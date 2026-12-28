#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog notes_tools/): Offline'owy planer notatek i checklist (Markdown / JSON) (PL / EN)
Utility module (notes_tools/ directory): Offline Notes & Checklist Planner (Markdown / JSON) (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess  # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from urllib.parse import quote
import uuid
import webbrowser

NOTES_DIR = Path(__file__).resolve().parent
BASE_DIR = NOTES_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_NOTES_DIR = BASE_DIR / "data" / "notes_tools"

CATEGORIES = [
    ("all", "Wszystkie", "All"),
    ("general", "Ogólne", "General"),
    ("photo", "Fotografia", "Photography"),
    ("code", "Programowanie", "Coding"),
    ("release", "Wydanie / Projekt", "Release / Project"),
    ("shopping", "Zakupy / Lista", "Shopping / List"),
    ("trip", "Wyjazd / Teren", "Trip / Field"),
]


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


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _notes_file_for_lang(lang: str) -> Path:
    suffix = "en" if lang == "en" else "pl"
    return DATA_NOTES_DIR / f"notes_planner_{suffix}.json"


def _default_sample_notes(lang: str) -> list[dict]:
    now = _now_iso()
    if lang == "en":
        return [
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Night Photo Checklist",
                "category": "photo",
                "tags": "astro, tripod, checklist",
                "body": "## Before leaving\nCheck weather, cloud cover, and the **Blue Hour** window.\n\n### Camera prep\n- Set RAW format\n- Check manual focus at 10x",
                "tasks": [
                    {"text": "Charge main and spare batteries", "done": True},
                    {"text": "Format / empty SD card", "done": False},
                    {"text": "Pack tripod, remote & lens hood", "done": False},
                    {"text": "Switch lens to MF & disable stabilization", "done": False},
                ],
                "updated": now,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Release & GitHub Checklist",
                "category": "release",
                "tags": "github, bandit, flake8, gplv3",
                "body": "## Pre-release checks\nRun static analysis before tagging a new version.\n\n> Remember to keep zero inline secrets and update the changelog.",
                "tasks": [
                    {"text": "Run flake8 and bandit checks", "done": False},
                    {"text": "Test PL / EN language switch", "done": False},
                    {"text": "Verify offline JSON read/write", "done": False},
                    {"text": "Update README & version tag", "done": False},
                ],
                "updated": now,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Code Refactoring Notes",
                "category": "code",
                "tags": "python, tkinter, clean-code",
                "body": "### Architecture notes\n- Keep dependencies strictly in Python stdlib\n- Use `pathlib.Path` for cross-platform paths\n- Atomic writes via `.tmp` file replacement",
                "tasks": [
                    {"text": "Remove unused imports", "done": True},
                    {"text": "Add type hints to helper functions", "done": False},
                    {"text": "Verify exception handling (OSError)", "done": False},
                ],
                "updated": now,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Day Trip / Field Packing",
                "category": "trip",
                "tags": "travel, field, pack",
                "body": "## Essentials\nCheck route, forecast, and daylight hours before departure.",
                "tasks": [
                    {"text": "Water bottle & light snacks", "done": False},
                    {"text": "Power bank & charging cable", "done": False},
                    {"text": "Rain shell / windbreaker", "done": False},
                    {"text": "ID, keys & offline map", "done": False},
                ],
                "updated": now,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Grocery Shopping List",
                "category": "shopping",
                "tags": "groceries, week",
                "body": "## Weekly essentials\nQuick offline shopping list.",
                "tasks": [
                    {"text": "Whole-grain bread", "done": False},
                    {"text": "Milk / coffee", "done": False},
                    {"text": "Fresh vegetables & fruit", "done": False},
                ],
                "updated": now,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Sample: Weekly General Notes",
                "category": "general",
                "tags": "notes, ideas",
                "body": "## Scratchpad\nUse this note for quick ideas, links, or reminders.\n\n---\nPress **Preview .md** to see formatted output.",
                "tasks": [
                    {"text": "Review backlog items", "done": False},
                    {"text": "Archive completed notes", "done": False},
                ],
                "updated": now,
            },
        ]
    return [
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Checklista na nocne zdjęcia",
            "category": "photo",
            "tags": "astro, statyw, checklista",
            "body": "## Przed wyjściem\nSprawdź pogodę, zachmurzenie i okno **niebieskiej godziny**.\n\n### Przygotowanie aparatu\n- Ustaw zapis RAW\n- Skontroluj ostrość w MF (powiększenie ×10)",
            "tasks": [
                {"text": "Naładuj główny i zapasowy akumulator", "done": True},
                {"text": "Sformatuj / opróżnij kartę SD", "done": False},
                {"text": "Spakuj statyw, pilot i osłonę przeciwsłoneczną", "done": False},
                {"text": "Przełącz obiektyw na MF i wyłącz stabilizację", "done": False},
            ],
            "updated": now,
        },
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Checklista wydania (GitHub)",
            "category": "release",
            "tags": "github, bandit, flake8, gplv3",
            "body": "## Kontrola przed publikacją\nUruchom analizę statyczną przed nadaniem nowego tagu wersji.\n\n> Pamiętaj o aktualizacji opisu zmian i sprawdzeniu obu języków.",
            "tasks": [
                {"text": "Uruchom testy flake8 oraz bandit", "done": False},
                {"text": "Sprawdź przełączanie języka PL / EN", "done": False},
                {"text": "Zweryfikuj zapis i odczyt pliku JSON", "done": False},
                {"text": "Zaktualizuj README i numer wersji", "done": False},
            ],
            "updated": now,
        },
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Notatki z refaktoryzacji kodu",
            "category": "code",
            "tags": "python, tkinter, clean-code",
            "body": "### Założenia techniczne\n- Tylko biblioteka standardowa Pythona\n- Używaj `pathlib.Path` dla zgodności między systemami\n- Bezpieczny zapis atomowy przez plik `.tmp`",
            "tasks": [
                {"text": "Usuń nieużywane importy", "done": True},
                {"text": "Dodaj adnotacje typów w funkcjach pomocniczych", "done": False},
                {"text": "Sprawdź obsługę wyjątków (OSError)", "done": False},
            ],
            "updated": now,
        },
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Lista na wyjazd / w teren",
            "category": "trip",
            "tags": "wyjazd, teren, pakowanie",
            "body": "## Podstawowe wyposażenie\nPrzed wyjściem sprawdź trasę, prognozę pogody i godzinę zachodu słońca.",
            "tasks": [
                {"text": "Woda i lekka przekąska", "done": False},
                {"text": "Powerbank i kabel do ładowania", "done": False},
                {"text": "Kurtka przeciwdeszczowa / wiatrówka", "done": False},
                {"text": "Dokumenty, klucze i mapa offline", "done": False},
            ],
            "updated": now,
        },
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Lista zakupów",
            "category": "shopping",
            "tags": "zakupy, tydzień",
            "body": "## Podstawy na tydzień\nProsta lista zakupów offline.",
            "tasks": [
                {"text": "Pieczywo", "done": False},
                {"text": "Mleko / kawa", "done": False},
                {"text": "Warzywa i owoce", "done": False},
            ],
            "updated": now,
        },
        {
            "id": uuid.uuid4().hex[:10],
            "title": "Przykład: Ogólne notatki tygodniowe",
            "category": "general",
            "tags": "notatki, pomysły",
            "body": "## Brudnopis\nMiejsce na szybkie pomysły, linki lub przypomnienia.\n\n---\nKliknij **Podgląd .md**, aby zobaczyć sformatowaną treść.",
            "tasks": [
                {"text": "Przejrzyj zaległe tematy", "done": False},
                {"text": "Zarchiwizuj ukończone notatki", "done": False},
            ],
            "updated": now,
        },
    ]


