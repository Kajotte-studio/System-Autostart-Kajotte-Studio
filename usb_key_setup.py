#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - USB Key Setup & Verification
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# PL: Ten program jest wolnym oprogramowaniem publikowanym na licencji GNU GPLv3.
#     Pełna treść licencji powinna znajdować się w pliku LICENSE w katalogu projektu.
# EN: This file is part of SAKS Beta and is distributed under the GNU GPLv3 license.
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
Licencja / License: GNU General Public License v3.0 (GPLv3)
"""

from __future__ import annotations

import ctypes
import errno
import getpass
import hashlib
import hmac
import json
import os
import platform
import plistlib
import secrets
import shutil
import string
import subprocess # nosec B404
import sys
import time
from pathlib import Path

# PL: Stałe globalne — ścieżki projektu zgodne z setup.py oraz usb_key_guard.py.
# EN: Global constants — project paths matching setup.py and usb_key_guard.py.
SCRIPT_DIR = Path(__file__).resolve().parent
KEY_FILENAME = ".saks_key"
DATA_DIR = SCRIPT_DIR / "data"
CONFIG_FILE = DATA_DIR / "config" / "saks_config.json"
GUARD_SCRIPT_PATH = SCRIPT_DIR / "usb_key_guard.py"
GUARD_LOG_PATH = DATA_DIR / "usb_key_guard.json"
GUARD_LOCK_PATH = DATA_DIR / "usb_key_guard.lock"

AUTOSTART_NAME = "SAKS_USB_Key_Guard"
LINUX_DESKTOP_FILE = Path.home() / ".config" / "autostart" / "saks-usb-guard.desktop"
MAC_PLIST_FILE = Path.home() / "Library" / "LaunchAgents" / "com.kajotte.saks.usbguard.plist"

# PL: Domyślne parametry strażnika zgodne z usb_key_guard.py.
# EN: Default background guard timings matching usb_key_guard.py.
DEFAULT_GUARD_POLL_SEC = 5.0
DEFAULT_GUARD_MISS_THRESHOLD = 3
DEFAULT_GUARD_SHUTDOWN_DELAY_SEC = 60
DEFAULT_GUARD_RELOCK_SEC = 10

# PL: Stałe Win32 API (atrybuty plików i typy napędów na Windows).
# EN: Win32 API constants (file attributes and drive types on Windows).
FILE_ATTRIBUTE_HIDDEN = 0x02
FILE_ATTRIBUTE_NORMAL = 0x80
INVALID_FILE_ATTRIBUTES = 0xFFFFFFFF
DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3

# PL: Priorytet sortowania wyświetlanych typów nośników (wymienne zawsze na początku).
# EN: Display sort priority for drive types (removable drives always listed first).
_DRIVE_SORT_ORDER = {
    "removable": 0,
    "mounted": 1,
    "fixed": 2,
    "unknown": 3,
}


def _get_current_user() -> str:
    """
    PL: Bezpiecznie pobiera nazwę bieżącego użytkownika systemowego.
    EN: Safely retrieves the current operating system username.
    """
    try:
        return getpass.getuser()
    except (OSError, KeyError):
        return os.getenv("USER", "") or os.getenv("LOGNAME", "")


def _set_windows_hidden(path: Path, hidden: bool) -> None:
    """
    PL: Ustawia lub zdejmuje atrybut ukrytego pliku na Windows (z zachowaniem innych flag).
    EN: Sets or clears the hidden file attribute on Windows while preserving other flags.
    """
    if platform.system() != "Windows":
        return

    try:
        kernel32 = ctypes.windll.kernel32
        kernel32.GetFileAttributesW.argtypes = [ctypes.c_wchar_p]
        kernel32.GetFileAttributesW.restype = ctypes.c_uint32
        kernel32.SetFileAttributesW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
        kernel32.SetFileAttributesW.restype = ctypes.c_int

        current = kernel32.GetFileAttributesW(str(path))
        if current == INVALID_FILE_ATTRIBUTES:
            return

        if hidden:
            new_attr = current | FILE_ATTRIBUTE_HIDDEN
        else:
            new_attr = current & ~FILE_ATTRIBUTE_HIDDEN
            if new_attr == 0:
                new_attr = FILE_ATTRIBUTE_NORMAL

        kernel32.SetFileAttributesW(str(path), new_attr)
    except (AttributeError, OSError):
        # PL: Brak uprawnień do zmiany atrybutu nie przerywa zapisu klucza.
        # EN: Failure to toggle the attribute must not abort key creation.
        pass


def _format_size(num_bytes: int | None) -> str:
    """
    PL: Formatuje liczbę bajtów do czytelnego rozmiaru (podstawa 1024, zgodnie z Windows).
    EN: Formats a byte count into a human-readable size string (base-1024, matching Windows).
    """
    if num_bytes is None or num_bytes < 0:
        return "rozmiar nieznany / unknown size"

    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if value < 1024.0 or unit == "PB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0

    return f"{value:.1f} PB"


def _get_drive_usage(path: Path) -> tuple[int | None, int | None]:
    """
    PL: Zwraca (rozmiar_calkowity, wolne_miejsce) w bajtach albo (None, None) przy błędzie.
    EN: Returns (total_bytes, free_bytes) or (None, None) if the drive cannot be queried.
    """
    try:
        usage = shutil.disk_usage(path)
        return usage.total, usage.free
    except OSError:
        return None, None


def _format_drive_entry(entry: dict) -> str:
    """
    PL: Buduje czytelną linię opisu nośnika (ścieżka, pojemność, wolne miejsce, typ).
    EN: Builds a readable summary line for a drive (path, capacity, free space, type).
    """
    path = entry["path"]
    total_bytes = entry["total_bytes"]
    free_bytes = entry["free_bytes"]
    type_label = entry["type_label"]

    if total_bytes is None:
        return f"{path}  — rozmiar nieznany / unknown size [{type_label}]"

    return (
        f"{path}  — {_format_size(total_bytes)} "
        f"(wolne / free: {_format_size(free_bytes)}) [{type_label}]"
    )


def get_candidate_drive_info() -> list[dict]:
    """
    PL: Zwraca listę unikalnych nośników wraz z typem (szczególnie na Windows) i pojemnością.
        Każdy element to słownik: path, type_code, type_label, total_bytes, free_bytes.
    EN: Returns a deduplicated list of candidate drives with drive type (Windows) and size.
        Each entry is a dict: path, type_code, type_label, total_bytes, free_bytes.
    """
    system = platform.system()
    drives: list[dict] = []
    seen: set[Path] = set()

    def add_unique(candidate: Path, type_code: str, type_label: str) -> None:
        # PL: Deduplikacja po ścieżce rzeczywistej (np. w razie dowiązań symbolicznych).
        # EN: Deduplicate by resolved path (e.g. when symlinks point to the same mount).
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if resolved not in seen:
            seen.add(resolved)
            total_bytes, free_bytes = _get_drive_usage(candidate)
            drives.append(
                {
                    "path": candidate,
                    "type_code": type_code,
                    "type_label": type_label,
                    "total_bytes": total_bytes,
                    "free_bytes": free_bytes,
                }
            )

    if system == "Windows":
        # PL: Pomijamy dysk systemowy (domyślnie C:), nawet jeśli Windows stoi na innej literze.
        # EN: Skip the OS system drive (default C:), even if Windows uses another drive letter.
        system_drive = os.environ.get("SystemDrive", "C:").strip()[:1].upper()
        kernel32 = None
        bitmask = 0

        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.GetLogicalDrives.restype = ctypes.c_uint32
            kernel32.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
            kernel32.GetDriveTypeW.restype = ctypes.c_uint
            bitmask = kernel32.GetLogicalDrives()
        except (AttributeError, OSError):
            kernel32 = None

        for index, letter in enumerate(string.ascii_uppercase):
            if letter == system_drive:
                continue
            # PL: Maska bitowa pozwala pominąć nieistniejące litery bez dotykania pustych slotów.
            # EN: The bitmask skips unused drive letters without probing empty slots.
            if bitmask and not (bitmask & (1 << index)):
                continue

            drive_str = f"{letter}:\\"
            type_code = "unknown"
            type_label = "nieznany / unknown"

            if kernel32 is not None:
                drive_type = kernel32.GetDriveTypeW(drive_str)
                # PL: Akceptujemy napędy wymienne (pendrive) i stałe (np. zewnętrzny SSD USB).
                # EN: Accept removable (flash drives) and fixed drives (e.g. external USB SSD).
                if drive_type == DRIVE_REMOVABLE:
                    type_code = "removable"
                    type_label = "wymienny / removable"
                elif drive_type == DRIVE_FIXED:
                    type_code = "fixed"
                    type_label = "stały / fixed"
                else:
                    continue

            path = Path(drive_str)
            try:
                if path.exists():
                    add_unique(path, type_code, type_label)
            except OSError:
                continue

    elif system == "Linux":
        user = _get_current_user()
        search_bases = [Path("/mnt")]
        if user:
            search_bases.extend([Path("/media") / user, Path("/run/media") / user])
        # PL: Awaryjnie sprawdzamy bezpośrednio /media (np. w starszych lub własnych konfiguracjach).
        # EN: Also inspect /media directly as a fallback for custom/older setups.
        search_bases.append(Path("/media"))

        for base in search_bases:
            try:
                if not base.is_dir():
                    continue
                for child in base.iterdir():
                    try:
                        # PL: Pomijamy katalog kontenera użytkownika w /media (np. /media/jan).
                        # EN: Skip the user container directory itself under /media.
                        if base == Path("/media") and user and child.name == user:
                            continue
                        # PL: os.path.ismount() upewnia się, że to faktycznie zamontowany nośnik.
                        # EN: os.path.ismount() ensures we list real mounted filesystems only.
                        if child.is_dir() and os.path.ismount(child):
                            add_unique(child, "mounted", "zamontowany / mounted")
                    except OSError:
                        continue
            except OSError:
                continue

    elif system == "Darwin":  # macOS
        volumes = Path("/Volumes")
        if volumes.exists():
            try:
                for child in volumes.iterdir():
                    try:
                        # PL: Pomijamy główny wolumin systemowy niezależnie od jego nazwy.
                        # EN: Skip the root system volume regardless of its display name.
                        if not child.is_dir() or child.resolve() == Path("/"):
                            continue
                        add_unique(child, "mounted", "zamontowany / mounted")
                    except OSError:
                        continue
            except OSError:
                pass

    drives.sort(
        key=lambda item: (
            _DRIVE_SORT_ORDER.get(item["type_code"], 99),
            str(item["path"]),
        )
    )
    return drives


def get_candidate_roots() -> list[Path]:
    """
    PL: Zwraca wyłącznie listę ścieżek punktów montowania potencjalnych nośników USB.
    EN: Returns only the list of candidate mount root paths for USB storage devices.
    """
    return [entry["path"] for entry in get_candidate_drive_info()]


def diagnose_write_error(exc: OSError, target_root: Path) -> str:
    """
    PL: Tłumaczy błąd systemowy (OSError/PermissionError) na czytelną diagnozę PL/EN.
        SAKS nigdy nie formatuje nośnika automatycznie — wskazuje tylko bezpieczne rozwiązanie.
    EN: Translates an OS error (OSError/PermissionError) into a clear PL/EN diagnostic message.
        SAKS never formats drives automatically — it only suggests safe manual steps.
    """
    winerror = getattr(exc, "winerror", None)
    err_no = exc.errno

    code_parts: list[str] = []
    if err_no is not None:
        code_parts.append(f"errno={err_no}")
    if winerror is not None:
        code_parts.append(f"winerror={winerror}")
    code_parts.append(str(exc))
    tech_details = ", ".join(code_parts)

    # PL: Najpierw sprawdzamy zabezpieczenie przed zapisem / tryb read-only
    #     (na Windows winerror=19 bywa podklasą PermissionError).
    # EN: Check write-protection / read-only filesystem first
    #     (on Windows winerror=19 may surface as a PermissionError subclass).
    if err_no == errno.EROFS or winerror == 19:
        return (
            f"\n[Błąd / Error] Nośnik jest tylko do odczytu ({target_root}).\n"
            "PL: Sprawdź przełącznik blokady zapisu na pendrive'ie/adapterze lub system plików "
            "(np. NTFS/HFS+ zamontowany bez prawa zapisu na Linux/macOS). Jeśli to konieczne, "
            "zabezpiecz dane i ręcznie sformatuj nośnik w systemie jako exFAT lub FAT32.\n"
            "EN: The drive is read-only. Check any physical write-protect switch or filesystem "
            "(e.g., NTFS/HFS+ mounted read-only on Linux/macOS). If needed, back up your files "
            "and manually format the drive as exFAT or FAT32 using your OS tools.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    if err_no == errno.ENOSPC or winerror in (39, 112):
        return (
            f"\n[Błąd / Error] Brak wolnego miejsca na nośniku ({target_root}).\n"
            "PL: Zwolnij kilka kilobajtów na pendrive'ie (plik klucza ma ok. 64 B) i spróbuj ponownie.\n"
            "EN: Free up a few kilobytes on the USB drive (the key file is ~64 B) and retry.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    if winerror in (1005, 1392):
        return (
            f"\n[Błąd / Error] Nierozpoznany lub uszkodzony system plików ({target_root}).\n"
            "PL: SAKS nie formatuje dysków automatycznie dla ochrony danych. Zabezpiecz pliki "
            "(jeśli istnieją), a następnie ręcznie sformatuj pendrive w systemie jako exFAT lub FAT32.\n"
            "EN: SAKS never formats drives automatically to protect your data. Back up any files "
            "and manually format the drive as exFAT or FAT32 using your OS tools.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    if err_no in (errno.EIO, errno.ENODEV, errno.ENXIO, errno.ENOENT) or winerror in (
        21,
        55,
        433,
        1117,
    ):
        return (
            f"\n[Błąd / Error] Nośnik nie jest gotowy lub wystąpił błąd wejścia/wyjścia ({target_root}).\n"
            "PL: Upewnij się, że pendrive jest poprawnie podłączony, nie został wyjęty ani uśpiony, "
            "i spróbuj użyć innego portu USB.\n"
            "EN: Make sure the USB drive is firmly plugged in, not disconnected or asleep, "
            "and try another USB port.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    if isinstance(exc, PermissionError) or err_no in (errno.EACCES, errno.EPERM) or winerror == 5:
        return (
            f"\n[Błąd / Error] Brak uprawnień do zapisu na nośniku ({target_root}).\n"
            "PL: Sprawdź, czy nośnik nie jest zamontowany tylko do odczytu, czy istniejący plik "
            f"'{KEY_FILENAME}' nie ma atrybutu tylko do odczytu oraz czy antywirus nie blokuje zapisu. "
            "Na Linux/macOS problemem bywa też właściciel montowanego woluminu.\n"
            "EN: Check whether the drive is mounted read-only, whether an existing "
            f"'{KEY_FILENAME}' file has the read-only attribute set, or whether antivirus software "
            "is blocking writes. On Linux/macOS, also verify mount ownership permissions.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    if (
        err_no is not None
        and err_no in (errno.EINVAL, getattr(errno, "EOPNOTSUPP", -1))
    ) or winerror == 87:
        return (
            f"\n[Błąd / Error] System plików nie obsługuje wymaganej operacji zapisu ({target_root}).\n"
            "PL: Upewnij się, że nośnik używa standardowego systemu plików z prawem zapisu "
            "(np. exFAT, FAT32, NTFS, ext4 lub APFS) — w razie potrzeby sformatuj go ręcznie.\n"
            "EN: Verify that the drive uses a standard writable filesystem (e.g., exFAT, FAT32, "
            "NTFS, ext4, or APFS) — format it manually in your OS if needed.\n"
            f"Szczegóły / Details: {tech_details}"
        )

    return (
        f"\n[Błąd / Error] Nie udało się zapisać klucza na nośniku ({target_root}).\n"
        "PL: Sprawdź, czy możesz ręcznie utworzyć zwykły plik na tym nośniku. SAKS nie formatuje "
        "dysków automatycznie — jeśli nośnik wymaga przygotowania, sformatuj go ręcznie w systemie "
        "(np. jako exFAT lub FAT32) po wcześniejszym zabezpieczeniu danych.\n"
        "EN: Verify that you can manually create a plain file on this drive. SAKS never formats "
        "drives automatically — if needed, back up your files and manually format the drive "
        "in your OS (e.g., as exFAT or FAT32).\n"
        f"Szczegóły / Details: {tech_details}"
    )


def hash_token(token: str) -> str:
    """
    PL: Zwraca skrót SHA-256 podanego tokena w postaci heksadecymalnej.
    EN: Returns the hexadecimal SHA-256 digest of the given token.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def load_config(config_path: Path = CONFIG_FILE) -> dict:
    """
    PL: Wczytuje konfigurację JSON; przy braku, błędzie lub złym typie zwraca pusty słownik.
    EN: Loads JSON config; returns an empty dict if missing, corrupt, or not a JSON object.
    """
    if not config_path.is_file():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return {}


