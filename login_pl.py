#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3 - PL)
Moduł startowy: login_pl.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import platform
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from version_data import SYSTEM_NAME, APP_VERSION, APP_NAME, COPYRIGHT_YEARS, SITE_URL, VERSION_INFO_PL, FULL_NAME, SHORT_NAME
from login_tools import open_tools_pl
from login_config import open_config_pl
from login_online import open_links_pl
from login_info import open_info_pl
from saks_license import open_license_pl
from shutdown import shutdown_device_pl
from assistant import open_assistant_pl
from download import open_download_pl
from update import open_update_pl
from login_calc import open_calc_pl
from login_guide import open_poradnik_pl
from login_entertainment import open_entertainment_pl
from login_time import open_time_pl
from tools import open_tools2_pl
from saks_report import open_raport_pl

try:
    from time_tools.calendar import get_upcoming_events
except ImportError:
    try:
        from time_tools.kalendarz import get_upcoming_events
    except ImportError:
        get_upcoming_events = None

try:
    from kajotte_tools import Colors, Tokens
except ImportError:
    print(f"""
[{SYSTEM_NAME}] Wymagany pakiet 'kajotte-studio-tools' nie jest zainstalowany.

Zainstaluj go poleceniem: 
pip install kajotte-studio-tools

Informacje:
https://github.com/Kajotte-studio/Python-colors
""")
    input("Naciśnij ENTER, aby zakończyć działanie programu.\n")
    sys.exit(1)

MAX_ATTEMPTS = 3

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
STATS_PATH = BASE_DIR / "data" / "login" / "session_stats.json"
MY_MODULE_PATH = BASE_DIR / "data" / "config" / "my_module.json"

BG_DEFAULT = "antiquewhite"
BG_ALARM = "tomato"


if not os.environ.get("SAKS_SESSION_KEY"):
    root = tk.Tk()
    root.withdraw()  # Ukrywa puste okno pomocnicze w tle

    if messagebox.askyesno(SHORT_NAME, "Czy uruchomić login.py?"):
        katalog_biezacy = Path(__file__).resolve().parent
        # Szuka login.py w tym samym folderze lub folder wyżej (dla podfolderów z modułami)
        sciezka_login = katalog_biezacy / "login.py"
        if not sciezka_login.exists():
            sciezka_login = katalog_biezacy.parent / "login.py"

        if sciezka_login.exists():
            subprocess.Popen([sys.executable, str(sciezka_login)], cwd=str(sciezka_login.parent)) # nosec B603
        else:
            messagebox.showerror(SHORT_NAME, "Nie znaleziono pliku login.py.")

    root.destroy()
    sys.exit()
    

def enable_ansi_colors() -> None:
    """Włącza obsługę sekwencji ANSI w konsoli Windows."""
    if os.name == "nt":
        os.system("") # nosec B605

def colorize(text: str, color_attr: str) -> str:
    """Formatuje tekst z wykorzystaniem kajotte_tools (Colors)."""
    code = getattr(Colors, color_attr, "")
    reset = getattr(Colors, "RESET", getattr(Tokens, "RESET", ""))
    if not code:
        return text
    return f"{code}{text}{reset}"

def clear_terminal() -> None:
    """Czyści okno terminala niezależnie od systemu operacyjnego."""
    try:
        os.system("cls" if os.name == "nt" else "clear") # nosec B605
    except OSError:
        print("\n" * 40)

def load_system_config() -> dict:
    """Wczytuje konfigurację użytkownika utworzoną przez moduł setup."""
    try:
        raw_data = CONFIG_PATH.read_text(encoding="utf-8")
        config = json.loads(raw_data)
    except FileNotFoundError:
        print(colorize(f"\n[{SYSTEM_NAME}] Brak pliku konfiguracyjnego systemu.", "RED"))
        print("Uruchom najpierw instalator: python setup.py\n")
        input("\nNaciśnij ENTER, aby zakończyć działanie programu.\n")
        sys.exit(1)
    except (PermissionError, OSError, json.JSONDecodeError) as err:
        print(colorize(f"\n[{SYSTEM_NAME}] Błąd odczytu konfiguracji: {err}", "RED"))
        print("Uruchom ponownie: python setup.py\n")
        input("\nNaciśnij ENTER, aby zakończyć działanie programu.\n")
        sys.exit(1)

    required_keys = ("username", "password_hash", "salt")
    if not all(key in config and config[key] for key in required_keys):
        print(colorize(f"\n[{SYSTEM_NAME}] Niekompletna konfiguracja systemu.", "RED"))
        print("Uruchom ponownie: python setup.py\n")
        input("\nNaciśnij ENTER, aby zakończyć działanie programu.\n")
        sys.exit(1)

    return config

