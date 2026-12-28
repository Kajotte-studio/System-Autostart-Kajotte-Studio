#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł analizy wydatków i budżetu
Expenses & Budget Analytics Module (PL / EN)
Lokalizacja / Location: calc/expenses.py
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import uuid

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _saks_root = Path(__file__).resolve().parent.parent
        _login = _saks_root / "login.py"
        if not _login.exists():
            _login = Path(__file__).resolve().parent / "login.py"

        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

MODULE_DIR = Path(__file__).resolve().parent
ROOT_DIR = MODULE_DIR.parent
DATA_DIR = ROOT_DIR / "data"
EXPENSES_JSON_PATH = DATA_DIR / "expenses.json"

DEFAULT_GROUPS_PL = ("Kot", "Rachunki", "Jedzenie", "Dom", "Transport", "Zdrowie")
DEFAULT_GROUPS_EN = ("Cat", "Bills", "Food", "Home", "Transport", "Health")

MONTH_NAMES_SHORT_PL = (
    "Sty", "Lut", "Mar", "Kwi", "Maj", "Cze",
    "Lip", "Sie", "Wrz", "Paź", "Lis", "Gru",
)
MONTH_NAMES_SHORT_EN = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)

GROUP_PALETTE = (
    "#1a4b8c",
    "#b45309",
    "#2b5b44",
    "#0369a1",
    "#991b1b",
    "#6d28d9",
    "#0f766e",
    "#c2410c",
    "#4338ca",
    "#15803d",
)

TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "win_title": "SAKS Beta — Wydatki i analiza budżetu",
        "banner_title": "MODUŁ WYDATKÓW KAJOTTE STUDIO",
        "banner_subtitle": "Rejestr wydatków, grupy tematyczne (np. Kot, Rachunki), statystyki i wykresy JSON",
        "badge_status": "WYDATKI • ANALIZA, GRUPY I WYKRESY",
        "kpi_total": "SUMA W OKRESIE",
        "kpi_avg": "ŚREDNIA W OKRESIE",
        "kpi_group": "WYBRANA GRUPA",
        "kpi_leader": "NAJWIĘKSZA GRUPA",
        "entries_unit": "wpisów",
        "entry_unit_one": "wpis",
        "avg_per_day": "dziennie",
        "avg_per_month": "miesięcznie",
        "share_of_total": "całości okresu",
        "no_data_short": "Brak danych",
        "add_heading": "Nowy wydatek",
        "quick_groups": "Szybki wybór:",
        "group_label": "Grupa:",
        "amount_label": "Kwota:",
        "date_label": "Data:",
        "today_btn": "Dziś",
        "note_label": "Opis:",
        "note_hint": "np. Karma mokra, Prąd, Chleb...",
        "add_btn": "+ Dodaj wydatek",
        "filter_heading": "Okres analizy i filtry",
        "mode_month": "Miesiąc",
        "mode_year": "Rok",
        "mode_range": "Zakres",
        "mode_all": "Całość",
        "from_label": "Od:",
        "to_label": "Do:",
        "apply_btn": "Zastosuj",
        "all_groups_opt": "Wszystkie grupy",
        "filter_group_label": "Grupa:",
        "search_label": "Szukaj:",
        "history_heading": "Historia wpisów",
        "col_date": "Data",
        "col_group": "Grupa",
        "col_note": "Opis",
        "col_amount": "Kwota",
        "delete_btn": "Usuń zaznaczony",
        "export_csv_btn": "Eksport CSV",
        "sample_btn": "Dane przykładowe",
        "chart_heading": "Wizualizacja i rozkład wydatków",
        "chart_timeline": "Słupki w czasie",
        "chart_groups": "Udział grup (%)",
        "chart_cumulative": "Trend narastający",
        "chart_empty": "Brak wpisów w wybranym okresie.\nDodaj wydatek po lewej stronie lub wczytaj dane przykładowe.",
        "chart_total_center": "ŁĄCZNIE",
        "chart_avg_line": "Średnia",
        "close_btn": "Zamknij",
        "err_group": "Podaj nazwę grupy wydatku (np. Kot, Rachunki).",
        "err_amount": "Podaj poprawną kwotę większą od 0 (np. 45.50).",
        "err_date": "Podaj poprawną datę w formacie RRRR-MM-DD.",
        "status_ready": "Gotowy • Plik danych",
        "status_added": "Zapisano wydatek",
        "status_deleted": "Usunięto wybrany wpis.",
        "status_no_sel": "Zaznacz wpis na liście, aby go usunąć.",
        "status_exported": "Wyeksportowano CSV",
        "status_samples": "Dodano przykładowe wpisy (Kot, Rachunki, Jedzenie, Dom).",
        "confirm_delete": "Czy na pewno usunąć zaznaczony wydatek?",
        "confirm_samples": "Dodać zestaw przykładowych wydatków z ostatnich miesięcy do pliku JSON?",
    },
    "en": {
        "win_title": "SAKS Beta — Expenses & Budget Analytics",
        "banner_title": "KAJOTTE STUDIO EXPENSES MODULE",
        "banner_subtitle": "Expense tracker, topic groups (e.g., Cat, Bills), statistics, and JSON charts",
        "badge_status": "EXPENSES • ANALYTICS, GROUPS & CHARTS",
        "kpi_total": "PERIOD TOTAL",
        "kpi_avg": "PERIOD AVERAGE",
        "kpi_group": "SELECTED GROUP",
        "kpi_leader": "TOP GROUP",
        "entries_unit": "entries",
        "entry_unit_one": "entry",
        "avg_per_day": "per day",
        "avg_per_month": "per month",
        "share_of_total": "of period total",
        "no_data_short": "No data",
        "add_heading": "New Expense",
        "quick_groups": "Quick select:",
        "group_label": "Group:",
        "amount_label": "Amount:",
        "date_label": "Date:",
        "today_btn": "Today",
        "note_label": "Note:",
        "note_hint": "e.g., Wet food, Electricity, Bread...",
        "add_btn": "+ Add Expense",
        "filter_heading": "Analysis Period & Filters",
        "mode_month": "Month",
        "mode_year": "Year",
        "mode_range": "Range",
        "mode_all": "All Time",
        "from_label": "From:",
        "to_label": "To:",
        "apply_btn": "Apply",
        "all_groups_opt": "All groups",
        "filter_group_label": "Group:",
        "search_label": "Search:",
        "history_heading": "Entry History",
        "col_date": "Date",
        "col_group": "Group",
        "col_note": "Note",
        "col_amount": "Amount",
        "delete_btn": "Delete Selected",
        "export_csv_btn": "Export CSV",
        "sample_btn": "Sample Data",
        "chart_heading": "Expense Visualization & Breakdown",
        "chart_timeline": "Bars Over Time",
        "chart_groups": "Group Share (%)",
        "chart_cumulative": "Cumulative Trend",
        "chart_empty": "No entries in the selected period.\nAdd an expense on the left or load sample data.",
        "chart_total_center": "TOTAL",
        "chart_avg_line": "Average",
        "close_btn": "Close",
        "err_group": "Enter an expense group name (e.g., Cat, Bills).",
        "err_amount": "Enter a valid amount greater than 0 (e.g., 45.50).",
        "err_date": "Enter a valid date in YYYY-MM-DD format.",
        "status_ready": "Ready • Data file",
        "status_added": "Saved expense",
        "status_deleted": "Deleted selected entry.",
        "status_no_sel": "Select an entry in the list to delete it.",
        "status_exported": "Exported CSV",
        "status_samples": "Added sample entries (Cat, Bills, Food, Home).",
        "confirm_delete": "Are you sure you want to delete the selected expense?",
        "confirm_samples": "Add sample expenses from recent months to your JSON file?",
    },
}


@dataclass(frozen=True)
class ExpenseEntry:
    entry_id: str
    entry_date: date
    group: str
    group_key: str
    amount: Decimal
    note: str


def _detect_lang() -> str:
    for idx, arg in enumerate(sys.argv[1:], start=1):
        if arg == "--lang" and idx < len(sys.argv) - 1:
            val = sys.argv[idx + 1].strip().lower()
            if val.startswith("en"):
                return "en"
            if val.startswith("pl"):
                return "pl"
        elif arg.startswith("--lang="):
            val = arg.split("=", 1)[1].strip().lower()
            if val.startswith("en"):
                return "en"
            if val.startswith("pl"):
                return "pl"
    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