def _load_notes(lang: str) -> list[dict]:
    path = _notes_file_for_lang(lang)
    if not path.is_file():
        notes = _default_sample_notes(lang)
        _save_notes(notes, lang)
        return notes
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("notes"), list):
            return raw["notes"]
        if isinstance(raw, list):
            return raw
    except (OSError, json.JSONDecodeError):
        pass
    return []


def _save_notes(notes: list[dict], lang: str) -> bool:
    try:
        DATA_NOTES_DIR.mkdir(parents=True, exist_ok=True)
        path = _notes_file_for_lang(lang)
        payload = {"version": 2, "lang": lang, "updated": _now_iso(), "notes": notes}
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return True
    except OSError:
        return False


def _cat_label(cat_id: str, lang: str) -> str:
    idx = 1 if lang == "pl" else 2
    for row in CATEGORIES:
        if row[0] == cat_id:
            return row[idx]
    return CATEGORIES[1][idx]


def _cat_id_from_label(label: str) -> str:
    for row in CATEGORIES:
        if label in (row[1], row[2]):
            return row[0]
    return "general"


def _note_to_markdown(note: dict, lang: str) -> str:
    title = note.get("title", "").strip() or ("Bez tytułu" if lang == "pl" else "Untitled")
    cat = _cat_label(note.get("category", "general"), lang)
    tags = note.get("tags", "").strip()
    updated = note.get("updated", "")
    body = note.get("body", "").rstrip()
    tasks = note.get("tasks", [])

    if lang == "pl":
        lines = [f"# {title}", "", f"- **Kategoria:** {cat}"]
        if tags:
            lines.append(f"- **Tagi:** {tags}")
        if updated:
            lines.append(f"- **Zaktualizowano:** {updated}")
        if body:
            lines.extend(["", body])
        if tasks:
            lines.extend(["", "## Checklista", ""])
            for t in tasks:
                mark = "x" if t.get("done") else " "
                lines.append(f"- [{mark}] {t.get('text', '')}")
    else:
        lines = [f"# {title}", "", f"- **Category:** {cat}"]
        if tags:
            lines.append(f"- **Tags:** {tags}")
        if updated:
            lines.append(f"- **Updated:** {updated}")
        if body:
            lines.extend(["", body])
        if tasks:
            lines.extend(["", "## Checklist", ""])
            for t in tasks:
                mark = "x" if t.get("done") else " "
                lines.append(f"- [{mark}] {t.get('text', '')}")

    return "\n".join(lines) + "\n"


def _parse_markdown_import(content: str, fallback_title: str) -> dict:
    """Prosty parser importu pliku .md do struktury notatki."""
    lines = content.splitlines()
    title = fallback_title
    body_lines: list[str] = []
    tasks: list[dict] = []
    title_taken = False

    task_re = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.*)$")
    for line in lines:
        if not title_taken and line.startswith("# "):
            title = line[2:].strip() or fallback_title
            title_taken = True
            continue
        m = task_re.match(line)
        if m:
            tasks.append({"text": m.group(2).strip(), "done": m.group(1).lower() == "x"})
        else:
            body_lines.append(line)

    return {
        "id": uuid.uuid4().hex[:10],
        "title": title,
        "category": "general",
        "tags": "import, md",
        "body": "\n".join(body_lines).strip(),
        "tasks": tasks,
        "updated": _now_iso(),
    }


