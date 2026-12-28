#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł podglądu licencji / License Viewer Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import argparse
import os
from pathlib import Path
import re
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

from version_data import APP_VERSION, SHORT_NAME

_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "LICENSE").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Wymagany jest login (login.py). Czy uruchomić teraz?\n\n"
        "Login (login.py) is required. Launch now?",
    ):
        _login_candidates = [BASE_DIR / "login.py", _SCRIPT_DIR / "login.py"]
        _login = next((p for p in _login_candidates if p.is_file()), None)
        if _login is not None:
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono pliku login.py.\n"
                "login.py file not found.",
            )

    _root.destroy()
    sys.exit()


LICENSE_PATH = (
    BASE_DIR / "LICENSE"
    if (BASE_DIR / "LICENSE").exists()
    else _SCRIPT_DIR / "LICENSE"
)
GITHUB_LICENSE_URL = (
    "https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/blob/main/LICENSE"
)
GITHUB_REPO_SHORT = "github.com/Kajotte-studio/System-Autostart-Kajotte-Studio ↗"

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BTN_NEUTRAL_HOVER = "#3b475c"
BORDER_COLOR = "#334155"
STATUS_OK = "#4ade80"
STATUS_ERR = "#f87171"

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Licencja GNU GPLv3",
        "subtitle": "System Autostart Kajotte Studio • Warunki wolnego oprogramowania",
        "btn_close": "Zamknij",
        "badge_spdx": "SPDX: GPL-3.0-or-later",
        "lbl_file": "Plik lokalny:",
        "lbl_repo": "Repozytorium:",
        "sec_doc": "Treść dokumentu (LICENSE)",
        "chk_wrap": "Zawijanie wierszy",
        "btn_github": "Otwórz na GitHub",
        "btn_copy": "Kopiuj treść",
        "status_ready": "Gotowy • Użyj Esc, aby zamknąć okno",
        "status_opened": "Otwarto treść licencji w domyślnej przeglądarce.",
        "status_copied": "Skopiowano pełną treść licencji do schowka.",
        "browser_err": "Błąd otwierania przeglądarki",
        "missing_msg": "Nie znaleziono pliku licencji:",
        "error_prefix": "Błąd odczytu pliku licencji"
    },
    "en": {
        "title": f"{SHORT_NAME} {APP_VERSION} — GNU GPLv3 License",
        "subtitle": "System Autostart Kajotte Studio • Free Software License Terms",
        "btn_close": "Close",
        "badge_spdx": "SPDX: GPL-3.0-or-later",
        "lbl_file": "Local file:",
        "lbl_repo": "Repository:",
        "sec_doc": "License Document (LICENSE)",
        "chk_wrap": "Word wrap",
        "btn_github": "Open on GitHub",
        "btn_copy": "Copy Text",
        "status_ready": "Ready • Press Esc to close window",
        "status_opened": "Opened license page in default browser.",
        "status_copied": "Full license text copied to clipboard.",
        "browser_err": "Browser error",
        "missing_msg": "License file not found:",
        "error_prefix": "Error reading license file"
    }
}


def _resolve_lang(explicit_lang=None):
    """
    [PL] Ustala język interfejsu z argumentu funkcji, CLI (--lang) lub zmiennej SAKS_LANG.
    [EN] Resolves UI language from function argument, CLI (--lang), or SAKS_LANG env variable.
    """
    if explicit_lang in ("pl", "en"):
        return explicit_lang

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", default=None)
    args, _ = parser.parse_known_args()

    candidate = (args.lang or os.environ.get("SAKS_LANG") or "pl").strip().lower()
    return "en" if candidate.startswith("en") else "pl"


def _load_license_text(lang: str) -> tuple[str, bool]:
    """
    [PL] Wczytuje zawartość pliku LICENSE. Zwraca (tekst, czy_wczytano).
    [EN] Reads LICENSE content. Returns (text, loaded_ok).
    """
    texts = UI_TEXTS[lang]
    if not LICENSE_PATH.exists():
        return f"{texts['missing_msg']}\n{LICENSE_PATH}", False

    try:
        return LICENSE_PATH.read_text(encoding="utf-8"), True
    except OSError as err:
        return f"{texts['error_prefix']}: {err}", False


