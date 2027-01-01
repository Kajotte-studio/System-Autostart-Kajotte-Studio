# (EN) Changelog

All notable changes to **System Autostart Kajotte Studio (SAKS Beta)** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

---

# (PL) Dziennik zmian

Wszystkie istotne zmiany w projekcie **System Autostart Kajotte Studio (SAKS Beta)** są dokumentowane w tym pliku.

Format opiera się na [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/), a projekt stosuje [Semantyczne wersjonowanie](https://semver.org/lang/pl/).

---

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

---

## [1.2.1] - 2027-01-01

### (EN) Fixed
- Fixed missing text labels on the **Open** and **Copy** buttons inside link cards in the **GitHub & PyPI Links** tab of `tools/kajotte_tools_manager.py`.
- Added automatic text wrapping (`wraplength`) for long URLs in link cards and improved button background contrast for narrower window widths.

### (PL) Poprawiono
- Naprawiono brakujące etykiety na przyciskach **Otwórz** i **Kopiuj** na kartach w zakładce **Linki z GitHub i PyPI** w module `tools/kajotte_tools_manager.py`.
- Dodano automatyczne zawijanie (`wraplength`) długich adresów URL na kartach linków oraz poprawiono kontrast tła przycisków dla węższego okna.

---

## (EN) [1.2.0] - 2026-12-31

### (EN) Added
- Added **kajotte-studio-tools Package Manager** (`tools/kajotte_tools_manager.py`) — a bilingual (PL/EN) module for managing the `kajotte-studio-tools` package in the current Python environment. It fetches live metadata, releases, and the README from GitHub and PyPI, handles installation and upgrades via `pip`, and provides an interactive live preview of ANSI colors, progress bars, and timers.
- Added GitHub Actions workflow (`.github/workflows/ci.yml`) running **Ruff** linter and **pip-audit** security check on push, pull requests, and a weekly schedule.
- Added `pyproject.toml` configuration for Ruff (enforcing core error and bug checks `E`, `F`, `W` while ignoring cosmetic rules `E501`, `W292`, `E402`, `E731`, `E741`, `W291`, `W293`).
- Added CI (`Code Quality & Security`) and Ruff badges to `README.md`.

### (EN) Changed
- Updated Python version in GitHub Actions workflows (`ci.yml`, `python-app.yml`) to dynamic `"3.x"` so checks always run on the latest stable Python 3 release.

### (EN) Removed
- Removed unused imports:
  - `version_data.APP_VERSION` in `system_autostart.py`
  - `math` in `tools/qr_generator.py` and `tools/screensaver/starfield.py`
  - `random` in `tools/screensaver/lorenz.py`

---

## (PL) [1.2.0] - 2026-12-31

### (PL) Dodano
- Dodano moduł **Menedżer pakietu kajotte-studio-tools** (`tools/kajotte_tools_manager.py`) — dwujęzyczne (PL/EN) narzędzie do zarządzania pakietem `kajotte-studio-tools` w bieżącym środowisku Python. Pobiera aktualne dane, wydania i plik README na żywo z GitHub oraz PyPI, umożliwia instalację i aktualizację przez `pip`, a także udostępnia interaktywny podgląd kolorów ANSI, paska postępu oraz timera.
- Dodano workflow GitHub Actions (`.github/workflows/ci.yml`) uruchamiający linter **Ruff** oraz audyt bezpieczeństwa **pip-audit** przy każdym `push`, `pull request` oraz raz w tygodniu z harmonogramu.
- Dodano plik konfiguracyjny `pyproject.toml` dla Ruffa (aktywne reguły błędów i poprawności `E`, `F`, `W`; wyciszone reguły czysto kosmetyczne: `E501`, `W292`, `E402`, `E731`, `E741`, `W291`, `W293`).
- Dodano odznaki (badges) CI (`Code Quality & Security`) oraz Ruff do pliku `README.md`.

### (PL) Zmieniono
- Zmieniono wersję Pythona w plikach workflow GitHub Actions (`ci.yml`, `python-app.yml`) na dynamiczną `"3.x"`, aby testy zawsze uruchamiały się na najnowszej stabilnej wersji Pythona 3.

### (PL) Usunięto
- Usunięto nieużywane importy:
  - `version_data.APP_VERSION` w `system_autostart.py`
  - `math` w `tools/qr_generator.py` oraz `tools/screensaver/starfield.py`
  - `random` w `tools/screensaver/lorenz.py`