TEXTS = {
    "pl": {
        "title": "SAKS Beta — Planer notatek i checklist (Markdown / JSON)",
        "banner": "PLANER NOTATEK I CHECKLIST SAKS BETA",
        "sub": "Osobne bazy PL/EN (JSON), edytor i podgląd Markdown (.md), autozapis i checklisty",
        "left_hdr": "Twoje notatki:",
        "search_lbl": "Szukaj:",
        "filter_lbl": "Kategoria:",
        "clear_btn": "×",
        "new_btn": "+ Nowa",
        "dup_btn": "Duplikuj",
        "del_btn": "Usuń",
        "import_md_btn": "Import .md",
        "no_notes": "Brak notatek w tej kategorii",
        "right_hdr": "Edycja notatki:",
        "title_lbl": "Tytuł:",
        "cat_lbl": "Kategoria:",
        "tags_lbl": "Tagi (po przecinku):",
        "body_lbl": "Treść (Markdown):",
        "mode_edit": "Edycja",
        "mode_preview": "Podgląd .md",
        "tb_list": "Lista",
        "tb_task": "Task",
        "tb_quote": "Cytat",
        "tb_hr": "Linia",
        "tasks_lbl": "Checklista zadań:",
        "add_task_btn": "Dodaj",
        "toggle_task_btn": "Zaznacz / Odznacz",
        "up_btn": "↑",
        "down_btn": "↓",
        "del_task_btn": "Usuń pkt",
        "clear_done_btn": "Usuń ukończone",
        "save_btn": "Zapisz (JSON)",
        "copy_md_btn": "Kopiuj Markdown",
        "email_btn": "Wyślij e-mail",
        "export_md_btn": "Eksport .md",
        "close": "Zamknij",
        "lang_btn": "EN (English)",
        "lang_switched": "Przełączono na bazę PL (notes_planner_pl.json).",
        "new_note_title": "Nowa notatka",
        "saved_ok": "Zapisano w {file}.",
        "autosaved": "Autozapis: {ts} ({file})",
        "save_err": "Błąd zapisu pliku JSON.",
        "copied_md": "Skopiowano notatkę w formacie Markdown do schowka.",
        "email_opened": "Otwarto klienta poczty z gotową notatką.",
        "email_truncated": "Notatka jest długa — skopiowano pełną treść do schowka i otwarto klienta poczty.",
        "email_err": "Nie udało się otworzyć klienta poczty.",
        "exported_md": "Wyeksportowano do: {path}",
        "imported_md": "Zaimportowano z: {path}",
        "export_err": "Nie udało się zapisać pliku Markdown.",
        "import_err": "Nie udało się wczytać pliku Markdown.",
        "deleted_ok": "Usunięto notatkę.",
        "confirm_del": "Czy na pewno usunąć zaznaczoną notatkę?",
        "confirm_del_title": "Usuwanie notatki",
        "progress": "Postęp: {done}/{total}",
        "updated_lbl": "Zmiana: {ts}",
        "dup_suffix": " (kopia)",
        "file_info": "Plik: {path}",
        "empty_cat_hint": "Brak notatek w tej kategorii — kliknij „+ Nowa”, aby dodać.",
    },
    "en": {
        "title": "SAKS Beta — Notes & Checklist Planner (Markdown / JSON)",
        "banner": "SAKS BETA NOTES & CHECKLIST PLANNER",
        "sub": "Separate PL/EN JSON stores, Markdown (.md) editor & preview, autosave & checklists",
        "left_hdr": "Your notes:",
        "search_lbl": "Search:",
        "filter_lbl": "Category:",
        "clear_btn": "×",
        "new_btn": "+ New",
        "dup_btn": "Duplicate",
        "del_btn": "Delete",
        "import_md_btn": "Import .md",
        "no_notes": "No notes in this category",
        "right_hdr": "Edit note:",
        "title_lbl": "Title:",
        "cat_lbl": "Category:",
        "tags_lbl": "Tags (comma-separated):",
        "body_lbl": "Body (Markdown):",
        "mode_edit": "Edit",
        "mode_preview": "Preview .md",
        "tb_list": "List",
        "tb_task": "Task",
        "tb_quote": "Quote",
        "tb_hr": "Rule",
        "tasks_lbl": "Task checklist:",
        "add_task_btn": "Add",
        "toggle_task_btn": "Toggle done",
        "up_btn": "↑",
        "down_btn": "↓",
        "del_task_btn": "Remove item",
        "clear_done_btn": "Clear done",
        "save_btn": "Save (JSON)",
        "copy_md_btn": "Copy Markdown",
        "email_btn": "Send Email",
        "export_md_btn": "Export .md",
        "close": "Close",
        "lang_btn": "PL (Polski)",
        "lang_switched": "Switched to EN database (notes_planner_en.json).",
        "new_note_title": "New note",
        "saved_ok": "Saved to {file}.",
        "autosaved": "Autosaved: {ts} ({file})",
        "save_err": "Failed to save JSON file.",
        "copied_md": "Note copied as Markdown to clipboard.",
        "email_opened": "Opened default email client with the note.",
        "email_truncated": "Note is long — full text copied to clipboard and email client opened.",
        "email_err": "Failed to open email client.",
        "exported_md": "Exported to: {path}",
        "imported_md": "Imported from: {path}",
        "export_err": "Failed to write Markdown file.",
        "import_err": "Failed to read Markdown file.",
        "deleted_ok": "Note deleted.",
        "confirm_del": "Delete the selected note?",
        "confirm_del_title": "Delete note",
        "progress": "Progress: {done}/{total}",
        "updated_lbl": "Updated: {ts}",
        "dup_suffix": " (copy)",
        "file_info": "File: {path}",
        "empty_cat_hint": "No notes in this category — click \"+ New\" to create one.",
    },
}


