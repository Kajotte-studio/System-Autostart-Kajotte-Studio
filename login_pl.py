#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3 - PL)
Moduł startowy: login_pl.py
Kajotte Studio (https://kajotte-studio.com)
Licencja: GNU General Public License v3.0 (GPLv3)
"""

from datetime import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tkinter as tk

ver = 1.0
name = "SAKS Beta"

try:
    from kajotte_tools import Colors, Tokens
except ImportError:
    print(f"""
[{name} {ver}] Wymagany pakiet 'kajotte-studio-tools' nie jest zainstalowany.

Zainstaluj go poleceniem: 
pip install kajotte-studio-tools

Informacje:
https://github.com/Kajotte-studio/Python-colors
""")
    input("Naciśnij ENTER, aby zakończyć działanie programu.\n")
    sys.exit(1)

APP_NAME = "Login"
APP_VERSION = "1.0.0"
SYSTEM_NAME = f"{name} {ver}"
COPYRIGHT_YEARS = "2020"
SITE_URL = "kajotte-studio.com"
MAX_ATTEMPTS = 3

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
STATS_PATH = BASE_DIR / "data" / "login" / "session_stats.json"

BG_DEFAULT = "antiquewhite"
BG_ALARM = "tomato"

def enable_ansi_colors() -> None:
    """Włącza obsługę sekwencji ANSI w konsoli Windows."""
    if os.name == "nt":
        os.system("")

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
        print(colorize(f"\n[{name} {ver}] Brak pliku konfiguracyjnego systemu.", "RED"))
        print("Uruchom najpierw instalator: python setup.py\n")
        input("\nNaciśnij ENTER, aby zakończyć działanie programu.\n")
        sys.exit(1)
    except (PermissionError, OSError, json.JSONDecodeError) as err:
        print(colorize(f"\n[{name} {ver}] Błąd odczytu konfiguracji: {err}", "RED"))
        print("Uruchom ponownie: python setup.py\n")
        input("\nNaciśnij ENTER, aby zakończyć działanie programu.\n")
        sys.exit(1)

    required_keys = ("username", "password_hash", "salt")
    if not all(key in config and config[key] for key in required_keys):
        print(colorize(f"\n[{name} {ver}] Niekompletna konfiguracja systemu.", "RED"))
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
    f"""Panel logowania pełnego systemu {name} {ver} (GNU GPLv3 - PL)."""

    def __init__(self, root: tk.Tk, config: dict) -> None:
        self.root = root
        self.config = config
        self.attempts_left = MAX_ATTEMPTS
        self.logged_in = False
        self.login_time = None
        self.start_time = datetime.now()
        self.date_str = self.start_time.strftime("%d.%m.%Y")
        self.total_runs = update_session_stats()

        self.font_main = ("TkDefaultFont", 10)
        self.font_entry = ("TkDefaultFont", 11)
        self.font_btn = ("TkDefaultFont", 9)

        self.root.title(f"| {APP_NAME} {APP_VERSION} | {SYSTEM_NAME} [GPLv3] | {SITE_URL} |")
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
            self.root, text="| ?? | reset |", font=self.font_main, bg=BG_DEFAULT, width=14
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
        print("  Polecenia pomocnicze -> Użytkownik: ?? (informacje) | reset (restart)")
        print(colorize(sep, "CYAN"))

    def print_info(self) -> None:
        f"""Wyświetla informacje o wydaniu {name} {ver} GPLv3."""
        clear_terminal()
        self.print_banner()
        print(colorize("\n  [INFORMACJE O SYSTEMIE]", "YELLOW"))
        print(f"  System:    {SYSTEM_NAME} — {APP_NAME} {APP_VERSION}")
        print("  Licencja:  GNU GPLv3 (pełne wydanie systemowe — GitHub)")
        print(f"  Autor:     Kajotte Studio ({COPYRIGHT_YEARS}) | {SITE_URL}")
        print("  Uwaga:     Dodatkowe moduły narzędziowe będą udostępniane w kolejnych wydaniach (1.1+).\n")

    def restart_app(self) -> None:
        """Ponownie uruchamia panel logowania."""
        clear_terminal()
        print(colorize(f"  Restartowanie systemu {name}...", "YELLOW"))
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
        """Odblokowuje pełny pasek sterujący systemu (845x115)."""
        self.logged_in = True
        self.login_time = datetime.now()

        self.root.configure(bg=BG_DEFAULT)
        self.lbl_user.configure(
            text=f"[ {APP_NAME} {APP_VERSION} ]", font=("TkDefaultFont", 11, "bold"), bg=BG_DEFAULT
        )
        self.lbl_pass.configure(text=self.date_str, font=self.font_main, fg="orangered", bg=BG_DEFAULT)
        self.lbl_status.configure(text="[ Zalogowano ]", bg=BG_DEFAULT)

        self.entry_user.delete(0, tk.END)
        self.entry_pass.delete(0, tk.END)
        self.entry_user.configure(state="disabled")
        self.entry_pass.configure(state="disabled")
        self.btn_submit.configure(state="disabled")
        self.lbl_date.destroy()

        self._center_window(845, 115)
        self.root.title(
            f"| {SYSTEM_NAME} [GPLv3] | Kajotte Studio | {APP_NAME} {APP_VERSION} | {SITE_URL} |"
        )

        self._build_main_buttons()
        self.clear_screen()
        print(
            colorize(
                f"  [OK] Zalogowano pomyślnie ({self.login_time.strftime('%Y-%m-%d %H:%M:%S')}).",
                "GREEN",
            )
        )

    def _build_main_buttons(self) -> None:
        """Buduje siatkę przycisków zgodną z układem SAKS Alpha."""
        # Wiersz 0 (kolumny 4-6)
        tk.Button(
            self.root, text="Czyść ekran", width=15, background="ivory2", font=self.font_btn,
            command=self.clear_screen
        ).grid(row=0, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Odblokuj Poziom 2", width=15, background="ivory2", font=self.font_btn,
            command=lambda: self.unavailable_module("Odblokuj Poziom 2")
        ).grid(row=0, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="Raport SAKS", width=15, background="palegoldenrod", font=self.font_btn,
            command=lambda: self.unavailable_module("Raport SAKS")
        ).grid(row=0, column=6, pady=1, padx=1)

        # Wiersz 1 (kolumny 3-6)
        tk.Button(
            self.root, text="Wyłącz [SDC-1s]", width=15, background="orangered2", fg="azure", font=self.font_btn,
            command=lambda: self.unavailable_module("Wyłącz [SDC-1s]")
        ).grid(row=1, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="[SDC-1s BSAKS]", width=15, background="orangered2", fg="azure", font=self.font_btn,
            command=lambda: self.unavailable_module("[SDC-1s BSAKS]")
        ).grid(row=1, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Blokuj Poziom 2", width=15, background="tomato2", fg="azure", font=self.font_btn,
            command=lambda: self.unavailable_module("Blokuj Poziom 2")
        ).grid(row=1, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="[BSAKS]", width=15, background="tomato2", fg="azure2", font=self.font_btn,
            command=lambda: self.unavailable_module("[BSAKS]")
        ).grid(row=1, column=6, pady=1, padx=1)

        # Wiersz 2 (kolumny 0-6)
        tk.Button(
            self.root, text="Oblicz", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Oblicz")
        ).grid(row=2, column=0, pady=1, padx=1)

        tk.Button(
            self.root, text="Magazyn", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Magazyn")
        ).grid(row=2, column=1, pady=1, padx=1)

        tk.Button(
            self.root, text="Poradnik", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Poradnik")
        ).grid(row=2, column=2, pady=1, padx=1)

        tk.Button(
            self.root, text="Rozrywka", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Rozrywka")
        ).grid(row=2, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="Czas", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Czas")
        ).grid(row=2, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Narzędzia", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Narzędzia")
        ).grid(row=2, column=5, pady=1, padx=1)

        tk.Label(
            self.root, text=SYSTEM_NAME, font=self.font_main, bg=BG_DEFAULT, width=15
        ).grid(row=2, column=6, pady=1, padx=1)

        # Wiersz 3 (kolumny 0-6)
        tk.Button(
            self.root, text="SAKS Info", width=15, background=BG_DEFAULT, font=self.font_btn,
            command=lambda: self.unavailable_module("SAKS Info")
        ).grid(row=3, column=0, pady=1, padx=1)

        tk.Button(
            self.root, text="Informacje", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Informacje")
        ).grid(row=3, column=1, pady=1, padx=1)

        tk.Button(
            self.root, text="Mój moduł", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Mój moduł")
        ).grid(row=3, column=2, pady=1, padx=1)

        tk.Button(
            self.root, text="Wiersz poleceń", width=15, background="bisque2", font=self.font_btn,
            command=self.open_terminal
        ).grid(row=3, column=3, pady=1, padx=1)

        tk.Button(
            self.root, text="Python", width=15, background="bisque2", font=self.font_btn,
            command=self.open_python_shell
        ).grid(row=3, column=4, pady=1, padx=1)

        tk.Button(
            self.root, text="Rejestr", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Rejestr")
        ).grid(row=3, column=5, pady=1, padx=1)

        tk.Button(
            self.root, text="Ochrona danych", width=15, background="lightsalmon2", font=self.font_btn,
            command=lambda: self.unavailable_module("Ochrona danych")
        ).grid(row=3, column=6, pady=1, padx=1)

    def clear_screen(self) -> None:
        """Czyści terminal i odświeża nagłówek systemowy."""
        clear_terminal()
        self.lbl_status.configure(text="[ Wyczyszczono ]")
        self.print_banner()

    def unavailable_module(self, module_name: str) -> None:
        f"""Informuje o niedostępności modułu w {name} {ver}."""
        self.lbl_status.configure(text="[ Niedostępne ]")
        print(
            colorize(
                f"\n  [INFO] Moduł „{module_name}” jest niedostępny w tej wersji ({SYSTEM_NAME}).",
                "YELLOW",
            )
        )

    def open_terminal(self) -> None:
        """Uruchamia natywną powłokę systemową w terminalu."""
        self.lbl_status.configure(text="[ Terminal ]")
        clear_terminal()
        shell_cmd = ["cmd"] if os.name == "nt" else [os.environ.get("SHELL", "/bin/sh")]
        print(colorize(f"  Powrót do {APP_NAME} {APP_VERSION}: wpisz 'exit'\n", "GREEN"))
        try:
            subprocess.run(shell_cmd, check=False)
        except OSError as err:
            print(colorize(f"  [BŁĄD] Nie udało się uruchomić terminala: {err}", "RED"))

    def open_python_shell(self) -> None:
        """Uruchamia interaktywną konsolę Pythona w terminalu."""
        self.lbl_status.configure(text="[ Python ]")
        clear_terminal()
        exit_hint = "CTRL + Z i Enter" if os.name == "nt" else "CTRL + D"
        print(colorize(f"  Powrót do {APP_NAME} {APP_VERSION}: {exit_hint} lub exit()\n", "GREEN"))
        try:
            subprocess.run([sys.executable], check=False)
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
