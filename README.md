[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-Kajotte--Studio-ea4aaa?style=for-the-badge&logo=github-sponsors)](https://kajotte-studio.com/support_en.html)

---

# System Autostart Kajotte Studio (SAKS)

![GitHub repo size](https://img.shields.io/github/repo-size/Kajotte-studio/System-Autostart-Kajotte-Studio?color=blue)
![Top Language](https://img.shields.io/github/languages/top/Kajotte-studio/System-Autostart-Kajotte-Studio?color=blue)
![GitHub last commit](https://img.shields.io/github/last-commit/Kajotte-studio/System-Autostart-Kajotte-Studio?color=orange)

### Python Engineering
- **Compatibility:** Built for the latest stable Python release with an up-to-date `pip`.
- **Structure:** Clean, PEP 8 compliant code designed for scalability.

![Dependabot](https://img.shields.io/badge/dependabot-enabled-brightgreen?logo=dependabot)
[![Ruff](https://img.shields.io/badge/Ruff-enabled-4c1?logo=ruff&logoColor=white)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/blob/main/pyproject.toml)
[![CodeQL](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/github-code-scanning/codeql)
[![Code Quality & Security](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/ci.yml)
[![SAKS Python Quality Check](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/python-app.yml/badge.svg)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/actions/workflows/python-app.yml)

---

[English Version](#english-version) | [Wersja polska](#wersja-polska)

---

[![Python](https://img.shields.io/badge/Python-latest_stable-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
![Status](https://img.shields.io/badge/status-active%20development-green.svg)
![GPLv3 License](https://img.shields.io/badge/License-GPLv3-black?style=flat-square)
[![SAKS-Beta Release](https://img.shields.io/github/v/release/Kajotte-studio/System-Autostart-Kajotte-Studio?label=SAKS-Beta&style=flat-square&color=blue)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)

# English Version

**System Autostart Kajotte Studio (SAKS)** is an original, modular **open-source ecosystem** written in Python. It combines cross-platform autostart, hardware security, system and network auditing, offline productivity tools, scientific calculators, specialized guides, and offline entertainment.

The project serves as an evolving **digital workshop** built around minimal external dependencies (Python standard library + `tkinter`, with optional `kajotte-studio-tools` for terminal styling). SAKS organizes its growing module library into independent subsystems:
- **Security, Autostart & Updates:** Cross-platform user-level autostart, background **USB Key Guard** (`usb_key_guard.py`), and a **dual-channel updater** (`update.py`) checking both GitHub (GPLv3) and `kajotte-studio.com` (MIT).
- **System, Network & Code Audit (`tools/`):** Read-only diagnostics (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`), file integrity and metadata inspection (`verifier.py`, `meta_inspector.py`), disk mapping (`disk_map.py`), code/license auditing (`structure_explorer.py`, `license_checker.py`, `env_check.py`), package tooling (`kajotte_tools_manager.py`), and additional utilities added across releases.
- **Productivity, Media & Desktop:** Offline Markdown and checklist planner (`notes_planner.py`), multi-tab HTML notebook with shared SAKS memory (`notebook.py`), QR/barcode generators (`qr_generator.py`, `barcode.py`), site launcher, wallpaper manager, and custom screensavers.
- **Time, Science & Guides (`time_tools/`, `calc/`, `guide/`):** Astronomical calendar with Moon phases and solstices (`calendar.py`), solar day calculator, scientific and geometry calculators, electronics/Arduino lab (`electro_lab.py`), studio metronome (`music_metronome.py`), interactive photo/astro planner, and an EN-PL dictionary.
- **Entertainment (`entertainment/`):** Space and heritage portals alongside offline Python games.

👉 **Live releases, changelog, and documentation:** [SAKS Beta Releases (kajotte-studio.com)](https://kajotte-studio.com/saks_releases_en.html)

**Project started on:** January 14, 2023

### 🔄 Project Evolution: SAKS Alpha → SAKS Beta

- **SAKS Alpha (2023):** Initial proof-of-concept developed since January 2023, serving as a digital workshop and testing ground.
- **SAKS Beta (v1.x):** Cross-platform environment (Windows, Linux, macOS) rebuilt in clean Python with PL/EN localization, modular architecture, hardware USB key protection, automated Ruff / CodeQL / `pip-audit` checks, and continuous feature releases.

---

### 🚀 Running the Program

The main launcher and primary entry point for the system is **`login.py`**.

- **First-time launch:** `login.py` checks for `data/config/saks_config.json`. If the system has not been configured yet, it launches the `setup.py` wizard (language selection, account setup, autostart, and optional USB key).
- **Language version:** After reading the saved configuration, `login.py` automatically routes to the appropriate panel (`login_pl.py` for Polish or `login_en.py` for English).
- **Session protection:** Individual modules verify `SAKS_SESSION_KEY` to prevent accidental unauthenticated execution outside the main launcher.

---

### 📜 Releases & Changelog

All version history, release archives, and detailed notes are maintained in one place rather than duplicated inside this file:

- **Releases portal on kajotte-studio.com:** [saks_releases_en.html](https://kajotte-studio.com/saks_releases_en.html) *(live view of releases, `CHANGELOG.md`, and `README.md`)*
- **Latest GitHub Release:** [releases/latest](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)
- **All GitHub Releases:** [releases](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases)
- **Full Changelog:** [CHANGELOG.md](CHANGELOG.md)

---

### 🌐 Official Links & Documentation

- **Releases & Changelog Portal:** [saks_releases_en.html (EN)](https://kajotte-studio.com/saks_releases_en.html)
- **SAKS Homepage:** [saks_en.html (EN)](https://kajotte-studio.com/saks_en.html)
- **Download Center (MIT Modules):** [saks_download_en.html (EN)](https://kajotte-studio.com/saks_download_en.html)
- **Archive — SAKS Beta 1.1 Showcase:** [saks_v11_en.html (EN)](https://kajotte-studio.com/saks_v11_en.html)
- **Archive — Release 1.0 Dossier:** [saks_v1_en.html (EN)](https://kajotte-studio.com/saks_v1_en.html)

---

### 💻 Requirements & Environment

- **Python:** Latest stable version recommended (older versions are automatically detected at startup)
- **pip:** Up-to-date version required (SAKS Beta will not run with an outdated `pip`)
- **OS:** Windows, Linux, macOS (with `tkinter`)

---

### 📊 Project Info

- **Status:** Active Development
- **Development Period:** since 2023
- **Author:** Kajotte Studio
- **Official Website:** [kajotte-studio.com](https://kajotte-studio.com)

---

### 🖎 License

**System Autostart Kajotte Studio (SAKS Beta)** is distributed under the **GNU GPLv3** license (selected standalone modules in the Download Center on `kajotte-studio.com` are published separately under the **MIT License**).

#### Key points (GNU GPLv3):

- the project is and will remain **free of charge**,
- any fork or modified version must also be released under **GPLv3**,
- all modified versions must **clearly state** that they are forks or modified versions of **“System Autostart Kajotte Studio”**,
- the name **“Kajotte Studio”** may not be removed from attribution notices or used in a way that suggests a modified version is the original project,
- the full license text is available in the `LICENSE` file.

These rules ensure that the project remains open, transparent, and aligned with the original author’s vision.

---

### 🌐 More about SAKS

For additional information on the toolkit’s capabilities and descriptions of specific modules not covered in this document, please visit the official project website:

👉 [kajotte-studio.com/index_saks_en.html](https://kajotte-studio.com/index_saks_en.html)

---

[![Python](https://img.shields.io/badge/Python-ostatnia_stabilna-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
![Status](https://img.shields.io/badge/status-aktywny%20rozwój-green.svg)
![Licencja GPLv3](https://img.shields.io/badge/Licencja-GPLv3-black?style=flat-square)
[![SAKS-Beta Release](https://img.shields.io/github/v/release/Kajotte-studio/System-Autostart-Kajotte-Studio?label=SAKS-Beta&style=flat-square&color=blue)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)

# Wersja polska

**System Autostart Kajotte Studio (SAKS)** to autorski, modułowy **ekosystem open-source** napisany w Pythonie. Łączy wieloplatformowy autostart, zabezpieczenia sprzętowe, audyt systemu i sieci, narzędzia produktywne offline, kalkulatory naukowe, poradniki oraz rozrywkę offline.

Projekt stanowi stale rozwijany **cyfrowy warsztat** oparty na minimalnej liczbie zależności (biblioteka standardowa Pythona + `tkinter` oraz opcjonalny pakiet `kajotte-studio-tools` do kolorowania terminala). SAKS porządkuje rosnącą bibliotekę modułów w niezależne podsystemy:
- **Bezpieczeństwo, autostart i aktualizacje:** wieloplatformowy autostart użytkownika, działający w tle **Strażnik klucza USB** (`usb_key_guard.py`) oraz **dwukanałowy moduł aktualizacji** (`update.py`) sprawdzający jednocześnie GitHub (GPLv3) i `kajotte-studio.com` (MIT).
- **Audyt systemu, sieci i kodu (`tools/`):** narzędzia diagnostyczne tylko do odczytu (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`), kontrola sum kontrolnych i metadanych (`verifier.py`, `meta_inspector.py`), mapa dysku (`disk_map.py`), audyt kodu i licencji (`structure_explorer.py`, `license_checker.py`, `env_check.py`), menedżer pakietu (`kajotte_tools_manager.py`) oraz kolejne narzędzia dodawane w nowych wydaniach.
- **Produktywność, media i pulpit:** offline’owy planer notatek Markdown i checklist (`notes_planner.py`), wielokartowy notatnik z edytorem HTML i współdzieloną pamięcią SAKS (`notebook.py`), generatory kodów QR i kreskowych (`qr_generator.py`, `barcode.py`), menedżer skrótów, menedżer tapety oraz wygaszacze ekranu.
- **Czas, nauka i poradniki (`time_tools/`, `calc/`, `guide/`):** kalendarz astronomiczny z fazami Księżyca i przesileniami (`calendar.py`), kalkulator dnia słonecznego, kalkulator naukowy i geometrii, laboratorium elektronika/Arduino (`electro_lab.py`), metronom studyjny (`music_metronome.py`), interaktywny planer foto/astro oraz słownik EN-PL.
- **Rozrywka (`entertainment/`):** integracja z portalami kosmicznym i dziedzictwa oraz gry offline w Pythonie.

👉 **Wydania, dziennik zmian i dokumentacja na żywo:** [Wydania SAKS Beta (kajotte-studio.com)](https://kajotte-studio.com/saks_releases_pl.html)

**Rozpoczęcie prac nad projektem:** 14 stycznia 2023

### 🔄 Ewolucja projektu: SAKS Alpha → SAKS Beta

- **SAKS Alpha (2023):** pierwotna wersja projektu (Proof of Concept) rozwijana od stycznia 2023 r., służąca jako cyfrowy warsztat i poligon doświadczalny.
- **SAKS Beta (v1.x):** wieloplatformowe środowisko (Windows, Linux, macOS) napisane od podstaw w czystym Pythonie z obsługą języków PL/EN, architekturą modułową, ochroną kluczem USB, automatyczną kontrolą Ruff / CodeQL / `pip-audit` oraz regularnymi aktualizacjami.

---

### 🚀 Uruchomienie programu

Głównym programem startowym oraz punktem wejścia do systemu jest skrypt **`login.py`**.

- **Pierwsze uruchomienie:** skrypt `login.py` sprawdza obecność pliku konfiguracyjnego `data/config/saks_config.json`. Jeśli system nie został jeszcze skonfigurowany, uruchomi kreator `setup.py` (wybór języka, konfiguracja konta, autostart i opcjonalny klucz USB).
- **Wersja językowa:** po odczytaniu zapisanej konfiguracji `login.py` automatycznie przekieruje do odpowiedniego panelu (`login_pl.py` dla wersji polskiej lub `login_en.py` dla angielskiej).
- **Ochrona sesji:** moduły weryfikują zmienną `SAKS_SESSION_KEY`, zabezpieczając przed przypadkowym uruchomieniem poza głównym panelem.

---

### 📜 Wydania i dziennik zmian

Pełna historia wersji, paczki wydań oraz szczegółowe opisy zmian znajdują się w jednym miejscu, bez powielania ich w tym pliku:

- **Portal wydań na kajotte-studio.com:** [saks_releases_pl.html](https://kajotte-studio.com/saks_releases_pl.html) *(podgląd wydań, `CHANGELOG.md` i `README.md` na żywo)*
- **Najnowsze wydanie (GitHub):** [releases/latest](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)
- **Wszystkie wydania (GitHub):** [releases](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases)
- **Pełny dziennik zmian:** [CHANGELOG.md](CHANGELOG.md)

---

### 🌐 Oficjalne odnośniki i dokumentacja

- **Portal wydań i dziennika zmian:** [saks_releases_pl.html (PL)](https://kajotte-studio.com/saks_releases_pl.html)
- **Strona główna SAKS:** [saks_pl.html (PL)](https://kajotte-studio.com/saks_pl.html)
- **Centrum pobierania (moduły MIT):** [saks_download_pl.html (PL)](https://kajotte-studio.com/saks_download_pl.html)
- **Archiwum — przegląd projektów SAKS Beta 1.1:** [saks_v11_pl.html (PL)](https://kajotte-studio.com/saks_v11_pl.html)
- **Archiwum — karta wydania 1.0:** [saks_v1_pl.html (PL)](https://kajotte-studio.com/saks_v1_pl.html)

---

### 💻 Wymagania i środowisko

- **Python:** zalecana najnowsza stabilna wersja (program automatycznie wykrywa przestarzałego Pythona przy starcie)
- **pip:** wymagana aktualna wersja (SAKS Beta nie uruchomi się ze starym `pip`)
- **Systemy:** Windows, Linux, macOS (z biblioteką `tkinter`)

---

### 📊 Informacje o projekcie

- **Status:** aktywny rozwój
- **Okres realizacji:** od 2023
- **Autor:** Kajotte Studio
- **Strona oficjalna:** [kajotte-studio.com](https://kajotte-studio.com)

---

### 🖎 Licencja

**System Autostart Kajotte Studio (SAKS Beta)** jest udostępniany na licencji **GNU GPLv3** (wybrane samodzielne moduły w Centrum pobierania na `kajotte-studio.com` są publikowane osobno na licencji **MIT**).

#### Najważniejsze zasady (GNU GPLv3):

- projekt jest i pozostaje **darmowy**,
- każdy fork lub zmodyfikowana wersja musi być również udostępniona na **GPLv3**,
- wszystkie zmodyfikowane wersje muszą **wyraźnie informować**, że są forkami lub modyfikacjami projektu **„System Autostart Kajotte Studio”**,
- nazwa **„Kajotte Studio”** nie może być usuwana z informacji o autorstwie ani używana w sposób sugerujący, że zmodyfikowana wersja jest oryginalnym projektem,
- pełny tekst licencji znajduje się w pliku `LICENSE`.

Dzięki temu projekt pozostaje otwarty, przejrzysty i zgodny z pierwotną wizją autora.

---

### 🌐 Więcej o SAKS

Dodatkowe informacje o możliwościach zestawu narzędzi oraz opisy wybranych modułów, których nie ujęto w tym dokumencie, znajdziesz na oficjalnej stronie projektu:

👉 [kajotte-studio.com/index_saks_pl.html](https://kajotte-studio.com/index_saks_pl.html)

---

© Kajotte Studio.
