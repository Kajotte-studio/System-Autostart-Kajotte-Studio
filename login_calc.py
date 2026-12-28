#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł obliczeniowy / Calculation Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser

from version_data import SHORT_NAME, APP_VERSION, SITE_URL

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = Path(__file__).resolve().parent / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

BASE_DIR = Path(__file__).resolve().parent
AUTO_CALC_DIR = BASE_DIR / "calc"

WEB_CALC_URL_PL = f"{SITE_URL}/index_kalk_pl.html"
WEB_PHYSICS_URL_PL = f"{SITE_URL}/physics_pl.html"

WEB_CALC_URL_EN = f"{SITE_URL}/index_kalk_en.html"
WEB_PHYSICS_URL_EN = f"{SITE_URL}/physics_en.html"

# ==============================================================================
# LISTA LOKALNYCH MODUŁÓW OBLICZENIOWYCH
# Aby dodać nowy moduł, dopisz kolejną krotkę:
# ("Tytuł modułu", "Krótki opis działania", "sciezka/względem/katalogu/plik.py")
# ==============================================================================
CALC_MODULES_PL: list[tuple[str, str, str]] = [
    (
        "Kalkulator podstawowy",
        "Szybkie działania arytmetyczne i obliczenia podręczne w Pythonie",
        "calc/kalk.py",
    ),
    (
        "Przelicznik jednostek",
        "Konwersja długości, masy, temperatury, prędkości i danych",
        "calc/converter.py",
    ),
    (
        "Obliczenia geometryczne",
        "Pola powierzchni, obwody oraz objętości figur i brył",
        "calc/geometry.py",
    ),
    (
        "Wydatki",
        "Rejestr kosztów w grupach, statystyki okresu, wykresy budżetu oraz zapis JSON i eksport CSV.",
        "calc/expenses.py",
    ),
    (
        "Kalkulator podatków, akcyzy i podziału udziałów",
        "Narzędzie do precyzyjnych obliczeń VAT, akcyzy i innych podatków oraz podziału kwot między wspólnikami z edytowalnymi profilami stawek, historią JSON i eksportem raportów do TXT, Markdown, CSV oraz e-maila.",
        "calc/tax_calculator.py",
    ),
]

CALC_MODULES_EN: list[tuple[str, str, str]] = [
    (
        "Basic Calculator",
        "Quick arithmetic operations and everyday calculations in Python",
        "calc/kalk.py",
    ),
    (
        "Unit Converter",
        "Convert length, mass, temperature, speed, and digital units",
        "calc/converter.py",
    ),
    (
        "Geometry Calculator",
        "Surface areas, perimeters, and volumes of 2D/3D shapes",
        "calc/geometry.py",
    ),
    (
        "Expenses",
        "Group-based cost tracker, period statistics, budget charts, JSON storage, and CSV export.",
        "calc/expenses.py",
    ),
    (
        "Tax, Excise & Equity Split Calculator",
        "A precision tool for calculating VAT, excise duties, other taxes, and partner payout splits featuring editable rate profiles, JSON history, and report exports to TXT, Markdown, CSV, and e-mail.",
        "calc/tax_calculator.py",
    ),
]

# ==============================================================================
# KATEGORIE DLA WIDOKU POGRUPOWANEGO
# Dopisuj tutaj nazwy plików z calc/ — nowe skrypty trafią automatycznie do "custom"
# ==============================================================================
CALC_CATEGORIES_PL: list[tuple[str, str]] = [
    ("math", "Matematyka i jednostki"),
    ("finance", "Finanse i podatki"),
    ("custom", "Inne / własne (auto)"),
]

CALC_CATEGORIES_EN: list[tuple[str, str]] = [
    ("math", "Math & Units"),
    ("finance", "Finance & Taxes"),
    ("custom", "Other / Custom (auto)"),
]

CALC_CATEGORY_MAP: dict[str, str] = {
    # Matematyka i jednostki
    "kalk.py": "math",
    "converter.py": "math",
    "geometry.py": "math",
    # Finanse i podatki
    "expenses.py": "finance",
    "tax_calculator.py": "finance",
}


