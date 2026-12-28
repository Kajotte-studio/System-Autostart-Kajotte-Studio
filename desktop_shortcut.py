#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł skrótu pulpitowego / Desktop Shortcut Module: desktop_shortcut.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

from version_data import SYSTEM_NAME

try:
    from kajotte_tools import Colors, Tokens
except ImportError:
    Colors, Tokens = None, None

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = Path(__file__).resolve().parent / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"
DEFAULT_ICON_STEM = "login_saks_[wypelnienie_SAKS]"

SHORTCUT_TEXTS = {
    "pl": {
        "ask": "Czy utworzyć skrót SAKS Beta z ikoną na pulpicie? (t/n): ",
        "creating": "Tworzenie skrótu na pulpicie...",
        "ok": "[OK] Skrót utworzony pomyślnie:",
        "icon_warn": "[UWAGA] Nie znaleziono pliku ikony w katalogu images/ — utworzono skrót z ikoną domyślną.",
        "missing_target": "[BŁĄD] Nie znaleziono pliku startowego login.py.",
        "no_desktop": "[BŁĄD] Nie udało się ustalić ścieżki katalogu Pulpit.",
        "unsupported": "[UWAGA] Automatyczne tworzenie skrótów nie jest obsługiwane dla systemu:",
        "fail": "[BŁĄD] Nie udało się utworzyć skrótu na pulpicie:",
    },
    "en": {
        "ask": "Do you want to create a SAKS Beta desktop shortcut with an icon? (y/n): ",
        "creating": "Creating desktop shortcut...",
        "ok": "[OK] Shortcut created successfully:",
        "icon_warn": "[WARNING] Icon file not found in images/ — created shortcut with default icon.",
        "missing_target": "[ERROR] Startup file login.py was not found.",
        "no_desktop": "[ERROR] Could not determine the Desktop directory path.",
        "unsupported": "[WARNING] Automatic shortcut creation is not supported on:",
        "fail": "[ERROR] Failed to create desktop shortcut:",
    },
}


def _colorize(text: str, color_attr: str) -> str:
    if Colors is None:
        return text
    code = getattr(Colors, color_attr, "")
    reset = getattr(Colors, "RESET", getattr(Tokens, "RESET", ""))
    if not code:
        return text
    return f"{code}{text}{reset}"


def _is_yes(answer: str, lang: str) -> bool:
    normalized = answer.strip().lower()
    if lang == "pl":
        return normalized in {"t", "tak", "y", "yes"}
    return normalized in {"y", "yes"}


def _resolve_icons() -> tuple[Path | None, Path | None]:
    """Zwraca ścieżki (ikona_ico, ikona_png) z katalogu images/."""
    ico_path: Path | None = IMAGES_DIR / f"{DEFAULT_ICON_STEM}.ico"
    png_path: Path | None = IMAGES_DIR / f"{DEFAULT_ICON_STEM}.png"

    if not ico_path.exists():
        ico_candidates = sorted(IMAGES_DIR.glob("*.ico")) if IMAGES_DIR.exists() else []
        ico_path = ico_candidates[0] if ico_candidates else None

    if not png_path.exists():
        png_candidates = sorted(IMAGES_DIR.glob("*.png")) if IMAGES_DIR.exists() else []
        png_path = png_candidates[0] if png_candidates else None

    return ico_path, png_path


def _get_desktop_dir() -> Path | None:
    """Wykrywa katalog Pulpitu niezależnie od języka systemu i przekierowań OneDrive."""
    system_name = platform.system()

    if system_name == "Windows":
        try:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "[Environment]::GetFolderPath('Desktop')",
                ],
                capture_output=True,
                text=True,
                check=False,
                creationflags=creation_flags,
            ) # nosec B603
            detected = result.stdout.strip()
            if detected:
                candidate = Path(detected)
                if candidate.exists():
                    return candidate
        except OSError:
            pass

    elif system_name == "Linux":
        try:
            result = subprocess.run(
                ["xdg-user-dir", "DESKTOP"],
                capture_output=True,
                text=True,
                check=False,
            ) # nosec B603
            detected = result.stdout.strip()
            if detected:
                candidate = Path(detected)
                if candidate.exists():
                    return candidate
        except OSError:
            pass

    for fallback_name in ("Desktop", "Pulpit"):
        candidate = Path.home() / fallback_name
        if candidate.exists() and candidate.is_dir():
            return candidate

    return None