class LicenseViewerApp:
    """
    [PL] Nowoczesne okno podglądu licencji GNU GPLv3 dla SAKS Beta.
    [EN] Modern GNU GPLv3 license viewer window for SAKS Beta.
    """

    def __init__(self, win: tk.Toplevel | tk.Tk, lang: str = "pl", parent: tk.Misc | None = None):
        """[PL] Inicjalizuje okno podglądu licencji. / [EN] Initializes license viewer window."""
        self.win = win
        self.parent = parent
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.font_size = 9
        self.var_wrap = tk.BooleanVar(value=True)
        self.var_status = tk.StringVar(value="")
        self._status_after_id = None
        self._license_content = ""
        self._license_loaded = False

        self._configure_styles()
        self._configure_window()
        self._build_ui()
        self._load_content()
        self._set_status(self._t("status_ready"), FG_MUTED, auto_reset=False)

    def _t(self, key: str) -> str:
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label from active language dictionary."""
        return UI_TEXTS[self.lang][key]

    def _configure_styles(self) -> None:
        """[PL] Konfiguruje ciemny styl pasków przewijania ttk. / [EN] Configures dark ttk scrollbar styles."""
        style = ttk.Style(self.win)
        try:
            if style.theme_use() != "clam":
                style.theme_use("clam")
        except tk.TclError:
            pass

        for orientation in ("Vertical", "Horizontal"):
            style_name = f"LicenseDark.{orientation}.TScrollbar"
            style.configure(
                style_name,
                gripcount=0,
                background=BTN_NEUTRAL,
                darkcolor=BG_CARD,
                lightcolor=BG_CARD,
                troughcolor=BG_PANEL,
                bordercolor=BORDER_COLOR,
                arrowcolor=FG_MUTED
            )
            style.map(
                style_name,
                background=[("active", ACCENT), ("pressed", ACCENT)],
                arrowcolor=[("active", BG_MAIN)]
            )

    def _configure_window(self) -> None:
        """[PL] Ustawia geometrię, centrowanie i skróty klawiszowe okna. / [EN] Configures window geometry, centering, and keybindings."""
        self.win.title(self._t("title"))
        self.win.configure(bg=BG_MAIN)
        self.win.minsize(680, 500)
        self.win.resizable(True, True)

        width, height = 840, 640
        if self.parent is not None:
            self.win.transient(self.parent)
            try:
                self.parent.update_idletasks()
                px = self.parent.winfo_rootx() + (self.parent.winfo_width() - width) // 2
                py = self.parent.winfo_rooty() + (self.parent.winfo_height() - height) // 2
                self.win.geometry(f"{width}x{height}+{max(20, px)}+{max(20, py)}")
            except tk.TclError:
                self.win.geometry(f"{width}x{height}")
        else:
            screen_w = self.win.winfo_screenwidth()
            screen_h = self.win.winfo_screenheight()
            pos_x = max(20, (screen_w - width) // 2)
            pos_y = max(20, (screen_h - height) // 2)
            self.win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")

        self.win.protocol("WM_DELETE_WINDOW", self.win.destroy)
        self.win.bind("<Escape>", lambda _e: self.win.destroy())

    def _build_ui(self) -> None:
        """[PL] Buduje nagłówek, kartę metadanych, czytnik licencji oraz pasek akcji. / [EN] Builds header, metadata card, license reader, and action bar."""
        # Górny nagłówek / Top header
        header = tk.Frame(self.win, bg=BG_MAIN)
        header.pack(fill="x", padx=20, pady=(16, 10))

        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box,
            text=self._t("title"),
            font=("Segoe UI", 14, "bold"),
            fg=ACCENT,
            bg=BG_MAIN,
            anchor="w"
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box,
            text=self._t("subtitle"),
            font=("Segoe UI", 9),
            fg=FG_MUTED,
            bg=BG_MAIN,
            anchor="w"
        )
        self.lbl_subtitle.pack(fill="x", pady=(1, 0))

        header_actions = tk.Frame(header, bg=BG_MAIN)
        header_actions.pack(side="right")

        self.btn_lang = tk.Button(
            header_actions,
            text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=ACCENT,
            activeforeground=BG_MAIN,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._toggle_language
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close_top = tk.Button(
            header_actions,
            text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg=BTN_RED,
            activebackground="#b91c1c",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self.win.destroy
        )
        self.btn_close_top.pack(side="left")

        # Karta metadanych pliku i repozytorium / File & repository metadata card
        meta_card = tk.Frame(
            self.win,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        meta_card.pack(fill="x", padx=20, pady=(0, 10))

        row_file = tk.Frame(meta_card, bg=BG_CARD)
        row_file.pack(fill="x", padx=12, pady=(8, 3))

        self.lbl_file_key = tk.Label(
            row_file,
            text=self._t("lbl_file"),
            font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_file_key.pack(side="left", padx=(0, 6))

        tk.Label(
            row_file,
            text=str(LICENSE_PATH),
            font=("Consolas", 8),
            fg=FG_TEXT,
            bg=BG_CARD
        ).pack(side="left")

        self.lbl_spdx_badge = tk.Label(
            row_file,
            text=self._t("badge_spdx"),
            font=("Consolas", 8, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            padx=8,
            pady=1
        )
        self.lbl_spdx_badge.pack(side="right")

        row_repo = tk.Frame(meta_card, bg=BG_CARD)
        row_repo.pack(fill="x", padx=12, pady=(2, 8))

        self.lbl_repo_key = tk.Label(
            row_repo,
            text=self._t("lbl_repo"),
            font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_repo_key.pack(side="left", padx=(0, 6))

        self.lbl_github_link = tk.Label(
            row_repo,
            text=GITHUB_REPO_SHORT,
            font=("Consolas", 8, "underline"),
            fg=ACCENT,
            bg=BG_CARD,
            cursor="hand2"
        )
        self.lbl_github_link.pack(side="left")
        self.lbl_github_link.bind("<Button-1>", lambda _e: self._open_github())
        self.lbl_github_link.bind("<Enter>", lambda _e: self.lbl_github_link.config(fg="#7dd3fc"))
        self.lbl_github_link.bind("<Leave>", lambda _e: self.lbl_github_link.config(fg=ACCENT))

        # Główna karta czytnika dokumentu / Main license reader card
        reader_card = tk.Frame(
            self.win,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        reader_card.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        reader_toolbar = tk.Frame(reader_card, bg=BG_CARD)
        reader_toolbar.pack(fill="x", padx=12, pady=(8, 6))

        self.lbl_sec_doc = tk.Label(
            reader_toolbar,
            text=self._t("sec_doc"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_doc.pack(side="left")

        view_controls = tk.Frame(reader_toolbar, bg=BG_CARD)
        view_controls.pack(side="right")

        self.chk_wrap = tk.Checkbutton(
            view_controls,
            text=self._t("chk_wrap"),
            variable=self.var_wrap,
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BG_CARD,
            selectcolor=BG_PANEL,
            activebackground=BG_CARD,
            activeforeground=FG_TEXT,
            cursor="hand2",
            command=self._toggle_wrap
        )
        self.chk_wrap.pack(side="left", padx=(0, 10))

        tk.Button(
            view_controls,
            text="A−",
            font=("Consolas", 8, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=ACCENT,
            activeforeground=BG_MAIN,
            relief="flat",
            padx=6,
            pady=1,
            cursor="hand2",
            command=lambda: self._change_font_size(-1)
        ).pack(side="left", padx=2)

        tk.Button(
            view_controls,
            text="A+",
            font=("Consolas", 8, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=ACCENT,
            activeforeground=BG_MAIN,
            relief="flat",
            padx=6,
            pady=1,
            cursor="hand2",
            command=lambda: self._change_font_size(1)
        ).pack(side="left", padx=(2, 0))

        # Kontener pola tekstowego i pasków przewijania / Text & scrollbars container
        text_container = tk.Frame(reader_card, bg=BG_CARD)
        text_container.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        text_container.rowconfigure(0, weight=1)
        text_container.columnconfigure(0, weight=1)

        self.text_box = tk.Text(
            text_container,
            wrap="word",
            font=("Consolas", self.font_size),
            fg=FG_TEXT,
            bg=BG_PANEL,
            insertbackground=ACCENT,
            selectbackground=ACCENT,
            selectforeground=BG_MAIN,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            relief="flat",
            padx=14,
            pady=12,
            spacing1=1,
            spacing3=2
        )
        self.text_box.grid(row=0, column=0, sticky="nsew")

        self.y_scrollbar = ttk.Scrollbar(
            text_container,
            orient="vertical",
            style="LicenseDark.Vertical.TScrollbar",
            command=self.text_box.yview
        )
        self.y_scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 0))

        self.x_scrollbar = ttk.Scrollbar(
            text_container,
            orient="horizontal",
            style="LicenseDark.Horizontal.TScrollbar",
            command=self.text_box.xview
        )
        self.x_scrollbar.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.x_scrollbar.grid_remove()

        self.text_box.configure(
            yscrollcommand=self.y_scrollbar.set,
            xscrollcommand=self.x_scrollbar.set
        )

        # Tagi formatowania nagłówków licencji / Formatting tags for license headings
        self.text_box.tag_configure(
            "gpl_title",
            foreground=ACCENT,
            font=("Consolas", self.font_size + 1, "bold")
        )
        self.text_box.tag_configure(
            "gpl_section",
            foreground="#f8fafc",
            font=("Consolas", self.font_size, "bold")
        )

        # Dolny pasek statusu i przycisków akcji / Bottom status & action bar
        footer = tk.Frame(self.win, bg=BG_MAIN)
        footer.pack(fill="x", padx=20, pady=(0, 16))

        self.lbl_status = tk.Label(
            footer,
            textvariable=self.var_status,
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_MAIN,
            anchor="w"
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.btn_github = tk.Button(
            footer,
            text=self._t("btn_github"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT,
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._open_github
        )
        self.btn_github.pack(side="left", padx=(8, 8))

        self.btn_copy = tk.Button(
            footer,
            text=self._t("btn_copy"),
            font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            activebackground="#7dd3fc",
            activeforeground=BG_MAIN,
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._copy_license
        )
        self.btn_copy.pack(side="left")

    def _load_content(self) -> None:
        """[PL] Wczytuje treść licencji i nakłada lekkie formatowanie nagłówków. / [EN] Loads license text and applies lightweight heading highlights."""
        self._license_content, self._license_loaded = _load_license_text(self.lang)
        self.text_box.configure(state="normal")
        self.text_box.delete("1.0", tk.END)
        self.text_box.insert("1.0", self._license_content)

        if self._license_loaded:
            lines = self._license_content.splitlines()
            section_pattern = re.compile(
                r"^(Preamble|TERMS AND CONDITIONS|END OF TERMS AND CONDITIONS|"
                r"How to Apply These Terms to Your New Programs|\d+\.\s+.+\.)$"
            )
            for idx, line in enumerate(lines, start=1):
                stripped = line.strip()
                if stripped in ("GNU GENERAL PUBLIC LICENSE", "Version 3, 29 June 2007"):
                    self.text_box.tag_add("gpl_title", f"{idx}.0", f"{idx}.end")
                elif section_pattern.match(stripped):
                    self.text_box.tag_add("gpl_section", f"{idx}.0", f"{idx}.end")

        self.text_box.configure(state="disabled")

    def _toggle_wrap(self) -> None:
        """[PL] Przełącza zawijanie wierszy w czytniku. / [EN] Toggles word wrapping in the license viewer."""
        if self.var_wrap.get():
            self.text_box.configure(wrap="word")
            self.x_scrollbar.grid_remove()
        else:
            self.text_box.configure(wrap="none")
            self.x_scrollbar.grid()

    def _change_font_size(self, delta: int) -> None:
        """[PL] Zmienia rozmiar czcionki tekstu licencji (8–13 pt). / [EN] Adjusts license text font size (8–13 pt)."""
        new_size = max(8, min(13, self.font_size + delta))
        if new_size == self.font_size:
            return
        self.font_size = new_size
        self.text_box.configure(font=("Consolas", self.font_size))
        self.text_box.tag_configure("gpl_title", font=("Consolas", self.font_size + 1, "bold"))
        self.text_box.tag_configure("gpl_section", font=("Consolas", self.font_size, "bold"))

    def _set_status(self, message: str, color: str = FG_MUTED, auto_reset: bool = True) -> None:
        """[PL] Wyświetla komunikat stanu na dole okna. / [EN] Updates bottom status message."""
        if self._status_after_id is not None:
            self.win.after_cancel(self._status_after_id)
            self._status_after_id = None

        self.lbl_status.configure(fg=color)
        self.var_status.set(message)

        if auto_reset:
            self._status_after_id = self.win.after(
                4000,
                lambda: self._set_status(self._t("status_ready"), FG_MUTED, auto_reset=False)
            )

    def _open_github(self) -> None:
        """[PL] Otwiera pełną treść licencji w repozytorium GitHub. / [EN] Opens the full license file on GitHub."""
        try:
            webbrowser.open(GITHUB_LICENSE_URL, new=2)
            self._set_status(self._t("status_opened"), STATUS_OK)
        except webbrowser.Error as err:
            self._set_status(f"{self._t('browser_err')}: {err}", STATUS_ERR)

    def _copy_license(self) -> None:
        """[PL] Kopiuje treść licencji do schowka systemowego. / [EN] Copies license text to system clipboard."""
        self.win.clipboard_clear()
        self.win.clipboard_append(self._license_content)
        self.win.update()
        self._set_status(self._t("status_copied"), STATUS_OK)

    def _toggle_language(self) -> None:
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.win.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_close_top.config(text=self._t("btn_close"))
        self.lbl_file_key.config(text=self._t("lbl_file"))
        self.lbl_repo_key.config(text=self._t("lbl_repo"))
        self.lbl_sec_doc.config(text=self._t("sec_doc"))
        self.chk_wrap.config(text=self._t("chk_wrap"))
        self.btn_github.config(text=self._t("btn_github"))
        self.btn_copy.config(text=self._t("btn_copy"))

        if not self._license_loaded:
            self._load_content()

        self._set_status(self._t("status_ready"), FG_MUTED, auto_reset=False)


def open_license_pl(parent: tk.Misc) -> LicenseViewerApp:
    """[PL] Otwiera okno podglądu pliku LICENSE dla wersji polskiej. / [EN] Opens LICENSE viewer in Polish."""
    win = tk.Toplevel(parent)
    return LicenseViewerApp(win, lang="pl", parent=parent)


def open_license_en(parent: tk.Misc) -> LicenseViewerApp:
    """[PL] Otwiera okno podglądu pliku LICENSE dla wersji angielskiej. / [EN] Opens LICENSE viewer in English."""
    win = tk.Toplevel(parent)
    return LicenseViewerApp(win, lang="en", parent=parent)


def open_tool(parent: tk.Misc | None = None, lang: str | None = None) -> LicenseViewerApp:
    """
    [PL] Uniwersalny punkt wejścia modułu (obsługuje uruchomienie samodzielne oraz z menu SAKS Beta).
    [EN] Universal module entry point (supports standalone execution and SAKS Beta menu launch).
    """
    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = LicenseViewerApp(window, lang=resolved_lang, parent=parent)
    if parent is None:
        window.mainloop()
    return app


if __name__ == "__main__":
    open_tool()