def _collect_modules(
    configured: list[tuple[str, str, str]],
    auto_desc: str,
) -> list[tuple[str, str, Path, bool]]:
    """Łączy listę zdefiniowaną w pliku z opcjonalnymi skryptami z folderu calc/."""
    items: list[tuple[str, str, Path, bool]] = []
    registered_paths: set[Path] = set()

    for title, desc, rel_path in configured:
        target = (BASE_DIR / rel_path).resolve()
        registered_paths.add(target)
        items.append((title, desc, target, target.is_file()))

    if AUTO_CALC_DIR.is_dir():
        for script in sorted(AUTO_CALC_DIR.glob("*.py")):
            if script.name.startswith("_"):
                continue
            resolved = script.resolve()
            if resolved in registered_paths:
                continue
            pretty_name = script.stem.replace("_", " ").capitalize()
            items.append((pretty_name, auto_desc, resolved, True))

    return items


def _group_calc_modules(
    modules: list[tuple[str, str, Path, bool]],
    categories: list[tuple[str, str]],
    category_map: dict[str, str],
) -> list[tuple[str, str, list[tuple[str, str, Path, bool]]]]:
    """Grupuje moduły według zdefiniowanej kolejności kategorii i pomija puste sekcje."""
    buckets: dict[str, list[tuple[str, str, Path, bool]]] = {key: [] for key, _ in categories}
    fallback_key = "custom" if "custom" in buckets else categories[-1][0]

    for item in modules:
        target_path = item[2]
        cat_key = category_map.get(target_path.name, fallback_key)
        if cat_key not in buckets:
            cat_key = fallback_key
        buckets[cat_key].append(item)

    return [
        (key, label, buckets[key])
        for key, label in categories
        if buckets[key]
    ]


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _is_descendant(widget: tk.Misc | None, ancestor: tk.Misc | None) -> bool:
    """Sprawdza, czy dany widżet znajduje się wewnątrz wskazanego kontenera."""
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