def save_config(data: dict, config_path: Path = CONFIG_FILE) -> None:
    """
    PL: Zapisuje konfigurację atomowo przez plik tymczasowy (ochrona przed uszkodzeniem pliku).
    EN: Atomically saves configuration via a temporary file to prevent file corruption.
    """
    config_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = config_path.with_suffix(config_path.suffix + ".tmp")
    content = json.dumps(data, indent=4, ensure_ascii=False)

    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, config_path)
    except OSError:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _get_silent_python() -> str:
    """
    PL: Na Windows zwraca pythonw.exe (brak okna konsoli); w przeciwnym razie sys.executable.
    EN: Returns pythonw.exe on Windows (no console window); otherwise sys.executable.
    """
    exe = Path(sys.executable)
    if platform.system() == "Windows":
        if exe.name.lower() == "python.exe":
            pythonw = exe.with_name("pythonw.exe")
            if pythonw.is_file():
                return str(pythonw)
        found = shutil.which("pythonw")
        if found:
            return found
    return str(exe)


def _desktop_exec_quote(value: str) -> str:
    """
    PL: Cytuje argument dla pola Exec w pliku .desktop zgodnie ze specyfikacją freedesktop.
    EN: Quotes an argument for the Exec field of a .desktop entry per freedesktop spec.
    """
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("`", "\\`")
        .replace("$", "\\$")
        .replace("%", "%%")
    )
    return f'"{escaped}"'