class NotesPlannerApp:
    """Interfejs graficzny modułu Planer notatek i checklist dla SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"

        self.notes: list[dict] = _load_notes(self.lang)
        self._filtered_notes: list[dict] = []
        self.active_id: str | None = self.notes[0]["id"] if self.notes else None
        self.search_str = ""
        self.filter_cat_id = "all"
        self.preview_mode = False
        self._autosave_job: str | None = None
        self._suppress_autosave = False

        self.root.title(self._t("title"))
        self.root.configure(bg="#f5f1e8")
        self.root.resizable(False, False)
        _fit_and_center(self.root, 1040, 700)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._refresh_notes_list(auto_select_first=True)
        self._load_active_into_editor()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _active_note(self) -> dict | None:
        if not self.active_id:
            return None
        for n in self.notes:
            if n.get("id") == self.active_id:
                return n
        return None

    def _cancel_autosave(self) -> None:
        if self._autosave_job is not None:
            try:
                self.root.after_cancel(self._autosave_job)
            except tk.TclError:
                pass
            self._autosave_job = None

    def _schedule_autosave(self, _event: tk.Event | None = None) -> None:
        if self._suppress_autosave or self.preview_mode or self._active_note() is None:
            return
        self._cancel_autosave()
        try:
            self._autosave_job = self.root.after(1500, self._perform_autosave)
        except tk.TclError:
            self._autosave_job = None

    def _perform_autosave(self) -> None:
        self._autosave_job = None
        note = self._active_note()
        if note is None:
            return
        self._commit_editor_to_active(touch_time=True)
        if _save_notes(self.notes, self.lang):
            self.updated_var.set(self._t("updated_lbl").format(ts=note["updated"]))
            self._refresh_notes_list(auto_select_first=False)
            self.status_var.set(
                self._t("autosaved").format(
                    ts=datetime.now().strftime("%H:%M:%S"),
                    file=_notes_file_for_lang(self.lang).name,
                )
            )

    def _commit_editor_to_active(self, touch_time: bool = True) -> None:
        note = self._active_note()
        if note is None:
            return
        note["title"] = self.title_var.get().strip()
        note["category"] = _cat_id_from_label(self.cat_var.get())
        note["tags"] = self.tags_var.get().strip()
        if not self.preview_mode:
            note["body"] = self.body_text.get("1.0", "end-1c")
        if touch_time:
            note["updated"] = _now_iso()

    def _on_close(self) -> None:
        self._cancel_autosave()
        if self._active_note() is not None:
            self._commit_editor_to_active(touch_time=False)
            _save_notes(self.notes, self.lang)
        self.root.destroy()

    def _toggle_language(self) -> None:
        self._cancel_autosave()
        if self._active_note() is not None:
            self._commit_editor_to_active(touch_time=False)
            _save_notes(self.notes, self.lang)

        self.lang = "en" if self.lang == "pl" else "pl"
        self.notes = _load_notes(self.lang)
        self.search_str = ""
        self.filter_cat_id = "all"
        self.preview_mode = False
        self.active_id = self.notes[0]["id"] if self.notes else None

        for child in self.root.winfo_children():
            child.destroy()

        self.root.title(self._t("title"))
        self._build_ui()
        self._refresh_notes_list(auto_select_first=True)
        self._load_active_into_editor()
        self.status_var.set(self._t("lang_switched"))

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=62, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(
            banner,
            text=self._t("banner"),
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(8, 0))
        tk.Label(
            banner,
            text=self._t("sub"),
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w")

        bottom = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=8)
        bottom.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(
            value=self._t("file_info").format(path=_notes_file_for_lang(self.lang).name)
        )
        tk.Label(
            bottom,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Button(
            bottom,
            text=self._t("close"),
            width=14,
            bg="#e7e0d2",
            command=self._on_close,
        ).pack(side="right")
        tk.Button(
            bottom,
            text=self._t("lang_btn"),
            width=12,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        ).pack(side="right", padx=(0, 8))

        main = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=10)
        main.pack(fill="both", expand=True)

        # Lewy panel — lista i filtrowanie
        left = tk.Frame(
            main,
            bg="#fffdf9",
            width=310,
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=10,
        )
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(
            left,
            text=self._t("left_hdr"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        s_row = tk.Frame(left, bg="#fffdf9")
        s_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            s_row,
            text=self._t("search_lbl"),
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar(value=self.search_str)
        s_ent = tk.Entry(
            s_row,
            textvariable=self.search_var,
            font=("TkDefaultFont", 8),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        s_ent.pack(side="left", fill="x", expand=True)
        s_ent.bind("<KeyRelease>", lambda _e: self._refresh_notes_list(auto_select_first=True))
        tk.Button(
            s_row,
            text=self._t("clear_btn"),
            width=2,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            pady=0,
            command=self._clear_search,
        ).pack(side="right", padx=(4, 0))

        f_row = tk.Frame(left, bg="#fffdf9")
        f_row.pack(fill="x", pady=(0, 6))
        tk.Label(
            f_row,
            text=self._t("filter_lbl"),
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))
        filter_opts = [r[1 if self.lang == "pl" else 2] for r in CATEGORIES]
        self.filter_var = tk.StringVar(value=_cat_label(self.filter_cat_id, self.lang))
        f_menu = tk.OptionMenu(
            f_row, self.filter_var, *filter_opts, command=self._on_filter_change
        )
        f_menu.config(
            bg="#f8fafc",
            font=("TkDefaultFont", 8),
            highlightthickness=1,
            highlightbackground="#d6cfc2",
            relief="flat",
            pady=2,
        )
        f_menu.pack(side="left", fill="x", expand=True)

        list_wrap = tk.Frame(left, bg="#fffdf9")
        list_wrap.pack(fill="both", expand=True, pady=(0, 8))
        l_scroll = tk.Scrollbar(list_wrap, orient="vertical")
        self.notes_list = tk.Listbox(
            list_wrap,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("TkDefaultFont", 9),
            relief="solid",
            bd=1,
            exportselection=False,
            yscrollcommand=l_scroll.set,
        )
        l_scroll.config(command=self.notes_list.yview)
        self.notes_list.pack(side="left", fill="both", expand=True)
        l_scroll.pack(side="right", fill="y")
        self.notes_list.bind("<<ListboxSelect>>", self._on_note_select)

        btn_left = tk.Frame(left, bg="#fffdf9")
        btn_left.pack(fill="x", pady=(0, 4))
        tk.Button(
            btn_left,
            text=self._t("new_btn"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self._new_note,
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(
            btn_left,
            text=self._t("dup_btn"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._duplicate_note,
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))
        tk.Button(
            btn_left,
            text=self._t("del_btn"),
            bg="#fee2e2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._delete_note,
        ).pack(side="right", fill="x", expand=True)

        tk.Button(
            left,
            text=self._t("import_md_btn"),
            bg="#f1f5f9",
            fg="#334155",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._import_markdown,
        ).pack(fill="x")

        # Prawy panel — edytor Markdown i checklista
        right = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        right.pack(side="left", fill="both", expand=True)

        hdr_row = tk.Frame(right, bg="#fffdf9")
        hdr_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            hdr_row,
            text=self._t("right_hdr"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")
        self.updated_var = tk.StringVar(value="")
        tk.Label(
            hdr_row,
            textvariable=self.updated_var,
            bg="#fffdf9",
            fg="#64748b",
            font=("Consolas", 8),
        ).pack(side="right")

        meta_top = tk.Frame(right, bg="#fffdf9")
        meta_top.pack(fill="x", pady=(0, 4))
        tk.Label(
            meta_top,
            text=self._t("title_lbl"),
            width=8,
            anchor="w",
            bg="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left")
        self.title_var = tk.StringVar(value="")
        t_ent = tk.Entry(
            meta_top,
            textvariable=self.title_var,
            font=("TkDefaultFont", 9, "bold"),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        t_ent.pack(side="left", fill="x", expand=True)
        t_ent.bind("<KeyRelease>", self._schedule_autosave)

        meta_bot = tk.Frame(right, bg="#fffdf9")
        meta_bot.pack(fill="x", pady=(0, 6))
        tk.Label(
            meta_bot,
            text=self._t("cat_lbl"),
            width=8,
            anchor="w",
            bg="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left")
        edit_cats = [r[1 if self.lang == "pl" else 2] for r in CATEGORIES[1:]]
        self.cat_var = tk.StringVar(value=edit_cats[0])
        c_menu = tk.OptionMenu(
            meta_bot, self.cat_var, *edit_cats, command=lambda _v: self._schedule_autosave()
        )
        c_menu.config(
            bg="#f8fafc",
            font=("TkDefaultFont", 8),
            highlightthickness=1,
            highlightbackground="#d6cfc2",
            relief="flat",
            pady=2,
            width=16,
        )
        c_menu.pack(side="left", padx=(0, 10))
        tk.Label(
            meta_bot,
            text=self._t("tags_lbl"),
            bg="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))
        self.tags_var = tk.StringVar(value="")
        tags_ent = tk.Entry(
            meta_bot,
            textvariable=self.tags_var,
            font=("TkDefaultFont", 8),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        tags_ent.pack(side="left", fill="x", expand=True)
        tags_ent.bind("<KeyRelease>", self._schedule_autosave)

        # Nagłówek + pasek narzędzi Markdown + przełącznik Podgląd
        md_top = tk.Frame(right, bg="#fffdf9")
        md_top.pack(fill="x", pady=(0, 2))
        tk.Label(
            md_top,
            text=self._t("body_lbl"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left")
        self.preview_btn = tk.Button(
            md_top,
            text=self._t("mode_preview"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 7, "bold"),
            cursor="hand2",
            padx=8,
            command=self._toggle_preview,
        )
        self.preview_btn.pack(side="right")

        tb = tk.Frame(
            right,
            bg="#f1f5f9",
            highlightbackground="#e2dcd0",
            highlightthickness=1,
            padx=3,
            pady=2,
        )
        tb.pack(fill="x", pady=(0, 3))
        tb_items = [
            ("H1", lambda: self._md_line_prefix("# ")),
            ("H2", lambda: self._md_line_prefix("## ")),
            ("H3", lambda: self._md_line_prefix("### ")),
            ("B", lambda: self._md_wrap("**", "**")),
            ("I", lambda: self._md_wrap("*", "*")),
            ("</>", lambda: self._md_wrap("`", "`")),
            (self._t("tb_list"), lambda: self._md_line_prefix("- ")),
            (self._t("tb_task"), lambda: self._md_line_prefix("- [ ] ")),
            (self._t("tb_quote"), lambda: self._md_line_prefix("> ")),
            (self._t("tb_hr"), lambda: self._md_insert("\n---\n")),
        ]
        for label, cmd in tb_items:
            tk.Button(
                tb,
                text=label,
                bg="#ffffff",
                fg="#141e30",
                font=("Consolas", 8, "bold" if label in ("H1", "H2", "H3", "B") else "normal"),
                relief="solid",
                bd=1,
                padx=5,
                pady=0,
                cursor="hand2",
                command=cmd,
            ).pack(side="left", padx=2)

        body_wrap = tk.Frame(right, bg="#fffdf9")
        body_wrap.pack(fill="x", pady=(0, 8))
        b_scroll = tk.Scrollbar(body_wrap, orient="vertical")
        self.body_text = tk.Text(
            body_wrap,
            height=9,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
            relief="solid",
            bd=1,
            wrap="word",
            yscrollcommand=b_scroll.set,
        )
        b_scroll.config(command=self.body_text.yview)
        self.body_text.pack(side="left", fill="x", expand=True)
        b_scroll.pack(side="right", fill="y")
        self.body_text.bind("<KeyRelease>", self._schedule_autosave)

        # Tagi podglądu Markdown
        self.body_text.tag_configure(
            "h1", font=("TkDefaultFont", 13, "bold"), foreground="#141e30", spacing1=4, spacing3=2
        )
        self.body_text.tag_configure(
            "h2", font=("TkDefaultFont", 11, "bold"), foreground="#1a4b8c", spacing1=4, spacing3=2
        )
        self.body_text.tag_configure(
            "h3", font=("TkDefaultFont", 10, "bold"), foreground="#334155", spacing1=3, spacing3=1
        )
        self.body_text.tag_configure(
            "bold", font=("TkDefaultFont", 9, "bold"), foreground="#0f172a"
        )
        self.body_text.tag_configure(
            "italic", font=("TkDefaultFont", 9, "italic"), foreground="#334155"
        )
        self.body_text.tag_configure(
            "code", font=("Consolas", 9), background="#e2e8f0", foreground="#7c2d12"
        )
        self.body_text.tag_configure(
            "quote",
            foreground="#475569",
            lmargin1=14,
            lmargin2=14,
            font=("TkDefaultFont", 9, "italic"),
        )
        self.body_text.tag_configure("rule", foreground="#94a3b8")

        t_hdr = tk.Frame(right, bg="#fffdf9")
        t_hdr.pack(fill="x", pady=(0, 2))
        tk.Label(
            t_hdr,
            text=self._t("tasks_lbl"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left")
        self.progress_var = tk.StringVar(value="")
        tk.Label(
            t_hdr,
            textvariable=self.progress_var,
            bg="#eef2ff",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=6,
        ).pack(side="right")

        add_row = tk.Frame(right, bg="#fffdf9")
        add_row.pack(fill="x", pady=(0, 4))
        self.new_task_var = tk.StringVar(value="")
        nt_ent = tk.Entry(
            add_row,
            textvariable=self.new_task_var,
            font=("TkDefaultFont", 9),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        nt_ent.pack(side="left", fill="x", expand=True, padx=(0, 6))
        nt_ent.bind("<Return>", lambda _e: self._add_task())
        tk.Button(
            add_row,
            text=self._t("add_task_btn"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            width=10,
            command=self._add_task,
        ).pack(side="right")

        task_wrap = tk.Frame(right, bg="#fffdf9")
        task_wrap.pack(fill="both", expand=True, pady=(0, 6))
        tk_scroll = tk.Scrollbar(task_wrap, orient="vertical")
        self.tasks_list = tk.Listbox(
            task_wrap,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 9),
            relief="solid",
            bd=1,
            yscrollcommand=tk_scroll.set,
        )
        tk_scroll.config(command=self.tasks_list.yview)
        self.tasks_list.pack(side="left", fill="both", expand=True)
        tk_scroll.pack(side="right", fill="y")
        self.tasks_list.bind("<Double-Button-1>", lambda _e: self._toggle_selected_task())

        task_btns = tk.Frame(right, bg="#fffdf9")
        task_btns.pack(fill="x", pady=(0, 8))
        tk.Button(
            task_btns,
            text=self._t("toggle_task_btn"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._toggle_selected_task,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            task_btns,
            text=self._t("up_btn"),
            width=3,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=lambda: self._move_task(-1),
        ).pack(side="left", padx=(0, 2))
        tk.Button(
            task_btns,
            text=self._t("down_btn"),
            width=3,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=lambda: self._move_task(1),
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            task_btns,
            text=self._t("del_task_btn"),
            bg="#fee2e2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._delete_selected_task,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            task_btns,
            text=self._t("clear_done_btn"),
            bg="#f1f5f9",
            fg="#475569",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._clear_done_tasks,
        ).pack(side="right")

        action_bar = tk.Frame(right, bg="#fffdf9")
        action_bar.pack(fill="x")
        tk.Button(
            action_bar,
            text=self._t("save_btn"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._save_current,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(
            action_bar,
            text=self._t("copy_md_btn"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._copy_markdown,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(
            action_bar,
            text=self._t("email_btn"),
            bg="#fef3c7",
            fg="#92400e",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._send_email,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(
            action_bar,
            text=self._t("export_md_btn"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            cursor="hand2",
            command=self._export_markdown,
        ).pack(side="right", fill="x", expand=True)

    # --- Pasek narzędzi i podgląd Markdown ---
    def _ensure_edit_mode(self) -> bool:
        if self.preview_mode:
            self._toggle_preview()
        return self._active_note() is not None

    def _md_wrap(self, prefix: str, suffix: str) -> None:
        if not self._ensure_edit_mode():
            return
        try:
            start = self.body_text.index("sel.first")
            end = self.body_text.index("sel.last")
            selected = self.body_text.get(start, end)
            self.body_text.delete(start, end)
            self.body_text.insert(start, f"{prefix}{selected}{suffix}")
        except tk.TclError:
            self.body_text.insert(tk.INSERT, f"{prefix}{suffix}")
        self._schedule_autosave()

    def _md_line_prefix(self, prefix: str) -> None:
        if not self._ensure_edit_mode():
            return
        line_start = self.body_text.index("insert linestart")
        self.body_text.insert(line_start, prefix)
        self._schedule_autosave()

    def _md_insert(self, text: str) -> None:
        if not self._ensure_edit_mode():
            return
        self.body_text.insert(tk.INSERT, text)
        self._schedule_autosave()

    def _toggle_preview(self) -> None:
        note = self._active_note()
        if not self.preview_mode:
            if note is not None:
                note["body"] = self.body_text.get("1.0", "end-1c")
            self.preview_mode = True
            self.preview_btn.configure(text=self._t("mode_edit"), bg="#fef3c7", fg="#92400e")
            self._render_markdown_preview(note.get("body", "") if note else "")
        else:
            self.preview_mode = False
            self.preview_btn.configure(text=self._t("mode_preview"), bg="#e8eef7", fg="#1a4b8c")
            self.body_text.configure(state="normal", bg="#f8fafc", font=("Consolas", 9))
            self.body_text.delete("1.0", tk.END)
            if note is not None:
                self.body_text.insert("1.0", note.get("body", ""))

    def _render_markdown_preview(self, md_text: str) -> None:
        t = self.body_text
        t.configure(state="normal", bg="#ffffff", font=("TkDefaultFont", 9))
        t.delete("1.0", tk.END)
        for line in md_text.splitlines():
            if line.startswith("### "):
                t.insert(tk.END, line[4:] + "\n", "h3")
            elif line.startswith("## "):
                t.insert(tk.END, line[3:] + "\n", "h2")
            elif line.startswith("# "):
                t.insert(tk.END, line[2:] + "\n", "h1")
            elif line.strip() == "---":
                t.insert(tk.END, "─" * 48 + "\n", "rule")
            elif line.startswith("> "):
                t.insert(tk.END, line[2:] + "\n", "quote")
            elif line.startswith("- [x] ") or line.startswith("- [X] "):
                self._insert_inline_md(f"☑ {line[6:]}\n")
            elif line.startswith("- [ ] "):
                self._insert_inline_md(f"☐ {line[6:]}\n")
            elif line.startswith("- "):
                self._insert_inline_md(f"• {line[2:]}\n")
            else:
                self._insert_inline_md(line + "\n")
        t.configure(state="disabled")

    def _insert_inline_md(self, text: str) -> None:
        pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                self.body_text.insert(tk.END, text[pos : m.start()])
            tok = m.group(0)
            if tok.startswith("**") and tok.endswith("**"):
                self.body_text.insert(tk.END, tok[2:-2], "bold")
            elif tok.startswith("`") and tok.endswith("`"):
                self.body_text.insert(tk.END, tok[1:-1], "code")
            elif tok.startswith("*") and tok.endswith("*"):
                self.body_text.insert(tk.END, tok[1:-1], "italic")
            pos = m.end()
        if pos < len(text):
            self.body_text.insert(tk.END, text[pos:])

    # --- Filtrowanie i zarządzanie listą notatek ---
    def _clear_search(self) -> None:
        self.search_var.set("")
        self._refresh_notes_list(auto_select_first=True)

    def _on_filter_change(self, selected_label: str) -> None:
        self._cancel_autosave()
        if self._active_note() is not None:
            self._commit_editor_to_active(touch_time=False)
            _save_notes(self.notes, self.lang)
        self.filter_cat_id = _cat_id_from_label(selected_label)
        self._refresh_notes_list(auto_select_first=True)
        self._load_active_into_editor()

    def _refresh_notes_list(self, auto_select_first: bool = False) -> None:
        query = self.search_var.get().strip().lower()
        self.notes_list.delete(0, tk.END)
        filtered: list[dict] = []

        for n in self.notes:
            if self.filter_cat_id != "all" and n.get("category") != self.filter_cat_id:
                continue
            tasks_txt = " ".join(t.get("text", "") for t in n.get("tasks", []))
            hay = f"{n.get('title', '')} {n.get('tags', '')} {n.get('body', '')} {tasks_txt}".lower()
            if query and query not in hay:
                continue
            filtered.append(n)

        self._filtered_notes = filtered
        if not filtered:
            self.notes_list.insert(tk.END, self._t("no_notes"))
            if auto_select_first:
                self.active_id = None
            return

        if auto_select_first and not any(n.get("id") == self.active_id for n in filtered):
            self.active_id = filtered[0]["id"]

        sel_idx: int | None = None
        for idx, n in enumerate(filtered):
            tasks = n.get("tasks", [])
            done = sum(1 for t in tasks if t.get("done"))
            badge = f" [{done}/{len(tasks)}]" if tasks else ""
            title = n.get("title", "").strip() or self._t("new_note_title")
            self.notes_list.insert(tk.END, f"{title}{badge}")
            if n.get("id") == self.active_id:
                sel_idx = idx

        if sel_idx is not None:
            self.notes_list.selection_set(sel_idx)
            self.notes_list.see(sel_idx)

    def _load_active_into_editor(self) -> None:
        self._suppress_autosave = True
        try:
            note = self._active_note()
            if self.preview_mode:
                self.preview_mode = False
                self.preview_btn.configure(text=self._t("mode_preview"), bg="#e8eef7", fg="#1a4b8c")

            self.body_text.configure(state="normal", bg="#f8fafc", font=("Consolas", 9))
            self.body_text.delete("1.0", tk.END)

            if note is None:
                self.title_var.set("")
                self.tags_var.set("")
                default_cat = self.filter_cat_id if self.filter_cat_id != "all" else "general"
                self.cat_var.set(_cat_label(default_cat, self.lang))
                self.tasks_list.delete(0, tk.END)
                self.progress_var.set("")
                self.updated_var.set("")
                if not self._filtered_notes:
                    self.status_var.set(self._t("empty_cat_hint"))
                return

            self.title_var.set(note.get("title", ""))
            self.cat_var.set(_cat_label(note.get("category", "general"), self.lang))
            self.tags_var.set(note.get("tags", ""))
            self.body_text.insert("1.0", note.get("body", ""))
            ts = note.get("updated", "")
            self.updated_var.set(self._t("updated_lbl").format(ts=ts) if ts else "")
            self._refresh_tasks_list()
        finally:
            self._suppress_autosave = False

    def _refresh_tasks_list(self, keep_idx: int | None = None) -> None:
        self.tasks_list.delete(0, tk.END)
        note = self._active_note()
        if note is None:
            self.progress_var.set("")
            return
        tasks = note.get("tasks", [])
        done = 0
        for t in tasks:
            is_done = bool(t.get("done"))
            if is_done:
                done += 1
            mark = "[x]" if is_done else "[ ]"
            self.tasks_list.insert(tk.END, f"{mark} {t.get('text', '')}")
        self.progress_var.set(self._t("progress").format(done=done, total=len(tasks)))
        if keep_idx is not None and 0 <= keep_idx < len(tasks):
            self.tasks_list.selection_set(keep_idx)
            self.tasks_list.see(keep_idx)

    def _on_note_select(self, _event: tk.Event) -> None:
        sel = self.notes_list.curselection()
        if not sel or not self._filtered_notes:
            return
        idx = sel[0]
        if idx >= len(self._filtered_notes):
            return
        chosen = self._filtered_notes[idx]
        if chosen.get("id") == self.active_id:
            return
        self._cancel_autosave()
        self._commit_editor_to_active(touch_time=False)
        _save_notes(self.notes, self.lang)
        self.active_id = chosen["id"]
        self._load_active_into_editor()

    def _new_note(self) -> None:
        self._cancel_autosave()
        self._commit_editor_to_active(touch_time=False)
        cat = self.filter_cat_id if self.filter_cat_id != "all" else "general"
        new_n = {
            "id": uuid.uuid4().hex[:10],
            "title": self._t("new_note_title"),
            "category": cat,
            "tags": "",
            "body": "",
            "tasks": [],
            "updated": _now_iso(),
        }
        self.notes.insert(0, new_n)
        self.active_id = new_n["id"]
        _save_notes(self.notes, self.lang)
        self._refresh_notes_list(auto_select_first=False)
        self._load_active_into_editor()
        self.status_var.set(self._t("saved_ok").format(file=_notes_file_for_lang(self.lang).name))

    def _duplicate_note(self) -> None:
        note = self._active_note()
        if note is None:
            return
        self._cancel_autosave()
        self._commit_editor_to_active(touch_time=False)
        dup = {
            "id": uuid.uuid4().hex[:10],
            "title": f"{note.get('title', '').strip()}{self._t('dup_suffix')}",
            "category": note.get("category", "general"),
            "tags": note.get("tags", ""),
            "body": note.get("body", ""),
            "tasks": [
                {"text": t.get("text", ""), "done": bool(t.get("done"))}
                for t in note.get("tasks", [])
            ],
            "updated": _now_iso(),
        }
        self.notes.insert(0, dup)
        self.active_id = dup["id"]
        _save_notes(self.notes, self.lang)
        self._refresh_notes_list(auto_select_first=False)
        self._load_active_into_editor()
        self.status_var.set(self._t("saved_ok").format(file=_notes_file_for_lang(self.lang).name))

    def _delete_note(self) -> None:
        note = self._active_note()
        if note is None:
            return
        if not messagebox.askyesno(self._t("confirm_del_title"), self._t("confirm_del")):
            return
        self._cancel_autosave()
        self.notes = [n for n in self.notes if n.get("id") != note["id"]]
        self.active_id = None
        _save_notes(self.notes, self.lang)
        self._refresh_notes_list(auto_select_first=True)
        self._load_active_into_editor()
        self.status_var.set(self._t("deleted_ok"))

    def _add_task(self) -> None:
        note = self._active_note()
        if note is None:
            self._new_note()
            note = self._active_note()
            if note is None:
                return
        text = self.new_task_var.get().strip()
        if not text:
            return
        note.setdefault("tasks", []).append({"text": text, "done": False})
        note["updated"] = _now_iso()
        self.new_task_var.set("")
        _save_notes(self.notes, self.lang)
        self._refresh_tasks_list(keep_idx=len(note["tasks"]) - 1)
        self._refresh_notes_list(auto_select_first=False)
        self.updated_var.set(self._t("updated_lbl").format(ts=note["updated"]))

    def _toggle_selected_task(self) -> None:
        note = self._active_note()
        sel = self.tasks_list.curselection()
        if note is None or not sel:
            return
        idx = sel[0]
        tasks = note.get("tasks", [])
        if 0 <= idx < len(tasks):
            tasks[idx]["done"] = not bool(tasks[idx].get("done"))
            note["updated"] = _now_iso()
            _save_notes(self.notes, self.lang)
            self._refresh_tasks_list(keep_idx=idx)
            self._refresh_notes_list(auto_select_first=False)

    def _move_task(self, delta: int) -> None:
        note = self._active_note()
        sel = self.tasks_list.curselection()
        if note is None or not sel:
            return
        idx = sel[0]
        new_idx = idx + delta
        tasks = note.get("tasks", [])
        if 0 <= new_idx < len(tasks):
            tasks[idx], tasks[new_idx] = tasks[new_idx], tasks[idx]
            note["updated"] = _now_iso()
            _save_notes(self.notes, self.lang)
            self._refresh_tasks_list(keep_idx=new_idx)

    def _delete_selected_task(self) -> None:
        note = self._active_note()
        sel = self.tasks_list.curselection()
        if note is None or not sel:
            return
        idx = sel[0]
        tasks = note.get("tasks", [])
        if 0 <= idx < len(tasks):
            tasks.pop(idx)
            note["updated"] = _now_iso()
            _save_notes(self.notes, self.lang)
            next_idx = min(idx, len(tasks) - 1) if tasks else None
            self._refresh_tasks_list(keep_idx=next_idx)
            self._refresh_notes_list(auto_select_first=False)

    def _clear_done_tasks(self) -> None:
        note = self._active_note()
        if note is None:
            return
        note["tasks"] = [t for t in note.get("tasks", []) if not t.get("done")]
        note["updated"] = _now_iso()
        _save_notes(self.notes, self.lang)
        self._refresh_tasks_list()
        self._refresh_notes_list(auto_select_first=False)

    def _save_current(self) -> None:
        self._cancel_autosave()
        if self._active_note() is None:
            return
        self._commit_editor_to_active(touch_time=True)
        fname = _notes_file_for_lang(self.lang).name
        if _save_notes(self.notes, self.lang):
            note = self._active_note()
            if note is not None:
                self.updated_var.set(self._t("updated_lbl").format(ts=note["updated"]))
            self._refresh_notes_list(auto_select_first=False)
            self.status_var.set(self._t("saved_ok").format(file=fname))
        else:
            self.status_var.set(self._t("save_err"))

    def _copy_markdown(self) -> None:
        note = self._active_note()
        if note is None:
            return
        self._commit_editor_to_active(touch_time=False)
        md = _note_to_markdown(note, self.lang)
        self.root.clipboard_clear()
        self.root.clipboard_append(md)
        self.root.update()
        self.status_var.set(self._t("copied_md"))

    def _send_email(self) -> None:
        note = self._active_note()
        if note is None:
            return
        self._commit_editor_to_active(touch_time=False)
        subject = note.get("title", "").strip() or self._t("new_note_title")
        md_body = _note_to_markdown(note, self.lang)

        # Limity długości URL mailto w systemach operacyjnych (szczególnie Windows)
        max_len = 1800
        truncated = len(md_body) > max_len
        if truncated:
            self.root.clipboard_clear()
            self.root.clipboard_append(md_body)
            self.root.update()
            note_hint = (
                "\n\n[...treść skrócona — pełną notatkę skopiowano do schowka, wklej ją Ctrl+V]"
                if self.lang == "pl"
                else "\n\n[...truncated — full note copied to clipboard, paste with Ctrl+V]"
            )
            body_param = md_body[:max_len] + note_hint
        else:
            body_param = md_body

        mailto_url = f"mailto:?subject={quote(subject)}&body={quote(body_param)}"
        try:
            webbrowser.open(mailto_url)
            self.status_var.set(
                self._t("email_truncated") if truncated else self._t("email_opened")
            )
        except Exception:
            self.status_var.set(self._t("email_err"))

    def _export_markdown(self) -> None:
        note = self._active_note()
        if note is None:
            return
        self._commit_editor_to_active(touch_time=False)
        safe_name = (
            "".join(
                ch if ch.isalnum() or ch in ("-", "_", " ") else "_"
                for ch in (note.get("title", "").strip() or "note")
            )
            .strip()
            .replace(" ", "_")
        )
        path = filedialog.asksaveasfilename(
            defaultextension=".md",
            initialfile=f"{safe_name}.md",
            filetypes=[("Markdown", "*.md"), ("Text", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            Path(path).write_text(_note_to_markdown(note, self.lang), encoding="utf-8")
            self.status_var.set(self._t("exported_md").format(path=Path(path).name))
        except OSError:
            self.status_var.set(self._t("export_err"))

    def _import_markdown(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Markdown", "*.md"), ("Text", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            p = Path(path)
            content = p.read_text(encoding="utf-8")
            new_n = _parse_markdown_import(content, p.stem)
            if self.filter_cat_id != "all":
                new_n["category"] = self.filter_cat_id
            self.notes.insert(0, new_n)
            self.active_id = new_n["id"]
            _save_notes(self.notes, self.lang)
            self._refresh_notes_list(auto_select_first=False)
            self._load_active_into_editor()
            self.status_var.set(self._t("imported_md").format(path=p.name))
        except OSError:
            self.status_var.set(self._t("import_err"))


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno(
            "SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent))  # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta", "Nie znaleziono login.py / Could not find login.py."
                )
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    NotesPlannerApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()