def _normalize_group_key(raw: str) -> str:
    return " ".join(raw.strip().lower().split())


def _canonical_group_label(raw: str) -> str:
    cleaned = " ".join(raw.strip().split())
    if not cleaned:
        return ""
    return cleaned[0].upper() + cleaned[1:]


def _group_color(group_key: str) -> str:
    acc = 0
    for idx, ch in enumerate(group_key):
        acc = (acc * 31 + ord(ch) + idx) % 1000003
    return GROUP_PALETTE[acc % len(GROUP_PALETTE)]


def _parse_amount(raw: str) -> Decimal:
    cleaned = raw.strip().replace(",", ".").replace(" ", "")
    if not cleaned:
        raise InvalidOperation("Empty amount")
    value = Decimal(cleaned)
    if not value.is_finite() or value <= Decimal("0"):
        raise InvalidOperation("Amount must be > 0")
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _format_money(amount: Decimal, lang: str, currency: str = "PLN") -> str:
    q = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    abs_val = abs(q)
    whole, frac = f"{abs_val:.2f}".split(".")
    if lang == "pl":
        grouped = f"{int(whole):,}".replace(",", " ")
        return f"{sign}{grouped},{frac} {currency}"
    grouped = f"{int(whole):,}"
    return f"{sign}{grouped}.{frac} {currency}"


def _load_expenses(json_path: Path) -> tuple[str, list[ExpenseEntry]]:
    if not json_path.is_file():
        return "PLN", []
    try:
        raw_data = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "PLN", []

    if not isinstance(raw_data, dict):
        return "PLN", []

    currency = str(raw_data.get("currency") or "PLN").strip() or "PLN"
    raw_entries = raw_data.get("entries", [])
    if not isinstance(raw_entries, list):
        return currency, []

    entries: list[ExpenseEntry] = []
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        try:
            d = date.fromisoformat(str(item["date"]))
            grp_raw = str(item.get("group") or item.get("item") or "").strip()
            if not grp_raw:
                continue
            grp_label = _canonical_group_label(grp_raw)
            grp_key = _normalize_group_key(grp_label)
            amt = Decimal(str(item["amount"])).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if amt <= Decimal("0"):
                continue
            entries.append(
                ExpenseEntry(
                    entry_id=str(item.get("id") or uuid.uuid4().hex[:10]),
                    entry_date=d,
                    group=grp_label,
                    group_key=grp_key,
                    amount=amt,
                    note=str(item.get("note", "")).strip(),
                )
            )
        except (KeyError, ValueError, InvalidOperation):
            continue

    entries.sort(key=lambda e: (e.entry_date, e.entry_id), reverse=True)
    return currency, entries


