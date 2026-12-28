#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Tools Module: Site & Workspace Launcher
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Minimalistyczny menedżer skrótów do witryn online oraz lokalnych plików
     stron offline (od 1 do 100 wpisów) z zapisem w katalogu data/ i weryfikacją SAKS_SESSION_KEY.
[EN] Minimalist shortcut manager for online websites and local offline HTML
     files (1 to 100 entries) saved in data/ with SAKS_SESSION_KEY verification.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser


# Limity oraz systemowe ścieżki zapisu danych / Limits and system data storage paths
MAX_SITES = 100
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "site_launcher.json"

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_INPUT = "#0d1117"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BORDER_COLOR = "#334155"

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Tools — Menedżer witryn i zasobów",
        "subtitle": "Szybki dostęp do stron online oraz lokalnych plików index.html (offline)",
        "form_header": "Dodaj lub edytuj witrynę",
        "label_name": "Nazwa (opcjonalnie):",
        "label_url": "Adres online (URL):",
        "label_path": "Plik lokalny (offline):",
        "btn_browse": "Plik...",
        "btn_add": "Dodaj witrynę",
        "btn_save": "Zapisz zmiany",
        "btn_clear": "Wyczyść",
        "btn_online": "Online",
        "btn_offline": "Offline",
        "btn_edit": "Edytuj",
        "btn_delete": "Usuń",
        "btn_close": "Zamknij",
        "empty_state": "Lista jest pusta (0 / 100).\nWpisz pierwszy adres online lub wybierz lokalny plik index.html powyżej.",
        "err_title": "Błąd danych",
        "err_empty": "Podaj przynajmniej adres online (URL) lub lokalny plik (np. index.html).",
        "err_is_dir": "W trybie offline należy wskazać konkretny plik (np. index.html), a nie katalog.",
        "err_limit": "Osiągnięto maksymalny limit 100 witryn.",
        "err_missing_file": "Lokalny plik nie istnieje lub został przeniesiony:\n",
        "err_open": "Nie udało się otworzyć zasobu:\n",
        "confirm_del_title": "Potwierdzenie usunięcia",
        "confirm_del_msg": "Czy na pewno usunąć pozycję: ",
        "select_file": "Wybierz lokalny plik witryny (np. index.html)",
        "filter_html": "Pliki HTML",
        "filter_all": "Wszystkie pliki",
        "default_name": "Witryna"
    },
    "en": {
        "title": "SAKS Tools — Site & Workspace Launcher",
        "subtitle": "Quick access to online websites and local offline index.html files",
        "form_header": "Add or edit site",
        "label_name": "Name (optional):",
        "label_url": "Online URL:",
        "label_path": "Local file (offline):",
        "btn_browse": "File...",
        "btn_add": "Add site",
        "btn_save": "Save changes",
        "btn_clear": "Clear",
        "btn_online": "Online",
        "btn_offline": "Offline",
        "btn_edit": "Edit",
        "btn_delete": "Delete",
        "btn_close": "Close",
        "empty_state": "The list is empty (0 / 100).\nEnter your first online URL or select a local index.html file above.",
        "err_title": "Input Error",
        "err_empty": "Please provide at least an online URL or a local file (e.g. index.html).",
        "err_is_dir": "Offline mode requires selecting a specific file (e.g. index.html), not a directory.",
        "err_limit": "Maximum limit of 100 sites reached.",
        "err_missing_file": "Local file does not exist or was moved:\n",
        "err_open": "Failed to open resource:\n",
        "confirm_del_title": "Confirm Deletion",
        "confirm_del_msg": "Are you sure you want to remove: ",
        "select_file": "Select local website file (e.g. index.html)",
        "filter_html": "HTML Files",
        "filter_all": "All Files",
        "default_name": "Website"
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


def _verify_session(parent=None):
    """
    [PL] Strażnik sesji: sprawdza obecność SAKS_SESSION_KEY i wyświetla krótki
         komunikat PL/EN z pytaniem o uruchomienie login.py.
    [EN] Session guard: checks for SAKS_SESSION_KEY and displays a short
         PL/EN prompt asking whether to launch login.py.
    """
    session_key = os.environ.get("SAKS_SESSION_KEY", "").strip()
    if session_key:
        return True

    temp_root = None
    if parent is None:
        temp_root = tk.Tk()
        temp_root.withdraw()

    try:
        launch_login = messagebox.askyesno(
            "SAKS Beta — Login",
            "Wymagany jest login (login.py). Czy uruchomić teraz?\n\n"
            "Login (login.py) is required. Launch now?",
            parent=parent or temp_root
        )
        if launch_login:
            login_candidates = [
                BASE_DIR / "login.py",
                Path(__file__).resolve().parent / "login.py"
            ]
            login_script = next((p for p in login_candidates if p.is_file()), None)

            if login_script is not None:
                subprocess.Popen(
                    [sys.executable, str(login_script)],
                    cwd=str(login_script.parent)
                ) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta — Login",
                    "Nie znaleziono pliku login.py.\n"
                    "login.py file not found.",
                    parent=parent or temp_root
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()

    return False


def _load_sites():
    """
    [PL] Wczytuje listę witryn z pliku data/site_launcher.json. Na starcie zwraca pustą listę.
    [EN] Loads the site list from data/site_launcher.json. Returns an empty list on first launch.
    """
    if not DATA_FILE.exists():
        return []
    try:
        with DATA_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            return data[:MAX_SITES]
    except (OSError, json.JSONDecodeError):
        pass
    return []


def _save_sites(sites):
    """
    [PL] Zapisuje aktualną listę witryn do systemowego katalogu data/ projektu SAKS Beta.
    [EN] Saves the current site list into the SAKS Beta system data/ directory.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(sites[:MAX_SITES], handle, ensure_ascii=False, indent=4)


def _normalize_url(raw_url):
    """
    [PL] Dodaje prefiks https://, jeśli użytkownik wpisał adres bez protokołu.
    [EN] Prepends https:// if the user entered an address without a protocol.
    """
    cleaned = raw_url.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://", "file://")):
        return "https://" + cleaned
    return cleaned


def _derive_name(name, url, local_path, fallback):
    """
    [PL] Generuje czytelną nazwę wpisu z domeny lub folderu nadrzędnego pliku index.html.
    [EN] Generates a readable entry name from domain or parent folder of index.html.
    """
    if name.strip():
        return name.strip()
    if url:
        stripped = url.replace("https://", "").replace("http://", "").rstrip("/")
        return stripped.split("/")[0] or fallback
    if local_path:
        path_obj = Path(local_path)
        if path_obj.name.lower() in ("index.html", "index.htm") and path_obj.parent.name:
            return path_obj.parent.name
        return path_obj.name if path_obj.name else local_path
    return fallback


class SiteLauncherApp:
    """
    [PL] Główne okno modułu szybkiego uruchamiania stron WWW i lokalnych plików offline.
    [EN] Main window class for the quick website and local offline file launcher module.
    """

    def __init__(self, root, lang="pl"):
        """[PL] Inicjalizuje stan aplikacji i buduje interfejs. / [EN] Initializes app state and builds UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.sites = _load_sites()
        self.edit_index = None

        self.var_name = tk.StringVar()
        self.var_url = tk.StringVar()
        self.var_path = tk.StringVar()
        self.var_counter = tk.StringVar()

        self._configure_window()
        self._build_ui()
        self._refresh_list()

    def _t(self, key):
        """[PL] Zwraca tekst z aktywnego słownika języka. / [EN] Returns string from active language dict."""
        return UI_TEXTS[self.lang][key]

    def _configure_window(self):
        """[PL] Ustawia tytuł, wymiary i tło okna. / [EN] Configures window title, size, and background."""
        self.root.title(self._t("title"))
        self.root.geometry("760x580")
        self.root.minsize(640, 480)
        self.root.configure(bg=BG_MAIN)

    def _build_ui(self):
        """[PL] Tworzy układ nagłówka, formularza i przewijanej listy. / [EN] Builds header, form, and scrollable list."""
        # Sekcja nagłówka / Header section
        header_frame = tk.Frame(self.root, bg=BG_MAIN)
        header_frame.pack(fill="x", padx=20, pady=(16, 10))

        title_box = tk.Frame(header_frame, bg=BG_MAIN)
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
        self.lbl_subtitle.pack(fill="x", pady=(2, 0))

        # Licznik wpisów, przełącznik języka i przycisk zamknięcia / Counter, language switcher, and close button
        right_controls = tk.Frame(header_frame, bg=BG_MAIN)
        right_controls.pack(side="right")

        self.lbl_counter = tk.Label(
            right_controls,
            textvariable=self.var_counter,
            font=("Consolas", 10, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            padx=10,
            pady=4
        )
        self.lbl_counter.pack(side="left", padx=(0, 8))

        self.btn_lang = tk.Button(
            right_controls,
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

        self.btn_close = tk.Button(
            right_controls,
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
            command=self._close_module
        )
        self.btn_close.pack(side="left")

        # Formularz dodawania i edycji / Add and edit form card
        form_card = tk.Frame(
            self.root,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        form_card.pack(fill="x", padx=20, pady=(0, 12))

        self.lbl_form_header = tk.Label(
            form_card,
            text=self._t("form_header"),
            font=("Segoe UI", 10, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_form_header.grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(10, 8))

        # Pole nazwy / Name input field
        self.lbl_name = tk.Label(form_card, text=self._t("label_name"), fg=FG_MUTED, bg=BG_CARD, font=("Segoe UI", 9))
        self.lbl_name.grid(row=1, column=0, sticky="w", padx=(14, 8), pady=4)

        entry_name = tk.Entry(
            form_card,
            textvariable=self.var_name,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            font=("Segoe UI", 10)
        )
        entry_name.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=4, ipady=4)

        # Pole adresu URL / Online URL input field
        self.lbl_url = tk.Label(form_card, text=self._t("label_url"), fg=FG_MUTED, bg=BG_CARD, font=("Segoe UI", 9))
        self.lbl_url.grid(row=2, column=0, sticky="w", padx=(14, 8), pady=4)

        entry_url = tk.Entry(
            form_card,
            textvariable=self.var_url,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            font=("Segoe UI", 10)
        )
        entry_url.grid(row=2, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=4, ipady=4)

        # Pole lokalnego pliku offline / Local offline file input field
        self.lbl_path = tk.Label(form_card, text=self._t("label_path"), fg=FG_MUTED, bg=BG_CARD, font=("Segoe UI", 9))
        self.lbl_path.grid(row=3, column=0, sticky="w", padx=(14, 8), pady=4)

        entry_path = tk.Entry(
            form_card,
            textvariable=self.var_path,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            font=("Segoe UI", 10)
        )
        entry_path.grid(row=3, column=1, sticky="ew", padx=(0, 8), pady=4, ipady=4)

        self.btn_browse = tk.Button(
            form_card,
            text=self._t("btn_browse"),
            font=("Segoe UI", 9),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=ACCENT,
            activeforeground=BG_MAIN,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._browse_file
        )
        self.btn_browse.grid(row=3, column=2, sticky="e", padx=(0, 14), pady=4)

        # Przyciski akcji formularza / Form action buttons
        btn_row = tk.Frame(form_card, bg=BG_CARD)
        btn_row.grid(row=4, column=0, columnspan=3, sticky="e", padx=14, pady=(8, 12))

        self.btn_clear = tk.Button(
            btn_row,
            text=self._t("btn_clear"),
            font=("Segoe UI", 9),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._reset_form
        )
        self.btn_clear.pack(side="left", padx=(0, 8))

        self.btn_submit = tk.Button(
            btn_row,
            text=self._t("btn_add"),
            font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._save_entry
        )
        self.btn_submit.pack(side="left")

        form_card.columnconfigure(1, weight=1)

        # Przewijany kontener listy witryn / Scrollable site list container
        list_wrapper = tk.Frame(self.root, bg=BG_MAIN)
        list_wrapper.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        self.canvas = tk.Canvas(list_wrapper, bg=BG_MAIN, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(list_wrapper, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = tk.Frame(self.canvas, bg=BG_MAIN)

        self.scroll_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self._bind_mousewheel()

    def _bind_mousewheel(self):
        """[PL] Obsługuje przewijanie listy kółkiem myszy na Windows, macOS i Linux. / [EN] Binds mouse wheel scrolling across OS platforms."""
        def _on_wheel(event):
            if sys.platform == "darwin":
                self.canvas.yview_scroll(int(-1 * event.delta), "units")
            else:
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.canvas.bind_all("<MouseWheel>", _on_wheel)
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

    def _close_module(self):
        """[PL] Zamyka okno modułu. / [EN] Closes the module window."""
        self.root.destroy()

    def _toggle_language(self):
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.lbl_form_header.config(text=self._t("form_header"))
        self.lbl_name.config(text=self._t("label_name"))
        self.lbl_url.config(text=self._t("label_url"))
        self.lbl_path.config(text=self._t("label_path"))
        self.btn_browse.config(text=self._t("btn_browse"))
        self.btn_clear.config(text=self._t("btn_clear"))
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_submit.config(text=self._t("btn_save") if self.edit_index is not None else self._t("btn_add"))
        self._refresh_list()

    def _browse_file(self):
        """
        [PL] Otwiera okno wyboru konkretnego pliku witryny (domyślnie index.html).
        [EN] Opens native file dialog to select a website file (defaulting to index.html).
        """
        selected = filedialog.askopenfilename(
            title=self._t("select_file"),
            initialfile="index.html",
            filetypes=[
                (self._t("filter_html"), "*.html *.htm"),
                (self._t("filter_all"), "*.*")
            ]
        )
        if selected:
            self.var_path.set(selected)

    def _reset_form(self):
        """[PL] Czyści pola formularza i wychodzi z trybu edycji. / [EN] Clears form fields and exits edit mode."""
        self.edit_index = None
        self.var_name.set("")
        self.var_url.set("")
        self.var_path.set("")
        self.btn_submit.config(text=self._t("btn_add"))

    def _save_entry(self):
        """[PL] Waliduje dane (wymaga pliku, nie katalogu) i zapisuje wpis w data/site_launcher.json. / [EN] Validates input (file, not dir) and saves to data/site_launcher.json."""
        url = _normalize_url(self.var_url.get())
        local_path = self.var_path.get().strip()

        if not url and not local_path:
            messagebox.showwarning(self._t("err_title"), self._t("err_empty"))
            return

        if local_path and os.path.isdir(local_path):
            messagebox.showwarning(self._t("err_title"), self._t("err_is_dir"))
            return

        if self.edit_index is None and len(self.sites) >= MAX_SITES:
            messagebox.showwarning(self._t("err_title"), self._t("err_limit"))
            return

        fallback = f"{self._t('default_name')} #{len(self.sites) + 1}"
        title = _derive_name(self.var_name.get(), url, local_path, fallback)

        entry = {
            "name": title,
            "url": url,
            "path": local_path
        }

        if self.edit_index is not None:
            self.sites[self.edit_index] = entry
        else:
            self.sites.append(entry)

        _save_sites(self.sites)
        self._reset_form()
        self._refresh_list()

    def _start_edit(self, index):
        """[PL] Ładuje wybrany wpis do formularza edycji. / [EN] Loads selected entry into the edit form."""
        item = self.sites[index]
        self.edit_index = index
        self.var_name.set(item.get("name", ""))
        self.var_url.set(item.get("url", ""))
        self.var_path.set(item.get("path", ""))
        self.btn_submit.config(text=self._t("btn_save"))

    def _delete_entry(self, index):
        """[PL] Usuwa wpis po potwierdzeniu przez użytkownika. / [EN] Deletes entry after user confirmation."""
        item = self.sites[index]
        confirmed = messagebox.askyesno(
            self._t("confirm_del_title"),
            f"{self._t('confirm_del_msg')}{item.get('name', '')}?"
        )
        if not confirmed:
            return

        self.sites.pop(index)
        if self.edit_index == index:
            self._reset_form()
        elif self.edit_index is not None and self.edit_index > index:
            self.edit_index -= 1

        _save_sites(self.sites)
        self._refresh_list()

    def _open_online(self, url):
        """[PL] Otwiera adres WWW w domyślnej przeglądarce. / [EN] Opens website URL in default web browser."""
        if not url:
            return
        try:
            webbrowser.open(url)
        except Exception as exc:
            messagebox.showerror(self._t("err_title"), f"{self._t('err_open')}{exc}")

    def _open_offline(self, local_path):
        """
        [PL] Otwiera wskazany lokalny plik (np. index.html) bezpośrednio w domyślnej przeglądarce.
        [EN] Opens the specified local file (e.g. index.html) directly in the default browser.
        """
        if not local_path:
            return
        if not os.path.isfile(local_path):
            messagebox.showwarning(self._t("err_title"), f"{self._t('err_missing_file')}{local_path}")
            return

        try:
            if sys.platform.startswith("win"):
                os.startfile(local_path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", local_path]) # nosec B603
            else:
                subprocess.Popen(["xdg-open", local_path]) # nosec B603
        except Exception as exc:
            messagebox.showerror(self._t("err_title"), f"{self._t('err_open')}{exc}")

    def _refresh_list(self):
        """[PL] Odświeża widok kart witryn oraz licznik (0-100). / [EN] Refreshes site cards view and counter (0-100)."""
        self.var_counter.set(f"{len(self.sites)} / {MAX_SITES}")

        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        if not self.sites:
            empty_lbl = tk.Label(
                self.scroll_frame,
                text=self._t("empty_state"),
                font=("Segoe UI", 10),
                fg=FG_MUTED,
                bg=BG_MAIN,
                justify="center",
                pady=50
            )
            empty_lbl.pack(fill="both", expand=True)
            return

        for idx, item in enumerate(self.sites):
            card = tk.Frame(
                self.scroll_frame,
                bg=BG_CARD,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1
            )
            card.pack(fill="x", pady=(0, 8))

            info_col = tk.Frame(card, bg=BG_CARD)
            info_col.pack(side="left", fill="both", expand=True, padx=12, pady=8)

            name_lbl = tk.Label(
                info_col,
                text=f"{idx + 1}. {item.get('name', '')}",
                font=("Segoe UI", 10, "bold"),
                fg=FG_TEXT,
                bg=BG_CARD,
                anchor="w"
            )
            name_lbl.pack(fill="x")

            url_val = item.get("url", "")
            path_val = item.get("path", "")

            if url_val:
                tk.Label(
                    info_col,
                    text=f"WWW: {url_val}",
                    font=("Consolas", 8),
                    fg=ACCENT,
                    bg=BG_CARD,
                    anchor="w"
                ).pack(fill="x", pady=(2, 0))

            if path_val:
                tk.Label(
                    info_col,
                    text=f"FILE: {path_val}",
                    font=("Consolas", 8),
                    fg=FG_MUTED,
                    bg=BG_CARD,
                    anchor="w"
                ).pack(fill="x", pady=(1, 0))

            actions_col = tk.Frame(card, bg=BG_CARD)
            actions_col.pack(side="right", padx=10, pady=8)

            btn_online = tk.Button(
                actions_col,
                text=self._t("btn_online"),
                font=("Segoe UI", 8, "bold"),
                fg=BG_MAIN if url_val else FG_MUTED,
                bg=ACCENT if url_val else BTN_NEUTRAL,
                state="normal" if url_val else "disabled",
                relief="flat",
                padx=8,
                pady=4,
                cursor="hand2" if url_val else "arrow",
                command=lambda u=url_val: self._open_online(u)
            )
            btn_online.pack(side="left", padx=3)

            btn_offline = tk.Button(
                actions_col,
                text=self._t("btn_offline"),
                font=("Segoe UI", 8, "bold"),
                fg="#ffffff" if path_val else FG_MUTED,
                bg=BTN_GREEN if path_val else BTN_NEUTRAL,
                state="normal" if path_val else "disabled",
                relief="flat",
                padx=8,
                pady=4,
                cursor="hand2" if path_val else "arrow",
                command=lambda p=path_val: self._open_offline(p)
            )
            btn_offline.pack(side="left", padx=3)

            tk.Button(
                actions_col,
                text=self._t("btn_edit"),
                font=("Segoe UI", 8),
                fg=FG_TEXT,
                bg=BTN_NEUTRAL,
                relief="flat",
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda i=idx: self._start_edit(i)
            ).pack(side="left", padx=3)

            tk.Button(
                actions_col,
                text=self._t("btn_delete"),
                font=("Segoe UI", 8),
                fg="#ffffff",
                bg=BTN_RED,
                relief="flat",
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda i=idx: self._delete_entry(i)
            ).pack(side="left", padx=(3, 0))


def open_tool(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu po pozytywnej weryfikacji klucza sesji SAKS_SESSION_KEY.
    [EN] Module entry point after passing SAKS_SESSION_KEY session verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = SiteLauncherApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)