def _open_calc_window(
    parent: tk.Misc,
    lang: str,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    web_cards: list[tuple[str, str, str, str]],
    open_web_label: str,
    copy_web_label: str,
    hide_web_label: str,
    show_web_label: str,
    list_heading: str,
    list_hint: str,
    view_list_label: str,
    view_cat_label: str,
    expand_all_label: str,
    collapse_all_label: str,
    categories: list[tuple[str, str]],
    auto_desc: str,
    ready_badge: str,
    missing_badge: str,
    run_btn_label: str,
    close_btn_label: str,
    opened_web_prefix: str,
    copied_web_prefix: str,
    launched_mod_prefix: str,
    missing_mod_prefix: str,
    error_prefix: str,
) -> None:
    active_lang = "en" if lang.strip().lower().startswith("en") else "pl"

    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 580, 620
    _center_toplevel(win, width, height)

    anim_state = {"phase": 0.0, "chars": 0, "running": True}
    view_state = {"show_web": True}

    def stop_animation() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_animation)

    # --- Górny baner z animacją matematyczną ---
    hero_height = 132
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(side="top", fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)

    # Siatka kartezjańska i sinusoida po prawej stronie banera
    wave_x0, wave_x1 = 395, 562
    wave_cy = 66
    for gx in range(wave_x0, wave_x1 + 1, 24):
        canvas.create_line(gx, 20, gx, 112, fill="#1c2c47", width=1)
    for gy in (34, 66, 98):
        canvas.create_line(
            wave_x0,
            gy,
            wave_x1,
            gy,
            fill="#273c61" if gy == wave_cy else "#1c2c47",
            width=1,
        )

    sine_wave = canvas.create_line(
        wave_x0, wave_cy, wave_x1, wave_cy, fill="#38bdf8", width=2, smooth=True
    )
    sine_dot = canvas.create_oval(
        wave_x1 - 3, wave_cy - 3, wave_x1 + 3, wave_cy + 3, fill="#f4a261", outline=""
    )

    # Subtelne symbole matematyczne
    math_symbols = [
        (canvas.create_text(412, 22, text="π", fill="#476996", font=("Consolas", 10, "bold")), 0.0),
        (canvas.create_text(458, 110, text="∑", fill="#476996", font=("Consolas", 10, "bold")), 1.4),
        (canvas.create_text(506, 20, text="∫", fill="#476996", font=("Consolas", 10, "bold")), 2.8),
        (canvas.create_text(548, 110, text="φ", fill="#476996", font=("Consolas", 10, "bold")), 4.2),
    ]

    # Lewa odznaka: okrąg jednostkowy i wektor trygonometryczny
    cx, cy = 76, 66
    pulse_ring = canvas.create_oval(
        cx - 43, cy - 43, cx + 43, cy + 43, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 37,
        cy - 37,
        cx + 37,
        cy + 37,
        start=0,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 30,
        cy - 30,
        cx + 30,
        cy + 30,
        start=180,
        extent=105,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 24,
        cy - 24,
        cx + 24,
        cy + 24,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    # Osie i okrąg jednostkowy wewnątrz soczewki
    r_unit = 15
    canvas.create_line(cx - 19, cy, cx + 19, cy, fill="#3b5984", width=1)
    canvas.create_line(cx, cy - 19, cx, cy + 19, fill="#3b5984", width=1)
    canvas.create_oval(
        cx - r_unit,
        cy - r_unit,
        cx + r_unit,
        cy + r_unit,
        outline="#4d79b8",
        width=1,
    )
    proj_x = canvas.create_line(cx, cy, cx + r_unit, cy, fill="#38bdf8", width=1, dash=(2, 2))
    proj_y = canvas.create_line(cx + r_unit, cy, cx + r_unit, cy, fill="#38bdf8", width=1, dash=(2, 2))
    radius_vec = canvas.create_line(cx, cy, cx + r_unit, cy, fill="#f8fafc", width=2)
    unit_dot = canvas.create_oval(
        cx + r_unit - 3, cy - 3, cx + r_unit + 3, cy + 3, fill="#f4a261", outline=""
    )

    # Teksty banera
    canvas.create_text(
        142,
        30,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        142,
        57,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(142, 88, 150, 96, fill="#22c55e", outline="")
    canvas.create_text(
        158,
        92,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=20, pady=12)
    body.pack(fill="both", expand=True)

    # Dolny pasek pakowany jako pierwszy, aby przycisk Zamknij był zawsze widoczny
    bottom_bar = tk.Frame(body, bg="#f5f1e8")
    bottom_bar.pack(side="bottom", fill="x", pady=(6, 0))

    status_var = tk.StringVar(value="")
    status_lbl = tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    )
    status_lbl.pack(fill="x", pady=(0, 6))

    tk.Button(
        bottom_bar,
        text=close_btn_label,
        width=18,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_animation,
    ).pack()

    def handle_open_web(target_url: str) -> None:
        try:
            webbrowser.open(target_url, new=2)
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{opened_web_prefix}: {target_url}")
        except webbrowser.Error as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy_web(target_url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(target_url)
        win.update()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{copied_web_prefix}: {target_url}")

    def handle_run_module(mod_title: str, target: Path) -> None:
        if not target.is_file():
            status_lbl.configure(fg="#b45309")
            status_var.set(f"{missing_mod_prefix}: {target.name}")
            return

        child_env = os.environ.copy()
        child_env["SAKS_LANG"] = active_lang

        try:
            subprocess.Popen(
                [sys.executable, str(target), "--lang", active_lang],
                cwd=str(target.parent),
                env=child_env,
            ) # nosec B603
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{launched_mod_prefix}: {mod_title} ({target.name})")
        except OSError as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    # Kontener na karty narzędzi online (chowany/pokazywany przyciskiem zmiany widoku)
    web_cards_container = tk.Frame(body, bg="#f5f1e8")
    web_cards_container.pack(side="top", fill="x")

    card_styles = [
        ("#e8eef7", "#1a4b8c", "#1a4b8c", "#235ea8"),
        ("#e6f4ea", "#166534", "#2b5b44", "#357054"),
    ]

    # Karty narzędzi online (Kalkulator naukowy + Laboratorium fizyczne)
    for idx, (card_badge, card_title, card_desc, card_url) in enumerate(web_cards):
        badge_bg, badge_fg, btn_bg, btn_hover = card_styles[idx % len(card_styles)]

        card = tk.Frame(
            web_cards_container,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=7,
        )
        card.pack(side="top", fill="x", pady=(0, 8))

        top_row = tk.Frame(card, bg="#fffdf9")
        top_row.pack(fill="x")

        tk.Label(
            top_row,
            text=card_title,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 10, "bold"),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            top_row,
            text=card_badge,
            bg=badge_bg,
            fg=badge_fg,
            font=("Consolas", 8, "bold"),
            padx=6,
            pady=1,
        ).pack(side="right")

        tk.Label(
            card,
            text=card_desc,
            bg="#fffdf9",
            fg="#334155",
            font=("TkDefaultFont", 8),
            anchor="w",
        ).pack(fill="x", pady=(2, 4))

        actions = tk.Frame(card, bg="#fffdf9")
        actions.pack(fill="x")

        link_lbl = tk.Label(
            actions,
            text=card_url,
            bg="#fffdf9",
            fg="#475569",
            font=("Consolas", 8),
            anchor="w",
        )
        link_lbl.pack(side="left")

        tk.Button(
            actions,
            text=copy_web_label,
            width=9,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda u=card_url: handle_copy_web(u),
        ).pack(side="right")

        open_btn = tk.Button(
            actions,
            text=open_web_label,
            width=10,
            bg=btn_bg,
            fg="#ffffff",
            activebackground=btn_hover,
            activeforeground="#ffffff",
            cursor="hand2",
            font=("TkDefaultFont", 8, "bold"),
            command=lambda u=card_url: handle_open_web(u),
        )
        open_btn.pack(side="right", padx=(8, 4))
        open_btn.bind("<Enter>", lambda _e, b=open_btn, c=btn_hover: b.configure(bg=c))
        open_btn.bind("<Leave>", lambda _e, b=open_btn, c=btn_bg: b.configure(bg=c))

    # ==========================================================================
    # SEKCJA LOKALNYCH MODUŁÓW OBLICZENIOWYCH (calc/) — 2 WIDOKI
    # ==========================================================================
    configured_list = CALC_MODULES_EN if active_lang == "en" else CALC_MODULES_PL
    modules = _collect_modules(configured_list, auto_desc)
    grouped_modules = _group_calc_modules(modules, categories, CALC_CATEGORY_MAP)

    list_view_state = {"mode": "flat"}  # "flat" | "grouped"
    expanded_cats: set[str] = set()     # np. {"math"}, żeby otworzyć sekcję na starcie

    # Nagłówek sekcji lokalnych modułów + przycisk zmiany widoku
    list_header = tk.Frame(body, bg="#f5f1e8")
    list_header.pack(side="top", fill="x", pady=(2, 4))

    tk.Label(
        list_header,
        text=list_heading,
        bg="#f5f1e8",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        list_header,
        text=f"({len(modules)})",
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="w",
    ).pack(side="left", padx=(6, 0))

    def toggle_web_cards() -> None:
        if view_state["show_web"]:
            web_cards_container.pack_forget()
            view_state["show_web"] = False
            toggle_btn.configure(
                text=show_web_label,
                bg="#1a4b8c",
                fg="#ffffff",
                activebackground="#235ea8",
                activeforeground="#ffffff",
            )
        else:
            web_cards_container.pack(side="top", fill="x", before=list_header)
            view_state["show_web"] = True
            toggle_btn.configure(
                text=hide_web_label,
                bg="#e7e0d2",
                fg="#141e30",
                activebackground="#dbd2c0",
                activeforeground="#141e30",
            )
        list_canvas.yview_moveto(0)

    toggle_btn = tk.Button(
        list_header,
        text=hide_web_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8, "bold"),
        cursor="hand2",
        padx=8,
        pady=1,
        command=toggle_web_cards,
    )
    toggle_btn.pack(side="right")

    # Pasek przełączania widoku: Lista (płaska) / Kategorie (zwijane sekcje)
    view_bar = tk.Frame(body, bg="#f5f1e8")
    view_bar.pack(side="top", fill="x", pady=(0, 5))

    list_mode_buttons: dict[str, tk.Button] = {}

    hint_lbl = tk.Label(
        view_bar,
        text=list_hint,
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="e",
    )

    expand_all_btn = tk.Button(
        view_bar,
        text=expand_all_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        padx=8,
        pady=1,
    )

    # Przewijana lista modułów lokalnych
    list_wrapper = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
    )
    list_wrapper.pack(side="top", fill="both", expand=True)

    list_canvas = tk.Canvas(
        list_wrapper,
        bg="#fffdf9",
        height=165,
        highlightthickness=0,
    )
    list_scrollbar = tk.Scrollbar(
        list_wrapper, orient="vertical", command=list_canvas.yview
    )
    list_inner = tk.Frame(list_canvas, bg="#fffdf9")

    list_inner.bind(
        "<Configure>",
        lambda _e: list_canvas.configure(scrollregion=list_canvas.bbox("all")),
    )
    inner_window = list_canvas.create_window((0, 0), window=list_inner, anchor="nw")
    list_canvas.bind(
        "<Configure>",
        lambda e: list_canvas.itemconfigure(inner_window, width=e.width),
    )
    list_canvas.configure(yscrollcommand=list_scrollbar.set)

    list_canvas.pack(side="left", fill="both", expand=True)
    list_scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event: tk.Event) -> str | None:
        if not list_canvas.winfo_exists():
            return None
        if list_canvas.yview() == (0.0, 1.0):
            return "break"
        if getattr(event, "num", None) == 4:
            list_canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            list_canvas.yview_scroll(1, "units")
        else:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                list_canvas.yview_scroll(-max(1, int(delta / 120)), "units")
            elif delta < 0:
                list_canvas.yview_scroll(max(1, int(-delta / 120)), "units")
        return "break"

    def _bind_scroll_recursive(widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", _on_mousewheel, add="+")
        widget.bind("<Button-4>", _on_mousewheel, add="+")
        widget.bind("<Button-5>", _on_mousewheel, add="+")
        for child in widget.winfo_children():
            _bind_scroll_recursive(child)

    _bind_scroll_recursive(list_wrapper)

    def _set_surfaces_bg(
        hovered: bool,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        bg_val = hov if hovered else base
        for w in surfaces:
            if w.winfo_exists():
                w.configure(bg=bg_val)

    def _on_surfaces_leave(
        event: tk.Event,
        container: tk.Frame,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        if not container.winfo_exists():
            return
        under = container.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(under, container):
            return
        _set_surfaces_bg(False, surfaces, base, hov)

    def _build_calc_row(
        idx: int,
        mod_title: str,
        mod_desc: str,
        target_path: Path,
        exists: bool,
        pad_left: int = 12,
    ) -> None:
        row_bg = "#fffdf9" if idx % 2 == 0 else "#f7f3ea"
        hover_bg = "#efe9dc"

        row = tk.Frame(list_inner, bg=row_bg, padx=0, pady=8)
        row.pack(fill="x")

        inner_row = tk.Frame(row, bg=row_bg)
        inner_row.pack(fill="x", padx=(pad_left, 12))

        # Przycisk pakowany najpierw po prawej stronie, aby nigdy nie został ucięty
        run_btn = tk.Button(
            inner_row,
            text=run_btn_label,
            width=10,
            bg="#2b5b44" if exists else "#e2dcd0",
            fg="#ffffff" if exists else "#475569",
            activebackground="#357054",
            activeforeground="#ffffff",
            cursor="hand2" if exists else "arrow",
            font=("TkDefaultFont", 9, "bold" if exists else "normal"),
            command=lambda t=mod_title, p=target_path: handle_run_module(t, p),
        )
        run_btn.pack(side="right", padx=(12, 0), anchor="center")

        info_col = tk.Frame(inner_row, bg=row_bg)
        info_col.pack(side="left", fill="both", expand=True)

        title_line = tk.Frame(info_col, bg=row_bg)
        title_line.pack(fill="x")

        title_lbl = tk.Label(
            title_line,
            text=mod_title,
            bg=row_bg,
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        title_lbl.pack(side="left")

        badge_bg = "#dcfce7" if exists else "#fef3c7"
        badge_fg = "#166534" if exists else "#92400e"
        tk.Label(
            title_line,
            text=ready_badge if exists else missing_badge,
            bg=badge_bg,
            fg=badge_fg,
            font=("Consolas", 7, "bold"),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(8, 0))

        tk.Label(
            title_line,
            text=target_path.name,
            bg="#ece6d8",
            fg="#475569",
            font=("Consolas", 7),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(5, 0))

        desc_lbl = tk.Label(
            info_col,
            text=mod_desc,
            bg=row_bg,
            fg="#334155",
            font=("TkDefaultFont", 8),
            justify="left",
            wraplength=400,
            anchor="nw",
        )
        desc_lbl.pack(fill="x", pady=(4, 0))

        last_wrap = {"w": 400}

        def _sync_wrap(
            event: tk.Event,
            lbl: tk.Label = desc_lbl,
            state: dict[str, int] = last_wrap,
        ) -> None:
            target_w = max(200, event.width - 4)
            if abs(target_w - state["w"]) > 2 and lbl.winfo_exists():
                state["w"] = target_w
                lbl.configure(wraplength=target_w)

        info_col.bind("<Configure>", _sync_wrap)

        row_surfaces = (row, inner_row, info_col, title_line, title_lbl, desc_lbl)
        for surf in row_surfaces:
            surf.bind(
                "<Enter>",
                lambda _e, s=row_surfaces, b=row_bg, h=hover_bg: _set_surfaces_bg(True, s, b, h),
            )
            surf.bind(
                "<Leave>",
                lambda e, c=row, s=row_surfaces, b=row_bg, h=hover_bg: _on_surfaces_leave(e, c, s, b, h),
            )

    def _all_expanded() -> bool:
        return bool(grouped_modules) and all(k in expanded_cats for k, _, _ in grouped_modules)

    def _sync_expand_all_btn() -> None:
        expand_all_btn.configure(
            text=collapse_all_label if _all_expanded() else expand_all_label
        )

    def _refresh_scrollregion(reset_scroll: bool) -> None:
        if not list_canvas.winfo_exists() or not list_inner.winfo_exists():
            return
        list_inner.update_idletasks()
        bbox = list_canvas.bbox("all")
        list_canvas.configure(scrollregion=bbox if bbox else (0, 0, 0, 0))
        if reset_scroll or (bbox and (bbox[3] - bbox[1]) <= list_canvas.winfo_height()):
            list_canvas.yview_moveto(0)

    def _render_calc_list(reset_scroll: bool = False) -> None:
        if not list_inner.winfo_exists():
            return
        for child in list_inner.winfo_children():
            child.destroy()

        if list_view_state["mode"] == "flat":
            for idx, (mod_title, mod_desc, target_path, exists) in enumerate(modules):
                _build_calc_row(idx, mod_title, mod_desc, target_path, exists, pad_left=12)
                if idx < len(modules) - 1:
                    tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")
        else:
            for g_idx, (cat_key, cat_label, cat_items) in enumerate(grouped_modules):
                is_open = cat_key in expanded_cats
                ready_cnt = sum(1 for item in cat_items if item[3])
                count_text = (
                    str(ready_cnt) if ready_cnt == len(cat_items) else f"{ready_cnt}/{len(cat_items)}"
                )

                hdr_bg = "#e4dcc9" if is_open else "#ede6d6"
                hdr_hover = "#dbd1ba"
                accent_bg = "#1a4b8c" if is_open else "#c8beaa"

                hdr = tk.Frame(list_inner, bg=hdr_bg, cursor="hand2")
                hdr.pack(fill="x")

                accent_bar = tk.Frame(hdr, bg=accent_bg, width=4, cursor="hand2")
                accent_bar.pack(side="left", fill="y")

                hdr_content = tk.Frame(hdr, bg=hdr_bg, padx=10, pady=6, cursor="hand2")
                hdr_content.pack(side="left", fill="x", expand=True)

                arrow_lbl = tk.Label(
                    hdr_content,
                    text="▼" if is_open else "▶",
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 8, "bold"),
                    width=2,
                    cursor="hand2",
                )
                arrow_lbl.pack(side="left")

                cat_lbl = tk.Label(
                    hdr_content,
                    text=cat_label,
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 9, "bold"),
                    anchor="w",
                    cursor="hand2",
                )
                cat_lbl.pack(side="left", padx=(2, 0))

                count_badge = tk.Label(
                    hdr_content,
                    text=count_text,
                    bg="#141e30" if is_open else "#d8cfb9",
                    fg="#ffffff" if is_open else "#334155",
                    font=("Consolas", 8, "bold"),
                    padx=6,
                    pady=0,
                    cursor="hand2",
                )
                count_badge.pack(side="right")

                hdr_surfaces = (hdr, hdr_content, arrow_lbl, cat_lbl)
                for surf in hdr_surfaces:
                    surf.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))
                    surf.bind(
                        "<Enter>",
                        lambda _e, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _set_surfaces_bg(True, s, b, h),
                    )
                    surf.bind(
                        "<Leave>",
                        lambda e, c=hdr, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _on_surfaces_leave(e, c, s, b, h),
                    )
                accent_bar.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))
                count_badge.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))

                if is_open:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")
                    for idx, (mod_title, mod_desc, target_path, exists) in enumerate(cat_items):
                        _build_calc_row(idx, mod_title, mod_desc, target_path, exists, pad_left=20)
                        if idx < len(cat_items) - 1:
                            tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")

                if g_idx < len(grouped_modules) - 1:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")

            _sync_expand_all_btn()

        for child in list_inner.winfo_children():
            _bind_scroll_recursive(child)

        _refresh_scrollregion(reset_scroll)

    def toggle_category(cat_key: str) -> None:
        if cat_key in expanded_cats:
            expanded_cats.remove(cat_key)
        else:
            expanded_cats.add(cat_key)
        _render_calc_list(reset_scroll=False)

    def toggle_expand_all() -> None:
        if _all_expanded():
            expanded_cats.clear()
        else:
            expanded_cats.update(k for k, _, _ in grouped_modules)
        _render_calc_list(reset_scroll=False)

    expand_all_btn.configure(command=toggle_expand_all)

    def select_list_mode(new_mode: str) -> None:
        list_view_state["mode"] = new_mode
        for key, btn in list_mode_buttons.items():
            if key == new_mode:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))

        if new_mode == "grouped":
            hint_lbl.pack_forget()
            expand_all_btn.pack(side="right")
            _sync_expand_all_btn()
        else:
            expand_all_btn.pack_forget()
            hint_lbl.pack(side="right")

        _render_calc_list(reset_scroll=True)

    for v_key, v_label in (("flat", view_list_label), ("grouped", view_cat_label)):
        v_btn = tk.Button(
            view_bar,
            text=v_label,
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=10,
            pady=1,
            command=lambda k=v_key: select_list_mode(k),
        )
        v_btn.pack(side="left", padx=(0, 5))
        list_mode_buttons[v_key] = v_btn

    select_list_mode("flat")

    # --- Pętla animacji ---
    def animate() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            # Pulsowanie pierścienia zewnętrznego
            pulse_r = 42 + 2.8 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            # Obrót łuków orbitalnych
            canvas.itemconfigure(arc_outer, start=(phase * 45) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 60) % 360)

            # Wektor na okręgu jednostkowym (cos θ, sin θ)
            theta = phase * 1.35
            ux = cx + r_unit * math.cos(theta)
            uy = cy - r_unit * math.sin(theta)
            canvas.coords(radius_vec, cx, cy, ux, uy)
            canvas.coords(proj_x, ux, cy, ux, uy)
            canvas.coords(proj_y, cx, uy, ux, uy)
            canvas.coords(unit_dot, ux - 3, uy - 3, ux + 3, uy + 3)

            # Fala sinusoidalna po prawej stronie banera
            wave_pts: list[float] = []
            for wx in range(wave_x0, wave_x1 + 1, 4):
                wy = wave_cy - 22 * math.sin((wx - wave_x0) * 0.068 - phase * 1.9)
                wave_pts.extend((wx, wy))
            canvas.coords(sine_wave, *wave_pts)
            last_x, last_y = wave_pts[-2], wave_pts[-1]
            canvas.coords(sine_dot, last_x - 3, last_y - 3, last_x + 3, last_y + 3)

            # Pulsowanie kolorów symboli matematycznych
            for sym_id, sym_offset in math_symbols:
                glow = math.sin(phase * 1.4 + sym_offset)
                sym_color = "#60a5fa" if glow > 0.35 else "#3b5984"
                canvas.itemconfigure(sym_id, fill=sym_color)

            # Pulsowanie diody statusu
            dot_color = "#22c55e" if math.sin(phase * 1.6) > -0.3 else "#15803d"
            canvas.itemconfigure(status_dot, fill=dot_color)

            # Płynne odkrywanie podtytułu
            if anim_state["chars"] < len(banner_subtitle):
                anim_state["chars"] += 2
                canvas.itemconfigure(
                    subtitle_item, text=banner_subtitle[: anim_state["chars"]]
                )

            win.after(33, animate)
        except tk.TclError:
            anim_state["running"] = False

    animate()