def verify_password(plain_password: str, salt_hex: str, expected_hash: str) -> bool:
    """Weryfikuje hasło użytkownika przy użyciu PBKDF2-HMAC-SHA256."""
    try:
        salt = bytes.fromhex(salt_hex)
        derived = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100_000).hex()
        return hmac.compare_digest(derived, expected_hash)
    except ValueError:
        return False

def update_session_stats() -> int:
    """Bezpiecznie aktualizuje licznik uruchomień w katalogu data/login."""
    stats = {"total_runs": 0, "last_start": ""}
    try:
        STATS_PATH.parent.mkdir(parents=True, exist_ok=True)
        if STATS_PATH.exists():
            stats.update(json.loads(STATS_PATH.read_text(encoding="utf-8")))
        stats["total_runs"] = int(stats.get("total_runs", 0)) + 1
        stats["last_start"] = datetime.now().isoformat(timespec="seconds")
        STATS_PATH.write_text(json.dumps(stats, indent=4), encoding="utf-8")
    except (FileNotFoundError, PermissionError, OSError, ValueError, json.JSONDecodeError):
        pass
    return int(stats.get("total_runs", 1))

class SaksLoginGPLPL:
    f"""Panel logowania pełnego systemu {SYSTEM_NAME} (GNU GPLv3 - PL)."""

    def __init__(self, root: tk.Tk, config: dict) -> None:
        self.root = root
        self.config = config
        self.attempts_left = MAX_ATTEMPTS
        self.logged_in = False
        self.login_time = None
        self.start_time = datetime.now()
        self.date_str = self.start_time.strftime("%d.%m.%Y")
        self.total_runs = update_session_stats()
        self.upcoming_events: list[dict] = []

        self.font_main = ("TkDefaultFont", 10)
        self.font_entry = ("TkDefaultFont", 11)
        self.font_btn = ("TkDefaultFont", 9)

        self.root.title(f"| {SYSTEM_NAME} [GPLv3] | {SITE_URL} |")
        self.root.configure(bg=BG_DEFAULT)
        self.root.resizable(False, False)
        self._center_window(465, 65)

        self._build_login_widgets()
        self.print_banner()

    def _center_window(self, width: int, height: int) -> None:
        """Centruje okno na aktywnym ekranie."""
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = max(0, (screen_w // 2) - (width // 2))
        pos_y = max(0, (screen_h // 2) - (height // 2))
        self.root.geometry(f"{width}x{height}+{pos_x}+{pos_y}")

    def _build_login_widgets(self) -> None:
        """Tworzy podstawowy pasek logowania (465x65)."""
        self.lbl_user = tk.Label(
            self.root, text="Użytkownik:", font=self.font_main, bg=BG_DEFAULT, width=14
        )
        self.lbl_user.grid(row=0, column=0, pady=1, padx=1)

        self.lbl_pass = tk.Label(
            self.root, text="Hasło:", font=self.font_main, bg=BG_DEFAULT, width=14
        )
        self.lbl_pass.grid(row=1, column=0, pady=1, padx=1)

        self.entry_user = tk.Entry(self.root, width=14, font=self.font_entry)
        self.entry_user.grid(row=0, column=1, pady=1, padx=1)

        self.entry_pass = tk.Entry(self.root, width=14, font=self.font_entry, show="*")
        self.entry_pass.grid(row=1, column=1, pady=1, padx=1)

        self.btn_submit = tk.Button(
            self.root,
            text="Wprowadź",
            width=15,
            background="palegoldenrod",
            font=self.font_btn,
            command=self.handle_login,
        )
        self.btn_submit.grid(row=0, column=2, pady=1, padx=1)

        self.btn_exit = tk.Button(
            self.root,
            text="Wyjdź",
            width=15,
            bg="orangered2",
            fg="azure",
            font=self.font_btn,
            command=self.exit_app,
        )
        self.btn_exit.grid(row=1, column=2, pady=1, padx=1)

        self.lbl_status = tk.Label(
            self.root, text="| ?? | reset |", font=("Alegreya", 10), bg=BG_DEFAULT, width=14
        )
        self.lbl_status.grid(row=0, column=3, pady=1, padx=1)

        self.lbl_date = tk.Label(
            self.root, text=self.date_str, font=self.font_main, bg=BG_DEFAULT, width=14
        )
        self.lbl_date.grid(row=1, column=3, pady=1, padx=1)

        self.root.bind("<Return>", self.handle_login)
        self.entry_user.focus_set()

    def print_banner(self) -> None:
        """Wyświetla nagłówek startowy systemu w terminalu."""
        sep = "=" * 72
        print(colorize(sep, "CYAN"))
        print(colorize(f"  {SYSTEM_NAME} — {APP_NAME} {APP_VERSION} (GNU GPLv3 - PL)", "GREEN"))
        print(
            f"  System: {platform.system()} {platform.release()} | Python: {platform.python_version()} | "
            f"Uruchomienia systemu: {self.total_runs}"
        )
        print("  Polecenia pomocnicze -> Użytkownik: ?? | reset")
        print(colorize(sep, "CYAN"))

    def print_info(self) -> None:
        f"""Wyświetla informacje o wydaniu {SYSTEM_NAME} GPLv3."""
        clear_terminal()
        self.print_banner()
        print(colorize("\n  [INFORMACJE O SYSTEMIE]", "YELLOW"))
        print(f"  System:    {SYSTEM_NAME} — {APP_NAME} {APP_VERSION}")
        print("  Licencja:  GNU GPLv3 (pełne wydanie systemowe — GitHub)")
        print(f"  Autor:     Kajotte Studio ({COPYRIGHT_YEARS}) | {SITE_URL}")
        print("  Uwaga:     Dodatkowe moduły narzędziowe będą udostępniane w kolejnych wydaniach (1.1+).\n")
        print(colorize(VERSION_INFO_PL, "CYAN"))

    def restart_app(self) -> None:
        """Ponownie uruchamia panel logowania."""
        clear_terminal()
        print(colorize(f"  Restartowanie systemu {SYSTEM_NAME}...", "YELLOW"))
        try:
            script_path = str(Path(__file__).resolve())
            os.execl(sys.executable, sys.executable, script_path, *sys.argv[1:])
        except OSError as err:
            print(colorize(f"  [BŁĄD] Nie udało się zrestartować programu: {err}", "RED"))

    def handle_login(self, _event=None) -> None:
        """Weryfikuje poświadczenia z pliku konfiguracyjnego setup."""
        if self.logged_in:
            return

        user_val = self.entry_user.get().strip()
        pass_val = self.entry_pass.get().strip()

        if user_val == "??":
            self.lbl_status.configure(text="[ Informacje ]")
            self.print_info()
            return

        if user_val == "reset":
            self.restart_app()
            return

        valid_user = hmac.compare_digest(user_val, str(self.config["username"]))
        valid_pass = verify_password(
            pass_val, str(self.config["salt"]), str(self.config["password_hash"])
        )

        if valid_user and valid_pass:
            self.unlock_panel()
            return

        self.attempts_left -= 1
        self.root.configure(bg=BG_ALARM)
        self.lbl_user.configure(bg=BG_ALARM)
        self.lbl_pass.configure(bg=BG_ALARM)
        self.lbl_status.configure(bg=BG_ALARM, text=f"[ Błąd {self.attempts_left}/{MAX_ATTEMPTS} ]")
        self.lbl_date.configure(bg=BG_ALARM)
        self.entry_pass.delete(0, tk.END)

        print(
            colorize(
                f"\n  [OSTRZEŻENIE] Nieprawidłowy login lub hasło. Pozostało prób: {self.attempts_left}/{MAX_ATTEMPTS}",
                "RED",
            )
        )

        if self.attempts_left <= 0:
            print(colorize("  [BLOKADA] Przekroczono limit prób logowania. Zamykanie systemu.", "RED"))
            self.exit_app()

    def unlock_panel(self) -> None:
        """Odblokowuje pełny pasek sterujący systemu (825x115)."""
        self.logged_in = True
        self.login_time = datetime.now()

        self.root.configure(bg=BG_DEFAULT)
        self.lbl_user.configure(
            text=f"[ {APP_NAME} {APP_VERSION} ]", font=("Borealis", 12), bg=BG_DEFAULT
        )
        self.lbl_pass.configure(text=self.date_str, font=("system", 11, "bold"), fg="orangered", bg=BG_DEFAULT)
        self.lbl_status.configure(text="[ Zalogowano ]", bg=BG_DEFAULT)

        self.entry_user.delete(0, tk.END)
        self.entry_pass.delete(0, tk.END)
        self.entry_user.configure(state="disabled")
        self.entry_pass.configure(state="disabled")
        self.btn_submit.configure(state="disabled")
        self.lbl_date.destroy()

        self._center_window(825, 115)
        self.root.title(
            f"| {FULL_NAME} [GPLv3] |"
        )

        self._build_main_buttons()
        self.clear_screen()
        print(
            colorize(
                f"  [OK] Zalogowano pomyślnie ({self.login_time.strftime('%Y-%m-%d %H:%M:%S')}).",
                "GREEN",
            )
        )
        self.check_upcoming_calendar_events()

    def _format_upcoming_events(self, events: list[dict]) -> list[str]:
        """Formatuje listę nadchodzących wydarzeń z kalendarza do wyświetlenia."""
        cat_names = {
            "note": "Notatka",
            "reminder": "Przypomnienie",
            "birthday": "Urodziny / Rocznica",
            "important": "Ważne wydarzenie",
        }
        lines: list[str] = []
        for ev in events:
            days_left = int(ev.get("days_left", 0))
            if days_left == 0:
                when_txt = "DZISIAJ"
            elif days_left == 1:
                when_txt = "jutro (za 1 dzień)"
            else:
                when_txt = f"za {days_left} dni"

            occ_date = ev.get("occurrence_date") or ev.get("date", "")
            cat_label = cat_names.get(str(ev.get("category", "note")), "Notatka")
            star = "★ " if ev.get("recurring_yearly") else "• "
            title = str(ev.get("title") or "(bez tytułu)").strip()
            lines.append(f"{star}{occ_date} ({when_txt}) — [{cat_label}] {title}")
        return lines

    def show_upcoming_events_popup(self, _event=None) -> None:
        """Wyświetla okno z nadchodzącymi wydarzeniami z kalendarza (7 dni)."""
        if not self.upcoming_events:
            return
        lines = self._format_upcoming_events(self.upcoming_events)
        messagebox.showinfo(
            f"{SYSTEM_NAME} — Kalendarz (7 dni)",
            "Nadchodzące wydarzenia i przypomnienia:\n\n" + "\n".join(lines),
            parent=self.root,
        )

    def check_upcoming_calendar_events(self) -> None:
        """Sprawdza nadchodzące wydarzenia z kalendarza na najbliższe 7 dni po zalogowaniu."""
        if get_upcoming_events is None:
            return

        try:
            nadchodzace = get_upcoming_events(days_ahead=7)
        except Exception:
            return

        self.upcoming_events = nadchodzace
        if not nadchodzace:
            return

        lines = self._format_upcoming_events(nadchodzace)
        print(colorize("\n  [KALENDARZ] Nadchodzące wydarzenia (najbliższe 7 dni):", "YELLOW"))
        for line in lines:
            col = "RED" if "(DZISIAJ)" in line else "CYAN"
            print(colorize(f"    {line}", col))
        print()

        self.lbl_status.configure(
            text=f"[ Kalendarz: {len(nadchodzace)} ]",
            fg="orangered",
            cursor="hand2",
        )
        self.lbl_status.bind("<Button-1>", self.show_upcoming_events_popup)

        if any(int(ev.get("days_left", -1)) == 0 for ev in nadchodzace):
            self.root.after(250, self.show_upcoming_events_popup)

    def _get_my_module(self) -> Path | None:
        """Odczytuje zapisaną ścieżkę własnego modułu z data/config/my_module.json."""
        if not MY_MODULE_PATH.exists():
            return None
        try:
            data = json.loads(MY_MODULE_PATH.read_text(encoding="utf-8"))
            rel_path = data.get("module_path", "")
            if not rel_path:
                return None
            target = (BASE_DIR / rel_path).resolve()
            return target if target.exists() and target.is_file() else None
        except (OSError, json.JSONDecodeError):
            return None

    def select_my_module(self, _event=None) -> Path | None:
        """Otwiera okno wyboru pliku .py i zapisuje go jako Mój moduł."""
        chosen = filedialog.askopenfilename(
            parent=self.root,
            title="Wybierz moduł Python (.py)",
            initialdir=str(BASE_DIR),
            filetypes=[("Moduły Python", "*.py")],
        )
        if not chosen:
            return None

        target = Path(chosen).resolve()
        try:
            stored_path = str(target.relative_to(BASE_DIR))
        except ValueError:
            stored_path = str(target)

        MY_MODULE_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "module_name": target.stem,
            "module_path": stored_path,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        MY_MODULE_PATH.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
        )

        self.btn_my_module.configure(text=f"Mój: {target.stem[:10]}")
        self.lbl_status.configure(text=f"[ Mój: {target.stem[:9]} ]")
        return target

    def run_my_module(self) -> None:
        """Uruchamia przypisany moduł lub prosi o jego wskazanie."""
        target = self._get_my_module()
        if target is None:
            target = self.select_my_module()
            if target is None:
                return

        clear_terminal()
        self.print_banner()
        self.lbl_status.configure(text=f"[ Mój: {target.stem[:9]} ]")
        print(
            colorize(
                f"  | {APP_NAME} {APP_VERSION} | Mój moduł: {target.name}\n",
                "GREEN",
            )
        )

        try:
            subprocess.Popen(
                [sys.executable, str(target)],
                cwd=str(target.parent),
                env=os.environ.copy(),
            ) # nosec B603
        except OSError as err:
            print(colorize(f"  [BŁĄD] Nie udało się uruchomić modułu: {err}", "RED"))
    
    def open_tools(self) -> None:
        self.lbl_status.configure(text="[ System ]")
        open_tools_pl(self.root)

    def open_config(self) -> None:
        self.lbl_status.configure(text="[ Rejestr ]")
        open_config_pl(self.root)

    def raport_saks_config(self) -> None:
        self.lbl_status.configure(text="[ Raport SAKS ]")
        self.print_info()
        open_raport_pl(
            self.root,
            total_runs=self.total_runs,
            login_time=self.login_time,
        )

    def open_online(self) -> None:
        self.lbl_status.configure(text="[ Online ]")
        open_links_pl(self.root)

    def open_info(self) -> None:
        self.lbl_status.configure(text="[ Informacje ]")
        open_info_pl(self.root)

    def open_license(self) -> None:
        self.lbl_status.configure(text="[ Licencja ]")
        open_license_pl(self.root)

    def open_assistant(self) -> None:
        self.lbl_status.configure(text="[ Asystent ]")
        open_assistant_pl(self.root)

    def open_download(self) -> None:
        self.lbl_status.configure(
            text="[ Centrum Pobierania ]",
            font=("Alegreya", 8),
        )
        open_download_pl(self.root)

    def open_update(self) -> None:
        self.lbl_status.configure(text="[ Aktualizacja ]")
        open_update_pl(self.root)

    def open_calc(self) -> None:
        self.lbl_status.configure(text="[ Kalkulator ]")
        open_calc_pl(self.root)

    def open_guide(self) -> None:
        self.lbl_status.configure(text="[ Poradnik ]")
        open_poradnik_pl(self.root)

    def open_entertainment(self) -> None:
        self.lbl_status.configure(text="[ Rozrywka ]")
        open_entertainment_pl(self.root)

    def open_time(self) -> None:
        self.lbl_status.configure(text="[ Czas ]")
        open_time_pl(self.root)

    def open_tools2(self) -> None:
        self.lbl_status.configure(text="[ Narzędzia ]")
        open_tools2_pl(self.root)

    def _build_main_buttons(self) -> None:
        """Buduje siatkę przycisków zgodną z układem SAKS Alpha."""
        # Wiersz 0 (kolumny 4-6)
        tk.Button(
            self.root, text="Czyść ekran", width=15, background="ivory", font=self.font_btn,
            command=self.clear_screen
        ).grid(row=0, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Online", width=15, background="ivory", font=self.font_btn,
            command=self.open_online
        ).grid(row=0, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="Raport SAKS", width=15, background="palegoldenrod", font=self.font_btn,
            command=self.raport_saks_config 
        ).grid(row=0, column=6, pady=1, padx=1)

        # Wiersz 1 (kolumny 3-6)
        tk.Button(
            self.root, text="Wyłącz SDC", width=15, background="orangered", fg="azure", font=self.font_btn,
            command=lambda: shutdown_device_pl(self.root)
        ).grid(row=1, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="Restart", width=15, background="orangered", fg="azure", font=self.font_btn,
            command=lambda: self.restart_app()
        ).grid(row=1, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Wiersz poleceń", width=15, background="tomato", fg="azure", font=self.font_btn,
            command=self.open_terminal
        ).grid(row=1, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="Python", width=15, background="tomato", fg="azure", font=self.font_btn,
            command=self.open_python_shell
        ).grid(row=1, column=6, pady=1, padx=1)

        # Wiersz 2 (kolumny 0-6)
        tk.Button(
            self.root, text="Aktualizacja", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_update
        ).grid(row=2, column=0, pady=1, padx=1)

        tk.Button(
            self.root, text="Oblicz", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_calc
        ).grid(row=2, column=1, pady=1, padx=1)

        tk.Button(
            self.root, text="Poradnik", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_guide
        ).grid(row=2, column=2, pady=1, padx=1)

        tk.Button(
            self.root, text="Rozrywka", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_entertainment
        ).grid(row=2, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="Czas", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_time
        ).grid(row=2, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Narzędzia", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_tools2
        ).grid(row=2, column=5, pady=1, padx=1)

        tk.Label(
            self.root, text=SYSTEM_NAME, font=("PenultimateLight", 10), bg=BG_DEFAULT, width=15
        ).grid(row=2, column=6, pady=1, padx=1)

        # Wiersz 3 (kolumny 0-6)
        tk.Button(
            self.root, text="Licencja", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_license
        ).grid(row=3, column=0, pady=1, padx=1)

        tk.Button(
            self.root, text="Informacje", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_info
        ).grid(row=3, column=1, pady=1, padx=1)

        saved_mod = self._get_my_module()
        my_mod_label = f"Mój: {saved_mod.stem[:10]}" if saved_mod else "Mój moduł"

        self.btn_my_module = tk.Button(
            self.root,
            text=my_mod_label,
            width=15,
            background="lightsalmon",
            font=self.font_btn,
            command=self.run_my_module,
        )
        self.btn_my_module.grid(row=3, column=2, pady=1, padx=1)
        self.btn_my_module.bind("<Button-3>", self.select_my_module)

        tk.Button(
            self.root, text="Centrum Pobierania", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_download
        ).grid(row=3, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="Asystent", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_assistant
        ).grid(row=3, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Rejestr", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_config
        ).grid(row=3, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="System", width=15, background="lightsalmon", font=self.font_btn,
            command=self.open_tools
        ).grid(row=3, column=6, pady=1, padx=1)

    def clear_screen(self) -> None:
        """Czyści terminal i odświeża nagłówek systemowy."""
        clear_terminal()
        self.lbl_status.configure(text="[ Wyczyszczono ]")
        self.print_banner()

    def open_terminal(self) -> None:
        """Uruchamia natywną powłokę systemową w terminalu."""
        self.lbl_status.configure(text="[ Terminal ]")
        clear_terminal()
        shell_cmd = ["cmd"] if os.name == "nt" else [os.environ.get("SHELL", "/bin/sh")]
        print(colorize(f"  Powrót do {APP_NAME} {APP_VERSION}: wpisz 'exit'\n", "GREEN"))
        try:
            subprocess.run(shell_cmd, check=False) # nosec B603
        except OSError as err:
            print(colorize(f"  [BŁĄD] Nie udało się uruchomić terminala: {err}", "RED"))

    def open_python_shell(self) -> None:
        """Uruchamia interaktywną konsolę Pythona w terminalu."""
        self.lbl_status.configure(text="[ Python ]")
        clear_terminal()
        exit_hint = "CTRL + Z i Enter" if os.name == "nt" else "CTRL + D"
        print(colorize(f"  Powrót do {APP_NAME} {APP_VERSION}: {exit_hint} lub exit()\n", "GREEN"))
        try:
            subprocess.run([sys.executable], check=False) # nosec B603
        except OSError as err:
            print(colorize(f"  [BŁĄD] Nie udało się uruchomić konsoli Python: {err}", "RED"))

    def exit_app(self) -> None:
        """Bezpiecznie zamyka aplikację."""
        print(colorize(f"\n  Zamykanie {SYSTEM_NAME} — {APP_NAME} {APP_VERSION}.", "CYAN"))
        self.root.destroy()
    

def main() -> None:
    enable_ansi_colors()
    config = load_system_config()
    root = tk.Tk()
    app = SaksLoginGPLPL(root, config)
    root.protocol("WM_DELETE_WINDOW", app.exit_app)
    root.mainloop()

if __name__ == "__main__":
    main()