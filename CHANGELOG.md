# (EN) Changelog

(EN) All notable changes to **System Autostart Kajotte Studio (SAKS Beta)** will be documented in this file.

(EN) The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

# (PL) Dziennik zmian

(PL) Wszystkie istotne zmiany w projekcie **System Autostart Kajotte Studio (SAKS Beta)** są dokumentowane w tym pliku.

(PL) Format opiera się na [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/), a projekt stosuje [semantyczne wersjonowanie](https://semver.org/lang/pl/).

## (EN) [Unreleased] / (PL) [Niewydany]

### (EN) Added
- Added new wallpapers to SAKS Beta resources.

### (PL) Dodano
- Dodano nowe tapety do zasobów SAKS Beta.

### (EN) Changed
- Renamed the `pegaz` graphic/file to `pegasus` for naming consistency.
- Updated and corrected the changelog (`CHANGELOG.md`) in the **saks** repository.

### (PL) Zmieniono
- Zmieniono nazwę pliku/grafiki `pegaz` na `pegasus` dla zachowania spójności nazewnictwa.
- Zaktualizowano i poprawiono dziennik zmian (`CHANGELOG.md`) w repozytorium **saks**.

### (EN) Fixed
-

### (PL) Poprawiono
-

### (EN) Removed
- Removed square graphics (1:1) from the main repository to reduce package size. They have been moved to the [SAKS Beta Download Center](https://kajotte-studio.com/saks_download_en.html) and are available under the MIT license (ideal for mobile devices and avatars).

### (PL) Usunięte
- Usunięto kwadratowe grafiki (1:1) z głównego repozytorium w celu zmniejszenia rozmiaru paczki. Grafiki zostały przeniesione do [Centrum Pobierania SAKS Beta](https://kajotte-studio.com/saks_download_pl.html) i są tam dostępne na licencji MIT (świetnie sprawdzają się m.in. na telefonach oraz jako avatary).

## [1.3.0] - 2027-01-01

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
- Added bilingual **SAKS Beta Releases Portal** on `kajotte-studio.com` ([saks_releases_en.html](https://kajotte-studio.com/saks_releases_en.html)), fetching `CHANGELOG.md` and `README.md` directly from GitHub raw files without REST API rate limits.

### (PL) Dodano
- Dodano moduł **Inspektor repozytoriów GitHub** (`tools/github_repos_inspector.py`) — wyszukuje publiczne repozytoria użytkownika/organizacji GitHub (domyślnie `Kajotte-studio`), wyciąga wykryte wersje, wymagania Pythona, najnowsze wydania oraz nagłówki z `README.md` i umożliwia eksport raportu do JSON.
- Dodano dwujęzyczny **portal wydań SAKS Beta** na `kajotte-studio.com` ([saks_releases_pl.html](https://kajotte-studio.com/saks_releases_pl.html)), pobierający `CHANGELOG.md` i `README.md` bezpośrednio z surowych plików na GitHubie bez limitów REST API.

### (EN) Changed
- Reworked `README.md` into a permanent, version-agnostic documentation hub linking directly to the live releases portal and `CHANGELOG.md`.
- Standardized `CHANGELOG.md` with `(EN)` / `(PL)` language tags and backfilled full release notes for versions `1.0.0`–`1.2.1`.

### (PL) Zmieniono
- Przebudowano `README.md` na uniwersalne centrum dokumentacji niezależne od numeru wersji, kierujące do portalu wydań i pliku `CHANGELOG.md`.
- Ujednolicono `CHANGELOG.md` przy użyciu tagów językowych `(EN)` / `(PL)` oraz uzupełniono pełną historię zmian dla wersji `1.0.0`–`1.2.1`.

## [1.2.1] - 2027-01-01

### (EN) Fixed
- Fixed missing text labels on the **Open** and **Copy** buttons inside link cards in the **GitHub & PyPI Links** tab of `tools/kajotte_tools_manager.py`.
- Added automatic text wrapping (`wraplength`) for long URLs in link cards and improved button background contrast so actions remain clearly visible at narrower window widths.

### (PL) Poprawiono
- Naprawiono brakujące etykiety na przyciskach **Otwórz** i **Kopiuj** na kartach w zakładce **Linki z GitHub i PyPI** w module `tools/kajotte_tools_manager.py`.
- Dodano automatyczne zawijanie (`wraplength`) długich adresów URL na kartach linków oraz poprawiono kontrast tła przycisków, aby były wyraźnie widoczne również przy węższym oknie.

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
- Updated `SECURITY.md` with version-agnostic support tables (`Latest version` / `Previous versions`).

### (PL) Zmieniono
- Zmieniono wersję Pythona w plikach workflow GitHub Actions (`ci.yml`, `python-app.yml`) na dynamiczną `"3.x"`, aby testy zawsze uruchamiały się na najnowszej stabilnej wersji Pythona 3.
- Zaktualizowano `SECURITY.md`, wprowadzając uniwersalne tabele wsparcia (`Ostatnia wersja` / `Poprzednie wersje`).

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

## [1.1.2] - 2026-12-30

### (EN) Changed
- **Centralized versioning (`version_data.py`):** Added support for patch version tracking via `saks-beta/ver_correction.txt` so every module displays the exact current version.
- **Update module (`update.py`):**
  - Enlarged the window (`640×640`) and added automatic text wrapping to prevent clipped lines.
  - Added installer (`setup`) status verification on a separate line for the GitHub GPLv3 channel.
  - Kept the `kajotte-studio.com` MIT channel focused on base version checks only.
  - Simplified bilingual (PL/EN) messages to be clearer and less technical for end users.
- **Version:** Set `saks-beta/ver_correction.txt` to `2` (`v1.1.2`).

### (PL) Zmieniono
- **Centralne wersjonowanie (`version_data.py`):** Dodano odczyt numeru poprawki z pliku `saks-beta/ver_correction.txt`, dzięki czemu każdy moduł wyświetla aktualną wersję aplikacji.
- **Moduł aktualizacji (`update.py`):**
  - Powiększono okno (`640×640`) i dodano automatyczne zawijanie tekstu, eliminując problem ucinanych linii.
  - Dodano wyświetlanie statusu aktualności instalatora (`setup`) w osobnej linii dla kanału GitHub (GNU GPLv3).
  - Pozostawiono sprawdzanie wyłącznie wersji bazowej dla kanału modułów MIT na `kajotte-studio.com`.
  - Uproszczono komunikaty dwujęzyczne (PL/EN), aby były bardziej przejrzyste i zrozumiałe dla użytkowników.
- **Wersja:** Ustawiono wartość `2` w pliku `saks-beta/ver_correction.txt` (`v1.1.2`).

## [1.1.1] - 2026-12-29

### (EN) Changed
- Minor maintenance release focused on repository configuration, automation, and documentation clarity (no functional changes to application modules).
- **Dependabot configuration:** Fixed YAML indentation and updated the target `directory` path to the repository root (`/`).
- **GitHub Actions workflow:** Adjusted and verified workflow configuration for cleaner repository automation.
- **Documentation (`README.md`):** Applied minor text, formatting, and clarity improvements.
- **Version:** `saks-beta/ver.txt` set to `1.1`.

### (PL) Zmieniono
- Drobna aktualizacja techniczna skupiona na konfiguracji repozytorium, automatyzacji oraz przejrzystości dokumentacji (brak zmian w działaniu samych modułów programu).
- **Konfiguracja Dependabot:** Poprawiono wcięcia w pliku YAML oraz zmieniono ścieżkę `directory` na katalog główny repozytorium (`/`).
- **GitHub Actions workflow:** Poprawiono i zweryfikowano konfigurację workflow dla sprawnej automatyzacji repozytorium.
- **Dokumentacja (`README.md`):** Wprowadzono drobne poprawki tekstowe, formatowania i czytelności.
- **Wersja:** `saks-beta/ver.txt` ustawiony na numer `1.1`.

## [1.1.0] - 2026-12-28

### (EN) Added
- Expanded SAKS Beta into a full cross-platform Python ecosystem (**more than 140 files, including 111 `.py` modules**), built on the Python standard library and `tkinter` (`kajotte-studio-tools` for terminal colors), with full PL/EN bilingual support and `SAKS_SESSION_KEY` session protection.
- **USB hardware key & background guard:**
  - `usb_key_setup.py` — configures a USB flash drive as a hardware key (`.saks_key`) without formatting or touching existing files, featuring OS-level write error diagnostics and constant-time SHA-256 verification (`hmac.compare_digest`).
  - `usb_key_guard.py` — silent background watcher (`pythonw.exe` on Windows or a detached session on Linux/macOS) with a `.lock` single-instance guard, wake-from-sleep detection, and configurable missing-key actions (screen lock, JSON logging to `data/usb_key_guard.json`, or delayed shutdown).
  - Tools panel integration with **Check guard**, **Add guard**, **Remove guard**, and **Purge guard** actions (full cleanup requires the configured USB key to be plugged in).
- **Cross-platform user-level autostart:** `system_autostart.py`, `setup_autostart.py`, and `remove_autostart.py` — registers and removes autostart entries without admin/root privileges on Windows (`HKCU\...\Run` with `pythonw.exe`), Linux (`~/.config/autostart/*.desktop`), and macOS (`~/Library/LaunchAgents/*.plist`).
- **System & audit tools (`tools/`) — categorized view** with collapsible sections, flat-list toggle, and automatic discovery of custom `.py` scripts placed in `tools/`:
  - **SAKS & Project:** `autostart_stats.py` (startup and log analyzer), `structure_explorer.py` (AST-based `.py` documentation and directory tree viewer), `cache_clean.py`, `saks_beta_size.py`, `env_check.py` (Python 3.11+, `venv`, and PEP 668 diagnostics), `license_checker.py`.
  - **System & Network Audit (read-only):** `system_pulse.py` (CPU, RAM, disks, processes), `netwatch.py` (open ports and active connections), `autorun_audit.py` (startup entries and services on Windows/Linux/macOS), `web_audit.py` (SSL/TLS certificates and HTTP/CSP headers).
  - **Disks & Files:** `disk_map.py`, `verifier.py` (checksum verification and `.json` manifests), `meta_inspector.py` (magic-byte inspection, EXIF/GPS/XMP detection, and lossless metadata stripping).
  - **Code & Generators:** `qr_generator.py` (ISO/IEC 18004) and `barcode.py`.
  - **Notes & Productivity:** multi-tab `notebook.py` and offline Markdown & checklist planner `notes_planner.py`.
  - **Desktop & Shortcuts:** `site_launcher.py` (1–100 online/offline sites), `wallpaper_manager.py`, and vector screensavers (`screensavers.py`).
- **Time, astronomy, guides & entertainment:** expanded NOAA solar day calculator, Moon phases, world time zones, EN-PL dictionary with auto-discovered submodules in `guide/dictionary/`, studio metronome, `activity_analyzer.py`, photo/astro planner, and offline games.
- **Diagnostics (`raport_saks.py`):** local environment report generator ready for GitHub Issues (excludes passwords and `SAKS_SESSION_KEY`).
- **Requirements & licensing:** Python 3.11+ (Python 3.15 recommended) with `tkinter` on Windows, Linux, and macOS; launched via `login.py` (`setup.py` initializes `data/config/saks_config.json`). Full suite under **GNU GPLv3** (`LICENSE`), standalone modules under **MIT** in the Download Center on `kajotte-studio.com`.
- **Full showcase:** [SAKS Beta 1.1 Showcase (EN)](https://kajotte-studio.com/saks_v11_en.html).

### (PL) Dodano
- Rozbudowano SAKS Beta do pełnego, wieloplatformowego ekosystemu w Pythonie (**więcej niż 140 plików, w tym 111 modułów `.py`**), opartego na bibliotece standardowej Pythona i `tkinter` (pakiet `kajotte-studio-tools` do obsługi kolorów w terminalu), z pełnym wsparciem dwujęzycznym (PL/EN) oraz ochroną sesji (`SAKS_SESSION_KEY`).
- **Zabezpieczenie kluczem USB i strażnik w tle:**
  - `usb_key_setup.py` — konfiguracja pendrive’a jako fizycznego klucza (`.saks_key`) bez formatowania nośnika i bez utraty danych, z diagnostyką błędów zapisu oraz porównywaniem skrótów SHA-256 (`hmac.compare_digest`).
  - `usb_key_guard.py` — niewidoczny proces w tle (`pythonw.exe` na Windows lub oderwana sesja na Linux/macOS) z blokadą pojedynczej instancji `.lock`, wykrywaniem wybudzenia po uśpieniu oraz konfigurowalną reakcją po wyjęciu klucza (blokada ekranu, zapis do `data/usb_key_guard.json` lub opóźnione wyłączenie).
  - Zarządzanie strażnikiem w Narzędziach — dedykowane akcje **Sprawdź strażnika**, **Dodaj strażnika**, **Usuń strażnika** oraz **Wyczyść strażnika** (pełne czyszczenie wymagające podłączenia skonfigurowanego nośnika USB).
- **Wieloplatformowy autostart (poziom użytkownika):** `system_autostart.py`, `setup_autostart.py` oraz `remove_autostart.py` — konfiguracja i usuwanie autostartu na poziomie bieżącego użytkownika (bez uprawnień administratora) na Windows (`HKCU\...\Run` z `pythonw.exe`), Linux (`~/.config/autostart/*.desktop`) oraz macOS (`~/Library/LaunchAgents/*.plist`).
- **Narzędzia systemowe i audytowe (`tools/`) — widok kategorii** z rozwijanymi sekcjami, przełącznikiem na klasyczną listę oraz automatycznym wykrywaniem własnych skryptów `.py` w `tools/`:
  - **SAKS i projekt:** `autostart_stats.py` (statystyki startu), `structure_explorer.py` (drzewo projektu i podgląd dokumentacji `.py` przez `ast`), `cache_clean.py`, `saks_beta_size.py`, `env_check.py` (kontrola Pythona 3.11+, `venv`, PEP 668), `license_checker.py`.
  - **Audyt systemu i sieci (tryb read-only):** `system_pulse.py` (CPU, RAM, dyski, procesy), `netwatch.py` (porty i połączenia sieciowe), `autorun_audit.py` (autostart i usługi na Windows/Linux/macOS), `web_audit.py` (certyfikaty SSL/TLS i nagłówki HTTP/CSP).
  - **Dyski i pliki:** `disk_map.py`, `verifier.py` (sumy kontrolne i manifesty `.json`), `meta_inspector.py` (sygnatury binarne *magic bytes*, EXIF/GPS/XMP oraz bezstratne czyszczenie metadanych).
  - **Kod i generatory:** generatory kodów QR (`qr_generator.py`, ISO/IEC 18004) i kodów kreskowych (`barcode.py`).
  - **Notatki i produktywność:** wielokartowy `notebook.py` oraz offline’owy planer Markdown i checklist `notes_planner.py`.
  - **Pulpit i skróty:** `site_launcher.py` (1–100 witryn online/offline), `wallpaper_manager.py`, wektorowe wygaszacze ekranu (`screensavers.py`).
- **Czas, astronomia, poradniki i rozrywka:** rozbudowany kalkulator dnia słonecznego NOAA, fazy Księżyca, strefy czasowe, słownik EN-PL z auto-wykrywaniem podmodułów w `guide/dictionary/`, metronom studyjny, analizator aktywności `activity_analyzer.py`, planer foto/astro oraz gry offline.
- **Diagnostyka (`raport_saks.py`):** lokalny generator raportu środowiska gotowy do zgłoszenia na GitHub Issues (z wyłączeniem haseł i `SAKS_SESSION_KEY`).
- **Wymagania i licencje:** Python 3.11 lub nowszy (zalecany Python 3.15) z biblioteką `tkinter` na Windows, Linux i macOS; start przez `login.py` (`setup.py` tworzy ustawienia w `data/config/saks_config.json`). Pełny system na licencji **GNU GPLv3** (`LICENSE`), wybrane samodzielne moduły na licencji **MIT** w Centrum pobierania na `kajotte-studio.com`.
- **Pełny przegląd projektów:** [Przegląd projektów SAKS Beta 1.1 (PL)](https://kajotte-studio.com/saks_v11_pl.html).

## [1.0.0] - 2026-12-07

### (EN) Added
- **Main entry launcher (`login.py`):** integrated startup script that validates `saks_config.json`, launches the `setup.py` wizard when unconfigured, and runs via `python login.py`.
- **Dual-language support (PL/EN):** automatic routing to `login_pl.py` or `login_en.py` based on user preferences.
- **Interactive setup wizard (`setup.py`):** guided installer creating the directory structure and hashing user credentials securely (`PBKDF2-HMAC-SHA256`).
- **`kajotte-studio-tools` integration:** standardized console text styling without raw ANSI escape code clutter (`pip install kajotte-studio-tools`).
- **Resilient I/O architecture:** graceful exception handling for missing files and system errors (`FileNotFoundError`, `OSError`).
- **Dual licensing model:** complete SAKS Beta under **GNU GPLv3**, standalone login module under the **MIT License** in the Download Center.
- **Links:** [SAKS Homepage (EN)](https://kajotte-studio.com/saks_en.html) | [Release 1.0 Dossier (EN)](https://kajotte-studio.com/saks_v1_en.html).

### (PL) Dodano
- **Główny launcher (`login.py`):** zintegrowany punkt startowy sprawdzający obecność `saks_config.json`, uruchamiający instalator `setup.py` przy braku ustawień (start poleceniem `python login.py`).
- **Wsparcie dwujęzyczne (PL/EN):** automatyczne przekierowanie do `login_pl.py` lub `login_en.py` na podstawie wybranego języka.
- **Interaktywny konfigurator (`setup.py`):** krok po kroku przygotowuje strukturę katalogów oraz bezpiecznie generuje poświadczenia użytkownika (`PBKDF2-HMAC-SHA256`).
- **Integracja z `kajotte-studio-tools`:** bezpieczne formatowanie komunikatów w konsoli bez podwójnych lub surowych kodów ANSI (`pip install kajotte-studio-tools`).
- **Odporna obsługa błędów:** stabilne przechwytywanie wyjątków wejścia/wyjścia (`FileNotFoundError`, `OSError`).
- **Model dystrybucji:** pełny system SAKS Beta na licencji **GNU GPLv3**, samodzielny moduł logowania na licencji **MIT** w Centrum pobierania.
- **Odnośniki:** [Strona projektu SAKS (PL)](https://kajotte-studio.com/saks_pl.html) | [Szczegółowa karta wydania 1.0 (PL)](https://kajotte-studio.com/saks_v1_pl.html).
