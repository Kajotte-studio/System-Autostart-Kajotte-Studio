#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł poradnika: Słownik i poradnik angielsko-polski
Guide Module: English-Polish Dictionary and Guide (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ast
from datetime import datetime
import json
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
SAVE_DIR = BASE_DIR / "data" / "guide"
CUSTOM_DICT_PATH = SAVE_DIR / "custom_dictionary.json"
DICTIONARY_MODULES_DIR = (
    SCRIPT_DIR / "dictionary"
    if (SCRIPT_DIR / "dictionary").exists() or SCRIPT_DIR.name == "guide"
    else BASE_DIR / "guide" / "dictionary"
)

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = SCRIPT_DIR / "login.py"
        if not _login.exists():
            _login = SCRIPT_DIR.parent / "login.py"

        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()


_PL_TRANSLIT = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def _normalize(text: str) -> str:
    """Normalizuje tekst do wyszukiwania bez rozróżniania wielkości liter i polskich znaków."""
    return text.strip().lower().translate(_PL_TRANSLIT)


def _format_size(size_bytes: int) -> str:
    """Formatuje rozmiar pliku do czytelnej postaci."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    return f"{size_bytes / 1024:.1f} KB"


def _humanize_module_stem(stem: str) -> str:
    """Zamienia nazwę pliku (snake_case/kebab-case) na czytelny tytuł."""
    cleaned = stem.replace("_", " ").replace("-", " ").strip()
    return cleaned.title() if cleaned else stem


def _extract_module_metadata(file_path: Path) -> dict[str, Any]:
    """Odczytuje metadane modułu .py bez jego uruchamiania ani importowania."""
    fallback_title = _humanize_module_stem(file_path.stem)
    size_bytes = 0
    mtime_str = "—"
    error_msg = ""

    try:
        stat = file_path.stat()
        size_bytes = stat.st_size
        mtime_str = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError as err:
        error_msg = str(err)

    title_pl = ""
    title_en = ""
    desc_pl = ""
    desc_en = ""

    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(file_path))

        # Opcjonalne stałe na poziomie modułu (MODULE_TITLE_PL itp.)
        constants: dict[str, str] = {}
        target_names = {
            "MODULE_TITLE_PL",
            "MODULE_TITLE_EN",
            "MODULE_DESC_PL",
            "MODULE_DESC_EN",
        }
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                tgt = node.targets[0]
                if (
                    isinstance(tgt, ast.Name)
                    and tgt.id in target_names
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                ):
                    constants[tgt.id] = node.value.value.strip()
            elif (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id in target_names
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                constants[node.target.id] = node.value.value.strip()

        title_pl = constants.get("MODULE_TITLE_PL", "")
        title_en = constants.get("MODULE_TITLE_EN", "")
        desc_pl = constants.get("MODULE_DESC_PL", "")
        desc_en = constants.get("MODULE_DESC_EN", "")

        docstring = ast.get_docstring(tree) or ""
        boilerplate_prefixes = (
            "saks beta",
            "copyright",
            "licencja",
            "license",
            "http://",
            "https://",
            "#!/",
        )
        pl_title_prefixes = (
            "moduł słownika:",
            "modul slownika:",
            "moduł poradnika:",
            "modul poradnika:",
            "moduł:",
            "modul:",
        )
        en_title_prefixes = (
            "dictionary module:",
            "guide module:",
            "module:",
        )

        extra_lines: list[str] = []
        for raw_line in docstring.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if any(low.startswith(prefix) for prefix in boilerplate_prefixes):
                continue

            matched_prefix = False
            for prefix in pl_title_prefixes:
                if low.startswith(prefix):
                    extracted = line[len(prefix) :].strip()
                    if extracted and not title_pl:
                        title_pl = extracted
                    matched_prefix = True
                    break
            if matched_prefix:
                continue

            for prefix in en_title_prefixes:
                if low.startswith(prefix):
                    extracted = line[len(prefix) :].strip()
                    if extracted and not title_en:
                        title_en = extracted
                    matched_prefix = True
                    break
            if matched_prefix:
                continue

            extra_lines.append(line)

        extra_desc = " ".join(extra_lines).strip()
        if not desc_pl and extra_desc:
            desc_pl = extra_desc
        if not desc_en and extra_desc:
            desc_en = extra_desc

    except SyntaxError as err:
        error_msg = f"SyntaxError: {err.msg} (line {err.lineno})"
    except (OSError, ValueError) as err:
        error_msg = str(err)

    resolved_pl = title_pl or title_en or fallback_title
    resolved_en = title_en or title_pl or fallback_title

    return {
        "filename": file_path.name,
        "path": file_path,
        "title_pl": resolved_pl,
        "title_en": resolved_en,
        "desc_pl": desc_pl or f"Skrypt Python ({_format_size(size_bytes)})",
        "desc_en": desc_en or f"Python script ({_format_size(size_bytes)})",
        "size_bytes": size_bytes,
        "mtime_str": mtime_str,
        "error": error_msg,
    }


def _discover_dictionary_modules(modules_dir: Path) -> tuple[list[dict[str, Any]], bool]:
    """Zwraca listę modułów .py z katalogu guide/dictionary oraz informację, czy katalog istnieje."""
    if not modules_dir.exists() or not modules_dir.is_dir():
        return [], False

    current_file = Path(__file__).resolve()
    candidates: list[Path] = []
    try:
        for entry in modules_dir.iterdir():
            if not entry.is_file():
                continue
            if entry.suffix.lower() != ".py":
                continue
            if entry.name.startswith("_"):
                continue
            if entry.resolve() == current_file:
                continue
            candidates.append(entry)
    except OSError:
        return [], True

    candidates.sort(key=lambda p: p.name.lower())
    return [_extract_module_metadata(path) for path in candidates], True


CATEGORIES: list[dict[str, str]] = [
    {"id": "all", "pl": "Wszystkie działy", "en": "All categories"},
    {"id": "calendar", "pl": "Miesiące, dni i czas", "en": "Months, days & time"},
    {"id": "general", "pl": "Słownik ogólny", "en": "General vocabulary"},
    {"id": "it", "pl": "IT, kod i sieć", "en": "IT, coding & web"},
    {"id": "numbers", "pl": "Liczebniki i nauki ścisłe", "en": "Numbers & science"},
    {"id": "verbs", "pl": "Czasowniki nieregularne", "en": "Irregular verbs"},
    {"id": "phrases", "pl": "Zwroty praktyczne", "en": "Practical phrases"},
    {"id": "custom", "pl": "Własne hasła użytkownika", "en": "Custom user entries"},
    {"id": "modules", "pl": "Moduły (dictionary/)", "en": "Modules (dictionary/)"},
]


# 12 miesięcy do wykorzystania w tabeli oraz w bieżącej dacie na żywo
MONTHS_TABLE: list[tuple[int, str, str, str, str]] = [
    (1, "January", "Jan.", "styczeń", "stycznia"),
    (2, "February", "Feb.", "luty", "lutego"),
    (3, "March", "Mar.", "marzec", "marca"),
    (4, "April", "Apr.", "kwiecień", "kwietnia"),
    (5, "May", "May", "maj", "maja"),
    (6, "June", "Jun.", "czerwiec", "czerwca"),
    (7, "July", "Jul.", "lipiec", "lipca"),
    (8, "August", "Aug.", "sierpień", "sierpnia"),
    (9, "September", "Sep.", "wrzesień", "września"),
    (10, "October", "Oct.", "październik", "października"),
    (11, "November", "Nov.", "listopad", "listopada"),
    (12, "December", "Dec.", "grudzień", "grudnia"),
]

WEEKDAYS_TABLE: list[tuple[str, str, str]] = [
    ("Monday", "Mon.", "poniedziałek"),
    ("Tuesday", "Tue.", "wtorek"),
    ("Wednesday", "Wed.", "środa"),
    ("Thursday", "Thu.", "czwartek"),
    ("Friday", "Fri.", "piątek"),
    ("Saturday", "Sat.", "sobota"),
    ("Sunday", "Sun.", "niedziela"),
]


def _build_builtin_entries() -> list[dict[str, str]]:
    """Buduje wbudowaną bazę haseł angielsko-polskich."""
    entries: list[dict[str, str]] = []

    # 1. Miesiące roku
    for num, en_m, abbr, pl_nom, pl_gen in MONTHS_TABLE:
        entries.append(
            {
                "cat": "calendar",
                "en": f"{en_m} ({abbr})",
                "pl": f"{pl_nom} (w dacie: {pl_gen})",
                "pos_pl": f"miesiąc #{num:02d}",
                "pos_en": f"month #{num:02d}",
                "ex_en": f"The project milestone is scheduled for {en_m} 15.",
                "ex_pl": f"Kamień milowy projektu zaplanowano na 15 {pl_gen}.",
            }
        )

    # Dni tygodnia
    for idx, (en_d, abbr, pl_d) in enumerate(WEEKDAYS_TABLE, start=1):
        entries.append(
            {
                "cat": "calendar",
                "en": f"{en_d} ({abbr})",
                "pl": pl_d,
                "pos_pl": f"dzień tyg. #{idx}",
                "pos_en": f"weekday #{idx}",
                "ex_en": f"We publish new notes every {en_d}.",
                "ex_pl": f"Nowe notatki publikujemy w każdy dzień: {pl_d}.",
            }
        )

    # Pory roku i określenia czasu
    time_items = [
        ("spring", "wiosna", "pora roku", "season", "Spring begins in March.", "Wiosna zaczyna się w marcu."),
        ("summer", "lato", "pora roku", "season", "Long summer evenings favor cycling.", "Długie letnie wieczory sprzyjają jeździe na rowerze."),
        ("autumn / fall", "jesień", "pora roku", "season", "In October, autumn leaves turn gold.", "W październiku jesienne liście stają się złote."),
        ("winter", "zima", "pora roku", "season", "December is the first month of winter.", "Grudzień jest pierwszym miesiącem zimy."),
        ("today", "dzisiaj / dziś", "przysłówek", "adverb", "Today is a good day to write clean code.", "Dzisiaj jest dobry dzień na pisanie czystego kodu."),
        ("tomorrow", "jutro", "przysłówek", "adverb", "I will back up the files tomorrow morning.", "Zrobię kopię zapasową plików jutro rano."),
        ("yesterday", "wczoraj", "przysłówek", "adverb", "Yesterday we updated the documentation.", "Wczoraj zaktualizowaliśmy dokumentację."),
        ("week / weekend", "tydzień / koniec tygodnia", "rzeczownik", "noun", "A week consists of seven days.", "Tydzień składa się z siedmiu dni."),
        ("month", "miesiąc", "rzeczownik", "noun", "February is the shortest month of the year.", "Luty jest najkrótszym miesiącem w roku."),
        ("year / leap year", "rok / rok przestępny", "rzeczownik", "noun", "A leap year has 366 days.", "Rok przestępny ma 366 dni."),
        ("decade / century", "dekada / wiek (stulecie)", "rzeczownik", "noun", "Technology evolved rapidly over the century.", "Technologia rozwinęła się szybko w ciągu stulecia."),
        ("dawn / dusk", "świt / zmierzch", "rzeczownik", "noun", "The sky turns deep blue at dusk.", "O zmierzchu niebo nabiera głębokiego błękitu."),
        ("midnight / noon", "północ / południe", "rzeczownik", "noun", "The script runs automatically at midnight.", "Skrypt uruchamia się automatycznie o północy."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in time_items:
        entries.append(
            {
                "cat": "calendar",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    # 2. Słownik ogólny
    general_items = [
        ("knowledge", "wiedza", "rzeczownik", "noun", "Open knowledge should be accessible to everyone.", "Otwarta wiedza powinna być dostępna dla każdego."),
        ("simplicity", "prostota", "rzeczownik", "noun", "Simplicity is the foundation of reliable design.", "Prostota jest fundamentem niezawodnego projektowania."),
        ("balance / harmony", "równowaga / harmonia", "rzeczownik", "noun", "Keep a healthy balance between work and rest.", "Zachowaj zdrową równowagę między pracą a odpoczynkiem."),
        ("curiosity", "ciekawość", "rzeczownik", "noun", "Curiosity drives independent learning.", "Ciekawość napędza samodzielną naukę."),
        ("patience", "cierpliwość", "rzeczownik", "noun", "Debugging complex issues requires patience.", "Debugowanie złożonych problemów wymaga cierpliwości."),
        ("solution", "rozwiązanie", "rzeczownik", "noun", "We found a clean and lightweight solution.", "Znaleźliśmy czyste i lekkie rozwiązanie."),
        ("purpose / goal", "cel / przeznaczenie", "rzeczownik", "noun", "Every module has a clearly defined purpose.", "Każdy moduł ma jasno określone przeznaczenie."),
        ("environment", "środowisko / otoczenie", "rzeczownik", "noun", "Protect the natural environment every day.", "Chroń środowisko naturalne każdego dnia."),
        ("journey / trail", "podróż / szlak", "rzeczownik", "noun", "A long walk along the river clears the mind.", "Długi spacer wzdłuż rzeki oczyszcza umysł."),
        ("silence / stillness", "cisza / bezruch", "rzeczownik", "noun", "In stillness it is easier to notice details.", "W ciszy łatwiej dostrzec szczegóły."),
        ("light / shadow", "światło / cień", "rzeczownik", "noun", "Photography is the art of capturing light and shadow.", "Fotografia to sztuka rejestrowania światła i cienia."),
        ("weather", "pogoda", "rzeczownik", "noun", "Check the weather forecast before a long ride.", "Sprawdź prognozę pogody przed długą trasą."),
        ("cloud / sky", "chmura / niebo", "rzeczownik", "noun", "Stars shine brightly when the sky is clear.", "Gwiazdy świecą jasno, gdy niebo jest bezchmurne."),
        ("water / air", "woda / powietrze", "rzeczownik", "noun", "Clean water and fresh air are essential.", "Czysta woda i świeże powietrze są niezbędne."),
        ("house / apartment", "dom / mieszkanie", "rzeczownik", "noun", "A small studio apartment can be very functional.", "Małe mieszkanie typu studio może być bardzo funkcjonalne."),
        ("book / notebook", "książka / notatnik", "rzeczownik", "noun", "Technical books provide structured foundations.", "Książki techniczne zapewniają uporządkowane podstawy."),
        ("tool / device", "narzędzie / urządzenie", "rzeczownik", "noun", "Choose the simplest tool that solves the problem.", "Wybierz najprostsze narzędzie, które rozwiązuje problem."),
        ("bridge / road", "most / droga", "rzeczownik", "noun", "The bridge connects both banks of the river.", "Most łączy oba brzegi rzeki."),
        ("north / south", "północ / południe", "kierunek", "direction", "The compass needle points toward magnetic north.", "Igła kompasu wskazuje magnetyczną północ."),
        ("east / west", "wschód / zachód", "kierunek", "direction", "The sun rises in the east and sets in the west.", "Słońce wschodzi na wschodzie, a zachodzi na zachodzie."),
        ("reliable", "niezawodny / rzetelny", "przymiotnik", "adjective", "Standard library code is portable and reliable.", "Kod oparty na bibliotece standardowej jest przenośny i niezawodny."),
        ("accurate / precise", "dokładny / precyzyjny", "przymiotnik", "adjective", "The instrument provides accurate measurements.", "Przyrząd zapewnia dokładne pomiary."),
        ("independent", "niezależny / samodzielny", "przymiotnik", "adjective", "Each module works as an independent script.", "Każdy moduł działa jako niezależny skrypt."),
        ("carefully", "ostrożnie / starannie", "przysłówek", "adverb", "Verify every line of configuration carefully.", "Sprawdź starannie każdą linię konfiguracji."),
        ("improve", "ulepszać / poprawiać", "czasownik", "verb", "We continuously improve code readability.", "Nieustannie poprawiamy czytelność kodu."),
        ("observe", "obserwować", "czasownik", "verb", "Observe how the system behaves under load.", "Obserwuj, jak system zachowuje się pod obciążeniem."),
        ("discover", "odkrywać", "czasownik", "verb", "Read the guide to discover hidden shortcuts.", "Przeczytaj poradnik, aby odkryć ukryte skróty."),
        ("protect", "chronić / zabezpieczać", "czasownik", "verb", "Strong passwords protect user accounts.", "Silne hasła chronią konta użytkowników."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in general_items:
        entries.append(
            {
                "cat": "general",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    # 3. IT, kod i sieć
    it_items = [
        ("source code", "kod źródłowy", "informatyka", "computing", "Clean source code is easy to audit.", "Czysty kod źródłowy jest łatwy do audytu."),
        ("variable / constant", "zmienna / stała", "programowanie", "programming", "Define configuration paths as constants.", "Zdefiniuj ścieżki konfiguracyjne jako stałe."),
        ("function / method", "funkcja / metoda", "programowanie", "programming", "A function should perform one clear task.", "Funkcja powinna wykonywać jedno jasno określone zadanie."),
        ("loop / condition", "pętla / warunek", "programowanie", "programming", "The loop iterates over all dictionary entries.", "Pętla przechodzi przez wszystkie wpisy słownika."),
        ("string / integer", "ciąg znaków / liczba całkowita", "typy danych", "data types", "Convert the text string into an integer.", "Przekonwertuj ciąg znaków na liczbę całkowitą."),
        ("list / dictionary", "lista / słownik (tablica asocjacyjna)", "struktury danych", "data structures", "Dictionaries allow instant lookup by key.", "Słowniki umożliwiają natychmiastowe wyszukiwanie po kluczu."),
        ("file / directory", "plik / katalog (folder)", "system plików", "filesystem", "Place all guide scripts inside the guide directory.", "Umieść wszystkie skrypty poradnika w katalogu guide."),
        ("path / relative path", "ścieżka / ścieżka względna", "system plików", "filesystem", "Use relative paths so the project stays portable.", "Używaj ścieżek względnych, aby projekt pozostał przenośny."),
        ("encryption / hash", "szyfrowanie / skrót kryptograficzny", "bezpieczeństwo", "security", "Never store passwords in plain text; use a salted hash.", "Nigdy nie przechowuj haseł jawnym tekstem; używaj skrótu z solą."),
        ("firewall", "zapora sieciowa", "bezpieczeństwo", "security", "The firewall blocks unauthorized incoming connections.", "Zapora sieciowa blokuje nieautoryzowane połączenia przychodzące."),
        ("permission / access", "uprawnienie / dostęp", "system", "system", "Verify read and write permissions for the data folder.", "Sprawdź uprawnienia odczytu i zapisu dla katalogu danych."),
        ("backup / restore", "kopia zapasowa / przywracanie", "administracja", "administration", "Create a backup before modifying system files.", "Utwórz kopię zapasową przed modyfikacją plików systemowych."),
        ("bandwidth / latency", "przepustowość / opóźnienie", "sieć", "networking", "Low latency is critical for real-time applications.", "Niskie opóźnienie jest kluczowe dla aplikacji czasu rzeczywistego."),
        ("server / client", "serwer / klient", "sieć", "networking", "The client requests data from the server over HTTPS.", "Klient pobiera dane z serwera przez protokół HTTPS."),
        ("command line / terminal", "wiersz poleceń / terminal", "system", "system", "You can pass language flags via the command line.", "Możesz przekazać flagi językowe przez wiersz poleceń."),
        ("dependency", "zależność (zewnętrzna biblioteka)", "programowanie", "programming", "Zero external dependencies means easier installation.", "Brak zewnętrznych zależności oznacza prostszą instalację."),
        ("open source", "otwarte oprogramowanie", "licencje", "licensing", "Open source software invites community review.", "Otwarte oprogramowanie sprzyja przeglądowi przez społeczność."),
        ("bug / workaround", "błąd w programie / obejście problemu", "programowanie", "programming", "Fix the root cause instead of relying on a workaround.", "Napraw przyczynę źródłową zamiast polegać na obejściu problemu."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in it_items:
        entries.append(
            {
                "cat": "it",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    # 4. Liczebniki i nauki ścisłe
    number_items = [
        ("zero / one / two / three", "zero / jeden / dwa / trzy", "liczebniki 0–3", "cardinals 0–3", "Count from zero to three.", "Policz od zera do trzech."),
        ("four / five / six / seven", "cztery / pięć / sześć / siedem", "liczebniki 4–7", "cardinals 4–7", "There are seven days in a week.", "W tygodniu jest siedem dni."),
        ("eight / nine / ten", "osiem / dziewięć / dziesięć", "liczebniki 8–10", "cardinals 8–10", "October used to be the eighth Roman month.", "Październik był niegdyś ósmym miesiącem rzymskim."),
        ("eleven / twelve", "jedenaście / dwanaście", "liczebniki 11–12", "cardinals 11–12", "There are twelve months in a calendar year.", "W roku kalendarzowym jest dwanaście miesięcy."),
        ("hundred / thousand / million", "sto / tysiąc / milion", "rzędy wielkości", "magnitudes", "One kilometer equals one thousand meters.", "Jeden kilometr równa się tysiącowi metrów."),
        ("first / second / third", "pierwszy / drugi / trzeci", "liczebniki porządkowe", "ordinals", "January is the first month of the year.", "Styczeń jest pierwszym miesiącem roku."),
        ("fraction / percentage", "ułamek / procent", "matematyka", "mathematics", "Express the ratio as a percentage.", "Wyraź ten stosunek w postaci procentu."),
        ("equation / constant", "równanie / stała matematyczna", "matematyka", "mathematics", "Pi is a fundamental mathematical constant.", "Pi jest fundamentalną stałą matematyczną."),
        ("angle / radius / diameter", "kąt / promień / średnica", "geometria", "geometry", "The diameter is twice the length of the radius.", "Średnica ma długość równą podwojonemu promieniowi."),
        ("frequency / wavelength", "częstotliwość / długość fali", "fizyka", "physics", "Frequency is measured in hertz (Hz).", "Częstotliwość mierzy się w hercach (Hz)."),
        ("velocity / acceleration", "prędkość (wektorowa) / przyspieszenie", "fizyka", "physics", "Velocity describes both speed and direction.", "Prędkość wektorowa opisuje zarówno wartość, jak i kierunek."),
        ("voltage / current / resistance", "napięcie / natężenie prądu / opór", "elektronika", "electronics", "Ohm's law relates voltage, current, and resistance.", "Prawo Ohma łączy napięcie, natężenie prądu i opór."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in number_items:
        entries.append(
            {
                "cat": "numbers",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    # 5. Czasowniki nieregularne
    verbs_items = [
        ("be — was/were — been", "być", "czasownik niereg.", "irregular verb", "I have been ready since morning.", "Jestem gotowy od rana."),
        ("begin — began — begun", "zaczynać (się)", "czasownik niereg.", "irregular verb", "The expedition began in April.", "Ekspedycja rozpoczęła się w kwietniu."),
        ("build — built — built", "budować", "czasownik niereg.", "irregular verb", "They built the application without external frameworks.", "Zbudowali aplikację bez zewnętrznych frameworków."),
        ("choose — chose — chosen", "wybierać", "czasownik niereg.", "irregular verb", "You have chosen the Polish language interface.", "Wybrałeś polski język interfejsu."),
        ("find — found — found", "znajdować", "czasownik niereg.", "irregular verb", "We found the exact entry in the dictionary.", "Znaleźliśmy dokładny wpis w słowniku."),
        ("give — gave — given", "dawać", "czasownik niereg.", "irregular verb", "Good documentation gives clear answers.", "Dobra dokumentacja daje jasne odpowiedzi."),
        ("go — went — gone", "iść / jechać", "czasownik niereg.", "irregular verb", "He went for a ten-kilometer walk.", "Poszedł na dziesięciokilometrowy spacer."),
        ("keep — kept — kept", "trzymać / zachowywać", "czasownik niereg.", "irregular verb", "Keep your workspace clean and organized.", "Utrzymuj swoje miejsce pracy w czystości i porządku."),
        ("know — knew — known", "wiedzieć / znać", "czasownik niereg.", "irregular verb", "She has known Python for several years.", "Ona zna Pythona od kilku lat."),
        ("learn — learnt/learned — learnt/learned", "uczyć się", "czasownik niereg.", "irregular verb", "We learn best by building real projects.", "Najlepiej uczymy się, budując prawdziwe projekty."),
        ("make — made — made", "robić / tworzyć", "czasownik niereg.", "irregular verb", "Make sure every file is encoded in UTF-8.", "Upewnij się, że każdy plik jest zakodowany w UTF-8."),
        ("read — read — read", "czytać", "czasownik niereg.", "irregular verb", "Read the instructions carefully before starting.", "Przeczytaj uważnie instrukcję przed rozpoczęciem."),
        ("run — ran — run", "biegać / uruchamiać (program)", "czasownik niereg.", "irregular verb", "The script runs smoothly on Windows and Linux.", "Skrypt działa płynnie na Windows i Linux."),
        ("see — saw — seen", "widzieć", "czasownik niereg.", "irregular verb", "Have you ever seen the Milky Way clearly?", "Czy widziałeś kiedyś wyraźnie Drogę Mleczną?"),
        ("take — took — taken", "brać / zajmować (czas)", "czasownik niereg.", "irregular verb", "Learning a language takes consistent practice.", "Nauka języka wymaga systematycznej praktyki."),
        ("understand — understood — understood", "rozumieć", "czasownik niereg.", "irregular verb", "I fully understand how this module works.", "W pełni rozumiem, jak działa ten moduł."),
        ("write — wrote — written", "pisać", "czasownik niereg.", "irregular verb", "He wrote the entire parser from scratch.", "Napisał cały parser od zera."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in verbs_items:
        entries.append(
            {
                "cat": "verbs",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    # 6. Zwroty praktyczne
    phrases_items = [
        ("Good morning / Good afternoon / Good evening", "Dzień dobry (rano) / Dzień dobry (po południu) / Dobry wieczór", "powitanie", "greeting", "Good morning! How can I help you today?", "Dzień dobry! W czym mogę Ci dzisiaj pomóc?"),
        ("Thank you very much / You're welcome", "Dziękuję bardzo / Nie ma za co (Proszę bardzo)", "uprzejmość", "politeness", "Thank you very much for your clear explanation.", "Dziękuję bardzo za Twoje jasne wyjaśnienie."),
        ("Excuse me, could you repeat that?", "Przepraszam, czy mógłby Pan / mogłaby Pani to powtórzyć?", "rozmowa", "conversation", "Excuse me, could you repeat that more slowly?", "Przepraszam, czy mógłby Pan powtórzyć to wolniej?"),
        ("What time is it? / What is today's date?", "Która jest godzina? / Jaka jest dzisiaj data?", "czas i data", "time & date", "What is today's date? It is December 14.", "Jaka jest dzisiaj data? Jest 14 grudnia."),
        ("Where is the nearest railway station?", "Gdzie jest najbliższa stacja kolejowa?", "podróż", "travel", "Excuse me, where is the nearest railway station?", "Przepraszam, gdzie jest najbliższa stacja kolejowa?"),
        ("I need help / Please call for assistance", "Potrzebuję pomocy / Proszę wezwać pomoc", "nagły wypadek", "emergency", "If an error occurs, check the log or ask for assistance.", "Jeśli wystąpi błąd, sprawdź dziennik lub poproś o pomoc."),
        ("Step by step", "Krok po kroku", "idiom", "idiom", "We solve complex engineering tasks step by step.", "Złożone zadania inżynieryjne rozwiązujemy krok po kroku."),
        ("Less is more", "Mniej znaczy więcej", "zasada", "maxim", "In minimalist design, less is truly more.", "W minimalistycznym projektowaniu mniej naprawdę znaczy więcej."),
    ]
    for en_w, pl_w, pos_pl, pos_en, ex_en, ex_pl in phrases_items:
        entries.append(
            {
                "cat": "phrases",
                "en": en_w,
                "pl": pl_w,
                "pos_pl": pos_pl,
                "pos_en": pos_en,
                "ex_en": ex_en,
                "ex_pl": ex_pl,
            }
        )

    return entries


def _detect_initial_lang() -> str:
    """Wykrywa język uruchomienia z argumentów wiersza poleceń lub zmiennych środowiska."""
    args = [arg.strip().lower() for arg in sys.argv[1:]]
    for idx, arg in enumerate(args):
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            val = arg.split("=", 1)[1]
            return "en" if val == "en" else "pl"
        if arg in ("--lang", "-l") and idx + 1 < len(args):
            return "en" if args[idx + 1] == "en" else "pl"

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang == "en":
        return "en"
    return "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    """Centruje okno na aktywnym ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


class SaksGuideDictionary:
    """Interfejs graficzny Słownika i Poradnika Angielsko-Polskiego dla SAKS Beta."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 960
        self.height = 700
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self._status_after_id: str | None = None
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.builtin_entries = _build_builtin_entries()
        self.custom_entries = self._load_custom_entries()
        self.filtered_entries: list[dict[str, str]] = []

        self.dictionary_modules: list[dict[str, Any]] = []
        self.modules_dir_exists = False
        self.filtered_modules: list[dict[str, Any]] = []

        self.active_cat_id = "calendar"  # Domyślnie startujemy od Miesięcy, dni i czasu

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self._apply_filters())

        self._build_ui()
        self._refresh_dictionary_modules(apply_view=False)
        self._apply_filters()
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        """Zwraca napis w aktywnym języku."""
        return pl_text if self.lang == "pl" else en_text

    def close_window(self) -> None:
        """Bezpiecznie zatrzymuje pętlę animacji i zamyka okno."""
        self.running = False
        if self._status_after_id is not None:
            try:
                self.win.after_cancel(self._status_after_id)
            except tk.TclError:
                pass
            self._status_after_id = None
        self.win.destroy()

    def _set_status(self, message: str) -> None:
        """Pokazuje krótki komunikat stanu w dolnym pasku."""
        if not self.running:
            return
        if self._status_after_id is not None:
            try:
                self.win.after_cancel(self._status_after_id)
            except tk.TclError:
                pass
            self._status_after_id = None

        self.lbl_status.configure(text=message)
        if message:
            self._status_after_id = self.win.after(
                4500,
                lambda: self._clear_status(),
            )

    def _clear_status(self) -> None:
        self._status_after_id = None
        if self.running:
            try:
                self.lbl_status.configure(text="")
            except tk.TclError:
                pass

    def _load_custom_entries(self) -> list[dict[str, str]]:
        """Wczytuje własne hasła dodane przez użytkownika."""
        if not CUSTOM_DICT_PATH.exists():
            return []
        try:
            raw = json.loads(CUSTOM_DICT_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return [item for item in raw if isinstance(item, dict) and "en" in item and "pl" in item]
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        return []

    def _save_custom_entries(self) -> None:
        """Zapisuje własne hasła użytkownika do pliku JSON."""
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            CUSTOM_DICT_PATH.write_text(
                json.dumps(self.custom_entries, indent=4, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as err:
            messagebox.showerror(
                "SAKS Beta",
                self.t(f"Błąd zapisu słownika: {err}", f"Dictionary save error: {err}"),
                parent=self.win,
            )

    def _format_live_date_banner(self) -> str:
        """Formatuje dzisiejszą datę w języku polskim i angielskim na podstawie danych modułu."""
        now = datetime.now()
        _, en_month, _, _, pl_month_gen = MONTHS_TABLE[now.month - 1]
        en_day, _, pl_day = WEEKDAYS_TABLE[now.weekday()]
        if self.lang == "pl":
            return f"Dzisiaj: {pl_day}, {now.day} {pl_month_gen} {now.year}  |  EN: {en_day}, {en_month} {now.day}, {now.year}"
        return f"Today: {en_day}, {en_month} {now.day}, {now.year}  |  PL: {pl_day}, {now.day} {pl_month_gen} {now.year}"

    def _build_ui(self) -> None:
        """Buduje pełny układ graficzny słownika i poradnika SAKS."""
        self.win.title(
            self.t(
                "SAKS Beta — Słownik i poradnik angielsko-polski",
                "SAKS Beta — English-Polish Dictionary & Reference Guide",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=78,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 76, self.width, 76, fill="#e09f3e", width=2)

        cx, cy = 46, 39
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 25, cy - 25, cx + 25, cy + 25, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 18, cy - 18, cx + 18, cy + 18, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_text(
            cx, cy, text="EN/PL", fill="#f8fafc", font=("Consolas", 8, "bold")
        )

        self.banner_title_id = self.hero_canvas.create_text(
            88,
            21,
            text=self.t(
                "PORADNIK JĘZYKOWY — SŁOWNIK ANGIELSKO-POLSKI",
                "LANGUAGE GUIDE — ENGLISH-POLISH DICTIONARY",
            ),
            anchor="w",
            fill="#f8fafc",
            font=("TkDefaultFont", 13, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            88,
            43,
            text=self.t(
                "Miesiące, kalendarz, słownictwo techniczne, czasowniki nieregularne i zwroty",
                "Months, calendar, technical vocabulary, irregular verbs, and practical phrases",
            ),
            anchor="w",
            fill="#cbd5e1",
            font=("TkDefaultFont", 9),
        )
        self.banner_date_id = self.hero_canvas.create_text(
            88,
            63,
            text=self._format_live_date_banner(),
            anchor="w",
            fill="#86efac",
            font=("Consolas", 8, "bold"),
        )

        # --- Główny kontener ---
        main_frame = tk.Frame(self.win, bg="#f5f1e8", padx=12, pady=8)
        main_frame.pack(fill="both", expand=True)

        # Pasek wyszukiwania i sterowania
        search_card = tk.Frame(
            main_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        search_card.pack(fill="x", pady=(0, 8))

        self.lbl_search = tk.Label(
            search_card,
            text=self.t("Szukaj (EN / PL):", "Search (EN / PL):"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        )
        self.lbl_search.pack(side="left", padx=(0, 6))

        self.search_entry = tk.Entry(
            search_card,
            textvariable=self.search_var,
            width=32,
            bg="#f8f5ee",
            fg="#141e30",
            font=("TkDefaultFont", 10),
        )
        self.search_entry.pack(side="left", padx=(0, 6))
        self.search_entry.focus_set()

        self.btn_clear_search = tk.Button(
            search_card,
            text=self.t("Wyczyść", "Clear"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda: self.search_var.set(""),
        )
        self.btn_clear_search.pack(side="left", padx=(0, 14))

        self.btn_quiz = tk.Button(
            search_card,
            text=self.t("Losowa fiszka", "Random Flashcard"),
            bg="#1a4b8c",
            fg="#ffffff",
            activebackground="#235ea8",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._pick_random_flashcard,
        )
        self.btn_quiz.pack(side="left", padx=(0, 6))

        self.btn_add_word = tk.Button(
            search_card,
            text=self.t("+ Dodaj hasło", "+ Add Entry"),
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._open_add_entry_dialog,
        )
        self.btn_add_word.pack(side="left")

        self.lbl_count = tk.Label(
            search_card,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=2,
        )
        self.lbl_count.pack(side="right")

        # Obszar dwukolumnowy: Lewa (Kategorie + Moduły dictionary/), Prawa (Tabela wyników + Podgląd szczegółów)
        content_frame = tk.Frame(main_frame, bg="#f5f1e8")
        content_frame.pack(fill="both", expand=True)

        # Lewa kolumna: Działy poradnika i szybkie uruchamianie modułów z guide/dictionary/
        left_col = tk.Frame(
            content_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            width=240,
            padx=8,
            pady=8,
        )
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        self.lbl_cats = tk.Label(
            left_col,
            text=self.t("DZIAŁY PORADNIKA", "GUIDE CATEGORIES"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_cats.pack(fill="x", pady=(0, 4))

        self.cat_buttons: dict[str, tk.Button] = {}
        for cat in CATEGORIES:
            cid = cat["id"]
            btn = tk.Button(
                left_col,
                text=cat["pl"] if self.lang == "pl" else cat["en"],
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
                padx=8,
                pady=2,
                relief="flat",
                cursor="hand2",
                command=lambda c=cid: self._select_category(c),
            )
            btn.pack(fill="x", pady=1)
            self.cat_buttons[cid] = btn

        # Panel modułów z katalogu guide/dictionary/
        modules_box = tk.Frame(
            left_col,
            bg="#f8f5ee",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=6,
            pady=5,
        )
        modules_box.pack(fill="x", pady=(8, 8))

        mod_hdr = tk.Frame(modules_box, bg="#f8f5ee")
        mod_hdr.pack(fill="x", pady=(0, 3))

        self.lbl_mod_box_title = tk.Label(
            mod_hdr,
            text="",
            bg="#f8f5ee",
            fg="#141e30",
            font=("Consolas", 7, "bold"),
            anchor="w",
        )
        self.lbl_mod_box_title.pack(side="left", fill="x", expand=True)

        self.btn_sidebar_refresh = tk.Button(
            mod_hdr,
            text="↻",
            bg="#e7e0d2",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            padx=4,
            pady=0,
            relief="flat",
            cursor="hand2",
            command=lambda: self._refresh_dictionary_modules(apply_view=True, announce=True),
        )
        self.btn_sidebar_refresh.pack(side="right")

        list_wrap = tk.Frame(modules_box, bg="#fffdf9")
        list_wrap.pack(fill="x")

        self.modules_listbox = tk.Listbox(
            list_wrap,
            height=5,
            bg="#fffdf9",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            highlightthickness=1,
            highlightbackground="#d6cfc2",
            relief="flat",
            exportselection=False,
            font=("Consolas", 8),
        )
        mod_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.modules_listbox.yview)
        self.modules_listbox.configure(yscrollcommand=mod_scroll.set)
        self.modules_listbox.pack(side="left", fill="x", expand=True)
        mod_scroll.pack(side="right", fill="y")
        self.modules_listbox.bind("<Double-1>", lambda _e: self._launch_from_sidebar())
        self.modules_listbox.bind("<Return>", lambda _e: self._launch_from_sidebar())

        mod_btns = tk.Frame(modules_box, bg="#f8f5ee")
        mod_btns.pack(fill="x", pady=(4, 0))

        self.btn_sidebar_launch = tk.Button(
            mod_btns,
            text=self.t("Uruchom", "Launch"),
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            pady=1,
            cursor="hand2",
            command=self._launch_from_sidebar,
        )
        self.btn_sidebar_launch.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_sidebar_dir = tk.Button(
            mod_btns,
            text=self.t("Folder", "Folder"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=6,
            pady=1,
            cursor="hand2",
            command=self._open_modules_dir,
        )
        self.btn_sidebar_dir.pack(side="right")

        # Szybka ściągawka pór roku na dole lewej kolumny
        seasons_box = tk.Frame(
            left_col,
            bg="#f8f5ee",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=7,
            pady=5,
        )
        seasons_box.pack(side="bottom", fill="x")

        self.lbl_seasons = tk.Label(
            seasons_box,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("Consolas", 7),
            justify="left",
            anchor="w",
        )
        self.lbl_seasons.pack(fill="x")

        # Prawa kolumna: Tabela słownika / modułów + Karta podglądu + Przyciski dolne
        right_col = tk.Frame(content_frame, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        table_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=6,
            pady=6,
        )
        table_card.pack(fill="both", expand=True, pady=(0, 8))

        style = ttk.Style()
        style.configure("SaksDict.Treeview", rowheight=24, font=("TkDefaultFont", 9))
        style.configure("SaksDict.Treeview.Heading", font=("TkDefaultFont", 9, "bold"))

        columns = ("en", "pl", "pos")
        self.tree = ttk.Treeview(
            table_card,
            columns=columns,
            show="headings",
            style="SaksDict.Treeview",
            selectmode="browse",
        )
        self.tree.heading("en", text=self.t("Angielski (English)", "English"))
        self.tree.heading("pl", text=self.t("Polski (Polish)", "Polish"))
        self.tree.heading("pos", text=self.t("Kategoria / Forma", "Category / Form"))

        self.tree.column("en", width=225, anchor="w")
        self.tree.column("pl", width=285, anchor="w")
        self.tree.column("pos", width=140, anchor="w")

        tree_scroll = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        self.tree.tag_configure("even", background="#fffdf9")
        self.tree.tag_configure("odd", background="#f8f5ee")
        self.tree.tag_configure("custom", background="#eef4fb")
        self.tree.tag_configure("module_even", background="#fffdf9", foreground="#141e30")
        self.tree.tag_configure("module_odd", background="#f4f7fb", foreground="#141e30")
        self.tree.tag_configure("module_err", background="#fef2f2", foreground="#991b1b")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<Double-1>", self._on_tree_activate)
        self.tree.bind("<Return>", self._on_tree_activate)

        # Karta szczegółów wybranego hasła / modułu
        detail_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        detail_card.pack(fill="x", pady=(0, 8))

        self.lbl_detail_head = tk.Label(
            detail_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 10, "bold"),
            anchor="w",
            justify="left",
            wraplength=650,
        )
        self.lbl_detail_head.pack(fill="x")

        self.lbl_detail_ex = tk.Label(
            detail_card,
            text="",
            bg="#f8f5ee",
            fg="#1e293b",
            font=("Consolas", 8),
            justify="left",
            anchor="w",
            wraplength=645,
            padx=8,
            pady=5,
        )
        self.lbl_detail_ex.pack(fill="x", pady=(4, 0))

        # Dolny pasek narzędziowy
        bottom_bar = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        bottom_bar.pack(fill="x")

        self.bottom_left_frame = tk.Frame(bottom_bar, bg="#fffdf9")
        self.bottom_left_frame.pack(side="left")

        self.btn_copy = tk.Button(
            self.bottom_left_frame,
            text=self.t("Kopiuj wpis do schowka", "Copy entry to clipboard"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._copy_selected_entry,
        )

        self.btn_del_custom = tk.Button(
            self.bottom_left_frame,
            text=self.t("Usuń własne hasło", "Delete custom entry"),
            bg="#fee2e2",
            fg="#991b1b",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            pady=2,
            cursor="hand2",
            state="disabled",
            command=self._delete_selected_custom,
        )

        self.btn_launch_mod = tk.Button(
            self.bottom_left_frame,
            text=self.t("Uruchom moduł", "Launch module"),
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._launch_selected_from_tree,
        )

        self.btn_open_dir = tk.Button(
            self.bottom_left_frame,
            text=self.t("Otwórz folder", "Open folder"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._open_modules_dir,
        )

        self.btn_refresh_mod = tk.Button(
            self.bottom_left_frame,
            text=self.t("Odśwież", "Refresh"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self._refresh_dictionary_modules(apply_view=True, announce=True),
        )

        self.btn_close = tk.Button(
            bottom_bar,
            text=self.t("Zamknij", "Close"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=12,
            pady=2,
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="right", padx=(6, 0))

        self.btn_lang = tk.Button(
            bottom_bar,
            text="EN" if self.lang == "pl" else "PL",
            width=4,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            pady=2,
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="right")

        self.lbl_status = tk.Label(
            bottom_bar,
            text="",
            bg="#fffdf9",
            fg="#2b5b44",
            font=("Consolas", 8),
            anchor="e",
            padx=8,
        )
        self.lbl_status.pack(side="right", fill="x", expand=True)

        self._update_static_labels()

    def _sync_bottom_actions(self) -> None:
        """Pokazuje odpowiednie przyciski w dolnym pasku dla słownika lub listy modułów."""
        for widget in (
            self.btn_copy,
            self.btn_del_custom,
            self.btn_launch_mod,
            self.btn_open_dir,
            self.btn_refresh_mod,
        ):
            widget.pack_forget()

        if self.active_cat_id == "modules":
            self.btn_launch_mod.pack(side="left", padx=(0, 6))
            self.btn_open_dir.pack(side="left", padx=(0, 6))
            self.btn_refresh_mod.pack(side="left", padx=(0, 6))
            self.btn_copy.pack(side="left")
        else:
            self.btn_copy.pack(side="left", padx=(0, 6))
            self.btn_del_custom.pack(side="left")

    def _update_modules_box_header(self) -> None:
        """Aktualizuje nagłówek sekcji modułów w lewej kolumnie."""
        count = len(self.dictionary_modules)
        self.lbl_mod_box_title.configure(
            text=f"{self.t('MODUŁY', 'MODULES')}: dictionary/ ({count})"
        )

    def _populate_modules_listbox(self) -> None:
        """Uzupełnia listę szybkiego uruchamiania modułów w lewej kolumnie."""
        prev_sel = self.modules_listbox.curselection()
        prev_idx = prev_sel[0] if prev_sel else 0
        self.modules_listbox.delete(0, tk.END)

        if not self.dictionary_modules:
            if not self.modules_dir_exists:
                msg = self.t("(brak katalogu)", "(no folder)")
            else:
                msg = self.t("(brak plików .py)", "(no .py files)")
            self.modules_listbox.insert(tk.END, msg)
            self.btn_sidebar_launch.configure(state="disabled")
        else:
            for mod in self.dictionary_modules:
                title = mod["title_pl"] if self.lang == "pl" else mod["title_en"]
                prefix = "! " if mod["error"] else "• "
                self.modules_listbox.insert(tk.END, f"{prefix}{title}")
            idx = min(prev_idx, len(self.dictionary_modules) - 1)
            self.modules_listbox.selection_set(idx)
            self.modules_listbox.activate(idx)
            self.btn_sidebar_launch.configure(state="normal")

        self._update_modules_box_header()

    def _refresh_dictionary_modules(
        self, apply_view: bool = True, announce: bool = False
    ) -> None:
        """Skanuje katalog guide/dictionary/ i aktualizuje listę modułów."""
        self.dictionary_modules, self.modules_dir_exists = _discover_dictionary_modules(
            DICTIONARY_MODULES_DIR
        )
        self._populate_modules_listbox()
        self._update_category_buttons()

        if apply_view and self.active_cat_id == "modules":
            self._apply_filters()

        if announce:
            count = len(self.dictionary_modules)
            self._set_status(
                self.t(f"Odświeżono ({count})", f"Refreshed ({count})")
            )

    def _update_category_buttons(self) -> None:
        """Odświeża etykiety i podświetlenie przycisków działów."""
        for cat in CATEGORIES:
            cid = cat["id"]
            btn = self.cat_buttons[cid]
            is_active = cid == self.active_cat_id
            label = cat["pl"] if self.lang == "pl" else cat["en"]
            if cid == "modules":
                label = f"{label} ({len(self.dictionary_modules)})"
            btn.configure(
                text=label,
                bg="#1a4b8c" if is_active else "#f8f5ee",
                fg="#ffffff" if is_active else "#141e30",
            )

    def _update_static_labels(self) -> None:
        """Odświeża teksty interfejsu po zmianie języka."""
        self.win.title(
            self.t(
                "SAKS Beta — Słownik i poradnik angielsko-polski",
                "SAKS Beta — English-Polish Dictionary & Reference Guide",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "PORADNIK JĘZYKOWY — SŁOWNIK ANGIELSKO-POLSKI",
                "LANGUAGE GUIDE — ENGLISH-POLISH DICTIONARY",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Miesiące, kalendarz, słownictwo techniczne, czasowniki nieregularne i zwroty",
                "Months, calendar, technical vocabulary, irregular verbs, and practical phrases",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_date_id,
            text=self._format_live_date_banner(),
        )
        self.lbl_search.configure(text=self.t("Szukaj (EN / PL):", "Search (EN / PL):"))
        self.btn_clear_search.configure(text=self.t("Wyczyść", "Clear"))
        self.btn_quiz.configure(text=self.t("Losowa fiszka", "Random Flashcard"))
        self.btn_add_word.configure(text=self.t("+ Dodaj hasło", "+ Add Entry"))
        self.lbl_cats.configure(text=self.t("DZIAŁY PORADNIKA", "GUIDE CATEGORIES"))
        self.btn_sidebar_launch.configure(text=self.t("Uruchom", "Launch"))
        self.btn_sidebar_dir.configure(text=self.t("Folder", "Folder"))
        self.btn_launch_mod.configure(text=self.t("Uruchom moduł", "Launch module"))
        self.btn_open_dir.configure(text=self.t("Otwórz folder", "Open folder"))
        self.btn_refresh_mod.configure(text=self.t("Odśwież", "Refresh"))
        self.btn_del_custom.configure(text=self.t("Usuń własne hasło", "Delete custom entry"))
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")

        if self.active_cat_id == "modules":
            self.btn_copy.configure(text=self.t("Kopiuj info", "Copy info"))
            self.tree.heading("en", text=self.t("Moduł (nazwa)", "Module (name)"))
            self.tree.heading("pl", text=self.t("Opis modułu", "Module description"))
            self.tree.heading("pos", text=self.t("Plik (.py)", "File (.py)"))
            self.tree.column("en", width=200, anchor="w")
            self.tree.column("pl", width=285, anchor="w")
            self.tree.column("pos", width=165, anchor="w")
        else:
            self.btn_copy.configure(text=self.t("Kopiuj wpis do schowka", "Copy entry to clipboard"))
            self.tree.heading("en", text=self.t("Angielski (English)", "English"))
            self.tree.heading("pl", text=self.t("Polski (Polish)", "Polish"))
            self.tree.heading("pos", text=self.t("Kategoria / Forma", "Category / Form"))
            self.tree.column("en", width=225, anchor="w")
            self.tree.column("pl", width=285, anchor="w")
            self.tree.column("pos", width=140, anchor="w")

        self._update_category_buttons()
        self._populate_modules_listbox()
        self._sync_bottom_actions()

        if self.lang == "pl":
            seasons_txt = (
                "PORY ROKU (SEASONS):\n"
                "• spring — wiosna\n"
                "• summer — lato\n"
                "• autumn — jesień\n"
                "• winter — zima"
            )
        else:
            seasons_txt = (
                "SEASONS (PORY ROKU):\n"
                "• spring — wiosna\n"
                "• summer — lato\n"
                "• autumn — jesień\n"
                "• winter — zima"
            )
        self.lbl_seasons.configure(text=seasons_txt)

    def toggle_language(self) -> None:
        """Przełącza język interfejsu (PL <-> EN) z zachowaniem filtrów."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self._update_static_labels()
        self._apply_filters()

    def _select_category(self, cat_id: str) -> None:
        """Ustawia aktywny dział poradnika."""
        self.active_cat_id = cat_id
        if cat_id == "modules":
            self._refresh_dictionary_modules(apply_view=False)
        self._update_static_labels()
        self._apply_filters()

    def _all_entries(self) -> list[dict[str, str]]:
        return self.builtin_entries + self.custom_entries

    def _apply_filters(self) -> None:
        """Filtruje hasła lub moduły po wybranym dziale i wpisanym zapytaniu."""
        query = _normalize(self.search_var.get())

        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        if self.active_cat_id == "modules":
            self.filtered_modules.clear()
            for mod in self.dictionary_modules:
                if query:
                    haystack = _normalize(
                        f"{mod['title_pl']} {mod['title_en']} {mod['desc_pl']} {mod['desc_en']} "
                        f"{mod['filename']} {mod['error']}"
                    )
                    if query not in haystack:
                        continue
                self.filtered_modules.append(mod)

            for idx, mod in enumerate(self.filtered_modules):
                title = mod["title_pl"] if self.lang == "pl" else mod["title_en"]
                desc = mod["error"] if mod["error"] else (
                    mod["desc_pl"] if self.lang == "pl" else mod["desc_en"]
                )
                if len(desc) > 120:
                    desc = desc[:117] + "..."
                tag = "module_err" if mod["error"] else ("module_even" if idx % 2 == 0 else "module_odd")
                self.tree.insert(
                    "",
                    tk.END,
                    iid=str(idx),
                    values=(title, desc, mod["filename"]),
                    tags=(tag,),
                )

            total = len(self.filtered_modules)
            self.lbl_count.configure(text=f"{self.t('Moduły', 'Modules')}: {total}")

            if self.filtered_modules:
                self.btn_launch_mod.configure(state="normal")
                self.tree.selection_set("0")
                self.tree.focus("0")
                self._show_module_details(self.filtered_modules[0])
            else:
                self.btn_launch_mod.configure(state="disabled")
                if not self.modules_dir_exists:
                    self.lbl_detail_head.configure(
                        text=self.t(
                            "Nie znaleziono katalogu guide/dictionary/.",
                            "Directory guide/dictionary/ was not found.",
                        )
                    )
                    self.lbl_detail_ex.configure(
                        text=self.t(
                            f"Oczekiwana ścieżka: {DICTIONARY_MODULES_DIR}\n"
                            "Kliknij „Otwórz folder”, aby go utworzyć i dodać własne moduły .py.",
                            f"Expected path: {DICTIONARY_MODULES_DIR}\n"
                            "Click \"Open folder\" to create it and add your .py modules.",
                        )
                    )
                elif query:
                    self.lbl_detail_head.configure(
                        text=self.t("Brak modułów pasujących do filtra.", "No modules match your search.")
                    )
                    self.lbl_detail_ex.configure(
                        text=self.t(
                            "Wyczyść wyszukiwanie lub kliknij Odśwież.",
                            "Clear the search box or click Refresh.",
                        )
                    )
                else:
                    self.lbl_detail_head.configure(
                        text=self.t(
                            "Brak plików .py w katalogu guide/dictionary/.",
                            "No .py files found in guide/dictionary/.",
                        )
                    )
                    self.lbl_detail_ex.configure(
                        text=self.t(
                            f"Ścieżka: {DICTIONARY_MODULES_DIR}\n"
                            "Pliki zaczynające się od znaku podkreślenia (_) są pomijane.",
                            f"Path: {DICTIONARY_MODULES_DIR}\n"
                            "Files starting with an underscore (_) are skipped.",
                        )
                    )
            return

        self.filtered_entries.clear()
        for item in self._all_entries():
            if self.active_cat_id != "all" and item.get("cat") != self.active_cat_id:
                continue
            if query:
                haystack = _normalize(
                    f"{item.get('en', '')} {item.get('pl', '')} {item.get('ex_en', '')} {item.get('ex_pl', '')}"
                )
                if query not in haystack:
                    continue
            self.filtered_entries.append(item)

        for idx, item in enumerate(self.filtered_entries):
            pos_txt = item.get("pos_pl") if self.lang == "pl" else item.get("pos_en")
            tag = "custom" if item.get("cat") == "custom" else ("even" if idx % 2 == 0 else "odd")
            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(item.get("en", ""), item.get("pl", ""), pos_txt or ""),
                tags=(tag,),
            )

        total = len(self.filtered_entries)
        self.lbl_count.configure(
            text=f"{self.t('Hasła', 'Entries')}: {total}"
        )

        if self.filtered_entries:
            self.tree.selection_set("0")
            self.tree.focus("0")
            self._show_entry_details(self.filtered_entries[0])
        else:
            self.btn_del_custom.configure(state="disabled")
            self.lbl_detail_head.configure(
                text=self.t("Brak wyników dla podanego zapytania.", "No matching entries found.")
            )
            self.lbl_detail_ex.configure(
                text=self.t(
                    "Wpisz inne słowo kluczowe lub przełącz dział po lewej stronie.",
                    "Enter another keyword or switch category on the left.",
                )
            )

    def _on_row_select(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if self.active_cat_id == "modules":
            if 0 <= idx < len(self.filtered_modules):
                self._show_module_details(self.filtered_modules[idx])
        elif 0 <= idx < len(self.filtered_entries):
            self._show_entry_details(self.filtered_entries[idx])

    def _on_tree_activate(self, _event: tk.Event) -> None:
        """Podwójne kliknięcie lub Enter w tabeli uruchamia moduł (w widoku modułów)."""
        if self.active_cat_id == "modules":
            self._launch_selected_from_tree()

    def _show_module_details(self, mod: dict[str, Any]) -> None:
        """Wyświetla szczegółowe informacje o wybranym module z guide/dictionary/."""
        title = mod["title_pl"] if self.lang == "pl" else mod["title_en"]
        desc = mod["desc_pl"] if self.lang == "pl" else mod["desc_en"]
        self.lbl_detail_head.configure(text=f"{title}   [{mod['filename']}]")

        size_txt = _format_size(mod["size_bytes"])
        lines = [
            f"{self.t('Plik', 'File')}: {mod['filename']}  |  "
            f"{self.t('Rozmiar', 'Size')}: {size_txt}  |  "
            f"{self.t('Zmodyfikowano', 'Modified')}: {mod['mtime_str']}",
            f"{self.t('Ścieżka', 'Path')}: {mod['path']}",
        ]
        if mod["error"]:
            lines.append(f"{self.t('Uwaga', 'Warning')}: {mod['error']}")
        elif desc:
            lines.append(f"{self.t('Opis', 'Description')}: {desc}")
        lines.append(
            self.t(
                "Wskazówka: kliknij dwukrotnie lub naciśnij Enter, aby uruchomić moduł.",
                "Tip: double-click or press Enter to launch this module.",
            )
        )
        self.lbl_detail_ex.configure(text="\n".join(lines))

    def _show_entry_details(self, item: dict[str, str]) -> None:
        """Wyświetla pełne informacje o zaznaczonym haśle."""
        pos_txt = item.get("pos_pl") if self.lang == "pl" else item.get("pos_en")
        self.lbl_detail_head.configure(
            text=f"{item.get('en', '')}  ⇄  {item.get('pl', '')}   [{pos_txt}]"
        )
        ex_en = item.get("ex_en", "").strip()
        ex_pl = item.get("ex_pl", "").strip()
        if ex_en or ex_pl:
            detail_body = f"EN: {ex_en}\nPL: {ex_pl}"
        else:
            detail_body = self.t(
                "Brak dodatkowego zdania przykładowego dla tego wpisu.",
                "No additional example sentence for this entry.",
            )
        self.lbl_detail_ex.configure(text=detail_body)

        is_custom = item.get("cat") == "custom"
        self.btn_del_custom.configure(state="normal" if is_custom else "disabled")

    def _launch_from_sidebar(self) -> None:
        """Uruchamia moduł zaznaczony w bocznym panelu szybkiego dostępu."""
        if not self.dictionary_modules:
            return
        sel = self.modules_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.dictionary_modules):
            self._launch_dictionary_module(self.dictionary_modules[idx])

    def _launch_selected_from_tree(self) -> None:
        """Uruchamia moduł zaznaczony w głównej tabeli."""
        if self.active_cat_id != "modules":
            return
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.filtered_modules):
            self._launch_dictionary_module(self.filtered_modules[idx])

    def _launch_dictionary_module(self, mod: dict[str, Any]) -> None:
        """Uruchamia wskazany moduł .py jako osobny proces z zachowaniem sesji SAKS."""
        module_path: Path = mod["path"]
        if not module_path.exists():
            messagebox.showerror(
                "SAKS Beta",
                self.t(
                    f"Nie znaleziono pliku modułu:\n{module_path}",
                    f"Module file not found:\n{module_path}",
                ),
                parent=self.win,
            )
            self._refresh_dictionary_modules(apply_view=True)
            return

        env = os.environ.copy()
        env["SAKS_LANG"] = self.lang

        try:
            subprocess.Popen(
                [sys.executable, str(module_path)],
                cwd=str(module_path.parent),
                env=env,
            ) # nosec B603
            title = mod["title_pl"] if self.lang == "pl" else mod["title_en"]
            self._set_status(
                self.t(f"Uruchomiono: {title}", f"Launched: {title}")
            )
        except OSError as err:
            messagebox.showerror(
                "SAKS Beta",
                self.t(
                    f"Nie udało się uruchomić modułu {mod['filename']}:\n{err}",
                    f"Could not launch module {mod['filename']}:\n{err}",
                ),
                parent=self.win,
            )

    def _open_modules_dir(self) -> None:
        """Otwiera katalog guide/dictionary/ w systemowym menedżerze plików."""
        if not DICTIONARY_MODULES_DIR.exists():
            create_it = messagebox.askyesno(
                "SAKS Beta",
                self.t(
                    f"Katalog jeszcze nie istnieje:\n{DICTIONARY_MODULES_DIR}\n\nCzy utworzyć go teraz?",
                    f"Directory does not exist yet:\n{DICTIONARY_MODULES_DIR}\n\nCreate it now?",
                ),
                parent=self.win,
            )
            if not create_it:
                return
            try:
                DICTIONARY_MODULES_DIR.mkdir(parents=True, exist_ok=True)
                self._refresh_dictionary_modules(apply_view=True)
            except OSError as err:
                messagebox.showerror(
                    "SAKS Beta",
                    self.t(f"Nie udało się utworzyć katalogu:\n{err}", f"Failed to create directory:\n{err}"),
                    parent=self.win,
                )
                return

        try:
            if sys.platform.startswith("win"):
                os.startfile(str(DICTIONARY_MODULES_DIR))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(DICTIONARY_MODULES_DIR)]) # nosec B603
            else:
                subprocess.Popen(["xdg-open", str(DICTIONARY_MODULES_DIR)]) # nosec B603
        except OSError as err:
            messagebox.showerror(
                "SAKS Beta",
                self.t(f"Nie udało się otworzyć folderu:\n{err}", f"Failed to open folder:\n{err}"),
                parent=self.win,
            )

    def _pick_random_flashcard(self) -> None:
        """Wybiera losowe hasło z aktywnej listy lub całego słownika do powtórki."""
        if self.active_cat_id == "modules":
            self.active_cat_id = "all"
            self._update_static_labels()
            self._apply_filters()

        pool = self.filtered_entries if self.filtered_entries else self._all_entries()
        if not pool:
            return
        idx = random.randrange(len(pool))
        iid = str(idx)
        if self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.see(iid)
        self._show_entry_details(pool[idx])

    def _copy_selected_entry(self) -> None:
        """Kopiuje zaznaczony wpis słownika lub informacje o module do schowka systemowego."""
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])

        if self.active_cat_id == "modules":
            if not (0 <= idx < len(self.filtered_modules)):
                return
            mod = self.filtered_modules[idx]
            title = mod["title_pl"] if self.lang == "pl" else mod["title_en"]
            desc = mod["desc_pl"] if self.lang == "pl" else mod["desc_en"]
            text_to_copy = f"{title} ({mod['filename']})\n{mod['path']}"
            if desc:
                text_to_copy += f"\n{desc}"
            self.win.clipboard_clear()
            self.win.clipboard_append(text_to_copy)
            messagebox.showinfo(
                "SAKS Beta",
                self.t(
                    f"Skopiowano informacje o module:\n{title} ({mod['filename']})",
                    f"Copied module info:\n{title} ({mod['filename']})",
                ),
                parent=self.win,
            )
            return

        if not (0 <= idx < len(self.filtered_entries)):
            return
        item = self.filtered_entries[idx]
        text_to_copy = f"{item.get('en', '')} — {item.get('pl', '')}"
        if item.get("ex_en"):
            text_to_copy += f"\nEN: {item['ex_en']}\nPL: {item.get('ex_pl', '')}"

        self.win.clipboard_clear()
        self.win.clipboard_append(text_to_copy)
        messagebox.showinfo(
            "SAKS Beta",
            self.t(
                f"Skopiowano do schowka:\n{item.get('en', '')} — {item.get('pl', '')}",
                f"Copied to clipboard:\n{item.get('en', '')} — {item.get('pl', '')}",
            ),
            parent=self.win,
        )

    def _open_add_entry_dialog(self) -> None:
        """Otwiera okno dodawania własnego hasła angielsko-polskiego."""
        dlg = tk.Toplevel(self.win)
        dlg.title(self.t("Dodaj własne hasło do słownika", "Add custom dictionary entry"))
        dlg.resizable(False, False)
        dlg.transient(self.win)
        dlg.grab_set()
        dlg.configure(bg="#f5f1e8")
        _fit_and_center(dlg, 430, 270)

        card = tk.Frame(
            dlg,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        card.pack(fill="both", expand=True, padx=10, pady=10)

        en_var = tk.StringVar()
        pl_var = tk.StringVar()
        ex_en_var = tk.StringVar()
        ex_pl_var = tk.StringVar()

        fields = [
            (self.t("Termin angielski (EN)*:", "English term (EN)*:"), en_var),
            (self.t("Tłumaczenie polskie (PL)*:", "Polish translation (PL)*:"), pl_var),
            (self.t("Przykład zdania (EN):", "Example sentence (EN):"), ex_en_var),
            (self.t("Przykład zdania (PL):", "Example sentence (PL):"), ex_pl_var),
        ]

        for idx, (label_txt, var) in enumerate(fields):
            tk.Label(
                card,
                text=label_txt,
                bg="#fffdf9",
                fg="#141e30",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
            ).grid(row=idx, column=0, sticky="w", pady=4)

            ent = tk.Entry(card, textvariable=var, width=30, bg="#f8f5ee", font=("TkDefaultFont", 9))
            ent.grid(row=idx, column=1, sticky="ew", padx=(8, 0), pady=4)
            if idx == 0:
                ent.focus_set()

        card.columnconfigure(1, weight=1)

        def save_new() -> None:
            en_val = en_var.get().strip()
            pl_val = pl_var.get().strip()
            if not en_val or not pl_val:
                messagebox.showwarning(
                    "SAKS Beta",
                    self.t(
                        "Uzupełnij oba wymagane pola (EN oraz PL).",
                        "Please fill in both required fields (EN and PL).",
                    ),
                    parent=dlg,
                )
                return

            self.custom_entries.append(
                {
                    "cat": "custom",
                    "en": en_val,
                    "pl": pl_val,
                    "pos_pl": "własny wpis",
                    "pos_en": "custom entry",
                    "ex_en": ex_en_var.get().strip(),
                    "ex_pl": ex_pl_var.get().strip(),
                }
            )
            self._save_custom_entries()
            dlg.destroy()
            self._select_category("custom")

        btn_row = tk.Frame(card, bg="#fffdf9")
        btn_row.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(12, 0))

        tk.Button(
            btn_row,
            text=self.t("Anuluj", "Cancel"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=10,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            btn_row,
            text=self.t("Zapisz hasło", "Save entry"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            cursor="hand2",
            command=save_new,
        ).pack(side="left")

    def _delete_selected_custom(self) -> None:
        """Usuwa zaznaczone własne hasło użytkownika."""
        if self.active_cat_id == "modules":
            return
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if not (0 <= idx < len(self.filtered_entries)):
            return
        target = self.filtered_entries[idx]
        if target.get("cat") != "custom":
            return

        if target in self.custom_entries:
            self.custom_entries.remove(target)
            self._save_custom_entries()
            self._apply_filters()

    def _animate(self) -> None:
        """Subtelna animacja pierścienia w nagłówku SAKS."""
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 24.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 46 - r, 39 - r, 46 + r, 39 + r)
            self.win.after(55, self._animate)
        except tk.TclError:
            self.running = False


def open_guide_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera słownik i poradnik angielsko-polski w wersji polskiej."""
    app = SaksGuideDictionary(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_guide_en(parent: tk.Misc | None = None) -> None:
    """Opens the English-Polish dictionary guide in English."""
    app = SaksGuideDictionary(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksGuideDictionary(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()