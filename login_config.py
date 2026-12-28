#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł podglądu rejestrów JSON / JSON Registry Viewer (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from collections.abc import Iterator
import json
import os
from pathlib import Path
import re
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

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
DATA_DIR = BASE_DIR / "data"

KNOWN_REGISTRIES = [
    DATA_DIR / "config" / "saks_config.json",
    DATA_DIR / "login" / "session_stats.json",
    BASE_DIR / "autostart_log.json",
]

# Stałe wymiary okna i limity wydajności / Fixed dimensions & performance limits
WINDOW_WIDTH = 780
WINDOW_HEIGHT = 560
MAX_DROPDOWN_ROWS = 10
MAX_RAW_PARSE_BYTES = 2_000_000
MAX_PREVIEW_CHARS = 350_000
MAX_SINGLE_LINE_LEN = 2_000
HIGHLIGHT_BATCH_SIZE = 2_000

# Paleta kolorów (Obsidian Slate) / Color palette
PALETTE = {
    "bg_main": "#11151c",
    "bg_panel": "#181e29",
    "bg_editor": "#0c0f14",
    "bg_btn": "#202736",
    "bg_btn_hover": "#2b3548",
    "bg_btn_active": "#1b3654",
    "border": "#2a3344",
    "accent": "#38bdf8",
    "accent_soft": "#1e3a5f",
    "text_primary": "#e6edf3",
    "text_muted": "#8b949e",
    "json_key": "#7dd3fc",
    "json_string": "#a7f3d0",
    "json_number": "#fbbf24",
    "json_bool": "#f472b6",
    "json_brace": "#94a3b8",
    "status_error": "#fca5a5",
}

_JSON_TOKEN_RE = re.compile(
    r'(?P<key>"(?:\\.|[^"\\])*")(?=\s*:)'
    r'|(?P<string>"(?:\\.|[^"\\])*")'
    r'|(?P<number>-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)'
    r'|(?P<bool>\b(?:true|false|null)\b)'
    r'|(?P<brace>[{}\[\]])'
)


def _discover_json_files() -> list[Path]:
    """Zwraca główne rejestry oraz wszelkie dodatkowe pliki .json z BASE_DIR i data/."""
    registries = list(KNOWN_REGISTRIES)
    seen = {p.resolve() for p in registries}

    extra_candidates: list[Path] = list(BASE_DIR.glob("*.json"))
    if DATA_DIR.exists() and DATA_DIR.is_dir():
        extra_candidates.extend(DATA_DIR.rglob("*.json"))

    for path in sorted(extra_candidates, key=lambda p: p.name.lower()):
        resolved = path.resolve()
        if resolved not in seen:
            registries.append(path)
            seen.add(resolved)

    return registries


def _load_json_text(
    target_path: Path,
    missing_msg: str,
    error_prefix: str,
    truncated_template: str,
) -> tuple[str, str]:
    """Wczytuje zawartość pliku JSON i zwraca (tekst, tryb_wyświetlania)."""
    if not target_path.exists():
        return f"{missing_msg}\n{target_path}", "error"

    try:
        file_size = target_path.stat().st_size
        if file_size > MAX_RAW_PARSE_BYTES:
            with target_path.open("r", encoding="utf-8", errors="replace") as fh:
                snippet = fh.read(MAX_PREVIEW_CHARS)
            notice = truncated_template.format(size=file_size)
            return f"{snippet}\n\n{notice}", "raw"

        raw_text = target_path.read_text(encoding="utf-8", errors="replace")
        try:
            parsed = json.loads(raw_text)
            formatted = json.dumps(parsed, indent=4, ensure_ascii=False)
            mode = "json"
        except json.JSONDecodeError:
            formatted = raw_text
            mode = "raw"

        if len(formatted) > MAX_PREVIEW_CHARS:
            notice = truncated_template.format(size=file_size)
            return f"{formatted[:MAX_PREVIEW_CHARS]}\n\n{notice}", mode

        return formatted, mode
    except OSError as err:
        return f"{error_prefix}: {err}", "error"


def _format_display_path(target_path: Path) -> str:
    """Zwraca czytelną ścieżkę względną względem katalogu SAKS, jeśli to możliwe."""
    try:
        return target_path.relative_to(BASE_DIR).as_posix()
    except ValueError:
        return str(target_path)