def _create_windows_shortcut(
    desktop_dir: Path, target_script: Path, ico_path: Path | None
) -> tuple[bool, Path | str]:
    """Tworzy natywny skrót .lnk w systemie Windows z oknem terminala (python.exe)."""
    shortcut_path = desktop_dir / f"{SYSTEM_NAME}.lnk"
    runner = Path(sys.executable)

    env = os.environ.copy()
    env["SAKS_SC_FILE"] = str(shortcut_path)
    env["SAKS_SC_TARGET"] = str(runner)
    env["SAKS_SC_ARGS"] = f'"{target_script}"'
    env["SAKS_SC_WORKDIR"] = str(BASE_DIR)
    env["SAKS_SC_DESC"] = f"{SYSTEM_NAME} — Kajotte Studio"
    env["SAKS_SC_ICON"] = str(ico_path) if ico_path else ""

    ps_script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$sc = $ws.CreateShortcut($env:SAKS_SC_FILE); "
        "$sc.TargetPath = $env:SAKS_SC_TARGET; "
        "$sc.Arguments = $env:SAKS_SC_ARGS; "
        "$sc.WorkingDirectory = $env:SAKS_SC_WORKDIR; "
        "$sc.Description = $env:SAKS_SC_DESC; "
        "if ($env:SAKS_SC_ICON -and (Test-Path -LiteralPath $env:SAKS_SC_ICON)) { "
        "$sc.IconLocation = $env:SAKS_SC_ICON }; "
        "$sc.Save()"
    )

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            creationflags=creation_flags,
        ) # nosec B603
    except OSError as err:
        return False, str(err)

    if result.returncode != 0 or not shortcut_path.exists():
        details = (result.stderr or result.stdout).strip()
        return False, details or "PowerShell error"

    return True, shortcut_path


def _create_linux_shortcut(
    desktop_dir: Path, target_script: Path, png_path: Path | None
) -> tuple[bool, Path | str]:
    """Tworzy aktywator .desktop w systemie Linux z uruchomieniem w terminalu."""
    desktop_file = desktop_dir / "SAKS_Beta.desktop"
    lines = [
        "[Desktop Entry]",
        "Version=1.0",
        "Type=Application",
        f"Name={SYSTEM_NAME}",
        "Comment=System Autostart Kajotte Studio",
        f'Exec="{sys.executable}" "{target_script}"',
        f"Path={BASE_DIR}",
        "Terminal=true",
        "Categories=Utility;System;",
    ]
    if png_path and png_path.exists():
        lines.append(f"Icon={png_path}")

    try:
        desktop_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        desktop_file.chmod(0o755)
        try:
            subprocess.run(
                ["gio", "set", str(desktop_file), "metadata::trusted", "true"],
                capture_output=True,
                check=False,
            ) # nosec B603
        except OSError:
            pass
        return True, desktop_file
    except OSError as err:
        return False, str(err)


