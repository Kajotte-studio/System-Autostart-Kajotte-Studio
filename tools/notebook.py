#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog tools/): Rozbudowany notatnik SAKS z edytorem HTML i pamięcią modułów
Utility Module (tools/): Advanced SAKS Notepad with HTML Editor and Module Memory (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import html as html_lib
import json
import os
from pathlib import Path
import re
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import webbrowser

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_DIR = BASE_DIR / "data"
NOTEBOOK_DATA_DIR = DATA_DIR / "tools"
NOTEBOOK_MEMORY_FILE = NOTEBOOK_DATA_DIR / "notebook_memory.json"
HTML_PREVIEW_DIR = NOTEBOOK_DATA_DIR / "html_previews"


def _detect_initial_lang() -> str:
    """Wykrywa język startowy z argumentów --lang lub zmiennej SAKS_LANG."""
    args_iter = iter(arg.strip().lower() for arg in sys.argv[1:])
    for arg in args_iter:
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            _, _, val = arg.partition("=")
            return "en" if val.startswith("en") else "pl"
        if arg in ("--lang", "-l"):
            nxt = next(args_iter, "")
            return "en" if nxt.startswith("en") else "pl"
    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    px = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    py = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")


def _read_json_safe(path: Path) -> dict | list | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_json_atomic(path: Path, payload: dict | list) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return True
    except OSError:
        return False


def load_notebook_memory() -> dict:
    """Wczytuje pamięć własną notatnika z data/tools/notebook_memory.json."""
    default_mem = {
        "schema_version": 1,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "notes": [],
        "recent_files": [],
        "settings": {"font_size": 11, "wrap": True, "theme": "light"},
    }
    loaded = _read_json_safe(NOTEBOOK_MEMORY_FILE)
    if not isinstance(loaded, dict):
        return default_mem

    if isinstance(loaded.get("notes"), list):
        default_mem["notes"] = loaded["notes"][:100]
    if isinstance(loaded.get("recent_files"), list):
        default_mem["recent_files"] = loaded["recent_files"][:15]
    if isinstance(loaded.get("settings"), dict):
        default_mem["settings"].update(loaded["settings"])
    default_mem["updated_at"] = loaded.get("updated_at", default_mem["updated_at"])
    return default_mem


def save_notebook_memory(mem: dict) -> bool:
    mem["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    return _write_json_atomic(NOTEBOOK_MEMORY_FILE, mem)


def collect_saks_memory_entries(lang: str = "pl") -> list[dict]:
    """
    Zbiera dane pamięci ze wszystkich modułów SAKS Beta (dedykowane parsery)
    oraz automatycznie dołącza wszystkie pozostałe pliki JSON z katalogu data/.
    """
    is_pl = lang == "pl"
    entries: list[dict] = []

    calc_mem_path = DATA_DIR / "calc" / "calc_memory.json"
    geom_hist_path = DATA_DIR / "calc" / "geometry_history.json"
    cal_data_path = DATA_DIR / "time_tools" / "calendar_data.json"
    solar_cfg_path = DATA_DIR / "time_tools" / "solar_config.json"
    saks_cfg_path = DATA_DIR / "config" / "saks_config.json"
    sess_stats_path = DATA_DIR / "login" / "session_stats.json"

    handled_files = {
        p.resolve()
        for p in (
            NOTEBOOK_MEMORY_FILE,
            calc_mem_path,
            geom_hist_path,
            cal_data_path,
            solar_cfg_path,
            saks_cfg_path,
            sess_stats_path,
        )
    }

    # 1. Zapisane notatki własne notatnika
    nb_mem = load_notebook_memory()
    for note in nb_mem.get("notes", []):
        title = str(note.get("title", "Notatka" if is_pl else "Note"))
        content = str(note.get("content", ""))
        ts = str(note.get("updated_at", ""))
        entries.append({
            "source": "Notatnik" if is_pl else "Notebook",
            "title": title,
            "preview": content[:80].replace("\n", " "),
            "insert_text": content,
            "meta": ts,
            "kind": "note",
        })

    # 2. Kalkulator naukowy (ANS + M1-M4 + ostatnie 5 obliczeń)
    calc_mem = _read_json_safe(calc_mem_path)
    if isinstance(calc_mem, dict):
        ans_val = calc_mem.get("last_result", 0)
        last_expr = calc_mem.get("last_expression", "")
        entries.append({
            "source": "Kalkulator" if is_pl else "Calculator",
            "title": f"ANS = {ans_val}",
            "preview": f"{last_expr} = {ans_val}" if last_expr else str(ans_val),
            "insert_text": f"{last_expr} = {ans_val}" if last_expr else str(ans_val),
            "meta": str(calc_mem.get("updated_at", "")),
            "kind": "calc",
        })
        slots = calc_mem.get("slots", {})
        if isinstance(slots, dict):
            for s_name in ("M1", "M2", "M3", "M4"):
                s_obj = slots.get(s_name)
                if isinstance(s_obj, dict):
                    val = s_obj.get("value", 0)
                    note_txt = s_obj.get("note", "")
                    if val != 0 or note_txt:
                        label = f"{s_name} ({note_txt})" if note_txt else s_name
                        entries.append({
                            "source": "Kalkulator" if is_pl else "Calculator",
                            "title": f"{label} = {val}",
                            "preview": f"{label}: {val}",
                            "insert_text": str(val),
                            "meta": str(s_obj.get("updated_at", "")),
                            "kind": "calc",
                        })
        for h_item in calc_mem.get("history", [])[:5]:
            if isinstance(h_item, dict):
                ex = h_item.get("expression", "")
                res = h_item.get("result", "")
                entries.append({
                    "source": "Kalkulator (historia)" if is_pl else "Calculator (history)",
                    "title": f"{ex} = {res}",
                    "preview": f"[{h_item.get('angle_mode', 'DEG')}] {ex} = {res}",
                    "insert_text": f"{ex} = {res}",
                    "meta": str(h_item.get("timestamp", "")),
                    "kind": "calc",
                })

    # 3. Geometria
    geom_hist = _read_json_safe(geom_hist_path)
    if isinstance(geom_hist, list):
        for g in geom_hist[:5]:
            if isinstance(g, dict):
                shape = g.get("shape", "Figura" if is_pl else "Shape")
                summary = g.get("summary", json.dumps(g, ensure_ascii=False))
                entries.append({
                    "source": "Geometria" if is_pl else "Geometry",
                    "title": str(shape),
                    "preview": str(summary)[:80],
                    "insert_text": f"{shape}: {summary}",
                    "meta": str(g.get("timestamp", "")),
                    "kind": "geom",
                })

    # 4. Kalendarz
    cal_data = _read_json_safe(cal_data_path)
    if isinstance(cal_data, dict):
        cal_events = cal_data.get("events", [])
        if isinstance(cal_events, list):
            for ev in cal_events[:10]:
                if isinstance(ev, dict):
                    ev_date = ev.get("date", "")
                    ev_title = ev.get("title", "")
                    ev_notes = ev.get("notes", "")
                    full = f"[{ev_date}] {ev_title}" + (f"\n{ev_notes}" if ev_notes else "")
                    entries.append({
                        "source": "Kalendarz" if is_pl else "Calendar",
                        "title": f"{ev_date} — {ev_title}",
                        "preview": ev_notes[:70] if ev_notes else str(ev_title),
                        "insert_text": full,
                        "meta": str(ev.get("category", "note")),
                        "kind": "cal",
                    })

    # 5. Dzień słoneczny (konfiguracja lokalizacji)
    solar_cfg = _read_json_safe(solar_cfg_path)
    if isinstance(solar_cfg, dict) and "lat" in solar_cfg:
        lat = solar_cfg.get("lat")
        lon = solar_cfg.get("lon")
        tz = solar_cfg.get("tz")
        txt = f"Lat: {lat}°, Lon: {lon}°, UTC{tz}"
        entries.append({
            "source": "Dzień słoneczny" if is_pl else "Solar Day",
            "title": "Domyślna lokalizacja" if is_pl else "Default location",
            "preview": txt,
            "insert_text": txt,
            "meta": "",
            "kind": "solar",
        })

    # 6. System (saks_config, session_stats, autostart_log)
    saks_cfg = _read_json_safe(saks_cfg_path)
    if isinstance(saks_cfg, dict):
        user = saks_cfg.get("username", "?")
        created = saks_cfg.get("created_at", "?")
        entries.append({
            "source": "System",
            "title": f"Konto SAKS: {user}" if is_pl else f"SAKS Account: {user}",
            "preview": f"created_at: {created}",
            "insert_text": f"SAKS User: {user} (created: {created})",
            "meta": str(created),
            "kind": "sys",
        })

    sess_stats = _read_json_safe(sess_stats_path)
    if isinstance(sess_stats, dict):
        runs = sess_stats.get("total_runs", 0)
        last_start = sess_stats.get("last_start", "")
        entries.append({
            "source": "System",
            "title": f"Uruchomienia: {runs}" if is_pl else f"Total runs: {runs}",
            "preview": f"last_start: {last_start}",
            "insert_text": f"SAKS total_runs={runs}, last_start={last_start}",
            "meta": str(last_start),
            "kind": "sys",
        })

    auto_log = _read_json_safe(BASE_DIR / "autostart_log.json")
    if isinstance(auto_log, list) and auto_log:
        last = auto_log[-1]
        if isinstance(last, dict):
            line = f"Boot: {last.get('boot_date')} {last.get('boot_time')} | OS: {last.get('os')}"
            entries.append({
                "source": "Autostart",
                "title": f"Ostatni start ({len(auto_log)} wpisów)" if is_pl else f"Last boot ({len(auto_log)} entries)",
                "preview": line,
                "insert_text": line,
                "meta": str(last.get("session_date", "")),
                "kind": "sys",
            })

    # 7. Automatyczne skanowanie pozostałych plików JSON w katalogu data/
    if DATA_DIR.is_dir():
        for json_path in sorted(DATA_DIR.rglob("*.json")):
            if json_path.resolve() in handled_files:
                continue

            data = _read_json_safe(json_path)
            if data is None:
                continue

            rel_path = json_path.relative_to(DATA_DIR)
            source = rel_path.parent.as_posix() if rel_path.parent != Path(".") else "data"
            stem = json_path.stem

            if isinstance(data, dict):
                pretty = json.dumps(data, indent=4, ensure_ascii=False)
                preview = ", ".join(f"{k}={v}" for k, v in list(data.items())[:4])
                meta = str(data.get("updated_at") or data.get("created_at") or data.get("last_start") or "")
                entries.append({
                    "source": source,
                    "title": f"{stem} ({len(data)} kluczy)" if is_pl else f"{stem} ({len(data)} keys)",
                    "preview": preview[:80].replace("\n", " "),
                    "insert_text": pretty,
                    "meta": meta,
                    "kind": "auto_json",
                })
            elif isinstance(data, list) and data:
                pretty = json.dumps(data, indent=4, ensure_ascii=False)
                entries.append({
                    "source": source,
                    "title": f"{stem} ({len(data)} wpisów)" if is_pl else f"{stem} ({len(data)} items)",
                    "preview": str(data[0])[:80].replace("\n", " "),
                    "insert_text": pretty,
                    "meta": "",
                    "kind": "auto_json",
                })

    return entries


HTML_TEMPLATES = {
    "html5": """<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nowa strona SAKS Beta</title>
    <style>
        body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 820px; background: #f5f1e8; color: #141e30; }
        header { background: #141e30; color: #f8fafc; padding: 1.5rem; border-bottom: 3px solid #e09f3e; border-radius: 8px; }
        main { background: #fffdf9; padding: 1.5rem; margin-top: 1rem; border: 1px solid #d6cfc2; border-radius: 8px; }
    </style>
</head>
<body>
    <header>
        <h1>Tytuł strony</h1>
        <p>Utworzono w Notatniku SAKS Beta (Kajotte Studio)</p>
    </header>
    <main>
        <h2>Sekcja główna</h2>
        <p>Wpisz tutaj treść dokumentu...</p>
    </main>
</body>
</html>
""",
    "card": """<section class="card" style="background:#fffdf9; border:1px solid #d6cfc2; padding:1rem; border-radius:6px; margin:1rem 0;">
    <h3>Nagłówek karty</h3>
    <p>Treść karty informacyjnej.</p>
</section>
""",
    "table": """<table border="1" cellpadding="8" cellspacing="0" style="border-collapse:collapse; width:100%;">
    <thead>
        <tr><th>Kolumna 1</th><th>Kolumna 2</th></tr>
    </thead>
    <tbody>
        <tr><td>Dane A</td><td>Dane B</td></tr>
    </tbody>
</table>
""",
    "link": '<a href="https://kajotte-studio.com" target="_blank" rel="noopener noreferrer">Kajotte Studio</a>',
    "img": '<img src="obrazek.png" alt="Opis obrazu" width="400">',
}


def text_to_html_document(raw_text: str, title: str = "Dokument SAKS Beta", lang: str = "pl") -> str:
    """Konwertuje zwykły tekst z edytora na gotową, estetyczną stronę HTML5."""
    escaped_title = html_lib.escape(title)
    paragraphs = []
    for block in raw_text.strip().split("\n\n"):
        lines_html = "<br>\n        ".join(html_lib.escape(ln) for ln in block.splitlines())
        if lines_html:
            paragraphs.append(f"        <p>{lines_html}</p>")
    body_html = "\n".join(paragraphs) if paragraphs else "        <p></p>"
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escaped_title}</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; line-height: 1.6; max-width: 820px; margin: 2rem auto; padding: 0 1rem; background: #f5f1e8; color: #141e30; }}
        article {{ background: #fffdf9; border: 1px solid #d6cfc2; border-top: 4px solid #e09f3e; border-radius: 8px; padding: 1.5rem 2rem; }}
        h1 {{ margin-top: 0; color: #141e30; }}
    </style>
</head>
<body>
    <article>
        <h1>{escaped_title}</h1>
{body_html}
    </article>
</body>
</html>
"""


TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Rozbudowany Notatnik i edytor HTML",
        "banner_title": "NOTATNIK SAKS BETA (EDYTOR HTML I PAMIĘĆ MODUŁÓW)",
        "banner_sub": "Karty dokumentów, edytor HTML z podglądem w przeglądarce oraz pamięć wszystkich modułów SAKS",
        "m_file": "Plik",
        "m_new_tab": "Nowa karta (Ctrl+N)",
        "m_open": "Otwórz plik... (Ctrl+O)",
        "m_save": "Zapisz (Ctrl+S)",
        "m_save_as": "Zapisz jako...",
        "m_close_tab": "Zamknij kartę (Ctrl+W)",
        "m_exit": "Zakończ",
        "m_edit": "Edycja",
        "m_undo": "Cofnij (Ctrl+Z)",
        "m_redo": "Ponów (Ctrl+Y)",
        "m_cut": "Wytnij",
        "m_copy": "Kopiuj",
        "m_paste": "Wklej",
        "m_select_all": "Zaznacz wszystko",
        "m_find": "Znajdź i zamień... (Ctrl+F)",
        "m_html": "HTML i szablony",
        "m_tpl_html5": "Wstaw szkielet HTML5",
        "m_tpl_card": "Wstaw kartę <section>",
        "m_tpl_table": "Wstaw tabelę <table>",
        "m_tpl_link": "Wstaw link <a>",
        "m_tpl_img": "Wstaw obraz <img>",
        "m_convert_html": "Konwertuj tekst na stronę HTML5",
        "m_preview_html": "Podgląd HTML w przeglądarce (F5)",
        "m_mem": "Pamięć SAKS",
        "m_save_to_mem": "Zapisz bieżący tekst do pamięci SAKS",
        "m_refresh_mem": "Odśwież pamięć wszystkich modułów",
        "m_insert_mem": "Wstaw wybrany wpis pamięci do edytora",
        "m_del_note": "Usuń wybraną notatkę z pamięci SAKS",
        "m_tools": "Narzędzia tekstu",
        "m_upper": "Zaznaczenie → WIELKIE LITERY",
        "m_lower": "Zaznaczenie → małe litery",
        "m_sort": "Sortuj linie A–Z",
        "m_dedup": "Usuń puste linie",
        "m_datetime": "Wstaw datę i godzinę",
        "m_view": "Widok",
        "m_toggle_wrap": "Zawijanie wierszy",
        "m_toggle_mem_panel": "Pokaż/ukryj panel pamięci SAKS",
        "m_font_up": "Powiększ czcionkę (+)",
        "m_font_down": "Pomniejsz czcionkę (-)",
        "m_lang": "Język: Polski / English",
        "mem_panel_hdr": "PAMIĘĆ SAKS (wszystkie moduły)",
        "mem_filter_lbl": "Filtr:",
        "mem_insert_btn": "Wstaw do edytora",
        "mem_save_btn": "Zapisz jako notatkę",
        "mem_refresh_btn": "Odśwież",
        "mem_del_btn": "Usuń notatkę",
        "untitled": "Nowy dokument",
        "status_fmt": "Linia: {ln} | Kol: {col} | Znaki: {chars} | Słowa: {words} | Linie: {lines} | Tryb: {syntax}",
        "saved_ok": "Zapisano plik: {name}",
        "saved_mem_ok": "Zapisano w pamięci SAKS: {title}",
        "note_title_prompt": "Podaj tytuł notatki w pamięci SAKS:",
        "find_title": "Znajdź i zamień",
        "find_lbl": "Szukaj:",
        "replace_lbl": "Zamień na:",
        "find_next_btn": "Znajdź następny",
        "replace_all_btn": "Zamień wszystko",
        "not_found": "Nie znaleziono szukanego tekstu.",
        "replaced_count": "Zamieniono wystąpień: {n}",
        "unsaved_q": "Karta '{name}' ma niezapisane zmiany. Zamknąć mimo to?",
        "preview_ok": "Otwarto podgląd HTML w przeglądarce.",
        "only_own_note": "Można usuwać wyłącznie własne notatki z pamięci Notatnika.",
        "del_confirm": "Usunąć notatkę '{title}' z pamięci SAKS?",
    },
    "en": {
        "win_title": "SAKS Beta — Advanced Notebook & HTML Editor",
        "banner_title": "SAKS BETA NOTEBOOK (HTML EDITOR & MODULE MEMORY)",
        "banner_sub": "Multi-tab documents, HTML editor with browser preview & shared SAKS memory",
        "m_file": "File",
        "m_new_tab": "New Tab (Ctrl+N)",
        "m_open": "Open File... (Ctrl+O)",
        "m_save": "Save (Ctrl+S)",
        "m_save_as": "Save As...",
        "m_close_tab": "Close Tab (Ctrl+W)",
        "m_exit": "Exit",
        "m_edit": "Edit",
        "m_undo": "Undo (Ctrl+Z)",
        "m_redo": "Redo (Ctrl+Y)",
        "m_cut": "Cut",
        "m_copy": "Copy",
        "m_paste": "Paste",
        "m_select_all": "Select All",
        "m_find": "Find & Replace... (Ctrl+F)",
        "m_html": "HTML & Templates",
        "m_tpl_html5": "Insert HTML5 Boilerplate",
        "m_tpl_card": "Insert <section> Card",
        "m_tpl_table": "Insert <table>",
        "m_tpl_link": "Insert <a> Link",
        "m_tpl_img": "Insert <img> Tag",
        "m_convert_html": "Convert Text to HTML5 Page",
        "m_preview_html": "Preview HTML in Browser (F5)",
        "m_mem": "SAKS Memory",
        "m_save_to_mem": "Save Current Text to SAKS Memory",
        "m_refresh_mem": "Refresh All Modules Memory",
        "m_insert_mem": "Insert Selected Memory Entry",
        "m_del_note": "Delete Selected Note from SAKS Memory",
        "m_tools": "Text Tools",
        "m_upper": "Selection → UPPERCASE",
        "m_lower": "Selection → lowercase",
        "m_sort": "Sort Lines A–Z",
        "m_dedup": "Remove Empty Lines",
        "m_datetime": "Insert Date & Time",
        "m_view": "View",
        "m_toggle_wrap": "Word Wrap",
        "m_toggle_mem_panel": "Show/Hide SAKS Memory Panel",
        "m_font_up": "Increase Font (+)",
        "m_font_down": "Decrease Font (-)",
        "m_lang": "Language: Polski / English",
        "mem_panel_hdr": "SAKS MEMORY (all modules)",
        "mem_filter_lbl": "Filter:",
        "mem_insert_btn": "Insert to editor",
        "mem_save_btn": "Save as note",
        "mem_refresh_btn": "Refresh",
        "mem_del_btn": "Delete note",
        "untitled": "Untitled",
        "status_fmt": "Ln: {ln} | Col: {col} | Chars: {chars} | Words: {words} | Lines: {lines} | Mode: {syntax}",
        "saved_ok": "Saved file: {name}",
        "saved_mem_ok": "Saved to SAKS Memory: {title}",
        "note_title_prompt": "Enter note title for SAKS Memory:",
        "find_title": "Find & Replace",
        "find_lbl": "Find:",
        "replace_lbl": "Replace:",
        "find_next_btn": "Find Next",
        "replace_all_btn": "Replace All",
        "not_found": "Search text not found.",
        "replaced_count": "Replaced occurrences: {n}",
        "unsaved_q": "Tab '{name}' has unsaved changes. Close anyway?",
        "preview_ok": "Opened HTML preview in browser.",
        "only_own_note": "Only custom notes saved in Notebook Memory can be deleted here.",
        "del_confirm": "Delete note '{title}' from SAKS Memory?",
    },
}


class SAKSNotebookApp:
    """Rozbudowany Notatnik SAKS Beta z kartami, edytorem HTML, menu rozwijanym i Pamięcią SAKS."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.nb_mem = load_notebook_memory()
        settings = self.nb_mem.get("settings", {})
        self.font_size = int(settings.get("font_size", 11))
        self.wrap_enabled = bool(settings.get("wrap", True))
        self.mem_panel_visible = True

        self.tabs: dict[str, dict] = {}
        self.tab_counter = 0
        self.mem_entries: list[dict] = []
        self.filtered_entries: list[dict] = []

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(820, 560)
        _fit_and_center(self.root, 1080, 700)

        self._build_menu()
        self._build_ui()
        self._new_tab()
        self._refresh_memory_panel()
        self._bind_shortcuts()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label=self._t("m_new_tab"), command=self._new_tab)
        m_file.add_command(label=self._t("m_open"), command=self._open_file)
        m_file.add_command(label=self._t("m_save"), command=self._save_file)
        m_file.add_command(label=self._t("m_save_as"), command=lambda: self._save_file(save_as=True))
        m_file.add_separator()
        m_file.add_command(label=self._t("m_close_tab"), command=self._close_current_tab)
        m_file.add_command(label=self._t("m_exit"), command=self.root.destroy)
        menubar.add_cascade(label=self._t("m_file"), menu=m_file)

        m_edit = tk.Menu(menubar, tearoff=0)
        m_edit.add_command(label=self._t("m_undo"), command=lambda: self._event_on_text("<<Undo>>"))
        m_edit.add_command(label=self._t("m_redo"), command=lambda: self._event_on_text("<<Redo>>"))
        m_edit.add_separator()
        m_edit.add_command(label=self._t("m_cut"), command=lambda: self._event_on_text("<<Cut>>"))
        m_edit.add_command(label=self._t("m_copy"), command=lambda: self._event_on_text("<<Copy>>"))
        m_edit.add_command(label=self._t("m_paste"), command=lambda: self._event_on_text("<<Paste>>"))
        m_edit.add_separator()
        m_edit.add_command(label=self._t("m_select_all"), command=self._select_all)
        m_edit.add_command(label=self._t("m_find"), command=self._open_find_replace)
        menubar.add_cascade(label=self._t("m_edit"), menu=m_edit)

        m_html = tk.Menu(menubar, tearoff=0)
        m_html.add_command(label=self._t("m_tpl_html5"), command=lambda: self._insert_snippet(HTML_TEMPLATES["html5"]))
        m_html.add_command(label=self._t("m_tpl_card"), command=lambda: self._insert_snippet(HTML_TEMPLATES["card"]))
        m_html.add_command(label=self._t("m_tpl_table"), command=lambda: self._insert_snippet(HTML_TEMPLATES["table"]))
        m_html.add_command(label=self._t("m_tpl_link"), command=lambda: self._insert_snippet(HTML_TEMPLATES["link"]))
        m_html.add_command(label=self._t("m_tpl_img"), command=lambda: self._insert_snippet(HTML_TEMPLATES["img"]))
        m_html.add_separator()
        m_html.add_command(label=self._t("m_convert_html"), command=self._convert_current_to_html)
        m_html.add_command(label=self._t("m_preview_html"), command=self._preview_html)
        menubar.add_cascade(label=self._t("m_html"), menu=m_html)

        m_mem = tk.Menu(menubar, tearoff=0)
        m_mem.add_command(label=self._t("m_save_to_mem"), command=self._save_tab_to_saks_memory)
        m_mem.add_command(label=self._t("m_insert_mem"), command=self._insert_selected_memory)
        m_mem.add_command(label=self._t("m_refresh_mem"), command=self._refresh_memory_panel)
        m_mem.add_separator()
        m_mem.add_command(label=self._t("m_del_note"), command=self._delete_selected_note)
        menubar.add_cascade(label=self._t("m_mem"), menu=m_mem)

        m_tools = tk.Menu(menubar, tearoff=0)
        m_tools.add_command(label=self._t("m_upper"), command=lambda: self._transform_selection(str.upper))
        m_tools.add_command(label=self._t("m_lower"), command=lambda: self._transform_selection(str.lower))
        m_tools.add_command(label=self._t("m_sort"), command=self._sort_lines)
        m_tools.add_command(label=self._t("m_dedup"), command=self._remove_empty_lines)
        m_tools.add_separator()
        m_tools.add_command(label=self._t("m_datetime"), command=lambda: self._insert_snippet(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        menubar.add_cascade(label=self._t("m_tools"), menu=m_tools)

        m_view = tk.Menu(menubar, tearoff=0)
        m_view.add_command(label=self._t("m_toggle_wrap"), command=self._toggle_wrap)
        m_view.add_command(label=self._t("m_toggle_mem_panel"), command=self._toggle_memory_panel)
        m_view.add_separator()
        m_view.add_command(label=self._t("m_font_up"), command=lambda: self._change_font_size(1))
        m_view.add_command(label=self._t("m_font_down"), command=lambda: self._change_font_size(-1))
        m_view.add_separator()
        m_view.add_command(label=self._t("m_lang"), command=self._toggle_language)
        menubar.add_cascade(label=self._t("m_view"), menu=m_view)

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=54, padx=16)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(banner, text=self._t("banner_title"), bg="#141e30", fg="#f8fafc", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(6, 0))
        tk.Label(banner, text=self._t("banner_sub"), bg="#141e30", fg="#cbd5e1", font=("TkDefaultFont", 8)).pack(anchor="w")

        toolbar = tk.Frame(self.root, bg="#ebe5d8", padx=10, pady=4)
        toolbar.pack(side="top", fill="x")
        open_lbl, *_ = self._t("m_open").split("...")
        save_lbl, *_ = self._t("m_save").split(" (")
        for lbl, cmd, bg, fg in [
            ("+", self._new_tab, "#fffdf9", "#141e30"),
            (open_lbl, self._open_file, "#fffdf9", "#141e30"),
            (save_lbl, self._save_file, "#2b5b44", "#ffffff"),
            ("HTML5", lambda: self._insert_snippet(HTML_TEMPLATES["html5"]), "#e8eef7", "#1a4b8c"),
            ("Preview HTML", self._preview_html, "#1a4b8c", "#ffffff"),
            (self._t("mem_save_btn"), self._save_tab_to_saks_memory, "#e09f3e", "#141e30"),
        ]:
            tk.Button(toolbar, text=lbl, bg=bg, fg=fg, font=("TkDefaultFont", 8, "bold"), padx=8, pady=2, cursor="hand2", command=cmd).pack(side="left", padx=(0, 4))

        bottom = tk.Frame(self.root, bg="#ebe5d8", padx=12, pady=5)
        bottom.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="")
        self.msg_var = tk.StringVar(value="")
        tk.Label(bottom, textvariable=self.status_var, bg="#ebe5d8", fg="#141e30", font=("Consolas", 8), anchor="w").pack(side="left")
        tk.Label(bottom, textvariable=self.msg_var, bg="#ebe5d8", fg="#166534", font=("Consolas", 8, "bold"), anchor="e").pack(side="right")

        self.paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg="#f5f1e8", sashwidth=5)
        self.paned.pack(fill="both", expand=True, padx=8, pady=6)

        self.editor_container = tk.Frame(self.paned, bg="#f5f1e8")
        self.notebook = ttk.Notebook(self.editor_container)
        self.notebook.pack(fill="both", expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", lambda _e: self._update_status())
        self.paned.add(self.editor_container, stretch="always")

        self.mem_panel = tk.Frame(self.paned, bg="#fffdf9", width=310, highlightbackground="#d6cfc2", highlightthickness=1, padx=8, pady=8)
        self.paned.add(self.mem_panel, minsize=250)

        tk.Label(self.mem_panel, text=self._t("mem_panel_hdr"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(0, 4))

        f_row = tk.Frame(self.mem_panel, bg="#fffdf9")
        f_row.pack(fill="x", pady=(0, 6))
        tk.Label(f_row, text=self._t("mem_filter_lbl"), bg="#fffdf9", font=("TkDefaultFont", 8)).pack(side="left")
        self.mem_filter_var = tk.StringVar(value="")
        self.mem_filter_var.trace_add("write", lambda *_a: self._apply_memory_filter())
        tk.Entry(f_row, textvariable=self.mem_filter_var, bg="#f8fafc", font=("Consolas", 9), relief="solid", bd=1).pack(side="left", fill="x", expand=True, padx=(4, 0))

        list_frame = tk.Frame(self.mem_panel, bg="#fffdf9")
        list_frame.pack(fill="both", expand=True)
        mem_scroll = tk.Scrollbar(list_frame, orient="vertical")
        self.mem_listbox = tk.Listbox(list_frame, bg="#f8fafc", fg="#141e30", selectbackground="#1a4b8c", font=("Consolas", 8), relief="solid", bd=1, yscrollcommand=mem_scroll.set)
        mem_scroll.config(command=self.mem_listbox.yview)
        self.mem_listbox.pack(side="left", fill="both", expand=True)
        mem_scroll.pack(side="right", fill="y")
        self.mem_listbox.bind("<Double-Button-1>", lambda _e: self._insert_selected_memory())

        mem_btns = tk.Frame(self.mem_panel, bg="#fffdf9")
        mem_btns.pack(fill="x", pady=(6, 0))
        tk.Button(mem_btns, text=self._t("mem_insert_btn"), bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._insert_selected_memory).pack(fill="x", pady=(0, 4))

        sub_btns = tk.Frame(mem_btns, bg="#fffdf9")
        sub_btns.pack(fill="x")
        tk.Button(sub_btns, text=self._t("mem_refresh_btn"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=self._refresh_memory_panel).pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(sub_btns, text=self._t("mem_del_btn"), bg="#fee2e2", fg="#991b1b", font=("TkDefaultFont", 8), command=self._delete_selected_note).pack(side="right", fill="x", expand=True)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-n>", lambda _e: self._new_tab())
        self.root.bind("<Control-o>", lambda _e: self._open_file())
        self.root.bind("<Control-s>", lambda _e: self._save_file())
        self.root.bind("<Control-w>", lambda _e: self._close_current_tab())
        self.root.bind("<Control-f>", lambda _e: self._open_find_replace())
        self.root.bind("<F5>", lambda _e: self._preview_html())

    def _current_tab_info(self) -> dict | None:
        sel = self.notebook.select()
        return self.tabs.get(sel)

    def _new_tab(self, title: str | None = None, content: str = "", file_path: Path | None = None) -> None:
        self.tab_counter += 1
        tab_title = title or (file_path.name if file_path else f"{self._t('untitled')} {self.tab_counter}")
        frame = tk.Frame(self.notebook, bg="#fffdf9")

        y_scroll = tk.Scrollbar(frame, orient="vertical")
        x_scroll = tk.Scrollbar(frame, orient="horizontal")
        text_w = tk.Text(
            frame,
            bg="#fffdf9",
            fg="#141e30",
            insertbackground="#141e30",
            font=("Consolas", self.font_size),
            wrap="word" if self.wrap_enabled else "none",
            undo=True,
            maxundo=-1,
            padx=10,
            pady=8,
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
        )
        y_scroll.config(command=text_w.yview)
        x_scroll.config(command=text_w.xview)
        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(side="bottom", fill="x")
        text_w.pack(side="left", fill="both", expand=True)

        text_w.tag_configure("html_tag", foreground="#1a4b8c", font=("Consolas", self.font_size, "bold"))
        text_w.tag_configure("html_comment", foreground="#64748b", font=("Consolas", self.font_size, "italic"))
        text_w.tag_configure("html_str", foreground="#166534")

        if content:
            text_w.insert("1.0", content)

        tab_id = str(frame)
        self.tabs[tab_id] = {
            "frame": frame,
            "text": text_w,
            "path": file_path,
            "title": tab_title,
            "dirty": False,
        }

        self.notebook.add(frame, text=tab_title)
        self.notebook.select(frame)

        def on_change(_e=None, tid=tab_id) -> None:
            info = self.tabs.get(tid)
            if not info:
                return
            info["dirty"] = True
            self._highlight_syntax(info["text"])
            self._update_status()

        text_w.bind("<KeyRelease>", on_change)
        text_w.bind("<ButtonRelease-1>", lambda _e: self._update_status())
        self._highlight_syntax(text_w)
        self._update_status()
        text_w.focus_set()

    def _highlight_syntax(self, text_w: tk.Text) -> None:
        raw = text_w.get("1.0", "end-1c")
        for tag in ("html_tag", "html_comment", "html_str"):
            text_w.tag_remove(tag, "1.0", "end")

        if "<" not in raw or ">" not in raw:
            return

        for m in re.finditer(r"<!--[\s\S]*?-->", raw):
            text_w.tag_add("html_comment", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"</?[a-zA-Z0-9]+(?:\s+[^<>]*?)?/?>", raw):
            text_w.tag_add("html_tag", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r'"[^"\n]*"', raw):
            text_w.tag_add("html_str", f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def _update_status(self) -> None:
        info = self._current_tab_info()
        if not info:
            self.status_var.set("")
            return
        tw: tk.Text = info["text"]
        ln, col = tw.index(tk.INSERT).split(".")
        raw = tw.get("1.0", "end-1c")
        words = len(raw.split())
        lines_str, _ = tw.index("end-1c").split(".")
        lines = int(lines_str)
        is_html = (info["path"] and info["path"].suffix.lower() in (".html", ".htm")) or ("<html" in raw.lower() or "<!doctype" in raw.lower())
        syntax = "HTML" if is_html else "TXT"
        self.status_var.set(
            self._t("status_fmt").format(ln=ln, col=col, chars=len(raw), words=words, lines=lines, syntax=syntax)
        )

    def _open_file(self) -> None:
        chosen = filedialog.askopenfilename(
            parent=self.root,
            initialdir=str(BASE_DIR),
            filetypes=[
                ("Wszystkie obsługiwane", "*.txt *.html *.htm *.md *.py *.json *.css *.js"),
                ("HTML", "*.html *.htm"),
                ("Tekst / Markdown", "*.txt *.md"),
                ("Wszystkie pliki", "*.*"),
            ],
        )
        if not chosen:
            return
        path = Path(chosen)
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)
            return
        self._new_tab(title=path.name, content=content, file_path=path)

    def _save_file(self, save_as: bool = False) -> None:
        info = self._current_tab_info()
        if not info:
            return
        target: Path | None = info["path"]
        if save_as or target is None:
            chosen = filedialog.asksaveasfilename(
                parent=self.root,
                initialdir=str(NOTEBOOK_DATA_DIR),
                defaultextension=".txt",
                filetypes=[("Tekst", "*.txt"), ("Strona HTML", "*.html"), ("Markdown", "*.md"), ("Wszystkie", "*.*")],
            )
            if not chosen:
                return
            target = Path(chosen)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(info["text"].get("1.0", "end-1c"), encoding="utf-8")
            info["path"] = target
            info["dirty"] = False
            self.notebook.tab(info["frame"], text=target.name)
            self.msg_var.set(self._t("saved_ok").format(name=target.name))
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _close_current_tab(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        if info["dirty"]:
            if not messagebox.askyesno("SAKS Beta", self._t("unsaved_q").format(name=info["title"]), parent=self.root):
                return
        tid = str(info["frame"])
        self.notebook.forget(info["frame"])
        info["frame"].destroy()
        self.tabs.pop(tid, None)
        if not self.tabs:
            self._new_tab()

    def _event_on_text(self, ev_name: str) -> None:
        info = self._current_tab_info()
        if info:
            info["text"].event_generate(ev_name)

    def _select_all(self) -> None:
        info = self._current_tab_info()
        if info:
            info["text"].tag_add("sel", "1.0", "end")

    def _insert_snippet(self, snippet: str) -> None:
        info = self._current_tab_info()
        if not info:
            return
        tw: tk.Text = info["text"]
        tw.insert(tk.INSERT, snippet)
        info["dirty"] = True
        self._highlight_syntax(tw)
        self._update_status()

    def _convert_current_to_html(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        raw = info["text"].get("1.0", "end-1c")
        html_doc = text_to_html_document(raw, title=info["title"], lang=self.lang)
        self._new_tab(title=f"{info['title']}.html", content=html_doc)

    def _preview_html(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        raw = info["text"].get("1.0", "end-1c")
        if "<html" not in raw.lower() and "<!doctype" not in raw.lower():
            raw = text_to_html_document(raw, title=info["title"], lang=self.lang)
        HTML_PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        preview_file = HTML_PREVIEW_DIR / "preview.html"
        preview_file.write_text(raw, encoding="utf-8")
        webbrowser.open(preview_file.as_uri(), new=2)
        self.msg_var.set(self._t("preview_ok"))

    def _refresh_memory_panel(self) -> None:
        self.mem_entries = collect_saks_memory_entries(lang=self.lang)
        self._apply_memory_filter()

    def _apply_memory_filter(self) -> None:
        q = self.mem_filter_var.get().strip().lower()
        self.mem_listbox.delete(0, tk.END)
        self.filtered_entries = []
        for entry in self.mem_entries:
            haystack = f"{entry['source']} {entry['title']} {entry['preview']}".lower()
            if q and q not in haystack:
                continue
            self.filtered_entries.append(entry)
            self.mem_listbox.insert(tk.END, f"[{entry['source']}] {entry['title']}")

    def _insert_selected_memory(self) -> None:
        sel = self.mem_listbox.curselection()
        if not sel:
            return
        idx = next(iter(sel))
        if 0 <= idx < len(self.filtered_entries):
            self._insert_snippet(self.filtered_entries[idx]["insert_text"] + "\n")

    def _save_tab_to_saks_memory(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        content = info["text"].get("1.0", "end-1c").strip()
        if not content:
            return
        title = simpledialog.askstring("SAKS Beta", self._t("note_title_prompt"), initialvalue=info["title"], parent=self.root)
        if not title:
            return
        mem = load_notebook_memory()
        mem["notes"].insert(0, {
            "title": title.strip()[:60],
            "content": content,
            "updated_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        })
        mem["notes"] = mem["notes"][:100]
        save_notebook_memory(mem)
        self._refresh_memory_panel()
        self.msg_var.set(self._t("saved_mem_ok").format(title=title.strip()))

    def _delete_selected_note(self) -> None:
        sel = self.mem_listbox.curselection()
        if not sel:
            return
        idx = next(iter(sel))
        entry = self.filtered_entries[idx]
        if entry["kind"] != "note":
            messagebox.showinfo("SAKS Beta", self._t("only_own_note"), parent=self.root)
            return
        if not messagebox.askyesno("SAKS Beta", self._t("del_confirm").format(title=entry["title"]), parent=self.root):
            return
        mem = load_notebook_memory()
        mem["notes"] = [n for n in mem.get("notes", []) if not (n.get("title") == entry["title"] and n.get("content") == entry["insert_text"])]
        save_notebook_memory(mem)
        self._refresh_memory_panel()

    def _transform_selection(self, fn) -> None:
        info = self._current_tab_info()
        if not info:
            return
        tw: tk.Text = info["text"]
        try:
            sel_text = tw.get("sel.first", "sel.last")
            tw.delete("sel.first", "sel.last")
            tw.insert(tk.INSERT, fn(sel_text))
        except tk.TclError:
            pass

    def _sort_lines(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        tw: tk.Text = info["text"]
        lines = sorted(tw.get("1.0", "end-1c").splitlines())
        tw.delete("1.0", "end")
        tw.insert("1.0", "\n".join(lines))

    def _remove_empty_lines(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        tw: tk.Text = info["text"]
        lines = [ln for ln in tw.get("1.0", "end-1c").splitlines() if ln.strip()]
        tw.delete("1.0", "end")
        tw.insert("1.0", "\n".join(lines))

    def _toggle_wrap(self) -> None:
        self.wrap_enabled = not self.wrap_enabled
        mode = "word" if self.wrap_enabled else "none"
        for info in self.tabs.values():
            info["text"].configure(wrap=mode)

    def _toggle_memory_panel(self) -> None:
        if self.mem_panel_visible:
            self.paned.forget(self.mem_panel)
        else:
            self.paned.add(self.mem_panel, minsize=250)
        self.mem_panel_visible = not self.mem_panel_visible

    def _change_font_size(self, delta: int) -> None:
        self.font_size = max(8, min(24, self.font_size + delta))
        for info in self.tabs.values():
            info["text"].configure(font=("Consolas", self.font_size))

    def _open_find_replace(self) -> None:
        info = self._current_tab_info()
        if not info:
            return
        dlg = tk.Toplevel(self.root)
        dlg.title(self._t("find_title"))
        dlg.transient(self.root)
        dlg.resizable(False, False)
        _fit_and_center(dlg, 380, 140)

        f_var = tk.StringVar()
        r_var = tk.StringVar()
        tk.Label(dlg, text=self._t("find_lbl")).grid(row=0, column=0, padx=8, pady=6, sticky="w")
        tk.Entry(dlg, textvariable=f_var, width=32).grid(row=0, column=1, padx=8, pady=6)
        tk.Label(dlg, text=self._t("replace_lbl")).grid(row=1, column=0, padx=8, pady=6, sticky="w")
        tk.Entry(dlg, textvariable=r_var, width=32).grid(row=1, column=1, padx=8, pady=6)

        btns = tk.Frame(dlg)
        btns.grid(row=2, column=0, columnspan=2, pady=8)

        def find_next() -> None:
            tw: tk.Text = info["text"]
            tw.tag_remove("sel", "1.0", "end")
            q = f_var.get()
            if not q:
                return
            pos = tw.search(q, tk.INSERT, stopindex="end", nocase=True)
            if not pos:
                pos = tw.search(q, "1.0", stopindex="end", nocase=True)
            if pos:
                end_pos = f"{pos}+{len(q)}c"
                tw.tag_add("sel", pos, end_pos)
                tw.mark_set(tk.INSERT, end_pos)
                tw.see(pos)
            else:
                messagebox.showinfo("SAKS Beta", self._t("not_found"), parent=dlg)

        def replace_all() -> None:
            tw: tk.Text = info["text"]
            q = f_var.get()
            if not q:
                return
            raw = tw.get("1.0", "end-1c")
            count = raw.count(q)
            if count:
                tw.delete("1.0", "end")
                tw.insert("1.0", raw.replace(q, r_var.get()))
            self.msg_var.set(self._t("replaced_count").format(n=count))

        tk.Button(btns, text=self._t("find_next_btn"), command=find_next).pack(side="left", padx=4)
        tk.Button(btns, text=self._t("replace_all_btn"), command=replace_all).pack(side="left", padx=4)

    def _toggle_language(self) -> None:
        saved_tabs = [
            {
                "title": info["title"],
                "content": info["text"].get("1.0", "end-1c"),
                "path": info["path"],
                "dirty": info["dirty"],
            }
            for info in self.tabs.values()
        ]
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.root.winfo_children():
            child.destroy()
        self.tabs.clear()
        self.tab_counter = 0

        self.root.title(self._t("win_title"))
        self._build_menu()
        self._build_ui()
        for t in saved_tabs:
            self._new_tab(title=t["title"], content=t["content"], file_path=t["path"])
        self._refresh_memory_panel()


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno("SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
            else:
                messagebox.showerror("SAKS Beta", "Nie znaleziono login.py / Could not find login.py.")
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    SAKSNotebookApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()