def _build_dropdown_labels(paths: list[Path]) -> list[str]:
    """Tworzy etykiety listy rozwijanej; dopisuje ścieżkę tylko przy duplikatach nazw."""
    name_counts: dict[str, int] = {}
    for p in paths:
        name_counts[p.name] = name_counts.get(p.name, 0) + 1

    labels: list[str] = []
    for p in paths:
        if name_counts[p.name] > 1:
            labels.append(f"{p.name}   ({_format_display_path(p)})")
        else:
            labels.append(p.name)
    return labels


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


def _center_window(win: tk.Toplevel, parent: tk.Misc) -> None:
    """Ustawia stały rozmiar okna i centruje je względem okna nadrzędnego lub ekranu."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()

    if parent.winfo_ismapped():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        pos_x = px + (pw - WINDOW_WIDTH) // 2
        pos_y = py + (ph - WINDOW_HEIGHT) // 2
    else:
        pos_x = (screen_w - WINDOW_WIDTH) // 2
        pos_y = (screen_h - WINDOW_HEIGHT) // 2

    pos_x = max(0, min(pos_x, screen_w - WINDOW_WIDTH))
    pos_y = max(0, min(pos_y, screen_h - WINDOW_HEIGHT))
    win.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{pos_x}+{pos_y}")


def _advance_line_col(
    text: str, start_pos: int, end_pos: int, line: int, col: int
) -> tuple[int, int]:
    """Przesuwa współrzędne (wiersz, kolumna) liniowo w czasie O(1) zamortyzowanym."""
    newlines = text.count("\n", start_pos, end_pos)
    if newlines == 0:
        return line, col + (end_pos - start_pos)
    last_nl = text.rfind("\n", start_pos, end_pos)
    return line + newlines, end_pos - last_nl - 1


def _has_overlong_line(content: str, limit: int = MAX_SINGLE_LINE_LEN) -> bool:
    """Sprawdza, czy tekst zawiera pojedynczą linię dłuższą niż podany limit."""
    pos = 0
    length = len(content)
    while pos < length:
        nl = content.find("\n", pos)
        if nl == -1:
            return (length - pos) > limit
        if (nl - pos) > limit:
            return True
        pos = nl + 1
    return False


def _open_config_window(
    parent: tk.Misc,
    title: str,
    selector_label: str,
    file_prefix: str,
    count_label: str,
    lines_label: str,
    missing_msg: str,
    error_prefix: str,
    truncated_template: str,
    refresh_label: str,
    close_label: str,
) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=PALETTE["bg_main"])
    win.resizable(False, False)
    win.transient(parent)
    _center_window(win, parent)

    after_jobs: dict[str, str | None] = {
        "fade": None,
        "sweep": None,
        "highlight": None,
    }
    dropdown_state: dict[str, tk.Frame | None] = {"panel": None}

    def cancel_job(name: str) -> None:
        job_id = after_jobs.get(name)
        if job_id is not None:
            try:
                win.after_cancel(job_id)
            except tk.TclError:
                pass
            after_jobs[name] = None

    def close_dropdown() -> None:
        panel = dropdown_state["panel"]
        dropdown_state["panel"] = None
        if panel is not None:
            try:
                if panel.winfo_exists():
                    panel.destroy()
            except tk.TclError:
                pass
        try:
            if win.winfo_exists():
                arrow_var.set("▾")
                if dropdown_box.winfo_exists():
                    dropdown_box.configure(highlightbackground=PALETTE["border"])
                if arrow_lbl.winfo_exists():
                    arrow_lbl.configure(bg=PALETTE["accent_soft"], fg=PALETTE["accent"])
        except tk.TclError:
            pass

    def handle_escape(_event: tk.Event | None = None) -> str:
        if dropdown_state["panel"] is not None:
            close_dropdown()
            return "break"
        win.destroy()
        return "break"

    win.bind("<Escape>", handle_escape)

    def cancel_all_jobs(event: tk.Event | None = None) -> None:
        if event is not None and event.widget is not win:
            return
        dropdown_state["panel"] = None
        for key in list(after_jobs):
            cancel_job(key)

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
        alpha = min(1.0, step / total_steps)
        try:
            win.attributes("-alpha", alpha)
        except tk.TclError:
            return
        if step < total_steps:
            after_jobs["fade"] = win.after(16, lambda: animate_fade(step + 1))

    # Główny kontener o zablokowanej propagacji rozmiaru
    container = tk.Frame(
        win,
        bg=PALETTE["bg_main"],
        padx=18,
        pady=16,
        width=WINDOW_WIDTH,
        height=WINDOW_HEIGHT,
    )
    container.pack(fill="both", expand=True)
    container.pack_propagate(False)

    # Górny pasek tytułowy
    top_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    top_bar.pack(fill="x")

    tk.Label(
        top_bar,
        text=title,
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=("Segoe UI", 12, "bold"),
        anchor="w",
    ).pack(side="left")

    count_var = tk.StringVar()
    tk.Label(
        top_bar,
        textvariable=count_var,
        bg=PALETTE["bg_panel"],
        fg=PALETTE["accent"],
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=3,
    ).pack(side="right")

    # Animowany pasek akcentu (Canvas)
    accent_canvas = tk.Canvas(
        container,
        height=2,
        bg=PALETTE["border"],
        highlightthickness=0,
        bd=0,
    )
    accent_canvas.pack(fill="x", pady=(8, 12))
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

    # Pasek wyboru rejestru (rozwijana lista + nawigacja ◀ / ▶)
    selector_row = tk.Frame(container, bg=PALETTE["bg_main"])
    selector_row.pack(fill="x", pady=(0, 10))

    dropdown_box = tk.Frame(
        selector_row,
        bg=PALETTE["bg_btn"],
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
        cursor="hand2",
    )
    dropdown_box.pack(side="left", fill="x", expand=True)

    prefix_lbl = tk.Label(
        dropdown_box,
        text=f"{selector_label}:",
        bg=PALETTE["bg_btn"],
        fg=PALETTE["text_muted"],
        font=("Segoe UI", 9),
        padx=10,
        pady=7,
        cursor="hand2",
    )
    prefix_lbl.pack(side="left")

    selected_name_var = tk.StringVar()
    selected_name_lbl = tk.Label(
        dropdown_box,
        textvariable=selected_name_var,
        bg=PALETTE["bg_btn"],
        fg=PALETTE["text_primary"],
        font=("Segoe UI", 9, "bold"),
        anchor="w",
        pady=7,
        cursor="hand2",
    )
    selected_name_lbl.pack(side="left", fill="x", expand=True)

    arrow_var = tk.StringVar(value="▾")
    arrow_lbl = tk.Label(
        dropdown_box,
        textvariable=arrow_var,
        bg=PALETTE["accent_soft"],
        fg=PALETTE["accent"],
        font=("Segoe UI", 10, "bold"),
        padx=12,
        pady=7,
        cursor="hand2",
    )
    arrow_lbl.pack(side="right")

    position_var = tk.StringVar()
    position_lbl = tk.Label(
        dropdown_box,
        textvariable=position_var,
        bg=PALETTE["bg_btn"],
        fg=PALETTE["text_muted"],
        font=("Consolas", 9),
        padx=10,
        pady=7,
        cursor="hand2",
    )
    position_lbl.pack(side="right")

    def set_dropdown_hover(hovered: bool) -> None:
        if dropdown_state["panel"] is not None:
            return
        bg = PALETTE["bg_btn_hover"] if hovered else PALETTE["bg_btn"]
        border = PALETTE["accent"] if hovered else PALETTE["border"]
        dropdown_box.configure(bg=bg, highlightbackground=border)
        prefix_lbl.configure(bg=bg)
        selected_name_lbl.configure(bg=bg)
        position_lbl.configure(bg=bg)

    def make_nav_button(symbol: str, step_delta: int) -> tk.Button:
        btn = tk.Button(
            selector_row,
            text=symbol,
            width=3,
            font=("Segoe UI", 9, "bold"),
            bg=PALETTE["bg_btn"],
            fg=PALETTE["text_primary"],
            activebackground=PALETTE["bg_btn_hover"],
            activeforeground=PALETTE["accent"],
            disabledforeground=PALETTE["text_muted"],
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            command=lambda: step_registry(step_delta),
        )
        btn.bind(
            "<Enter>",
            lambda _e: btn.configure(
                bg=PALETTE["bg_btn_hover"], highlightbackground=PALETTE["accent"]
            )
            if str(btn["state"]) == "normal"
            else None,
        )
        btn.bind(
            "<Leave>",
            lambda _e: btn.configure(
                bg=PALETTE["bg_btn"], highlightbackground=PALETTE["border"]
            ),
        )
        return btn

    prev_btn = make_nav_button("◀", -1)
    prev_btn.pack(side="left", padx=(6, 0))

    next_btn = make_nav_button("▶", 1)
    next_btn.pack(side="left", padx=(4, 0))

    # Pasek metadanych wybranego pliku
    meta_bar = tk.Frame(
        container,
        bg=PALETTE["bg_panel"],
        padx=10,
        pady=6,
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    meta_bar.pack(fill="x", pady=(0, 8))

    header_var = tk.StringVar()
    tk.Label(
        meta_bar,
        textvariable=header_var,
        bg=PALETTE["bg_panel"],
        fg=PALETTE["text_primary"],
        font=("Consolas", 9),
        anchor="w",
    ).pack(side="left", fill="x", expand=True)

    stats_var = tk.StringVar()
    tk.Label(
        meta_bar,
        textvariable=stats_var,
        bg=PALETTE["bg_panel"],
        fg=PALETTE["text_muted"],
        font=("Segoe UI", 9),
        anchor="e",
    ).pack(side="right", padx=(8, 0))

    # Dolny pasek przycisków akcji (pakowany przed polem tekstowym, aby zawsze był widoczny)
    actions_frame = tk.Frame(container, bg=PALETTE["bg_main"])
    actions_frame.pack(side="bottom", fill="x", pady=(12, 0))

    # Pole podglądu zawartości JSON
    text_frame = tk.Frame(
        container,
        bg=PALETTE["bg_editor"],
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    text_frame.pack(fill="both", expand=True)

    y_scrollbar = tk.Scrollbar(text_frame, orient="vertical")
    y_scrollbar.pack(side="right", fill="y")

    x_scrollbar = tk.Scrollbar(text_frame, orient="horizontal")
    x_scrollbar.pack(side="bottom", fill="x")

    text_box = tk.Text(
        text_frame,
        wrap="none",
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        font=("Consolas", 10),
        relief="flat",
        bd=0,
        yscrollcommand=y_scrollbar.set,
        xscrollcommand=x_scrollbar.set,
        padx=12,
        pady=10,
    )
    text_box.pack(side="left", fill="both", expand=True)
    y_scrollbar.config(command=text_box.yview)
    x_scrollbar.config(command=text_box.xview)

    # Konfiguracja tagów kolorowania składni
    text_box.tag_configure("key", foreground=PALETTE["json_key"])
    text_box.tag_configure("string", foreground=PALETTE["json_string"])
    text_box.tag_configure("number", foreground=PALETTE["json_number"])
    text_box.tag_configure("bool", foreground=PALETTE["json_bool"])
    text_box.tag_configure("brace", foreground=PALETTE["json_brace"])
    text_box.tag_configure("status_error", foreground=PALETTE["status_error"])

    def schedule_json_highlighting(content: str, mode: str) -> None:
        """Koloruje składnię liniowo w czasie O(N) bez blokowania pętli zdarzeń."""
        cancel_job("highlight")

        if mode == "error":
            text_box.tag_add("status_error", "1.0", "end")
            return

        if mode != "json":
            return

        matches_iter: Iterator[re.Match[str]] = _JSON_TOKEN_RE.finditer(content)
        cursor_state = {"pos": 0, "line": 1, "col": 0}

        def process_batch() -> None:
            if not win.winfo_exists():
                return

            pos = cursor_state["pos"]
            line = cursor_state["line"]
            col = cursor_state["col"]
            processed = 0

            for match in matches_iter:
                tag_name = match.lastgroup
                if not tag_name:
                    continue

                m_start = match.start()
                m_end = match.end()
                line, col = _advance_line_col(content, pos, m_start, line, col)
                start_idx = f"{line}.{col}"
                line, col = _advance_line_col(content, m_start, m_end, line, col)
                end_idx = f"{line}.{col}"
                pos = m_end

                text_box.tag_add(tag_name, start_idx, end_idx)
                processed += 1
                if processed >= HIGHLIGHT_BATCH_SIZE:
                    cursor_state["pos"] = pos
                    cursor_state["line"] = line
                    cursor_state["col"] = col
                    after_jobs["highlight"] = win.after(1, process_batch)
                    return

            after_jobs["highlight"] = None

        process_batch()

    registry_state: dict[str, object] = {
        "files": [],
        "labels": [],
        "index": 0,
        "current_path": KNOWN_REGISTRIES[0],
    }

    def select_by_index(index: int, animate: bool = True) -> None:
        files: list[Path] = registry_state["files"]  # type: ignore[assignment]
        labels: list[str] = registry_state["labels"]  # type: ignore[assignment]
        if not files:
            return

        cancel_job("highlight")
        safe_idx = index % len(files)
        target_path = files[safe_idx]
        registry_state["index"] = safe_idx
        registry_state["current_path"] = target_path

        selected_name_var.set(labels[safe_idx])
        position_var.set(f"{safe_idx + 1}/{len(files)}")
        header_var.set(f"{file_prefix}: {_format_display_path(target_path)}")

        content, mode = _load_json_text(
            target_path, missing_msg, error_prefix, truncated_template
        )
        line_count = content.count("\n") + 1
        byte_size = target_path.stat().st_size if target_path.exists() else 0
        stats_var.set(f"{byte_size} B  |  {lines_label}: {line_count}")

        wrap_mode = "char" if _has_overlong_line(content) else "none"
        text_box.configure(state="normal", wrap=wrap_mode)
        text_box.delete("1.0", "end")
        text_box.insert("1.0", content)
        schedule_json_highlighting(content, mode)
        text_box.configure(state="disabled")

        if animate:
            run_accent_sweep(0)

    def step_registry(delta: int) -> None:
        close_dropdown()
        current_idx: int = registry_state["index"]  # type: ignore[assignment]
        select_by_index(current_idx + delta, animate=True)

    def open_dropdown() -> None:
        files: list[Path] = registry_state["files"]  # type: ignore[assignment]
        labels: list[str] = registry_state["labels"]  # type: ignore[assignment]
        current_idx: int = registry_state["index"]  # type: ignore[assignment]
        if not files:
            return

        close_dropdown()
        win.update_idletasks()

        panel = tk.Frame(
            container,
            bg=PALETTE["bg_panel"],
            highlightbackground=PALETTE["accent"],
            highlightthickness=1,
        )
        dropdown_state["panel"] = panel

        arrow_var.set("▴")
        dropdown_box.configure(highlightbackground=PALETTE["accent"])
        arrow_lbl.configure(bg=PALETTE["accent"], fg=PALETTE["bg_main"])

        visible_rows = min(len(labels), MAX_DROPDOWN_ROWS)

        if len(labels) > MAX_DROPDOWN_ROWS:
            list_scroll = tk.Scrollbar(panel, orient="vertical")
            list_scroll.pack(side="right", fill="y")
        else:
            list_scroll = None

        listbox = tk.Listbox(
            panel,
            height=visible_rows,
            bg=PALETTE["bg_panel"],
            fg=PALETTE["text_primary"],
            selectbackground=PALETTE["bg_btn_active"],
            selectforeground=PALETTE["accent"],
            activestyle="none",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=0,
            exportselection=False,
            cursor="hand2",
            yscrollcommand=list_scroll.set if list_scroll else None,
        )
        listbox.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        if list_scroll:
            list_scroll.config(command=listbox.yview)

        for lbl in labels:
            listbox.insert("end", f"  {lbl}")

        listbox.selection_set(current_idx)
        listbox.activate(current_idx)
        listbox.see(current_idx)

        drop_x = selector_row.winfo_x()
        drop_y = selector_row.winfo_y() + selector_row.winfo_height() + 2
        drop_w = dropdown_box.winfo_width()
        panel.place(x=drop_x, y=drop_y, width=drop_w)
        panel.lift()

        def confirm_choice(idx: int | None = None) -> None:
            if idx is None:
                sel = listbox.curselection()
                idx = int(sel[0]) if sel else current_idx
            close_dropdown()
            select_by_index(idx, animate=True)

        def on_motion(event: tk.Event) -> None:
            hovered_idx = listbox.nearest(event.y)
            if 0 <= hovered_idx < len(labels):
                listbox.selection_clear(0, "end")
                listbox.selection_set(hovered_idx)
                listbox.activate(hovered_idx)

        def on_click_release(event: tk.Event) -> None:
            clicked_idx = listbox.nearest(event.y)
            if 0 <= clicked_idx < len(labels):
                confirm_choice(clicked_idx)

        def on_mousewheel(event: tk.Event) -> str:
            if event.delta:
                listbox.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        listbox.bind("<Motion>", on_motion)
        listbox.bind("<ButtonRelease-1>", on_click_release)
        listbox.bind("<Return>", lambda _e: confirm_choice())
        listbox.bind("<KP_Enter>", lambda _e: confirm_choice())
        listbox.bind("<Escape>", lambda _e: close_dropdown())
        listbox.bind("<MouseWheel>", on_mousewheel)
        listbox.bind(
            "<Button-4>", lambda _e: (listbox.yview_scroll(-1, "units"), "break")[1]
        )
        listbox.bind(
            "<Button-5>", lambda _e: (listbox.yview_scroll(1, "units"), "break")[1]
        )

        listbox.focus_set()

    def toggle_dropdown(_event: tk.Event | None = None) -> None:
        if dropdown_state["panel"] is not None:
            close_dropdown()
        else:
            open_dropdown()

    def on_window_click(event: tk.Event) -> None:
        if dropdown_state["panel"] is None:
            return
        if _is_descendant(event.widget, dropdown_box) or _is_descendant(
            event.widget, dropdown_state["panel"]
        ):
            return
        close_dropdown()

    win.bind("<Button-1>", on_window_click, add="+")

    dropdown_box.bind("<Button-1>", toggle_dropdown)
    dropdown_box.bind("<Enter>", lambda _e: set_dropdown_hover(True))
    dropdown_box.bind("<Leave>", lambda _e: set_dropdown_hover(False))
    for child in dropdown_box.winfo_children():
        child.bind("<Button-1>", toggle_dropdown)
        child.bind("<Enter>", lambda _e: set_dropdown_hover(True))
        child.bind("<Leave>", lambda _e: set_dropdown_hover(False))

    def refresh_registries(animate: bool = True) -> None:
        close_dropdown()
        discovered = _discover_json_files()
        labels = _build_dropdown_labels(discovered)
        prev_path: Path = registry_state["current_path"]  # type: ignore[assignment]

        registry_state["files"] = discovered
        registry_state["labels"] = labels
        count_var.set(f"{count_label}: {len(discovered)}")

        nav_state = "normal" if len(discovered) > 1 else "disabled"
        prev_btn.configure(state=nav_state)
        next_btn.configure(state=nav_state)

        target_idx = 0
        for idx, p in enumerate(discovered):
            if p == prev_path:
                target_idx = idx
                break

        select_by_index(target_idx, animate=animate)

    refresh_registries(animate=False)

    def create_action_button(
        parent_frame: tk.Misc, text: str, command: object, primary: bool = False
    ) -> tk.Button:
        base_bg = PALETTE["accent_soft"] if primary else PALETTE["bg_btn"]
        hover_bg = "#254975" if primary else PALETTE["bg_btn_hover"]
        fg_color = PALETTE["accent"] if primary else PALETTE["text_primary"]
        border_color = PALETTE["accent"] if primary else PALETTE["border"]

        btn = tk.Button(
            parent_frame,
            text=text,
            width=16,
            font=("Segoe UI", 9, "bold"),
            bg=base_bg,
            fg=fg_color,
            activebackground=hover_bg,
            activeforeground=fg_color,
            relief="flat",
            bd=0,
            pady=7,
            cursor="hand2",
            highlightbackground=border_color,
            highlightthickness=1,
            command=command,
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=base_bg))
        return btn

    btn_box = tk.Frame(actions_frame, bg=PALETTE["bg_main"])
    btn_box.pack()

    create_action_button(
        btn_box,
        refresh_label,
        command=lambda: refresh_registries(animate=True),
        primary=True,
    ).pack(side="left", padx=6)

    create_action_button(
        btn_box,
        close_label,
        command=win.destroy,
        primary=False,
    ).pack(side="left", padx=6)

    animate_fade(1)
    run_accent_sweep(0)


def open_config_pl(parent: tk.Misc) -> None:
    """Otwiera okno podglądu rejestrów JSON dla wersji polskiej."""
    _open_config_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Rejestry JSON",
        selector_label="Rejestr",
        file_prefix="Plik",
        count_label="Rejestry",
        lines_label="Linie",
        missing_msg="Nie znaleziono pliku:",
        error_prefix="Błąd odczytu pliku",
        truncated_template="... [Podgląd ograniczony do 350 KB — pełny rozmiar pliku: {size} B]",
        refresh_label="Odśwież",
        close_label="Zamknij",
    )


def open_config_en(parent: tk.Misc) -> None:
    """Opens the JSON registries viewer window for the English version."""
    _open_config_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — JSON Registries",
        selector_label="Registry",
        file_prefix="File",
        count_label="Registries",
        lines_label="Lines",
        missing_msg="File not found:",
        error_prefix="Error reading file",
        truncated_template="... [Preview truncated to 350 KB — full file size: {size} B]",
        refresh_label="Refresh",
        close_label="Close",
    )