def _save_expenses(
    json_path: Path, entries: list[ExpenseEntry], currency: str = "PLN"
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    sorted_entries = sorted(
        entries, key=lambda e: (e.entry_date, e.entry_id), reverse=True
    )
    payload = {
        "schema_version": 1,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "currency": currency,
        "entries": [
            {
                "id": e.entry_id,
                "date": e.entry_date.isoformat(),
                "group": e.group,
                "group_key": e.group_key,
                "amount": float(e.amount),
                "note": e.note,
            }
            for e in sorted_entries
        ],
    }
    tmp_path = json_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    tmp_path.replace(json_path)


def _center_window(win: tk.Tk | tk.Toplevel, width: int, height: int) -> None:
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start_d = date(year, month, 1)
    if month == 12:
        end_d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_d = date(year, month + 1, 1) - timedelta(days=1)
    return start_d, end_d


def _open_expenses_window(
    parent: tk.Misc | None = None,
    lang: str = "pl",
) -> tk.Tk | tk.Toplevel:
    state: dict[str, object] = {
        "lang": "en" if lang.strip().lower().startswith("en") else "pl",
        "currency": "PLN",
        "entries": [],
        "filtered_all_groups": [],
        "filtered_view": [],
        "period_mode": "month",  # month | year | range | all
        "sel_year": date.today().year,
        "sel_month": date.today().month,
        "chart_mode": "timeline",  # timeline | groups | cumulative
        "anim_phase": 0.0,
        "anim_chars": 0,
        "anim_running": True,
        "hover_regions": [],
    }

    currency_loaded, entries_loaded = _load_expenses(EXPENSES_JSON_PATH)
    state["currency"] = currency_loaded
    state["entries"] = entries_loaded

    win: tk.Tk | tk.Toplevel = tk.Tk() if parent is None else tk.Toplevel(parent)
    if isinstance(win, tk.Toplevel) and parent is not None:
        win.transient(parent)

    width, height = 960, 740
    win.minsize(900, 690)
    win.configure(bg="#f5f1e8")
    _center_window(win, width, height)

    def t(key: str) -> str:
        cur_lang = str(state["lang"])
        return TEXTS[cur_lang].get(key, key)

    win.title(t("win_title"))

    def stop_and_close() -> None:
        state["anim_running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_and_close)

    # ==========================================================================
    # GÓRNY BANER Z ANIMOWANYM EMBLEMATEM I TELEMETRIĄ WYKRESU
    # ==========================================================================
    hero_height = 114
    hero_canvas = tk.Canvas(
        win,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    hero_canvas.pack(side="top", fill="x")

    hero_gold_line = hero_canvas.create_line(
        0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2
    )

    # Lewy pierścień orbitalny z ikoną słupków i monety
    cx, cy = 74, 57
    pulse_ring = hero_canvas.create_oval(
        cx - 40, cy - 40, cx + 40, cy + 40, outline="#2b4c7e", width=2
    )
    arc_outer = hero_canvas.create_arc(
        cx - 34, cy - 34, cx + 34, cy + 34,
        start=0, extent=115, style=tk.ARC, outline="#38bdf8", width=2.5,
    )
    arc_inner = hero_canvas.create_arc(
        cx - 28, cy - 28, cx + 28, cy + 28,
        start=180, extent=105, style=tk.ARC, outline="#f4a261", width=2,
    )
    hero_canvas.create_oval(
        cx - 22, cy - 22, cx + 22, cy + 22,
        fill="#1e2f4d", outline="#60a5fa", width=1.5,
    )
    # Mini słupki wewnątrz odznaki
    hero_canvas.create_rectangle(cx - 11, cy + 1, cx - 6, cy + 10, fill="#38bdf8", outline="")
    hero_canvas.create_rectangle(cx - 3, cy - 6, cx + 2, cy + 10, fill="#fbbf24", outline="")
    hero_canvas.create_rectangle(cx + 5, cy - 11, cx + 10, cy + 10, fill="#22c55e", outline="")

    banner_title_id = hero_canvas.create_text(
        138, 26, text=t("banner_title"), anchor="w",
        fill="#f8fafc", font=("TkDefaultFont", 13, "bold"),
    )
    banner_sub_id = hero_canvas.create_text(
        138, 52, text="", anchor="w",
        fill="#cbd5e1", font=("TkDefaultFont", 9),
    )
    status_dot = hero_canvas.create_oval(138, 80, 146, 88, fill="#22c55e", outline="")
    badge_status_id = hero_canvas.create_text(
        154, 84, text=t("badge_status"), anchor="w",
        fill="#86efac", font=("Consolas", 8, "bold"),
    )

    # Animowane słupki po prawej stronie banera
    hero_bars: list[tuple[int, int, float]] = []
    for idx in range(7):
        bx = 680 + idx * 22
        bar_id = hero_canvas.create_rectangle(
            bx, 60, bx + 13, 94,
            fill="#2b4c7e" if idx % 2 == 0 else "#38bdf8",
            outline="",
        )
        hero_bars.append((bar_id, bx, idx * 0.7))

    lang_toggle_btn = tk.Button(
        hero_canvas,
        text="PL / EN",
        bg="#1e2f4d",
        fg="#f8fafc",
        activebackground="#2b4c7e",
        activeforeground="#ffffff",
        relief="solid",
        bd=1,
        cursor="hand2",
        font=("Consolas", 8, "bold"),
        padx=8,
        pady=2,
    )
    lang_btn_win = hero_canvas.create_window(width - 20, 24, window=lang_toggle_btn, anchor="ne")

    def _on_hero_resize(event: tk.Event) -> None:
        w = max(600, event.width)
        hero_canvas.coords(hero_gold_line, 0, hero_height - 2, w, hero_height - 2)
        hero_canvas.coords(lang_btn_win, w - 18, 20)
        base_x = w - 255
        for i, (b_id, _old_x, phase_off) in enumerate(hero_bars):
            nx = base_x + i * 21
            hero_bars[i] = (b_id, nx, phase_off)

    hero_canvas.bind("<Configure>", _on_hero_resize)

    # ==========================================================================
    # GŁÓWNY KONTENER I DOLNY PASEK STATUSU
    # ==========================================================================
    main_body = tk.Frame(win, bg="#f5f1e8", padx=16, pady=10)
    main_body.pack(fill="both", expand=True)

    bottom_bar = tk.Frame(main_body, bg="#f5f1e8")
    bottom_bar.pack(side="bottom", fill="x", pady=(8, 0))

    status_var = tk.StringVar(value=f"{t('status_ready')}: data/{EXPENSES_JSON_PATH.name}")
    status_lbl = tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    )
    status_lbl.pack(side="left", fill="x", expand=True)

    close_btn = tk.Button(
        bottom_bar,
        text=t("close_btn"),
        width=16,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_and_close,
    )
    close_btn.pack(side="right")

    # ==========================================================================
    # PASEK 4 KART KPI (PODSUMOWANIE OKRESU I GRUPY)
    # ==========================================================================
    kpi_row = tk.Frame(main_body, bg="#f5f1e8")
    kpi_row.pack(side="top", fill="x", pady=(0, 8))
    for col_idx in range(4):
        kpi_row.columnconfigure(col_idx, weight=1, uniform="kpi")

    def _make_kpi_card(
        col: int, accent_color: str
    ) -> tuple[tk.Label, tk.StringVar, tk.StringVar]:
        outer = tk.Frame(
            kpi_row,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
        )
        pad_r = 0 if col == 3 else 7
        outer.grid(row=0, column=col, sticky="nsew", padx=(0, pad_r))

        tk.Frame(outer, bg=accent_color, width=4).pack(side="left", fill="y")
        inner = tk.Frame(outer, bg="#fffdf9", padx=10, pady=6)
        inner.pack(side="left", fill="both", expand=True)

        title_lbl = tk.Label(
            inner,
            text="",
            bg="#fffdf9",
            fg="#64748b",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        title_lbl.pack(fill="x")

        val_var = tk.StringVar(value="0,00 PLN")
        tk.Label(
            inner,
            textvariable=val_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 13, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(1, 0))

        sub_var = tk.StringVar(value="")
        tk.Label(
            inner,
            textvariable=sub_var,
            bg="#fffdf9",
            fg="#1a4b8c",
            font=("TkDefaultFont", 8),
            anchor="w",
        ).pack(fill="x")

        return title_lbl, val_var, sub_var

    kpi1_lbl, kpi1_val, kpi1_sub = _make_kpi_card(0, "#141e30")
    kpi2_lbl, kpi2_val, kpi2_sub = _make_kpi_card(1, "#1a4b8c")
    kpi3_lbl, kpi3_val, kpi3_sub = _make_kpi_card(2, "#b45309")
    kpi4_lbl, kpi4_val, kpi4_sub = _make_kpi_card(3, "#2b5b44")

    # ==========================================================================
    # DWIE KOLUMNY: LEWA (DODAWANIE + FILTRY + TABELA) | PRAWA (WYKRESY CANVAS)
    # ==========================================================================
    workspace = tk.Frame(main_body, bg="#f5f1e8")
    workspace.pack(side="top", fill="both", expand=True)

    left_col = tk.Frame(workspace, bg="#f5f1e8", width=410)
    left_col.pack(side="left", fill="both", padx=(0, 9))
    left_col.pack_propagate(False)

    right_col = tk.Frame(
        workspace,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=8,
    )
    right_col.pack(side="right", fill="both", expand=True)

    # --------------------------------------------------------------------------
    # LEWA KARTA 1: DODAWANIE WYDATKU (GRUPA NP. KOT / RACHUNKI + OPIS)
    # --------------------------------------------------------------------------
    add_card = tk.Frame(
        left_col,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=11,
        pady=8,
    )
    add_card.pack(side="top", fill="x", pady=(0, 7))

    add_head_lbl = tk.Label(
        add_card,
        text=t("add_heading"),
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    )
    add_head_lbl.pack(fill="x", pady=(0, 4))

    # Pigułki szybkiego wyboru grup (Kot, Rachunki, Jedzenie...)
    pills_row = tk.Frame(add_card, bg="#fffdf9")
    pills_row.pack(fill="x", pady=(0, 5))

    quick_lbl = tk.Label(
        pills_row,
        text=t("quick_groups"),
        bg="#fffdf9",
        fg="#64748b",
        font=("TkDefaultFont", 8),
    )
    quick_lbl.pack(side="left", padx=(0, 4))

    pills_container = tk.Frame(pills_row, bg="#fffdf9")
    pills_container.pack(side="left", fill="x", expand=True)

    group_input_var = tk.StringVar(value="")
    amount_input_var = tk.StringVar(value="")
    date_input_var = tk.StringVar(value=date.today().isoformat())
    note_input_var = tk.StringVar(value="")

    def _rebuild_quick_pills() -> None:
        for w in pills_container.winfo_children():
            w.destroy()
        cur_lang = str(state["lang"])
        defaults = DEFAULT_GROUPS_PL if cur_lang == "pl" else DEFAULT_GROUPS_EN
        seen_keys: set[str] = set()
        ordered: list[str] = []
        for g in defaults[:4]:
            k = _normalize_group_key(g)
            seen_keys.add(k)
            ordered.append(g)
        for e in state["entries"]:  # type: ignore[attr-defined]
            if e.group_key not in seen_keys and len(ordered) < 5:
                seen_keys.add(e.group_key)
                ordered.append(e.group)

        for grp_name in ordered:
            btn = tk.Button(
                pills_container,
                text=grp_name,
                bg="#f2ede2",
                fg="#141e30",
                activebackground="#e2dcd0",
                font=("TkDefaultFont", 8),
                padx=6,
                pady=0,
                cursor="hand2",
                command=lambda g=grp_name: group_input_var.set(g),
            )
            btn.pack(side="left", padx=(0, 3))

    # Wiersz 1 formularza: Grupa (Combobox) + Kwota
    form_r1 = tk.Frame(add_card, bg="#fffdf9")
    form_r1.pack(fill="x", pady=(0, 4))

    grp_lbl = tk.Label(
        form_r1, text=t("group_label"), width=6, bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"), anchor="w",
    )
    grp_lbl.pack(side="left")

    group_combo = ttk.Combobox(
        form_r1, textvariable=group_input_var, width=15, font=("TkDefaultFont", 9)
    )
    group_combo.pack(side="left", padx=(0, 8))

    amt_lbl = tk.Label(
        form_r1, text=t("amount_label"), bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"), anchor="w",
    )
    amt_lbl.pack(side="left", padx=(0, 4))

    amount_entry = tk.Entry(
        form_r1, textvariable=amount_input_var, width=11,
        bg="#f8fafc", fg="#141e30", font=("Consolas", 9), relief="solid", bd=1,
    )
    amount_entry.pack(side="left", fill="x", expand=True)

    # Wiersz 2 formularza: Data + Dziś + Opis
    form_r2 = tk.Frame(add_card, bg="#fffdf9")
    form_r2.pack(fill="x", pady=(0, 5))

    dt_lbl = tk.Label(
        form_r2, text=t("date_label"), width=6, bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"), anchor="w",
    )
    dt_lbl.pack(side="left")

    date_entry = tk.Entry(
        form_r2, textvariable=date_input_var, width=11,
        bg="#f8fafc", fg="#141e30", font=("Consolas", 9), relief="solid", bd=1,
    )
    date_entry.pack(side="left", padx=(0, 4))

    today_btn = tk.Button(
        form_r2,
        text=t("today_btn"),
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        padx=5,
        pady=0,
        command=lambda: date_input_var.set(date.today().isoformat()),
    )
    today_btn.pack(side="left", padx=(0, 6))

    note_lbl = tk.Label(
        form_r2, text=t("note_label"), bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"), anchor="w",
    )
    note_lbl.pack(side="left", padx=(0, 4))

    note_entry = tk.Entry(
        form_r2, textvariable=note_input_var,
        bg="#f8fafc", fg="#141e30", font=("TkDefaultFont", 8), relief="solid", bd=1,
    )
    note_entry.pack(side="left", fill="x", expand=True)

    add_btn = tk.Button(
        add_card,
        text=t("add_btn"),
        bg="#2b5b44",
        fg="#ffffff",
        activebackground="#357054",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 9, "bold"),
        pady=3,
    )
    add_btn.pack(fill="x")

    # --------------------------------------------------------------------------
    # LEWA KARTA 2: FILTRY OKRESU I GRUPY
    # --------------------------------------------------------------------------
    filter_card = tk.Frame(
        left_col,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=11,
        pady=7,
    )
    filter_card.pack(side="top", fill="x", pady=(0, 7))

    filter_head_lbl = tk.Label(
        filter_card,
        text=t("filter_heading"),
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    )
    filter_head_lbl.pack(fill="x", pady=(0, 4))

    period_tabs_row = tk.Frame(filter_card, bg="#fffdf9")
    period_tabs_row.pack(fill="x", pady=(0, 5))

    period_mode_btns: dict[str, tk.Button] = {}

    period_ctrl_row = tk.Frame(filter_card, bg="#fffdf9")
    period_ctrl_row.pack(fill="x", pady=(0, 5))

    range_from_var = tk.StringVar(
        value=(date.today() - timedelta(days=30)).isoformat()
    )
    range_to_var = tk.StringVar(value=date.today().isoformat())

    # Wiersz filtra grupy i wyszukiwania
    group_filter_row = tk.Frame(filter_card, bg="#fffdf9")
    group_filter_row.pack(fill="x")

    f_grp_lbl = tk.Label(
        group_filter_row, text=t("filter_group_label"), bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"),
    )
    f_grp_lbl.pack(side="left", padx=(0, 4))

    filter_group_var = tk.StringVar(value=t("all_groups_opt"))
    filter_group_combo = ttk.Combobox(
        group_filter_row, textvariable=filter_group_var, state="readonly",
        width=15, font=("TkDefaultFont", 8),
    )
    filter_group_combo.pack(side="left", padx=(0, 8))

    search_lbl = tk.Label(
        group_filter_row, text=t("search_label"), bg="#fffdf9",
        fg="#475569", font=("TkDefaultFont", 8, "bold"),
    )
    search_lbl.pack(side="left", padx=(0, 4))

    search_var = tk.StringVar(value="")
    search_entry = tk.Entry(
        group_filter_row, textvariable=search_var,
        bg="#f8fafc", fg="#141e30", font=("TkDefaultFont", 8), relief="solid", bd=1,
    )
    search_entry.pack(side="left", fill="x", expand=True)

    # --------------------------------------------------------------------------
    # LEWA KARTA 3: HISTORIA WPISÓW (TREEVIEW + PRZYCISKI AKCJI)
    # --------------------------------------------------------------------------
    hist_card = tk.Frame(
        left_col,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=10,
        pady=7,
    )
    hist_card.pack(side="top", fill="both", expand=True)

    hist_head_lbl = tk.Label(
        hist_card,
        text=t("history_heading"),
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    )
    hist_head_lbl.pack(fill="x", pady=(0, 4))

    tree_frame = tk.Frame(hist_card, bg="#fffdf9")
    tree_frame.pack(fill="both", expand=True)

    tree_scroll = tk.Scrollbar(tree_frame, orient="vertical")
    tree = ttk.Treeview(
        tree_frame,
        columns=("date", "group", "note", "amount"),
        show="headings",
        selectmode="browse",
        yscrollcommand=tree_scroll.set,
        height=8,
    )
    tree_scroll.configure(command=tree.yview)

    tree.column("date", width=82, anchor="center", stretch=False)
    tree.column("group", width=88, anchor="w", stretch=False)
    tree.column("note", width=115, anchor="w", stretch=True)
    tree.column("amount", width=86, anchor="e", stretch=False)

    tree.pack(side="left", fill="both", expand=True)
    tree_scroll.pack(side="right", fill="y")

    hist_actions = tk.Frame(hist_card, bg="#fffdf9")
    hist_actions.pack(fill="x", pady=(6, 0))

    delete_btn = tk.Button(
        hist_actions,
        text=t("delete_btn"),
        bg="#fee2e2",
        fg="#991b1b",
        font=("TkDefaultFont", 8, "bold"),
        padx=7,
    )
    delete_btn.pack(side="left")

    export_btn = tk.Button(
        hist_actions,
        text=t("export_csv_btn"),
        bg="#e7e0d2",
        fg="#141e30",
        font=("TkDefaultFont", 8),
        padx=7,
    )
    export_btn.pack(side="left", padx=(5, 0))

    sample_btn = tk.Button(
        hist_actions,
        text=t("sample_btn"),
        bg="#e8eef7",
        fg="#1a4b8c",
        font=("TkDefaultFont", 8),
        padx=7,
    )
    sample_btn.pack(side="right")

    # --------------------------------------------------------------------------
    # PRAWA KOLUMNA: WYKRESY NA TK.CANVAS (3 TRYBY + HOVER TOOLTIP)
    # --------------------------------------------------------------------------
    chart_top = tk.Frame(right_col, bg="#fffdf9")
    chart_top.pack(fill="x", pady=(0, 6))

    chart_head_lbl = tk.Label(
        chart_top,
        text=t("chart_heading"),
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    )
    chart_head_lbl.pack(side="left")

    chart_tabs = tk.Frame(right_col, bg="#fffdf9")
    chart_tabs.pack(fill="x", pady=(0, 6))

    chart_mode_btns: dict[str, tk.Button] = {}

    chart_canvas = tk.Canvas(
        right_col,
        bg="#fffdf9",
        highlightthickness=0,
    )
    chart_canvas.pack(fill="both", expand=True)

    # ==========================================================================
    # LOGIKA FILTROWANIA, AGREGACJI I RYSOWANIA WYKRESÓW
    # ==========================================================================
    def _current_date_bounds() -> tuple[date | None, date | None]:
        mode = str(state["period_mode"])
        y = int(state["sel_year"])  # type: ignore[arg-type]
        m = int(state["sel_month"])  # type: ignore[arg-type]
        if mode == "month":
            return _month_bounds(y, m)
        if mode == "year":
            return date(y, 1, 1), date(y, 12, 31)
        if mode == "range":
            try:
                d1 = date.fromisoformat(range_from_var.get().strip())
                d2 = date.fromisoformat(range_to_var.get().strip())
                if d1 > d2:
                    d1, d2 = d2, d1
                return d1, d2
            except ValueError:
                return None, None
        return None, None

    def _refresh_group_selectors() -> None:
        cur_lang = str(state["lang"])
        defaults = DEFAULT_GROUPS_PL if cur_lang == "pl" else DEFAULT_GROUPS_EN
        seen: dict[str, str] = {}
        for g in defaults:
            seen[_normalize_group_key(g)] = g
        for e in state["entries"]:  # type: ignore[attr-defined]
            if e.group_key not in seen:
                seen[e.group_key] = e.group

        combo_values = list(seen.values())
        group_combo.configure(values=combo_values)

        all_opt = t("all_groups_opt")
        prev_choice = filter_group_var.get()
        filter_values = [all_opt] + combo_values
        filter_group_combo.configure(values=filter_values)
        if prev_choice not in filter_values:
            filter_group_var.set(all_opt)

    def _draw_charts() -> None:
        chart_canvas.delete("all")
        state["hover_regions"] = []

        cw = max(360, chart_canvas.winfo_width())
        ch = max(320, chart_canvas.winfo_height())

        cur_lang = str(state["lang"])
        currency = str(state["currency"])
        entries_view: list[ExpenseEntry] = state["filtered_view"]  # type: ignore[assignment]
        entries_period: list[ExpenseEntry] = state["filtered_all_groups"]  # type: ignore[assignment]
        chart_mode = str(state["chart_mode"])

        if not entries_view:
            chart_canvas.create_rectangle(
                14, 14, cw - 14, ch - 14,
                fill="#f7f3ea", outline="#e2dcd0", dash=(4, 4),
            )
            chart_canvas.create_text(
                cw // 2, ch // 2,
                text=t("chart_empty"),
                fill="#64748b",
                font=("TkDefaultFont", 10),
                justify="center",
            )
            return

        if chart_mode == "groups":
            _draw_groups_breakdown(cw, ch, entries_period, cur_lang, currency)
        elif chart_mode == "cumulative":
            _draw_cumulative_chart(cw, ch, entries_view, cur_lang, currency)
        else:
            _draw_timeline_bars(cw, ch, entries_view, cur_lang, currency)

    def _draw_timeline_bars(
        cw: int,
        ch: int,
        entries_view: list[ExpenseEntry],
        cur_lang: str,
        currency: str,
    ) -> None:
        mode = str(state["period_mode"])
        buckets: list[tuple[str, str, Decimal]] = []

        if mode == "year":
            sel_y = int(state["sel_year"])  # type: ignore[arg-type]
            month_names = MONTH_NAMES_SHORT_PL if cur_lang == "pl" else MONTH_NAMES_SHORT_EN
            totals_by_m: dict[int, Decimal] = defaultdict(lambda: Decimal("0.00"))
            for e in entries_view:
                totals_by_m[e.entry_date.month] += e.amount
            for m_idx in range(1, 13):
                label = month_names[m_idx - 1]
                full_lbl = f"{sel_y}-{m_idx:02d} ({label})"
                buckets.append((label, full_lbl, totals_by_m[m_idx]))
        else:
            totals_by_d: dict[date, Decimal] = defaultdict(lambda: Decimal("0.00"))
            for e in entries_view:
                totals_by_d[e.entry_date] += e.amount
            sorted_days = sorted(totals_by_d.keys())
            if len(sorted_days) > 18:
                totals_by_w: dict[date, Decimal] = defaultdict(lambda: Decimal("0.00"))
                for d_key, val in totals_by_d.items():
                    wk_start = d_key - timedelta(days=d_key.weekday())
                    totals_by_w[wk_start] += val
                for wk in sorted(totals_by_w.keys()):
                    lbl = wk.strftime("%d.%m")
                    buckets.append((lbl, f"Tydz. / Wk {wk.isoformat()}", totals_by_w[wk]))
            else:
                for d_key in sorted_days:
                    lbl = d_key.strftime("%d.%m")
                    buckets.append((lbl, d_key.isoformat(), totals_by_d[d_key]))

        pad_l, pad_r, pad_t, pad_b = 64, 22, 34, 44
        plot_w = max(120, cw - pad_l - pad_r)
        plot_h = max(120, ch - pad_t - pad_b)

        max_val = max((b[2] for b in buckets), default=Decimal("1.00"))
        if max_val <= Decimal("0"):
            max_val = Decimal("1.00")

        for step in range(5):
            frac = Decimal(step) / Decimal(4)
            y_pos = pad_t + plot_h - int(float(frac) * plot_h)
            grid_val = (max_val * frac).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            chart_canvas.create_line(
                pad_l, y_pos, cw - pad_r, y_pos,
                fill="#e5dec9" if step > 0 else "#94a3b8",
                dash=(2, 3) if step > 0 else (),
            )
            chart_canvas.create_text(
                pad_l - 8, y_pos,
                text=f"{int(grid_val)}",
                anchor="e",
                fill="#64748b",
                font=("Consolas", 8),
            )

        count = max(1, len(buckets))
        slot_w = plot_w / count
        bar_w = max(8.0, min(38.0, slot_w * 0.62))

        hover_list: list[tuple[float, float, float, float, str]] = state["hover_regions"]  # type: ignore[assignment]
        selected_grp = filter_group_var.get()
        all_opt = t("all_groups_opt")
        active_color = (
            _group_color(_normalize_group_key(selected_grp))
            if selected_grp != all_opt
            else "#1a4b8c"
        )

        for idx, (short_lbl, full_lbl, val) in enumerate(buckets):
            center_x = pad_l + slot_w * (idx + 0.5)
            x0 = center_x - bar_w / 2.0
            x1 = center_x + bar_w / 2.0
            ratio = float(val / max_val) if max_val > 0 else 0.0
            bar_h = ratio * plot_h
            y1 = pad_t + plot_h
            y0 = y1 - bar_h

            if val > 0:
                chart_canvas.create_rectangle(
                    x0, y0, x1, y1,
                    fill=active_color,
                    outline="#141e30",
                    width=1,
                )
                if count <= 14:
                    val_short = f"{int(val.quantize(Decimal('1'), rounding=ROUND_HALF_UP))}"
                    chart_canvas.create_text(
                        center_x, max(pad_t - 10, y0 - 8),
                        text=val_short,
                        fill="#141e30",
                        font=("Consolas", 8, "bold"),
                    )

            if count <= 15 or idx % 2 == 0:
                chart_canvas.create_text(
                    center_x, y1 + 14,
                    text=short_lbl,
                    fill="#334155",
                    font=("Consolas", 8),
                )

            tip = f"{full_lbl}: {_format_money(val, cur_lang, currency)}"
            hover_list.append((x0 - 2, pad_t, x1 + 2, y1, tip))

    def _draw_groups_breakdown(
        cw: int,
        ch: int,
        entries_period: list[ExpenseEntry],
        cur_lang: str,
        currency: str,
    ) -> None:
        if not entries_period:
            return

        totals_by_g: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        labels_by_g: dict[str, str] = {}
        grand_total = Decimal("0.00")

        for e in entries_period:
            totals_by_g[e.group_key] += e.amount
            labels_by_g[e.group_key] = e.group
            grand_total += e.amount

        ranked = sorted(totals_by_g.items(), key=lambda kv: kv[1], reverse=True)
        hover_list: list[tuple[float, float, float, float, str]] = state["hover_regions"]  # type: ignore[assignment]

        donut_cx = min(135, int(cw * 0.27))
        donut_cy = ch // 2 - 6
        outer_r = min(105, donut_cx - 18, (ch // 2) - 34)
        inner_r = int(outer_r * 0.56)

        start_ang = 90.0
        for g_key, g_val in ranked:
            share = float(g_val / grand_total) if grand_total > 0 else 0.0
            extent = share * 360.0
            color = _group_color(g_key)
            if extent >= 359.9:
                chart_canvas.create_oval(
                    donut_cx - outer_r, donut_cy - outer_r,
                    donut_cx + outer_r, donut_cy + outer_r,
                    fill=color, outline="#fffdf9", width=2,
                )
            elif extent > 0.4:
                chart_canvas.create_arc(
                    donut_cx - outer_r, donut_cy - outer_r,
                    donut_cx + outer_r, donut_cy + outer_r,
                    start=start_ang, extent=-extent,
                    fill=color, outline="#fffdf9", width=2,
                )
            start_ang -= extent

        chart_canvas.create_oval(
            donut_cx - inner_r, donut_cy - inner_r,
            donut_cx + inner_r, donut_cy + inner_r,
            fill="#fffdf9", outline="#e2dcd0", width=1,
        )
        chart_canvas.create_text(
            donut_cx, donut_cy - 10,
            text=t("chart_total_center"),
            fill="#64748b",
            font=("Consolas", 7, "bold"),
        )
        chart_canvas.create_text(
            donut_cx, donut_cy + 8,
            text=_format_money(grand_total, cur_lang, currency),
            fill="#141e30",
            font=("Consolas", 8, "bold"),
        )

        list_x0 = donut_cx + outer_r + 24
        list_x1 = cw - 16
        bar_max_w = max(80, list_x1 - list_x0)
        row_y = 22

        for g_key, g_val in ranked[:8]:
            if row_y + 38 > ch - 12:
                break
            g_name = labels_by_g[g_key]
            pct = (g_val / grand_total * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            color = _group_color(g_key)

            chart_canvas.create_oval(
                list_x0, row_y + 2, list_x0 + 9, row_y + 11,
                fill=color, outline="",
            )
            chart_canvas.create_text(
                list_x0 + 15, row_y + 6,
                text=f"{g_name} ({pct}%)",
                anchor="w",
                fill="#141e30",
                font=("TkDefaultFont", 8, "bold"),
            )
            chart_canvas.create_text(
                list_x1, row_y + 6,
                text=_format_money(g_val, cur_lang, currency),
                anchor="e",
                fill="#334155",
                font=("Consolas", 8, "bold"),
            )

            track_y0 = row_y + 16
            track_y1 = row_y + 25
            chart_canvas.create_rectangle(
                list_x0, track_y0, list_x1, track_y1,
                fill="#f2ede2", outline="",
            )
            fill_w = max(4.0, bar_max_w * float(g_val / grand_total))
            chart_canvas.create_rectangle(
                list_x0, track_y0, list_x0 + fill_w, track_y1,
                fill=color, outline="",
            )

            tip = f"{g_name}: {_format_money(g_val, cur_lang, currency)} ({pct}%)"
            hover_list.append((list_x0, row_y, list_x1, track_y1 + 2, tip))
            row_y += 38

    def _draw_cumulative_chart(
        cw: int,
        ch: int,
        entries_view: list[ExpenseEntry],
        cur_lang: str,
        currency: str,
    ) -> None:
        totals_by_d: dict[date, Decimal] = defaultdict(lambda: Decimal("0.00"))
        for e in entries_view:
            totals_by_d[e.entry_date] += e.amount

        ordered_days = sorted(totals_by_d.keys())
        running = Decimal("0.00")
        series: list[tuple[date, Decimal, Decimal]] = []
        for d_key in ordered_days:
            day_amt = totals_by_d[d_key]
            running += day_amt
            series.append((d_key, day_amt, running))

        pad_l, pad_r, pad_t, pad_b = 68, 24, 30, 44
        plot_w = max(120, cw - pad_l - pad_r)
        plot_h = max(120, ch - pad_t - pad_b)

        max_cum = series[-1][2] if series else Decimal("1.00")
        if max_cum <= Decimal("0"):
            max_cum = Decimal("1.00")

        for step in range(5):
            frac = Decimal(step) / Decimal(4)
            y_pos = pad_t + plot_h - int(float(frac) * plot_h)
            grid_val = (max_cum * frac).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            chart_canvas.create_line(
                pad_l, y_pos, cw - pad_r, y_pos,
                fill="#e5dec9" if step > 0 else "#94a3b8",
                dash=(2, 3) if step > 0 else (),
            )
            chart_canvas.create_text(
                pad_l - 8, y_pos,
                text=f"{int(grid_val)}",
                anchor="e",
                fill="#64748b",
                font=("Consolas", 8),
            )

        n = len(series)
        coords: list[tuple[float, float, date, Decimal, Decimal]] = []
        for idx, (d_key, day_amt, cum_val) in enumerate(series):
            if n == 1:
                px = pad_l + plot_w / 2.0
            else:
                px = pad_l + (plot_w * idx) / (n - 1)
            py = pad_t + plot_h - float(cum_val / max_cum) * plot_h
            coords.append((px, py, d_key, day_amt, cum_val))

        baseline_y = pad_t + plot_h
        if len(coords) >= 2:
            poly_pts: list[float] = [coords[0][0], baseline_y]
            for px, py, *_ in coords:
                poly_pts.extend([px, py])
            poly_pts.extend([coords[-1][0], baseline_y])
            chart_canvas.create_polygon(*poly_pts, fill="#e8eef7", outline="")

            line_pts: list[float] = []
            for px, py, *_ in coords:
                line_pts.extend([px, py])
            chart_canvas.create_line(
                *line_pts, fill="#1a4b8c", width=2.5, smooth=False
            )

        hover_list: list[tuple[float, float, float, float, str]] = state["hover_regions"]  # type: ignore[assignment]
        label_step = max(1, n // 7)

        for idx, (px, py, d_key, day_amt, cum_val) in enumerate(coords):
            chart_canvas.create_oval(
                px - 4, py - 4, px + 4, py + 4,
                fill="#f4a261", outline="#141e30", width=1.2,
            )
            if idx % label_step == 0 or idx == n - 1:
                chart_canvas.create_text(
                    px, baseline_y + 14,
                    text=d_key.strftime("%d.%m"),
                    fill="#334155",
                    font=("Consolas", 8),
                )
            tip = (
                f"{d_key.isoformat()}  |  +{_format_money(day_amt, cur_lang, currency)}"
                f"  |  Σ {_format_money(cum_val, cur_lang, currency)}"
            )
            hover_list.append((px - 8, py - 10, px + 8, baseline_y, tip))

    def _on_chart_hover(event: tk.Event) -> None:
        chart_canvas.delete("hover_tip")
        hover_list: list[tuple[float, float, float, float, str]] = state["hover_regions"]  # type: ignore[assignment]
        matched_tip: str | None = None
        for x0, y0, x1, y1, tip in hover_list:
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                matched_tip = tip
                break
        if not matched_tip:
            return

        cw = chart_canvas.winfo_width()
        box_w = max(170, len(matched_tip) * 6 + 18)
        bx0 = min(max(8, event.x - box_w // 2), max(8, cw - box_w - 8))
        by0 = 4
        chart_canvas.create_rectangle(
            bx0, by0, bx0 + box_w, by0 + 22,
            fill="#141e30", outline="#e09f3e", width=1, tags="hover_tip",
        )
        chart_canvas.create_text(
            bx0 + box_w // 2, by0 + 11,
            text=matched_tip,
            fill="#f8fafc",
            font=("Consolas", 8, "bold"),
            tags="hover_tip",
        )

    chart_canvas.bind("<Motion>", _on_chart_hover)
    chart_canvas.bind("<Leave>", lambda _e: chart_canvas.delete("hover_tip"))
    chart_canvas.bind("<Configure>", lambda _e: _draw_charts())

    # ==========================================================================
    # AKTUALIZACJA KPI, TABELI ORAZ WYKRESÓW
    # ==========================================================================
    def _recalculate_and_render() -> None:
        cur_lang = str(state["lang"])
        currency = str(state["currency"])
        all_entries: list[ExpenseEntry] = state["entries"]  # type: ignore[assignment]

        d_from, d_to = _current_date_bounds()
        period_entries: list[ExpenseEntry] = []
        for e in all_entries:
            if d_from and e.entry_date < d_from:
                continue
            if d_to and e.entry_date > d_to:
                continue
            period_entries.append(e)

        state["filtered_all_groups"] = period_entries

        selected_group = filter_group_var.get()
        all_opt = t("all_groups_opt")
        sel_group_key = (
            "" if selected_group == all_opt else _normalize_group_key(selected_group)
        )
        query = search_var.get().strip().lower()

        view_entries: list[ExpenseEntry] = []
        for e in period_entries:
            if sel_group_key and e.group_key != sel_group_key:
                continue
            if query and query not in e.group_key and query not in e.note.lower():
                continue
            view_entries.append(e)

        state["filtered_view"] = view_entries

        period_sum = sum((e.amount for e in period_entries), Decimal("0.00"))
        view_sum = sum((e.amount for e in view_entries), Decimal("0.00"))

        kpi1_val.set(_format_money(period_sum, cur_lang, currency))
        cnt_word = t("entry_unit_one") if len(period_entries) == 1 else t("entries_unit")
        kpi1_sub.set(f"{len(period_entries)} {cnt_word}")

        mode = str(state["period_mode"])
        if mode == "year":
            avg_val = (period_sum / Decimal("12")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            kpi2_val.set(_format_money(avg_val, cur_lang, currency))
            kpi2_sub.set(t("avg_per_month"))
        else:
            if d_from and d_to:
                span_days = max(1, (d_to - d_from).days + 1)
            elif period_entries:
                min_d = min(e.entry_date for e in period_entries)
                max_d = max(e.entry_date for e in period_entries)
                span_days = max(1, (max_d - min_d).days + 1)
            else:
                span_days = 1
            avg_day = (period_sum / Decimal(span_days)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            kpi2_val.set(_format_money(avg_day, cur_lang, currency))
            kpi2_sub.set(f"{t('avg_per_day')} ({span_days} d)")

        kpi3_val.set(_format_money(view_sum, cur_lang, currency))
        if period_sum > Decimal("0"):
            share_pct = (view_sum / period_sum * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            grp_name_disp = selected_group if sel_group_key else all_opt
            kpi3_sub.set(f"{grp_name_disp}: {share_pct}% {t('share_of_total')}")
        else:
            kpi3_sub.set(t("no_data_short"))

        if period_entries:
            by_g: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
            lbl_g: dict[str, str] = {}
            for e in period_entries:
                by_g[e.group_key] += e.amount
                lbl_g[e.group_key] = e.group
            top_key, top_amt = max(by_g.items(), key=lambda kv: kv[1])
            kpi4_val.set(lbl_g[top_key])
            kpi4_sub.set(_format_money(top_amt, cur_lang, currency))
        else:
            kpi4_val.set("—")
            kpi4_sub.set(t("no_data_short"))

        for row_id in tree.get_children():
            tree.delete(row_id)
        for e in view_entries:
            tree.insert(
                "",
                "end",
                iid=e.entry_id,
                values=(
                    e.entry_date.isoformat(),
                    e.group,
                    e.note,
                    _format_money(e.amount, cur_lang, currency),
                ),
            )

        _draw_charts()

    # ==========================================================================
    # STEROWANIE OKRESEM (MIESIĄC / ROK / ZAKRES / CAŁOŚĆ)
    # ==========================================================================
    def _rebuild_period_controls() -> None:
        for w in period_ctrl_row.winfo_children():
            w.destroy()

        mode = str(state["period_mode"])
        for m_key, btn in period_mode_btns.items():
            if m_key == mode:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))

        if mode == "month":
            def _step_month(delta: int) -> None:
                y = int(state["sel_year"])  # type: ignore[arg-type]
                m = int(state["sel_month"]) + delta  # type: ignore[arg-type]
                if m < 1:
                    m = 12
                    y -= 1
                elif m > 12:
                    m = 1
                    y += 1
                state["sel_year"] = y
                state["sel_month"] = m
                _rebuild_period_controls()
                _recalculate_and_render()

            tk.Button(
                period_ctrl_row, text="◀", width=3, bg="#e7e0d2",
                font=("TkDefaultFont", 8), command=lambda: _step_month(-1),
            ).pack(side="left")

            cur_y = int(state["sel_year"])  # type: ignore[arg-type]
            cur_m = int(state["sel_month"])  # type: ignore[arg-type]
            tk.Label(
                period_ctrl_row,
                text=f"{cur_y}-{cur_m:02d}",
                bg="#f8fafc",
                fg="#141e30",
                font=("Consolas", 10, "bold"),
                width=12,
                relief="solid",
                bd=1,
            ).pack(side="left", padx=6)

            tk.Button(
                period_ctrl_row, text="▶", width=3, bg="#e7e0d2",
                font=("TkDefaultFont", 8), command=lambda: _step_month(1),
            ).pack(side="left")

        elif mode == "year":
            def _step_year(delta: int) -> None:
                state["sel_year"] = int(state["sel_year"]) + delta  # type: ignore[arg-type]
                _rebuild_period_controls()
                _recalculate_and_render()

            tk.Button(
                period_ctrl_row, text="◀", width=3, bg="#e7e0d2",
                font=("TkDefaultFont", 8), command=lambda: _step_year(-1),
            ).pack(side="left")

            tk.Label(
                period_ctrl_row,
                text=str(state["sel_year"]),
                bg="#f8fafc",
                fg="#141e30",
                font=("Consolas", 10, "bold"),
                width=10,
                relief="solid",
                bd=1,
            ).pack(side="left", padx=6)

            tk.Button(
                period_ctrl_row, text="▶", width=3, bg="#e7e0d2",
                font=("TkDefaultFont", 8), command=lambda: _step_year(1),
            ).pack(side="left")

        elif mode == "range":
            tk.Label(
                period_ctrl_row, text=t("from_label"), bg="#fffdf9",
                fg="#475569", font=("TkDefaultFont", 8),
            ).pack(side="left")
            tk.Entry(
                period_ctrl_row, textvariable=range_from_var, width=10,
                bg="#f8fafc", font=("Consolas", 8), relief="solid", bd=1,
            ).pack(side="left", padx=(2, 6))

            tk.Label(
                period_ctrl_row, text=t("to_label"), bg="#fffdf9",
                fg="#475569", font=("TkDefaultFont", 8),
            ).pack(side="left")
            tk.Entry(
                period_ctrl_row, textvariable=range_to_var, width=10,
                bg="#f8fafc", font=("Consolas", 8), relief="solid", bd=1,
            ).pack(side="left", padx=(2, 6))

            tk.Button(
                period_ctrl_row, text=t("apply_btn"), bg="#1a4b8c", fg="#ffffff",
                font=("TkDefaultFont", 8, "bold"), padx=6,
                command=_recalculate_and_render,
            ).pack(side="left")
        else:
            all_e: list[ExpenseEntry] = state["entries"]  # type: ignore[assignment]
            if all_e:
                d_min = min(e.entry_date for e in all_e).isoformat()
                d_max = max(e.entry_date for e in all_e).isoformat()
                span_txt = f"{d_min}  →  {d_max}"
            else:
                span_txt = "—"
            tk.Label(
                period_ctrl_row, text=span_txt, bg="#fffdf9",
                fg="#1a4b8c", font=("Consolas", 9, "bold"),
            ).pack(side="left")

    def _select_period_mode(new_mode: str) -> None:
        state["period_mode"] = new_mode
        _rebuild_period_controls()
        _recalculate_and_render()

    for p_key in ("month", "year", "range", "all"):
        p_btn = tk.Button(
            period_tabs_row,
            text="",
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=8,
            pady=1,
            command=lambda k=p_key: _select_period_mode(k),
        )
        p_btn.pack(side="left", padx=(0, 4))
        period_mode_btns[p_key] = p_btn

    def _select_chart_mode(new_chart: str) -> None:
        state["chart_mode"] = new_chart
        for c_key, btn in chart_mode_btns.items():
            if c_key == new_chart:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))
        _draw_charts()

    for c_key in ("timeline", "groups", "cumulative"):
        c_btn = tk.Button(
            chart_tabs,
            text="",
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=9,
            pady=2,
            command=lambda k=c_key: _select_chart_mode(k),
        )
        c_btn.pack(side="left", padx=(0, 5))
        chart_mode_btns[c_key] = c_btn

    # ==========================================================================
    # AKCJE DODAWANIA, USUWANIA, EKSPORTU CSV I DANYCH PRZYKŁADOWYCH
    # ==========================================================================
    def _handle_add_expense() -> None:
        grp_clean = _canonical_group_label(group_input_var.get())
        if not grp_clean:
            status_lbl.configure(fg="firebrick")
            status_var.set(t("err_group"))
            return

        try:
            amt_val = _parse_amount(amount_input_var.get())
        except InvalidOperation:
            status_lbl.configure(fg="firebrick")
            status_var.set(t("err_amount"))
            return

        try:
            dt_val = date.fromisoformat(date_input_var.get().strip())
        except ValueError:
            status_lbl.configure(fg="firebrick")
            status_var.set(t("err_date"))
            return

        new_entry = ExpenseEntry(
            entry_id=f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}",
            entry_date=dt_val,
            group=grp_clean,
            group_key=_normalize_group_key(grp_clean),
            amount=amt_val,
            note=" ".join(note_input_var.get().strip().split()),
        )

        entries_list: list[ExpenseEntry] = state["entries"]  # type: ignore[assignment]
        entries_list.insert(0, new_entry)
        _save_expenses(EXPENSES_JSON_PATH, entries_list, str(state["currency"]))

        amount_input_var.set("")
        note_input_var.set("")
        state["sel_year"] = dt_val.year
        state["sel_month"] = dt_val.month

        _refresh_group_selectors()
        _rebuild_quick_pills()
        _rebuild_period_controls()
        _recalculate_and_render()

        cur_lang = str(state["lang"])
        currency = str(state["currency"])
        status_lbl.configure(fg="darkgreen")
        status_var.set(
            f"{t('status_added')}: {new_entry.group} ({_format_money(new_entry.amount, cur_lang, currency)})"
        )

    def _handle_delete_selected() -> None:
        selected = tree.selection()
        if not selected:
            status_lbl.configure(fg="#b45309")
            status_var.set(t("status_no_sel"))
            return

        if not messagebox.askyesno(t("win_title"), t("confirm_delete"), parent=win):
            return

        target_id = selected[0]
        entries_list: list[ExpenseEntry] = state["entries"]  # type: ignore[assignment]
        state["entries"] = [e for e in entries_list if e.entry_id != target_id]
        _save_expenses(EXPENSES_JSON_PATH, state["entries"], str(state["currency"]))  # type: ignore[arg-type]

        _refresh_group_selectors()
        _recalculate_and_render()
        status_lbl.configure(fg="darkgreen")
        status_var.set(t("status_deleted"))

    def _handle_export_csv() -> None:
        view_entries: list[ExpenseEntry] = state["filtered_view"]  # type: ignore[assignment]
        save_path = filedialog.asksaveasfilename(
            parent=win,
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"wydatki_{date.today().isoformat()}.csv",
        )
        if not save_path:
            return
        with open(save_path, "w", encoding="utf-8-sig", newline="") as fp:
            writer = csv.writer(fp, delimiter=";")
            writer.writerow(["date", "group", "note", "amount", "currency"])
            for e in view_entries:
                writer.writerow(
                    [e.entry_date.isoformat(), e.group, e.note, f"{e.amount:.2f}", state["currency"]]
                )
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{t('status_exported')}: {Path(save_path).name}")

    def _handle_load_samples() -> None:
        if not messagebox.askyesno(t("win_title"), t("confirm_samples"), parent=win):
            return
        today = date.today()
        cur_lang = str(state["lang"])
        g_cat = "Kot" if cur_lang == "pl" else "Cat"
        g_bills = "Rachunki" if cur_lang == "pl" else "Bills"
        g_food = "Jedzenie" if cur_lang == "pl" else "Food"
        g_home = "Dom" if cur_lang == "pl" else "Home"

        sample_specs = [
            (0, g_cat, "64.50", "Karma mokra i sucha" if cur_lang == "pl" else "Wet & dry food"),
            (2, g_food, "38.20", "Chleb, ryba, warzywa" if cur_lang == "pl" else "Bread, fish, vegetables"),
            (4, g_bills, "245.00", "Prąd i internet" if cur_lang == "pl" else "Electricity & fiber"),
            (7, g_cat, "32.00", "Żwirek" if cur_lang == "pl" else "Cat litter"),
            (11, g_food, "54.80", "Zakupy spożywcze" if cur_lang == "pl" else "Groceries"),
            (18, g_home, "89.00", "Środki czystości" if cur_lang == "pl" else "Household supplies"),
            (32, g_cat, "120.00", "Kontrola u weterynarza" if cur_lang == "pl" else "Vet checkup"),
            (36, g_bills, "240.00", "Rachunki miesięczne" if cur_lang == "pl" else "Monthly bills"),
            (44, g_food, "67.40", "Zakupy tygodniowe" if cur_lang == "pl" else "Weekly groceries"),
            (65, g_cat, "58.90", "Karma zapas" if cur_lang == "pl" else "Food stock"),
            (70, g_bills, "238.50", "Prąd i internet" if cur_lang == "pl" else "Electricity & fiber"),
        ]

        entries_list: list[ExpenseEntry] = state["entries"]  # type: ignore[assignment]
        for days_ago, grp, amt_str, note_str in sample_specs:
            d_item = today - timedelta(days=days_ago)
            entries_list.append(
                ExpenseEntry(
                    entry_id=f"sample-{uuid.uuid4().hex[:8]}",
                    entry_date=d_item,
                    group=grp,
                    group_key=_normalize_group_key(grp),
                    amount=Decimal(amt_str),
                    note=note_str,
                )
            )
        _save_expenses(EXPENSES_JSON_PATH, entries_list, str(state["currency"]))
        _refresh_group_selectors()
        _rebuild_quick_pills()
        _recalculate_and_render()
        status_lbl.configure(fg="darkgreen")
        status_var.set(t("status_samples"))

    add_btn.configure(command=_handle_add_expense)
    delete_btn.configure(command=_handle_delete_selected)
    export_btn.configure(command=_handle_export_csv)
    sample_btn.configure(command=_handle_load_samples)

    amount_entry.bind("<Return>", lambda _e: _handle_add_expense())
    note_entry.bind("<Return>", lambda _e: _handle_add_expense())
    filter_group_combo.bind("<<ComboboxSelected>>", lambda _e: _recalculate_and_render())
    search_var.trace_add("write", lambda *_a: _recalculate_and_render())

    # ==========================================================================
    # PRZEŁĄCZANIE JĘZYKA PL / EN NA ŻYWO
    # ==========================================================================
    def _apply_language() -> None:
        win.title(t("win_title"))
        hero_canvas.itemconfigure(banner_title_id, text=t("banner_title"))
        hero_canvas.itemconfigure(badge_status_id, text=t("badge_status"))
        state["anim_chars"] = 0

        kpi1_lbl.configure(text=t("kpi_total"))
        kpi2_lbl.configure(text=t("kpi_avg"))
        kpi3_lbl.configure(text=t("kpi_group"))
        kpi4_lbl.configure(text=t("kpi_leader"))

        add_head_lbl.configure(text=t("add_heading"))
        quick_lbl.configure(text=t("quick_groups"))
        grp_lbl.configure(text=t("group_label"))
        amt_lbl.configure(text=t("amount_label"))
        dt_lbl.configure(text=t("date_label"))
        today_btn.configure(text=t("today_btn"))
        note_lbl.configure(text=t("note_label"))
        add_btn.configure(text=t("add_btn"))

        filter_head_lbl.configure(text=t("filter_heading"))
        f_grp_lbl.configure(text=t("filter_group_label"))
        search_lbl.configure(text=t("search_label"))

        period_mode_btns["month"].configure(text=t("mode_month"))
        period_mode_btns["year"].configure(text=t("mode_year"))
        period_mode_btns["range"].configure(text=t("mode_range"))
        period_mode_btns["all"].configure(text=t("mode_all"))

        hist_head_lbl.configure(text=t("history_heading"))
        tree.heading("date", text=t("col_date"))
        tree.heading("group", text=t("col_group"))
        tree.heading("note", text=t("col_note"))
        tree.heading("amount", text=t("col_amount"))

        delete_btn.configure(text=t("delete_btn"))
        export_btn.configure(text=t("export_csv_btn"))
        sample_btn.configure(text=t("sample_btn"))

        chart_head_lbl.configure(text=t("chart_heading"))
        chart_mode_btns["timeline"].configure(text=t("chart_timeline"))
        chart_mode_btns["groups"].configure(text=t("chart_groups"))
        chart_mode_btns["cumulative"].configure(text=t("chart_cumulative"))
        close_btn.configure(text=t("close_btn"))

        _refresh_group_selectors()
        filter_group_var.set(t("all_groups_opt"))
        _rebuild_quick_pills()
        _rebuild_period_controls()
        _select_chart_mode(str(state["chart_mode"]))
        _recalculate_and_render()

    def _toggle_language() -> None:
        state["lang"] = "en" if state["lang"] == "pl" else "pl"
        _apply_language()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{t('status_ready')}: data/{EXPENSES_JSON_PATH.name}")

    lang_toggle_btn.configure(command=_toggle_language)

    # ==========================================================================
    # PĘTLA ANIMACJI BANERA
    # ==========================================================================
    def _animate_hero() -> None:
        if not state["anim_running"]:
            return
        try:
            if not win.winfo_exists() or not hero_canvas.winfo_exists():
                return

            phase = float(state["anim_phase"])  # type: ignore[arg-type]
            state["anim_phase"] = phase + 0.08

            pulse_r = 39 + 2.4 * math.sin(phase)
            hero_canvas.coords(
                pulse_ring, cx - pulse_r, cy - pulse_r, cx + pulse_r, cy + pulse_r
            )
            hero_canvas.itemconfigure(arc_outer, start=(phase * 42) % 360)
            hero_canvas.itemconfigure(arc_inner, start=(-phase * 56) % 360)

            for bar_id, bx, shift in hero_bars:
                h_bar = 14 + 26 * (0.5 + 0.5 * math.sin(phase * 0.9 + shift))
                hero_canvas.coords(bar_id, bx, 94 - h_bar, bx + 13, 94)

            dot_color = "#22c55e" if math.sin(phase * 1.6) > -0.3 else "#15803d"
            hero_canvas.itemconfigure(status_dot, fill=dot_color)

            sub_full = t("banner_subtitle")
            chars = int(state["anim_chars"])  # type: ignore[arg-type]
            if chars < len(sub_full):
                chars = min(len(sub_full), chars + 3)
                state["anim_chars"] = chars
                hero_canvas.itemconfigure(banner_sub_id, text=sub_full[:chars])

            win.after(33, _animate_hero)
        except tk.TclError:
            state["anim_running"] = False

    _apply_language()
    _animate_hero()
    return win


def open_expenses_pl(parent: tk.Misc) -> None:
    """Otwiera okno modułu Wydatki dla wersji polskiej."""
    _open_expenses_window(parent=parent, lang="pl")


def open_expenses_en(parent: tk.Misc) -> None:
    """Opens the Expenses & Budget Analytics window for the English version."""
    _open_expenses_window(parent=parent, lang="en")


if __name__ == "__main__":
    _main_win = _open_expenses_window(parent=None, lang=_detect_lang())
    _main_win.mainloop()