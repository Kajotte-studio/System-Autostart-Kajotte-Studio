#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta (System Autostart Kajotte Studio) - Wallpaper Manager
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
License: GNU General Public License v3.0 (GPLv3)
Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ctypes
import json
import os
import platform
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

MODULE_DIR = Path(__file__).resolve().parent
BASE_DIR = MODULE_DIR.parent if MODULE_DIR.name.lower() == "tools" else MODULE_DIR
BASE_DIR_KEY = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
WALLPAPER_DIR = BASE_DIR / "images" / "wallpaper"
CONFIG_FILE = DATA_DIR / "wallpaper_config.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME

TEXTS = {
    "pl": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Menedżer tapety",
        "subtitle": "Wieloplatformowa zmiana tapety (offline-first)",
        "dir_label": "Katalog źródłowy:",
        "found_label": "Wykryte obrazy:",
        "no_files": "Brak plików graficznych w katalogu images/wallpaper.",
        "btn_refresh": "Odśwież listę",
        "btn_apply": "Ustaw wybraną tapetę",
        "btn_random": "Ustaw losową",
        "btn_lang": "EN",
        "btn_exit": "Zamknij",
        "status_ready": "Gotowy do pracy.",
        "status_applied": "Tapeta została zmieniona:",
        "status_select": "Najpierw wybierz plik z listy.",
        "status_no_dir": "Katalog images/wallpaper nie istnieje — utworzono pusty.",
        "status_error": "Nie udało się zmienić tapety:",
    },
    "en": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Wallpaper Manager",
        "subtitle": "Cross-platform wallpaper switcher (offline-first)",
        "dir_label": "Source directory:",
        "found_label": "Detected images:",
        "no_files": "No image files found in images/wallpaper.",
        "btn_refresh": "Refresh list",
        "btn_apply": "Set selected wallpaper",
        "btn_random": "Set random",
        "btn_lang": "PL",
        "btn_exit": "Close",
        "status_ready": "Ready.",
        "status_applied": "Wallpaper updated:",
        "status_select": "Please select a file from the list first.",
        "status_no_dir": "Directory images/wallpaper did not exist — created empty folder.",
        "status_error": "Failed to change wallpaper:",
    },
}

THEME = {
    "bg": "#121212",
    "surface": "#1e1e1e",
    "surface_alt": "#262626",
    "fg": "#e8e8e8",
    "fg_muted": "#9aa0a6",
    "accent": "#4f9cf9",
    "accent_hover": "#3a84de",
    "border": "#333333",
    "success": "#4caf50",
    "error": "#ef5350",
}

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()


def get_cli_lang() -> str | None:
    """Zwraca język z flagi --lang pl/en (lub --lang=pl / --lang=en)."""
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        lower = arg.lower()
        if lower == "--lang" and i + 1 < len(args):
            candidate = args[i + 1].lower()
            if candidate in TEXTS:
                return candidate
        if lower.startswith("--lang="):
            candidate = lower.split("=", 1)[1]
            if candidate in TEXTS:
                return candidate
    return None


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("lang", "pl")
                data.setdefault("last_wallpaper", "")
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"lang": "pl", "last_wallpaper": ""}


