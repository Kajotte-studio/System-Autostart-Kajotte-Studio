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
SYSTEM_NAME = f"{SHORT_NAME} {APP_VERSION}.0"
APP_NAME = "Login"
SETUP_VERSION = f"setup {APP_VERSION}.0"
COPYRIGHT_YEARS = "2020"
SITE_URL_MAIN = "https://kajotte-studio"
SITE_URL = f"{SITE_URL_MAIN}.com"
SITE_URL_PL = f"{SITE_URL_MAIN}.pl"

VERSION_INFO_PL = """
Opis wersji:
1.Wymuszone działanie przez LOGIN
2.Dodatkowy moduł, upraszający kod SAKS beta (version_data)
3.Moduł autostart - zapis uruchomienia systemu
4.Usunięcie z autostart systemu
5.Moduł setup sprawdza dodanie modułu autostart
6.Raport SAKS
7.Powrót do ustawień początkowych
8.Rejestry
9.Komunikaty label
10.Poprawa font
11.Login przyciski
12.Licencja
13.Instalator ikona na pulpit
"""

VERSION_INFO_EN = """
Version description:
1. Forced action via LOGIN
2. Additional module simplifying SAKS beta code (version_data)
3. Autostart module - logs system startup
4. Removal from system autostart
5. Setup module checks the addition of the autostart module
6. SAKS Report
7. Return to default settings
8.Registers
9.Messages in label
10.font fix
11.Login buttons
12.License
13.Descop Icon
"""