def get_guard_wait_timeout(config: dict) -> float:
    """
    PL: Wylicza czas oczekiwania na zakończenie strażnika na podstawie poprzedniego interwału.
    EN: Computes how long to wait for the guard to exit based on its previous poll interval.
    """
    usb_cfg = config.get("usb_key")
    prev_poll = usb_cfg.get("guard_poll_sec", DEFAULT_GUARD_POLL_SEC) if isinstance(usb_cfg, dict) else DEFAULT_GUARD_POLL_SEC
    try:
        poll_val = DEFAULT_GUARD_POLL_SEC if isinstance(prev_poll, bool) else float(prev_poll)
    except (TypeError, ValueError):
        poll_val = DEFAULT_GUARD_POLL_SEC
    return min(max(poll_val + 2.0, 7.0), 15.0)


def install_guard_autostart(guard_script: Path = GUARD_SCRIPT_PATH) -> bool:
    """
    PL: Dodaje usb_key_guard.py do autostartu bieżącego użytkownika (tryb niewidoczny, bez admina).
    EN: Registers usb_key_guard.py in current-user autostart (silent, no admin required).
    """
    guard_path = guard_script.resolve()
    if not guard_path.is_file():
        return False

    system = platform.system()
    python_bin = _get_silent_python()

    try:
        if system == "Windows":
            import winreg

            command = f'"{python_bin}" "{guard_path}"'
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                winreg.SetValueEx(key, AUTOSTART_NAME, 0, winreg.REG_SZ, command)
            return True

        if system == "Linux":
            LINUX_DESKTOP_FILE.parent.mkdir(parents=True, exist_ok=True)
            exec_cmd = f"{_desktop_exec_quote(python_bin)} {_desktop_exec_quote(str(guard_path))}"
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=SAKS USB Key Guard\n"
                "Comment=Background USB key watcher for SAKS Beta\n"
                f"Exec={exec_cmd}\n"
                "Terminal=false\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            LINUX_DESKTOP_FILE.write_text(content, encoding="utf-8")
            return True

        if system == "Darwin":
            MAC_PLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
            plist_data = {
                "Label": "com.kajotte.saks.usbguard",
                "ProgramArguments": [python_bin, str(guard_path)],
                "RunAtLoad": True,
                "KeepAlive": False,
                "WorkingDirectory": str(guard_path.parent),
            }
            MAC_PLIST_FILE.write_bytes(plistlib.dumps(plist_data))
            return True
    except OSError:
        return False

    return False