def open_calc_pl(parent: tk.Misc) -> None:
    """Otwiera okno modułu Oblicz dla wersji polskiej."""
    _open_calc_window(
        parent=parent,
        lang="pl",
        title=f"{SHORT_NAME} {APP_VERSION} — Oblicz i kalkulatory",
        banner_title="MODUŁ OBLICZENIOWY KAJOTTE STUDIO",
        banner_subtitle="Kalkulator naukowy, laboratorium fizyczne oraz narzędzia Python",
        badge_status="MATEMATYKA I FIZYKA • GOTOWY",
        web_cards=[
            (
                "KAJOTTE STUDIO ONLINE",
                "Kalkulator naukowy (wersja przeglądarkowa)",
                "Trygonometria, logarytmy, potęgi, stałe matematyczne oraz wysyłka wyników.",
                WEB_CALC_URL_PL,
            ),
            (
                "SYMULACJE I FALE",
                "Laboratorium fizyczne (oscyloskop i analiza sygnałów)",
                "Dwukanałowy oscyloskop, generator przebiegów, widmo częstotliwości i zjawiska falowe.",
                WEB_PHYSICS_URL_PL,
            ),
        ],
        open_web_label="Otwórz",
        copy_web_label="Kopiuj",
        hide_web_label="Ukryj online",
        show_web_label="Pokaż online",
        list_heading="Lokalne moduły obliczeniowe (Python):",
        list_hint="folder: calc",
        view_list_label="Lista",
        view_cat_label="Kategorie",
        expand_all_label="Rozwiń wszystkie",
        collapse_all_label="Zwiń wszystkie",
        categories=CALC_CATEGORIES_PL,
        auto_desc="Dodatkowy moduł obliczeniowy wykryty automatycznie w katalogu calc/",
        ready_badge="GOTOWY",
        missing_badge="BRAK PLIKU",
        run_btn_label="Uruchom",
        close_btn_label="Zamknij",
        opened_web_prefix="Otwarto w przeglądarce",
        copied_web_prefix="Skopiowano adres",
        launched_mod_prefix="Uruchomiono moduł",
        missing_mod_prefix="Nie znaleziono pliku modułu",
        error_prefix="Błąd",
    )


