# (EN) Changelog

(EN) All notable changes to **System Autostart Kajotte Studio (SAKS Beta)** will be documented in this file.

(EN) The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

# (PL) Dziennik zmian

(PL) Wszystkie istotne zmiany w projekcie **System Autostart Kajotte Studio (SAKS Beta)** są dokumentowane w tym pliku.

(PL) Format opiera się na [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/), a projekt stosuje [Semantyczne wersjonowanie](https://semver.org/lang/pl/).

## (EN) [Unreleased] / (PL) [Niewydany]

### (EN) Security
- Hardened TLS connections in `tools/web_audit.py` by enforcing `TLSv1.2` as the minimum protocol version (CodeQL alert #2).
- Updated `AUTHOR_TRAIL_RE` in `tools/license_checker.py` to match both `-->` and `--!>` HTML comment terminators (CodeQL alert #3).
- Added explicit read-only `permissions: contents: read` to `.github/workflows/ci.yml` (CodeQL alerts #4, #5).
- Reviewed and dismissed CodeQL alert #1 in `guide/activity_analyzer.py` as a false positive (local JSON storage with no secrets).

### (PL) Bezpieczeństwo
- Utwardzono połączenia TLS w `tools/web_audit.py` przez wymuszenie minimalnej wersji protokołu `TLSv1.2` (alert CodeQL #2).
- Zaktualizowano `AUTHOR_TRAIL_RE` w `tools/license_checker.py`, aby obsługiwało oba zakończenia komentarza HTML: `-->` oraz `--!>` (alert CodeQL #3).
- Dodano jawne uprawnienia tylko do odczytu (`permissions: contents: read`) w `.github/workflows/ci.yml` (alerty CodeQL #4, #5).
- Zweryfikowano i zamknięto alert CodeQL #1 w `guide/activity_analyzer.py` jako fałszywy alarm (lokalny plik JSON bez sekretów).

### (EN) Added
- Added **GitHub Repositories Inspector** (`tools/github_repos_inspector.py`) — discovers public repositories for a GitHub user/org (default: `Kajotte-studio`), extracts detected versions, Python requirements, latest releases, and Markdown README headings, and supports JSON export.

### (PL) Dodano
- Dodano moduł **Inspektor repozytoriów GitHub** (`tools/github_repos_inspector.py`) — wyszukuje publiczne repozytoria użytkownika/organizacji GitHub (domyślnie `Kajotte-studio`), wyciąga wykryte wersje, wymagania Pythona, najnowsze wydania oraz nagłówki z `README.md` i umożliwia eksport raportu do JSON.

## [1.2.1] - 2027-01-01

### (EN) Fixed
- Fixed missing text labels on the **Open** and **Copy** buttons inside link cards in the **GitHub & PyPI Links** tab of `tools/kajotte_tools_manager.py`.
- Added automatic text wrapping (`wraplength`) for long URLs in link cards and improved button background contrast for narrower window widths.

### (PL) Poprawiono
- Naprawiono brakujące etykiety na przyciskach **Otwórz** i **Kopiuj** na kartach w zakładce **Linki z GitHub i PyPI** w module `tools/kajotte_tools_manager.py`.
- Dodano automatyczne zawijanie (`wraplength`) długich adresów URL na kartach linków oraz poprawiono kontrast tła przycisków dla węższego okna.

## [1.2.0] - 2026-12-31

### (EN) Added
- Added **kajotte-studio-tools Package Manager** (`tools/kajotte_tools_manager.py`) — a bilingual (PL/EN) module for managing the `kajotte-studio-tools` package in the current Python environment. It fetches live metadata, releases, and the README from GitHub and PyPI, handles installation and upgrades via `pip`, and provides an interactive live preview of ANSI colors, progress bars, and timers.
- Added GitHub Actions workflow (`.github/workflows/ci.yml`) running **Ruff** linter and **pip-audit** security check on push, pull requests, and a weekly schedule.
- Added `pyproject.toml` configuration for Ruff (enforcing core error and bug checks `E`, `F`, `W` while ignoring cosmetic rules `E501`, `W292`, `E402`, `E731`, `E741`, `W291`, `W293`).
- Added CI (`Code Quality & Security`) and Ruff badges to `README.md`.

### (PL) Dodano
- Dodano moduł **Menedżer pakietu kajotte-studio-tools** (`tools/kajotte_tools_manager.py`) — dwujęzyczne (PL/EN) narzędzie do zarządzania pakietem `kajotte-studio-tools` w bieżącym środowisku Python. Pobiera aktualne dane, wydania i plik README na żywo z GitHub oraz PyPI, umożliwia instalację i aktualizację przez `pip`, a także udostępnia interaktywny podgląd kolorów ANSI, paska postępu oraz timera.
- Dodano workflow GitHub Actions (`.github/workflows/ci.yml`) uruchamiający linter **Ruff** oraz audyt bezpieczeństwa **pip-audit** przy każdym `push`, `pull request` oraz raz w tygodniu z harmonogramu.
- Dodano plik konfiguracyjny `pyproject.toml` dla Ruffa (aktywne reguły błędów i poprawności `E`, `F`, `W`; wyciszone reguły czysto kosmetyczne: `E501`, `W292`, `E402`, `E731`, `E741`, `W291`, `W293`).
- Dodano odznaki (badges) CI (`Code Quality & Security`) oraz Ruff do pliku `README.md`.

### (EN) Changed
- Updated Python version in GitHub Actions workflows (`ci.yml`, `python-app.yml`) to dynamic `"3.x"` so checks always run on the latest stable Python 3 release.

### (PL) Zmieniono
- Zmieniono wersję Pythona w plikach workflow GitHub Actions (`ci.yml`, `python-app.yml`) na dynamiczną `"3.x"`, aby testy zawsze uruchamiały się na najnowszej stabilnej wersji Pythona 3.

### (EN) Removed
- Removed unused imports:
  - `version_data.APP_VERSION` in `system_autostart.py`
  - `math` in `tools/qr_generator.py` and `tools/screensaver/starfield.py`
  - `random` in `tools/screensaver/lorenz.py`

### (PL) Usunięto
- Usunięto nieużywane importy:
  - `version_data.APP_VERSION` w `system_autostart.py`
  - `math` w `tools/qr_generator.py` oraz `tools/screensaver/starfield.py`
  - `random` w `tools/screensaver/lorenz.py`

## [1.1.2] - 2026-12

### (EN) Fixed
- [TODO: add exact release notes from GitHub Release v1.1.2]

### (PL) Poprawiono
- [TODO: uzupełnij dokładny opis zmian z wydania GitHub v1.1.2]

## [1.1.1] - 2026-12

### (EN) Fixed
- [TODO: add exact release notes from GitHub Release v1.1.1]

### (PL) Poprawiono
- [TODO: uzupełnij dokładny opis zmian z wydania GitHub v1.1.1]

## [1.1.0] - 2026-12

### (EN) Added
- Major expansion to **more than 140 files (111 `.py` modules)** organized across dedicated subsystems (`tools/`, `time_tools/`, `calc/`, `guide/`, `notes_tools/`, `entertainment/`).
- Background **USB Key Guard** (`usb_key_guard.py`) with sleep detection, `.lock` single-instance guard, JSON logging, and full management in Tools (Check / Add / Remove / Purge).
- **Dual-channel Updater** (`update.py`) reading local `saks-beta/ver.txt` and verifying both `kajotte-studio.com` (MIT) and GitHub (GPLv3).
- **Categorized Tools Hub** featuring 20+ utilities (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`, `meta_inspector.py`, `verifier.py`, `disk_map.py`, `structure_explorer.py`, `license_checker.py`, `env_check.py`, `qr_generator.py`, `barcode.py`, Wallpaper Manager, and screensavers).
- **Productivity, time, astronomy, and guides:** Astronomical Calendar (`calendar.py`) with login reminders, Solar Day calculator, Markdown Notes & Checklist Planner (`notes_planner.py`), multi-tab HTML notebook (`notebook.py`), Studio Metronome (`music_metronome.py`), Electro Lab (`electro_lab.py`), and Photo/Astro Planner.
- **Entertainment (`entertainment/`):** Space and heritage portals plus offline Python games.
- Full overview of the release: [SAKS Beta 1.1 Showcase (EN)](https://kajotte-studio.com/saks_v11_en.html).

### (PL) Dodano
- Rozbudowa ekosystemu do **więcej niż 140 plików (111 modułów `.py`)** uporządkowanych w dedykowanych katalogach (`tools/`, `time_tools/`, `calc/`, `guide/`, `notes_tools/`, `entertainment/`).
- Niewidoczny w tle **Strażnik klucza USB** (`usb_key_guard.py`) z wykrywaniem wybudzenia, blokadą pojedynczej instancji `.lock`, logowaniem JSON i pełnym zarządzaniem w Narzędziach (Sprawdź / Dodaj / Usuń / Wyczyść).
- **Dwukanałowy moduł aktualizacji** (`update.py`) odczytujący lokalną wersję z `saks-beta/ver.txt` i sprawdzający niezależnie `kajotte-studio.com` (MIT) oraz GitHub (GPLv3).
- **Widok kategorii w Narzędziach** z ponad 20 modułami (`system_pulse.py`, `netwatch.py`, `autorun_audit.py`, `web_audit.py`, `meta_inspector.py`, `verifier.py`, `disk_map.py`, `structure_explorer.py`, `license_checker.py`, `env_check.py`, `qr_generator.py`, `barcode.py`, Menedżer tapety i wygaszacze ekranu).
- **Produktywność, czas, astronomia i poradniki:** Kalendarz astronomiczny (`calendar.py`) z przypomnieniami przy logowaniu, Kalkulator dnia słonecznego, Planer notatek Markdown i checklist (`notes_planner.py`), wielokartowy notatnik z edytorem HTML (`notebook.py`), Metronom studyjny (`music_metronome.py`), Electro Lab (`electro_lab.py`) oraz Planer foto/astro.
- **Rozrywka (`entertainment/`):** Integracja z portalami kosmicznym i dziedzictwa oraz gry offline w Pythonie.
- Pełny opis wydania: [Przegląd projektów SAKS Beta 1.1 (PL)](https://kajotte-studio.com/saks_v11_pl.html).

## [1.0.0] - 2026-12

### (EN) Added
- Established the core cross-platform shell: startup login panel (`login.py`), interactive installer (`setup.py`), PL/EN localization (`login_pl.py`, `login_en.py`), and structured `FileNotFoundError` handling.
- Introduced the dual-licensing model: full SAKS Beta under **GNU GPLv3** (GitHub Releases) and standalone `login.py` module under the **MIT License** (Download Center on `kajotte-studio.com`).
- Release documentation: [SAKS Beta 1.0 Release Notes (EN)](https://kajotte-studio.com/saks_v1_en.html).

### (PL) Dodano
- Utworzono wieloplatformowy fundament systemu: startowy panel logowania (`login.py`), interaktywny konfigurator (`setup.py`), obsługę języków PL/EN (`login_pl.py`, `login_en.py`) oraz bezpieczne przechwytywanie wyjątków `FileNotFoundError`.
- Wprowadzono podwójny model dystrybucji: pełny, zintegrowany SAKS Beta na licencji **GNU GPLv3** (GitHub Releases) oraz samodzielny moduł logowania `login.py` na licencji **MIT** (Centrum pobierania na `kajotte-studio.com`).
- Dokumentacja wydania: [Opis wydania SAKS Beta 1.0 (PL)](https://kajotte-studio.com/saks_v1_pl.html).