def _create_macos_shortcut(
    desktop_dir: Path,
    target_script: Path,
    png_path: Path | None,
    ico_path: Path | None,
) -> tuple[bool, Path | str]:
    """Tworzy paczkę aplikacji .app na pulpicie macOS otwierającą sesję w Terminal.app."""
    app_bundle = desktop_dir / f"{SYSTEM_NAME}.app"
    contents_dir = app_bundle / "Contents"
    macos_dir = contents_dir / "MacOS"
    resources_dir = contents_dir / "Resources"

    try:
        if app_bundle.exists():
            shutil.rmtree(app_bundle)
        macos_dir.mkdir(parents=True, exist_ok=True)
        resources_dir.mkdir(parents=True, exist_ok=True)

        shell_cmd = (
            f"cd {shlex.quote(str(BASE_DIR))} && "
            f"{shlex.quote(sys.executable)} {shlex.quote(str(target_script))}"
        )
        as_escaped = shell_cmd.replace("\\", "\\\\").replace('"', '\\"')

        launcher = macos_dir / "SAKS_Beta"
        launcher_code = (
            "#!/bin/bash\n"
            "osascript << 'EOF'\n"
            'tell application "Terminal"\n'
            "    activate\n"
            f'    do script "{as_escaped}"\n'
            "end tell\n"
            "EOF\n"
        )
        launcher.write_text(launcher_code, encoding="utf-8")
        launcher.chmod(0o755)

        icon_entry = ""
        source_icon = png_path if (png_path and png_path.exists()) else ico_path
        if source_icon and source_icon.exists():
            icns_target = resources_dir / "saks_beta.icns"
            subprocess.run(
                ["sips", "-s", "format", "icns", str(source_icon), "--out", str(icns_target)],
                capture_output=True,
                check=False,
            ) # nosec B603
            if icns_target.exists():
                icon_entry = "    <key>CFBundleIconFile</key>\n    <string>saks_beta.icns</string>\n"

        plist_content = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n'
            "<dict>\n"
            "    <key>CFBundleExecutable</key>\n"
            "    <string>SAKS_Beta</string>\n"
            "    <key>CFBundleIdentifier</key>\n"
            "    <string>com.kajottestudio.saksbeta</string>\n"
            f"    <key>CFBundleName</key>\n"
            f"    <string>{SYSTEM_NAME}</string>\n"
            "    <key>CFBundlePackageType</key>\n"
            "    <string>APPL</string>\n"
            f"{icon_entry}"
            "</dict>\n"
            "</plist>\n"
        )
        (contents_dir / "Info.plist").write_text(plist_content, encoding="utf-8")
        return True, app_bundle
    except OSError as err:
        return False, str(err)


def create_desktop_shortcut(lang: str = "en") -> bool:
    """Pyta użytkownika i tworzy wieloplatformowy skrót SAKS Beta na pulpicie."""
    t = SHORTCUT_TEXTS.get(lang, SHORTCUT_TEXTS["en"])

    choice = input(f"\n  {t['ask']}")
    if not _is_yes(choice, lang):
        return False

    target_script = BASE_DIR / "login.py"
    if not target_script.exists():
        print(_colorize(f"  {t['missing_target']}", "RED"))
        return False

    desktop_dir = _get_desktop_dir()
    if desktop_dir is None:
        print(_colorize(f"  {t['no_desktop']}", "RED"))
        return False

    ico_path, png_path = _resolve_icons()
    system_name = platform.system()

    print(_colorize(f"  {t['creating']}", "CYAN"))

    if system_name == "Windows":
        has_icon = ico_path is not None
        ok, result = _create_windows_shortcut(desktop_dir, target_script, ico_path)
    elif system_name == "Linux":
        has_icon = png_path is not None
        ok, result = _create_linux_shortcut(desktop_dir, target_script, png_path)
    elif system_name == "Darwin":
        has_icon = (png_path is not None) or (ico_path is not None)
        ok, result = _create_macos_shortcut(desktop_dir, target_script, png_path, ico_path)
    else:
        print(_colorize(f"  {t['unsupported']} {system_name}", "YELLOW"))
        return False

    if not ok:
        print(_colorize(f"  {t['fail']} {result}", "RED"))
        return False

    if not has_icon:
        print(_colorize(f"  {t['icon_warn']}", "YELLOW"))

    print(_colorize(f"  {t['ok']} {result}", "GREEN"))
    return True