def open_calc_en(parent: tk.Misc) -> None:
    """Opens the Calculate module window for the English version."""
    _open_calc_window(
        parent=parent,
        lang="en",
        title=f"{SHORT_NAME} {APP_VERSION} — Calculate & Calculators",
        banner_title="KAJOTTE STUDIO CALCULATION MODULE",
        banner_subtitle="Scientific calculator, physics lab, and local Python tools",
        badge_status="MATHEMATICS & PHYSICS • READY",
        web_cards=[
            (
                "KAJOTTE STUDIO ONLINE",
                "Scientific Calculator (Web Version)",
                "Trigonometry, logarithms, powers, mathematical constants, and result export.",
                WEB_CALC_URL_EN,
            ),
            (
                "SIMULATIONS & WAVES",
                "Physics Laboratory (Oscilloscope & Signal Analyzer)",
                "Dual-channel oscilloscope, waveform generator, frequency spectrum, and wave physics.",
                WEB_PHYSICS_URL_EN,
            ),
        ],
        open_web_label="Open",
        copy_web_label="Copy",
        hide_web_label="Hide online",
        show_web_label="Show online",
        list_heading="Local calculation modules (Python):",
        list_hint="folder: calc",
        view_list_label="List",
        view_cat_label="Categories",
        expand_all_label="Expand all",
        collapse_all_label="Collapse all",
        categories=CALC_CATEGORIES_EN,
        auto_desc="Additional calculation module auto-detected in calc/ directory",
        ready_badge="READY",
        missing_badge="MISSING FILE",
        run_btn_label="Run",
        close_btn_label="Close",
        opened_web_prefix="Opened in browser",
        copied_web_prefix="Copied URL",
        launched_mod_prefix="Launched module",
        missing_mod_prefix="Module file not found",
        error_prefix="Error",
    )