def cleanup_guard_files(wait_timeout_sec: float = 8.0) -> bool:
    """
    PL: Usuwa pliki data/usb_key_guard.lock, data/usb_key_guard.json oraz ewentualny .tmp.
        Czeka chwilę na zwolnienie blokady, aby zamykany strażnik nie odtworzył pliku JSON.
    EN: Removes data/usb_key_guard.lock, data/usb_key_guard.json, and any leftover .tmp file.
        Waits briefly for lock release so the exiting guard cannot recreate the JSON log.
    """
    deadline = time.monotonic() + max(0.0, wait_timeout_sec)
    try:
        lock_removed = not GUARD_LOCK_PATH.exists()
    except OSError:
        lock_removed = False

    while not lock_removed:
        try:
            if platform.system() != "Windows":
                # PL: Na Linux/macOS unlink() usuwa plik mimo aktywnego flock — najpierw sprawdzamy blokadę.
                # EN: On Linux/macOS unlink() succeeds despite an active flock — probe the lock first.
                import fcntl

                with open(GUARD_LOCK_PATH, "r+", encoding="utf-8") as fh:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            GUARD_LOCK_PATH.unlink(missing_ok=True)
            lock_removed = True
        except FileNotFoundError:
            lock_removed = True
        except OSError:
            if time.monotonic() >= deadline:
                break
            time.sleep(0.5)

    # PL: Jeśli strażnik nadal trzyma blokadę, nie usuwamy pliku JSON, bo mógłby go odtworzyć.
    # EN: Do not delete the JSON log while the guard still holds the lock.
    if not lock_removed:
        return False

    removed_all = True
    for target in (
        GUARD_LOG_PATH,
        GUARD_LOG_PATH.with_suffix(GUARD_LOG_PATH.suffix + ".tmp"),
    ):
        try:
            target.unlink(missing_ok=True)
        except OSError:
            removed_all = False

    return removed_all


