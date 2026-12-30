#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł danych wersji / Version Data Module: version_data.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
from pathlib import Path

FULL_NAME = "System Autostart Kajotte Studio"
SHORT_NAME = "SAKS Beta"
APP_VERSION = (Path(__file__).resolve().parent / "saks-beta" / "ver.txt").read_text(encoding="utf-8").strip()
APP_CORRECTION = (Path(__file__).resolve().parent / "saks-beta" / "ver_correction.txt").read_text(encoding="utf-8").strip()
SYSTEM_NAME = f"{SHORT_NAME} {APP_VERSION}.{APP_CORRECTION}"
APP_NAME = "Login"
SETUP_VERSION = f"setup {APP_VERSION}.0"
COPYRIGHT_YEARS = "2020"
SITE_URL_MAIN = "https://kajotte-studio"
SITE_URL = f"{SITE_URL_MAIN}.com"
SITE_URL_PL = f"{SITE_URL_MAIN}.pl"

VERSION_INFO_PL = f"""
Opis wersji:
{SYSTEM_NAME} — Autostart, klucz USB, audyt systemu i narzędzia offline
"""

VERSION_INFO_EN = f"""
Version description:
{SYSTEM_NAME} — Autostart, USB Key Guard, System Audit & Offline Tools
"""