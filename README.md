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

[English Version](#en) | [Wersja Polska](#pl)

<a name="en"></a>
[![Python](https://img.shields.io/badge/Python-latest_stable-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
![Status](https://img.shields.io/badge/status-active%20development-green.svg)
<img src="https://img.shields.io/badge/License-GPLv3-black?style=flat-square" alt="GPLv3 License" />
[![SAKS-Beta Release](https://img.shields.io/github/v/release/Kajotte-studio/System-Autostart-Kajotte-Studio?label=SAKS-Beta&style=flat-square&color=blue)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)

# English Version
**System Autostart Kajotte Studio (SAKS)** is an original, versatile **open-source ecosystem** written in Python. In version **1.2**, SAKS Beta has grown into a full modular environment consisting of **more than 140 files (including 112 Python modules)**, combining cross-platform autostart, hardware security, system/network auditing, offline productivity tools, scientific calculators, and specialized guides.

The project serves as an advanced **digital workshop** built around a **zero-external-dependency** philosophy (standard library + `tkinter`, with `kajotte-studio-tools` for terminal styling). SAKS integrates multiple independent subsystems:
- **Security, Autostart & Updates:** Cross-platform user-level autostart, a silent background **USB Key Guard** (`usb_key_guard.py`), and a **dual-channel updater** (`update.py`) checking both GitHub (GPLv3) and `kajotte-studio.com` (MIT).
- **System & Network Audit (`tools/`):** Read-only diagnostics (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`), file integrity & metadata inspection (`verifier.py`, `meta_inspector.py`), disk mapping (`disk_map.py`), code/license auditing (`structure_explorer.py`, `license_checker.py`, `env_check.py`), and the **`kajotte-studio-tools` Package Manager** (`kajotte_tools_manager.py`).
- **Productivity, Media & Desktop:** Offline Markdown & checklist planner (`notes_planner.py`), multi-tab HTML notebook with shared SAKS memory (`notebook.py`), QR/barcode generators (`qr_generator.py`, `barcode.py`), site launcher, wallpaper manager, and custom screensavers.
- **Time, Science & Guides (`time_tools/`, `calc/`, `guide/`):** Astronomical calendar with Moon phases & solstices (`calendar.py`), solar day calculator, scientific & geometry calculators, electronics/Arduino lab (`electro_lab.py`), studio metronome (`music_metronome.py`), interactive photo/astro planner, and an EN-PL dictionary.
- **Entertainment (`entertainment/`):** Space & heritage portals plus offline Python games (Story RPG, Asteroids, Urban Strategy).

👉 **Full overview of the most important SAKS Beta 1.1 projects:** [SAKS Beta 1.1 Showcase (EN)](https://kajotte-studio.com/saks_v11_en.html)

**Project started on:** January 14, 2023

## &#128209; SAKS Versions
- [x] PoC / Proof of Concept
- [x] alpha / v0.0.1
- [x] testing / v0.1.0
- [x] beta / v0.0.2
- [x] testing / v0.2.0
- [x] stable / v1.0
- [x] stable / v1.1
- [x] stable / v1.1.1
- [x] stable / v1.1.2
- [x] stable / v1.2.0
- [x] stable / v1.2.1 <sub>[ Current release ]</sub>

### 🔄 Project Evolution: SAKS Alpha → SAKS Beta

- **SAKS Alpha (2023):** Initial internal proof-of-concept developed since January 2023, serving as a digital workshop and testing ground.
- **SAKS Beta (v1.0 → v1.2):** Next-generation cross-platform environment (Windows, Linux, macOS) built from scratch in pure Python. Version 1.0 established the core shell (`login.py`, `setup.py`, PL/EN localization), **v1.1** expanded it into a 111-module ecosystem with hardware USB key protection, categorized utilities, offline planners, astronomical/scientific tools, and dual-channel updates, and **v1.2** adds the `kajotte-studio-tools` Package Manager alongside automated Ruff linting and `pip-audit` security checks.

---

### 🚀 Running the Program

The main launcher and primary entry point for the system is the **`login.py`** script.

- **First-time launch:** `login.py` checks for `data/config/saks_config.json`. If the system has not been configured yet, it launches the `setup.py` wizard (language selection, account setup, autostart, and optional USB key).
- **Language version:** After reading the saved configuration, `login.py` automatically routes to the appropriate panel (`login_pl.py` for Polish or `login_en.py` for English).
- **Session protection:** Individual modules verify `SAKS_SESSION_KEY` to prevent accidental unauthenticated execution outside the main launcher.

---

### 📜 Release History (Changelog)

#### 🚀 Version 1.2.1 (SAKS Beta 1.2.1)
- **Release Date:** January 2027
- **Fixed:**
  - Fixed missing text labels on the **Open** and **Copy** buttons inside link cards in the **GitHub & PyPI Links** tab of `tools/kajotte_tools_manager.py`.
  - Added automatic text wrapping (`wraplength`) for long URLs in link cards and improved button background contrast for narrower window widths.

#### 🚀 Version 1.2.0 (SAKS Beta 1.2.0)
- **Release Date:** December 2026
- **Key Additions:**
  - Added **kajotte-studio-tools Package Manager** (`tools/kajotte_tools_manager.py`) — fetches live metadata, releases, and README from GitHub and PyPI, handles installation/upgrades via `pip`, and provides an interactive live preview of ANSI colors, progress bars, and timers.
  - Added GitHub Actions CI workflow (`.github/workflows/ci.yml`) with **Ruff** linting and **pip-audit** security checks, `pyproject.toml` Ruff configuration, and CI/Ruff badges in `README.md`.
- **Changed & Removed:**
  - Switched Python version in GitHub Actions workflows (`ci.yml`, `python-app.yml`) to dynamic `"3.x"`.
  - Removed unused imports in `system_autostart.py`, `tools/qr_generator.py`, `tools/screensaver/starfield.py`, and `tools/screensaver/lorenz.py`.

#### 🚀 Version 1.1 (SAKS Beta 1.1)
- **Release Date:** December 2026
- **Release Scope:** Major expansion to **more than 140 files (111 `.py` modules)** across organized subsystems (`tools/`, `time_tools/`, `calc/`, `guide/`, `notes_tools/`, `entertainment/`).
- **Key Additions:**
  - Background **USB Key Guard** (`usb_key_guard.py`) with sleep detection, `.lock` single-instance guard, JSON logging, and full management in Tools (Check / Add / Remove / Purge).
  - **Dual-channel Updater** (`update.py`) reading local `saks-beta/ver.txt` and verifying both `kajotte-studio.com` (MIT) and GitHub (GPLv3).
  - **Categorized Tools Hub** featuring 20+ utilities (System Pulse, NetWatch, Autorun Audit, Web Audit, Meta Inspector, Verifier, Disk Map, Structure Explorer, Environment Check, QR/Barcode generators, Wallpaper Manager, Screensavers).
  - **Astronomy, Time & Guides:** Astronomical Calendar (`calendar.py`) with login reminders, Solar Day calculator, Markdown Notes & Checklist Planner (`notes_planner.py`), Studio Metronome, Electro Lab, and Photo/Astro Planner.
- 🔗 **[Read full SAKS Beta 1.1 Project Showcase on kajotte-studio.com](https://kajotte-studio.com/saks_v11_en.html)**

#### 🚀 Version 1.0.0 (SAKS Beta 1.0)
- **Release Date:** December 2026
- **Release Scope:** Established the core cross-platform shell – startup login panel (`login.py`), interactive installer (`setup.py`), PL/EN localization, and structured `FileNotFoundError` handling.
- **Licensing Tracks:** 
  - Complete SAKS Beta under **GNU GPLv3** (GitHub Releases).
  - Standalone `login.py` module under the **MIT License** (Download Center).
- 🔗 **[Read SAKS Beta 1.0 Release Notes on kajotte-studio.com](https://kajotte-studio.com/saks_v1_en.html)**

---

### 🌐 Official Links & Documentation
- **SAKS Beta 1.1 Showcase:** [saks_v11_en.html (EN)](https://kajotte-studio.com/saks_v11_en.html)
- **SAKS Homepage:** [saks_en.html (EN)](https://kajotte-studio.com/saks_en.html)
- **Download Center (MIT Modules):** [saks_download_en.html (EN)](https://kajotte-studio.com/saks_download_en.html)
- **Release 1.0 Dossier:** [saks_v1_en.html (EN)](https://kajotte-studio.com/saks_v1_en.html)

## [Changelog](CHANGELOG.md)

---

## 💻 Requirements & Environment
- **Python:** Latest stable version recommended (older versions are automatically detected at startup)
- **pip:** Up-to-date version required (SAKS Beta will not run with an outdated `pip`)
- **OS:** Windows, Linux, macOS (with `tkinter`)

---

## 📊 Project Info
- **Status:** Active Development
- **Development Period:** since 2023
- **Author:** Kajotte Studio
- **Official Website:** [kajotte-studio.com](https://kajotte-studio.com)

---

## &#128394; License

**System Autostart Kajotte Studio (SAKS beta)** is distributed under the **GNU GPLv3** license.

### Key points:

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

<a name="pl"></a>

[![Python](https://img.shields.io/badge/Python-ostatnia_stabilna-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
![Status](https://img.shields.io/badge/status-aktywny%20rozwój-green.svg)
<img src="https://img.shields.io/badge/Licencja-GPLv3-black?style=flat-square" alt="GPLv3 License" />
[![SAKS-Beta Release](https://img.shields.io/github/v/release/Kajotte-studio/System-Autostart-Kajotte-Studio?label=SAKS-Beta&style=flat-square&color=blue)](https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/releases/latest)

# POLSKA WERSJA
**System Autostart Kajotte Studio (SAKS)** to autorski, wszechstronny **ekosystem open-source** napisany w Pythonie. W wydaniu **1.2** projekt urósł do pełnego, modułowego środowiska liczącego **więcej niż 140 plików (w tym 112 modułów `.py`)**, które łączy wieloplatformowy autostart, zabezpieczenia sprzętowe, audyt systemu i sieci, narzędzia produktywne offline, kalkulatory naukowe oraz poradniki.

Projekt stanowi zaawansowany **cyfrowy warsztat** oparty na zasadzie **braku ciężkich zależności zewnętrznych** (czysta biblioteka standardowa Pythona + `tkinter` oraz pakiet `kajotte-studio-tools` do kolorowania terminala). SAKS integruje szereg niezależnych podsystemów:
- **Bezpieczeństwo, autostart i aktualizacje:** Wieloplatformowy autostart użytkownika, niewidoczny w tle **Strażnik klucza USB** (`usb_key_guard.py`) oraz **dwukanałowy moduł aktualizacji** (`update.py`) sprawdzający jednocześnie GitHub (GPLv3) i `kajotte-studio.com` (MIT).
- **Audyt systemu i sieci (`tools/`):** Narzędzia diagnostyczne tylko do odczytu (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`), kontrola sum kontrolnych i metadanych (`verifier.py`, `meta_inspector.py`), mapa dysku (`disk_map.py`), audyt kodu i licencji (`structure_explorer.py`, `license_checker.py`, `env_check.py`) oraz **Menedżer pakietu `kajotte-studio-tools`** (`kajotte_tools_manager.py`).
- **Produktywność, media i pulpit:** Offline’owy planer notatek Markdown i checklist (`notes_planner.py`), wielokartowy notatnik z edytorem HTML i współdzieloną pamięcią SAKS (`notebook.py`), generatory kodów QR i kreskowych (`qr_generator.py`, `barcode.py`), menedżer skrótów, menedżer tapety oraz wygaszacze ekranu.
- **Czas, nauka i poradniki (`time_tools/`, `calc/`, `guide/`):** Kalendarz astronomiczny z fazami Księżyca i przesileniami (`calendar.py`), kalkulator dnia słonecznego, kalkulator naukowy i geometrii, laboratorium elektronika/Arduino (`electro_lab.py`), metronom studyjny (`music_metronome.py`), interaktywny planer foto/astro oraz słownik EN-PL.
- **Rozrywka (`entertainment/`):** Integracja z portalami kosmicznym i dziedzictwa oraz gry offline w Pythonie (RPG fabularne, Asteroids, strategia miejska).

👉 **Pełny opis najważniejszych projektów SAKS Beta 1.1:** [Przegląd projektów SAKS Beta 1.1 (PL)](https://kajotte-studio.com/saks_v11_pl.html)

**Rozpoczęcie prac nad projektem:** 14 stycznia 2023

## &#128209; Wersje SAKS
- [x] PoC
- [x] alpha / v0.0.1
- [x] testy / v0.1.0
- [x] beta / v0.0.2
- [x] testy / v0.2.0
- [x] stabilna / v1.0
- [x] stabilna / v1.1
- [x] stabilna / v1.1.1
- [x] stabilna / v1.1.2
- [x] stabilna / v1.2.0
- [x] stabilna / v1.2.1 <sub>[ Aktualne wydanie ]</sub>

### 🔄 Ewolucja projektu: SAKS Alpha → SAKS Beta

- **SAKS Alpha (2023):** Pierwotna wersja projektu (Proof of Concept) rozwijana od stycznia 2023 r., służąca jako cyfrowy warsztat i poligon doświadczalny.
- **SAKS Beta (v1.0 → v1.2):** Nowa generacja wieloplatformowego środowiska (Windows, Linux, macOS) napisana od podstaw w czystym Pythonie. Wersja 1.0 położyła fundamenty (`login.py`, `setup.py`, obsługa PL/EN), **wersja 1.1** rozbudowała całość do 111-modułowego ekosystemu z ochroną kluczem USB, skategoryzowanymi narzędziami, planerami offline, modułami astronomicznymi i podwójną weryfikacją aktualizacji, a **wersja 1.2** dodaje Menedżer pakietu `kajotte-studio-tools` oraz zautomatyzowany linter Ruff i audyt bezpieczeństwa `pip-audit`.

---

### 🚀 Uruchomienie programu

Głównym programem startowym oraz punktem wejścia do systemu jest skrypt **`login.py`**.

- **Pierwsze uruchomienie:** Skrypt `login.py` sprawdza obecność pliku konfiguracyjnego `data/config/saks_config.json`. Jeśli system nie został jeszcze skonfigurowany, uruchomi kreator `setup.py` (wybór języka, konfiguracja konta, autostart i opcjonalny klucz USB).
- **Wersja językowa:** Po odczytaniu zapisanej konfiguracji `login.py` automatycznie przekieruje do odpowiedniego panelu (`login_pl.py` dla wersji polskiej lub `login_en.py` dla angielskiej).
- **Ochrona sesji:** Moduły weryfikują zmienną `SAKS_SESSION_KEY`, zabezpieczając przed przypadkowym uruchomieniem poza głównym panelem.

---

### 📜 Historia aktualizacji (Changelog)

#### 🚀 Wersja 1.2.1 (SAKS Beta 1.2.1)
- **Data publikacji:** Styczeń 2027
- **Poprawiono:**
  - Naprawiono brakujące etykiety na przyciskach **Otwórz** i **Kopiuj** na kartach w zakładce **Linki z GitHub i PyPI** w module `tools/kajotte_tools_manager.py`.
  - Dodano automatyczne zawijanie (`wraplength`) długich adresów URL na kartach linków oraz poprawiono kontrast tła przycisków dla węższego okna.

#### 🚀 Wersja 1.2.0 (SAKS Beta 1.2.0)
- **Data publikacji:** Grudzień 2026
- **Najważniejsze nowości:**
  - Dodano moduł **Menedżer pakietu kajotte-studio-tools** (`tools/kajotte_tools_manager.py`) — pobiera aktualne dane, wydania i plik README na żywo z GitHub oraz PyPI, umożliwia instalację i aktualizację przez `pip`, a także udostępnia interaktywny podgląd kolorów ANSI, paska postępu oraz timera.
  - Dodano workflow GitHub Actions (`.github/workflows/ci.yml`) z linterem **Ruff** i audytem bezpieczeństwa **pip-audit**, plik `pyproject.toml` oraz odznaki CI/Ruff w `README.md`.
- **Zmieniono i usunięto:**
  - Zmieniono wersję Pythona w plikach workflow GitHub Actions (`ci.yml`, `python-app.yml`) na dynamiczną `"3.x"`.
  - Usunięto nieużywane importy w `system_autostart.py`, `tools/qr_generator.py`, `tools/screensaver/starfield.py` oraz `tools/screensaver/lorenz.py`.

#### 🚀 Wersja 1.1 (SAKS Beta 1.1)
- **Data publikacji:** Grudzień 2026
- **Zakres wydania:** Rozbudowa ekosystemu do **więcej niż 140 plików (111 modułów `.py`)** uporządkowanych w dedykowanych katalogach (`tools/`, `time_tools/`, `calc/`, `guide/`, `notes_tools/`, `entertainment/`).
- **Najważniejsze nowości:**
  - Niewidoczny w tle **Strażnik klucza USB** (`usb_key_guard.py`) z wykrywaniem wybudzenia, blokadą pojedynczej instancji `.lock`, logowaniem JSON i pełnym zarządzaniem w Narzędziach (Sprawdź / Dodaj / Usuń / Wyczyść).
  - **Dwukanałowy moduł aktualizacji** (`update.py`) odczytujący lokalną wersję z `saks-beta/ver.txt` i sprawdzający niezależnie `kajotte-studio.com` (MIT) oraz GitHub (GPLv3).
  - **Widok kategorii w Narzędziach** z ponad 20 modułami (System Pulse, NetWatch, Autorun Audit, Web Audit, Meta Inspektor, Weryfikator sum, Mapa dysku, Eksplorator struktury, Diagnostyka środowiska, generatory QR/kodów kreskowych, Menedżer tapety, Wygaszacze ekranu).
  - **Czas, astronomia i poradniki:** Kalendarz astronomiczny (`calendar.py`) z przypomnieniami przy logowaniu, Kalkulator dnia słonecznego, Planer notatek Markdown i checklist (`notes_planner.py`), Metronom studyjny, Electro Lab oraz Planer foto/astro.
- 🔗 **[Zobacz pełny opis projektów SAKS Beta 1.1 na kajotte-studio.com](https://kajotte-studio.com/saks_v11_pl.html)**

#### 🚀 Wersja 1.0.0 (SAKS Beta 1.0)
- **Data publikacji:** Grudzień 2026
- **Zakres wydania:** Utworzenie wieloplatformowego fundamentu systemu – startowy panel logowania (`login.py`), interaktywny konfigurator (`setup.py`), obsługa języków PL/EN oraz bezpieczne przechwytywanie wyjątków `FileNotFoundError`.
- **Model dystrybucji:** 
  - Pełny, zintegrowany SAKS Beta na licencji **GNU GPLv3** (GitHub Releases).
  - Samodzielny moduł logowania `login.py` na licencji **MIT** (Centrum Pobierania).
- 🔗 **[Zobacz opis wydania SAKS Beta 1.0 na kajotte-studio.com](https://kajotte-studio.com/saks_v1_pl.html)**

---

### 🌐 Oficjalne odnośniki i dokumentacja
- **Przegląd projektów SAKS Beta 1.1:** [saks_v11_pl.html (PL)](https://kajotte-studio.com/saks_v11_pl.html)
- **Strona główna SAKS:** [saks_pl.html (PL)](https://kajotte-studio.com/saks_pl.html)
- **Centrum Pobierania (Moduły MIT):** [saks_download_pl.html (PL)](https://kajotte-studio.com/saks_download_pl.html)
- **Karta wydania 1.0:** [saks_v1_pl.html (PL)](https://kajotte-studio.com/saks_v1_pl.html)

## [Dziennik zmian](CHANGELOG.md)

---

## 💻 Wymagania i środowisko
- **Python:** Zalecana najnowsza stabilna wersja (program automatycznie wykrywa przestarzałego Pythona przy starcie)
- **pip:** Wymagana aktualna wersja (SAKS Beta nie uruchomi się ze starym `pip`)
- **Systemy:** Windows, Linux, macOS (z biblioteką `tkinter`)

---

## 📊 Informacje o projekcie
- **Status:** Aktywny rozwój
- **Okres realizacji:** od 2023
- **Autor:** Kajotte Studio
- **Strona oficjalna:** [kajotte-studio.com](https://kajotte-studio.com)

---

## &#128394; Licencja

**System Autostart Kajotte Studio (SAKS beta)** jest udostępniany na licencji **GNU GPLv3**.

### Najważniejsze zasady:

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

<div align="center">
  <sub>© Kajotte Studio.</sub>
</div>