def uninstall_guard_autostart(remove_data: bool = True, wait_timeout_sec: float = 8.0) -> bool:
    """
    PL: Usuwa wpis autostartu strażnika USB oraz (domyślnie) jego pliki z katalogu data/.
    EN: Removes the USB key guard autostart entry and (by default) its files from data/.
    """
    system = platform.system()
    autostart_ok = False
    try:
        if system == "Windows":
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                try:
                    winreg.DeleteValue(key, AUTOSTART_NAME)
                except FileNotFoundError:
                    pass
            autostart_ok = True

        elif system == "Linux":
            if LINUX_DESKTOP_FILE.exists():
                LINUX_DESKTOP_FILE.unlink()
            autostart_ok = True

        elif system == "Darwin":
            if MAC_PLIST_FILE.exists():
                MAC_PLIST_FILE.unlink()
            autostart_ok = True
    except OSError:
        autostart_ok = False

    if not remove_data:
        return autostart_ok

    files_ok = cleanup_guard_files(wait_timeout_sec=wait_timeout_sec)
    return autostart_ok and files_ok


def start_guard_background(guard_script: Path = GUARD_SCRIPT_PATH) -> bool:
    """
    PL: Natychmiast uruchamia strażnika w osobnym procesie w tle (bez blokowania konfiguratora).
    EN: Immediately starts the guard in a background process without blocking setup.
    """
    guard_path = guard_script.resolve()
    if not guard_path.is_file():
        return False

    python_bin = _get_silent_python()
    system = platform.system()

    try:
        if system == "Windows":
            # PL: Bez DETACHED_PROCESS — z CREATE_NO_WINDOW działa poprawnie bez konfliktu flag Win32.
            # EN: Avoid combining DETACHED_PROCESS with CREATE_NO_WINDOW (Win32 flag conflict).
            flags = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            subprocess.Popen(
                [python_bin, str(guard_path)],
                cwd=str(guard_path.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                close_fds=True,
            ) # nosec B603
        else:
            subprocess.Popen(
                [python_bin, str(guard_path)],
                cwd=str(guard_path.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            ) # nosec B603
        return True
    except OSError:
        return False


def _read_existing_guard_timings(usb_cfg: object) -> dict:
    """
    PL: Zachowuje wcześniej dostrojone czasy strażnika albo zwraca wartości domyślne.
    EN: Preserves previously customized guard timings or returns safe defaults.
    """
    src = usb_cfg if isinstance(usb_cfg, dict) else {}

    def safe_float(key: str, default: float, min_val: float) -> float:
        raw = src.get(key, default)
        if isinstance(raw, bool):
            return default
        try:
            return max(min_val, float(raw))
        except (TypeError, ValueError):
            return default

    def safe_int(key: str, default: int, min_val: int) -> int:
        raw = src.get(key, default)
        if isinstance(raw, bool):
            return default
        try:
            return max(min_val, int(raw))
        except (TypeError, ValueError):
            return default

    return {
        "guard_poll_sec": safe_float("guard_poll_sec", DEFAULT_GUARD_POLL_SEC, 2.0),
        "guard_miss_threshold": safe_int("guard_miss_threshold", DEFAULT_GUARD_MISS_THRESHOLD, 1),
        "guard_shutdown_delay_sec": safe_int(
            "guard_shutdown_delay_sec", DEFAULT_GUARD_SHUTDOWN_DELAY_SEC, 30
        ),
        "guard_relock_sec": safe_int("guard_relock_sec", DEFAULT_GUARD_RELOCK_SEC, 5),
    }


def configure_usb_key(config_path: Path = CONFIG_FILE) -> bool:
    """
    PL: Interaktywny instalator klucza USB i strażnika w tle (setup.py lub samodzielnie).
        Nie formatuje dysków i nie usuwa danych użytkownika.
        Zwraca True, jeśli klucz USB został poprawnie utworzony i zapisany.
    EN: Interactive USB key and background guard setup wizard (via setup.py or standalone).
        Does not format drives or remove existing user files.
        Returns True if the USB key was successfully created and saved.
    """
    print("\n--- Konfiguracja klucza USB / USB Key Setup (SAKS Beta) ---")
    print("PL: Formatowanie nośnika NIE jest wymagane — SAKS zapisze tylko mały plik klucza")
    print("    i nie usunie ani nie zmieni Twoich pozostałych plików.")
    print("EN: Formatting is NOT required — SAKS only writes a small key file")
    print("    and will not delete or modify your existing files.\n")
    print("1. Używaj SAKS BEZ klucza USB / Use SAKS WITHOUT a USB key")
    print("2. Skonfiguruj pendrive jako klucz USB / Configure a USB drive as a key")

    choice = input("Wybierz opcję / Choose option [1/2]: ").strip()
    config = load_config(config_path)

    if choice == "1":
        wait_sec = get_guard_wait_timeout(config)
        config["usb_key"] = {"enabled": False, "guard_enabled": False}
        try:
            save_config(config, config_path)
        except OSError as exc:
            print(f"Błąd zapisu konfiguracji / Config save error: {exc}")
            return False

        if not uninstall_guard_autostart(remove_data=False):
            print(
                "[UWAGA / WARNING] Nie udało się usunąć wpisu autostartu strażnika USB / "
                "Failed to remove USB guard autostart entry."
            )
        if not cleanup_guard_files(wait_timeout_sec=wait_sec):
            print(
                "[UWAGA / WARNING] Nie udało się usunąć plików strażnika z katalogu data/ "
                "(sprawdź, czy proces zakończył działanie) / Could not remove guard files from data/."
            )
        print(
            "Zapisano: SAKS bez klucza USB (strażnik wyłączony) / "
            "Saved: SAKS without USB key (guard disabled)."
        )
        return False

    if choice != "2":
        print("Nieprawidłowy wybór / Invalid choice.")
        return False

    input("\nPodłącz pendrive i naciśnij Enter / Plug in the USB drive and press Enter...")
    drive_entries = get_candidate_drive_info()

    if not drive_entries:
        print("Nie wykryto zewnętrznych nośników / No external drives detected.")
        print(
            "PL: Jeśli pendrive jest zupełnie nowy (niesformatowany), sformatuj go ręcznie "
            "w systemie (np. exFAT lub FAT32) i uruchom konfigurację ponownie."
        )
        print(
            "EN: If the USB drive is brand new (unformatted), format it manually in your OS "
            "(e.g., exFAT or FAT32) and run setup again."
        )
        return False

    print("\nWykryte nośniki / Detected drives:")
    for idx, entry in enumerate(drive_entries, start=1):
        print(f"  [{idx}] {_format_drive_entry(entry)}")

    try:
        selected_idx = int(input("Wybierz numer nośnika / Select drive number: ").strip()) - 1
        if selected_idx < 0:
            raise IndexError
        selected_entry = drive_entries[selected_idx]
    except (ValueError, IndexError):
        print("Nieprawidłowy numer nośnika / Invalid drive number.")
        return False

    target_root = selected_entry["path"]

    if selected_entry["type_code"] == "fixed":
        print(
            "\nUwaga / Note: Wybrano dysk stały (np. partycję lub zewnętrzny SSD). "
            "Istniejące pliki pozostaną nietknięte. / Fixed drive selected "
            "(e.g., partition or external SSD). Existing files will not be touched."
        )

    key_path = target_root / KEY_FILENAME
    unhid_existing = False
    try:
        if key_path.is_dir():
            print(f"Ścieżka jest katalogiem / Target path is a directory: {key_path}")
            return False

        # PL: Ostrzeżenie przed nadpisaniem istniejącego klucza na tym samym nośniku.
        # EN: Warn before overwriting an existing key on the same drive.
        if key_path.exists():
            confirm = input(
                "Na nośniku istnieje już klucz. Nadpisać? / Key already exists. Overwrite? [t/N]: "
            ).strip().lower()
            if confirm not in ("t", "y"):
                print("Anulowano / Cancelled.")
                return False
            # PL: Na Windows nadpisanie ukrytego pliku może rzucić PermissionError bez zdjęcia flagi.
            # EN: On Windows, overwriting a hidden file may raise PermissionError unless unhidden first.
            _set_windows_hidden(key_path, hidden=False)
            unhid_existing = True
    except OSError as exc:
        print(diagnose_write_error(exc, target_root))
        return False

    token = secrets.token_hex(32)

    try:
        key_path.write_text(token, encoding="utf-8")
        _set_windows_hidden(key_path, hidden=True)
    except OSError as exc:
        if unhid_existing:
            # PL: Jeśli zapis się nie powiódł, przywracamy ukrycie poprzedniego pliku klucza.
            # EN: Restore hidden attribute on the existing key file if overwriting failed.
            _set_windows_hidden(key_path, hidden=True)
        print(diagnose_write_error(exc, target_root))
        return False

    print(f"\nGotowe / Done: {key_path}")
    print("Nie usuwaj tego pliku z pendrive'a / Do not delete this file from the USB drive.")

    # PL: Opcjonalna konfiguracja strażnika w tle (usb_key_guard.py) z zachowaniem własnych czasów.
    # EN: Optional background guard setup (usb_key_guard.py), preserving custom timings if set.
    config = load_config(config_path)
    wait_sec = get_guard_wait_timeout(config)
    timings = _read_existing_guard_timings(config.get("usb_key"))
    guard_enabled = False
    guard_action = "lock"

    if not GUARD_SCRIPT_PATH.is_file():
        print(
            "\n[UWAGA / WARNING] Nie znaleziono usb_key_guard.py — klucz będzie sprawdzany "
            "tylko przy logowaniu / usb_key_guard.py not found — login-only verification."
        )
    else:
        ask_guard = input(
            "\nUruchomić niewidocznego strażnika USB w tle (poza SAKS Beta)? / "
            "Enable silent background USB guard (outside SAKS Beta)? [t/N]: "
        ).strip().lower()
        if ask_guard in ("t", "tak", "y", "yes"):
            guard_enabled = True
            relock_sec = timings["guard_relock_sec"]
            shutdown_delay = timings["guard_shutdown_delay_sec"]
            print("\nWybierz reakcję strażnika / Choose guard action:")
            print(
                f"  1. Blokada ekranu z odliczaniem co {relock_sec} s (zalecane) / "
                f"Lock screen with {relock_sec} s countdown (recommended)"
            )
            print(
                "  2. Tylko zapis zdarzeń w data/usb_key_guard.json / "
                "Log events only to data/usb_key_guard.json"
            )
            print(
                f"  3. Ostrzeżenie {relock_sec} s i wyłączenie (opóźnienie {shutdown_delay} s; "
                f"anulowanie Windows: shutdown /a) / {relock_sec} s warning then shutdown ({shutdown_delay} s)"
            )
            act_choice = input("Wybierz akcję / Choose action [1/2/3, Enter = 1]: ").strip()
            if act_choice == "2":
                guard_action = "log_only"
            elif act_choice == "3":
                guard_action = "shutdown"
            else:
                guard_action = "lock"

    usb_payload = {
        "enabled": True,
        "token_hash": hash_token(token),
        "key_filename": KEY_FILENAME,
        # PL: Zapisane wyłącznie informacyjnie — weryfikacja i tak skanuje wszystkie nośniki.
        # EN: Stored for reference only — verification always scans all candidate mounts.
        "last_mount": str(target_root),
        "guard_enabled": guard_enabled,
        "guard_action": guard_action,
        **timings,
    }
    config["usb_key"] = usb_payload

    try:
        save_config(config, config_path)
    except OSError as exc:
        print(f"Błąd zapisu konfiguracji / Config save error: {exc}")
        return False

    if guard_enabled:
        if install_guard_autostart(GUARD_SCRIPT_PATH):
            print("[OK] Strażnik USB dodany do autostartu / USB guard registered in autostart.")
        else:
            print(
                "[UWAGA / WARNING] Nie udało się dodać strażnika do autostartu / "
                "Failed to register USB guard in autostart."
            )

        if start_guard_background(GUARD_SCRIPT_PATH):
            print("[OK] Strażnik USB uruchomiony w tle / USB guard started in background.")
        else:
            print(
                "[UWAGA / WARNING] Nie udało się uruchomić strażnika teraz (wystartuje po zalogowaniu) / "
                "Could not start guard now (will start at next OS login)."
            )
    else:
        if not uninstall_guard_autostart(remove_data=False):
            print(
                "[UWAGA / WARNING] Nie udało się usunąć starego wpisu autostartu strażnika USB / "
                "Failed to remove previous USB guard autostart entry."
            )
        if not cleanup_guard_files(wait_timeout_sec=wait_sec):
            print(
                "[UWAGA / WARNING] Nie udało się usunąć plików strażnika z katalogu data/ / "
                "Could not remove guard files from data/."
            )
        print(
            "[OK] Strażnik USB wyłączony (weryfikacja tylko w SAKS Beta) / "
            "USB guard disabled (SAKS Beta login verification only)."
        )

    return True


def verify_usb_key(
    retries: int = 3,
    delay_sec: float = 2.0,
    config_path: Path = CONFIG_FILE,
) -> bool:
    """
    PL: Bezpiecznie weryfikuje obecność klucza USB z ponownymi próbami
        (chroni przed fałszywym brakiem wykrycia po wybudzeniu komputera lub monitora).
    EN: Safely verifies the USB key with retries
        (prevents false negatives right after screen/system wake-up).
    """
    config = load_config(config_path)
    usb_cfg = config.get("usb_key")

    # PL: Brak konfiguracji USB lub wyłączony tryb oznacza standardowe uruchomienie bez klucza.
    # EN: Missing/disabled USB config means standard startup without a hardware key.
    if not isinstance(usb_cfg, dict) or not usb_cfg.get("enabled"):
        return True

    expected_hash = usb_cfg.get("token_hash", "")
    key_filename = usb_cfg.get("key_filename", KEY_FILENAME)

    # PL: Wczesna walidacja konfiguracji i ochrona przed ścieżkami typu "../", "." i "..".
    # EN: Early config validation and path-traversal guard (rejecting "../", ".", and "..").
    if not isinstance(expected_hash, str) or not expected_hash:
        return False
    if (
        not isinstance(key_filename, str)
        or not key_filename
        or key_filename in (".", "..")
        or Path(key_filename).name != key_filename
    ):
        return False

    safe_retries = max(1, retries)
    safe_delay = max(0.0, delay_sec)

    for attempt in range(1, safe_retries + 1):
        for root in get_candidate_roots():
            candidate = root / key_filename
            try:
                if candidate.is_file():
                    # PL: Ograniczamy odczyt do 129 znaków (token ma 64 znaki hex).
                    # EN: Cap read size to 129 chars (expected token is 64 hex chars).
                    with candidate.open("r", encoding="utf-8") as fh:
                        raw = fh.read(129)
                    if len(raw) > 128:
                        continue
                    token = raw.strip()
                    if not token:
                        continue
                    # PL: Porównanie stałoczasowe (odporne na ataki czasowe).
                    # EN: Constant-time comparison to prevent timing side-channel leaks.
                    if hmac.compare_digest(hash_token(token), expected_hash):
                        return True
            except (OSError, UnicodeDecodeError):
                continue

        if attempt < safe_retries and safe_delay > 0:
            time.sleep(safe_delay)

    return False


if __name__ == "__main__":
    # PL: Blokada bezpośredniego uruchomienia bez aktywnej sesji login.py (SAKS_SESSION_KEY).
    #     Umieszczona w __main__, aby importy z setup.py i usb_key_guard.py (działającego w tle
    #     niezależnie od logowania) nie wywoływały okna logowania ani sys.exit().
    # EN: Guard against direct execution without an active login.py session (SAKS_SESSION_KEY).
    #     Kept inside __main__ so imports from setup.py and usb_key_guard.py (running in the
    #     background independently of login state) never trigger the popup or sys.exit().
    if not os.environ.get("SAKS_SESSION_KEY"):
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()  # Hides the empty helper root window

        if messagebox.askyesno("SAKS Beta", "Do you want to run login.py?"):
            current_dir = Path(__file__).resolve().parent
            # Looks for login.py in the current directory or one level up
            login_path = current_dir / "login.py"
            if not login_path.exists():
                login_path = current_dir.parent / "login.py"

            if login_path.exists():
                subprocess.Popen([sys.executable, str(login_path)], cwd=str(login_path.parent)) # nosec B603
            else:
                messagebox.showerror("SAKS Beta", "Could not find login.py.")

        root.destroy()
        sys.exit()

    configure_usb_key()