def save_config(cfg: dict) -> None:
    try:
        CONFIG_FILE.write_text(
            json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    except OSError:
        pass


def scan_wallpapers(directory: Path) -> tuple[list[Path], bool]:
    created = False
    if not directory.exists():
        directory.mkdir(parents=True, exist_ok=True)
        created = True

    files = sorted(
        (
            p
            for p in directory.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        ),
        key=lambda x: x.name.lower(),
    )
    return files, created


def set_wallpaper_os(image_path: Path) -> tuple[bool, str]:
    abs_path = str(image_path.resolve())
    system = platform.system()

    try:
        if system == "Windows":
            # SPI_SETDESKWALLPAPER = 20, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE = 3
            result = ctypes.windll.user32.SystemParametersInfoW(
                20, 0, abs_path, 3
            )
            if not result:
                return False, "SystemParametersInfoW returned 0"
            return True, ""

        if system == "Darwin":
            script = (
                'tell application "System Events" to tell every desktop to '
                f'set picture to "{abs_path}"'
            )
            subprocess.run(["osascript", "-e", script], check=True) # nosec B603
            return True, ""

        if system == "Linux":
            uri = image_path.resolve().as_uri()
            desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()

            if "gnome" in desktop or "ubuntu" in desktop:
                subprocess.run(
                    [
                        "gsettings",
                        "set",
                        "org.gnome.desktop.background",
                        "picture-uri",
                        uri,
                    ],
                    check=True,
                ) # nosec B603
                subprocess.run(
                    [
                        "gsettings",
                        "set",
                        "org.gnome.desktop.background",
                        "picture-uri-dark",
                        uri,
                    ],
                    check=False,
                ) # nosec B603
                return True, ""

            if "cinnamon" in desktop:
                subprocess.run(
                    [
                        "gsettings",
                        "set",
                        "org.cinnamon.desktop.background",
                        "picture-uri",
                        uri,
                    ],
                    check=True,
                ) # nosec B603
                return True, ""

            if "xfce" in desktop:
                subprocess.run(
                    [
                        "xfconf-query",
                        "-c",
                        "xfce4-desktop",
                        "-p",
                        "/backdrop/screen0/monitor0/workspace0/last-image",
                        "-s",
                        abs_path,
                    ],
                    check=True,
                ) # nosec B603
                return True, ""

            for cmd in (
                ["feh", "--bg-fill", abs_path],
                ["nitrogen", "--set-zoom-fill", abs_path],
            ):
                try:
                    subprocess.run(cmd, check=True) # nosec B603
                    return True, ""
                except FileNotFoundError:
                    continue

            return False, f"Unsupported Linux desktop: {desktop or 'unknown'}"

        return False, f"Unsupported OS: {system}"

    except (OSError, subprocess.CalledProcessError) as exc:
        return False, str(exc)


class WallpaperManagerApp(tk.Tk):
    def __init__(self, cfg: dict) -> None:
        super().__init__()
        self.cfg = cfg
        self.lang = cfg.get("lang", "pl")
        if self.lang not in TEXTS:
            self.lang = "pl"
        self.t = TEXTS[self.lang]
        self.wallpapers: list[Path] = []

        self.title(self.t["title"])
        self.geometry("620x460")
        self.minsize(540, 400)
        self.configure(bg=THEME["bg"])

        self._build_ui()
        self.refresh_list()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=THEME["surface"], padx=18, pady=12)
        header.pack(fill="x")

        title_box = tk.Frame(header, bg=THEME["surface"])
        title_box.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_box,
            text=self.t["title"],
            bg=THEME["surface"],
            fg=THEME["fg"],
            font=("Segoe UI", 13, "bold"),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            title_box,
            text=self.t["subtitle"],
            bg=THEME["surface"],
            fg=THEME["fg_muted"],
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x")

        tk.Button(
            header,
            text=self.t["btn_lang"],
            command=self.switch_language,
            bg=THEME["surface_alt"],
            fg=THEME["fg"],
            activebackground=THEME["border"],
            activeforeground=THEME["fg"],
            relief="flat",
            width=5,
            pady=4,
            cursor="hand2",
        ).pack(side="right")

        body = tk.Frame(self, bg=THEME["bg"], padx=18, pady=14)
        body.pack(fill="both", expand=True)

        info_text = f"{self.t['dir_label']}  {WALLPAPER_DIR.as_posix()}"
        tk.Label(
            body,
            text=info_text,
            bg=THEME["bg"],
            fg=THEME["fg_muted"],
            font=("Consolas", 9),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.count_label = tk.Label(
            body,
            text=f"{self.t['found_label']} 0",
            bg=THEME["bg"],
            fg=THEME["fg"],
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.count_label.pack(fill="x", pady=(0, 6))

        list_frame = tk.Frame(
            body,
            bg=THEME["surface"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )
        list_frame.pack(fill="both", expand=True, pady=(0, 12))

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            list_frame,
            bg=THEME["surface"],
            fg=THEME["fg"],
            selectbackground=THEME["accent"],
            selectforeground="#ffffff",
            highlightthickness=0,
            borderwidth=0,
            font=("Consolas", 10),
            yscrollcommand=scrollbar.set,
        )
        self.listbox.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        self.listbox.bind("<Double-Button-1>", lambda _e: self.apply_selected())
        scrollbar.config(command=self.listbox.yview)

        actions = tk.Frame(body, bg=THEME["bg"])
        actions.pack(fill="x", pady=(0, 10))

        tk.Button(
            actions,
            text=self.t["btn_apply"],
            command=self.apply_selected,
            bg=THEME["accent"],
            fg="#ffffff",
            activebackground=THEME["accent_hover"],
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            actions,
            text=self.t["btn_random"],
            command=self.apply_random,
            bg=THEME["surface_alt"],
            fg=THEME["fg"],
            activebackground=THEME["border"],
            activeforeground=THEME["fg"],
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            actions,
            text=self.t["btn_refresh"],
            command=self.refresh_list,
            bg=THEME["surface_alt"],
            fg=THEME["fg"],
            activebackground=THEME["border"],
            activeforeground=THEME["fg"],
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left")

        tk.Button(
            actions,
            text=self.t["btn_exit"],
            command=self.destroy,
            bg=THEME["surface_alt"],
            fg=THEME["fg_muted"],
            activebackground=THEME["border"],
            activeforeground=THEME["fg"],
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

        self.status_label = tk.Label(
            self,
            text=self.t["status_ready"],
            bg=THEME["surface"],
            fg=THEME["fg_muted"],
            font=("Segoe UI", 9),
            anchor="w",
            padx=18,
            pady=8,
        )
        self.status_label.pack(fill="x", side="bottom")

    def set_status(self, message: str, color: str | None = None) -> None:
        self.status_label.config(
            text=message, fg=color or THEME["fg_muted"]
        )

    def refresh_list(self) -> None:
        self.wallpapers, created = scan_wallpapers(WALLPAPER_DIR)
        self.listbox.delete(0, "end")

        for path in self.wallpapers:
            self.listbox.insert("end", path.name)

        self.count_label.config(
            text=f"{self.t['found_label']} {len(self.wallpapers)}"
        )

        if created:
            self.set_status(self.t["status_no_dir"])
        elif not self.wallpapers:
            self.set_status(self.t["no_files"])
        else:
            self.set_status(self.t["status_ready"])

    def apply_selected(self) -> None:
        selection = self.listbox.curselection()
        if not selection:
            self.set_status(self.t["status_select"], THEME["error"])
            return
        self._apply_path(self.wallpapers[selection[0]])

    def apply_random(self) -> None:
        if not self.wallpapers:
            self.set_status(self.t["no_files"], THEME["error"])
            return
        chosen = random.choice(self.wallpapers)
        self._apply_path(chosen)

    def _apply_path(self, path: Path) -> None:
        ok, err = set_wallpaper_os(path)
        if ok:
            self.cfg["last_wallpaper"] = path.name
            save_config(self.cfg)
            self.set_status(
                f"{self.t['status_applied']} {path.name}", THEME["success"]
            )
        else:
            self.set_status(f"{self.t['status_error']} {err}", THEME["error"])

    def switch_language(self) -> None:
        new_lang = "en" if self.lang == "pl" else "pl"
        self.cfg["lang"] = new_lang
        save_config(self.cfg)

        cmd = [sys.executable, str(Path(__file__).resolve()), "--lang", new_lang]
        self.destroy()
        subprocess.Popen(cmd) # nosec B603


def main() -> None:
    cfg = load_config()
    cli_lang = get_cli_lang()
    if cli_lang:
        cfg["lang"] = cli_lang
        save_config(cfg)

    app = WallpaperManagerApp(cfg)
    app.mainloop()


if __name__ == "__main__":
    main()