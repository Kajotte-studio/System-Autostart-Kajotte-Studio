#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł linków projektu / Project Links Module (PL / EN)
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

# (etykieta, adres_url, znacznik_kategorii, kolor_znacznika)
PORTAL_LINKS_PL: list[tuple[str, str, str, str]] = [
    ("Portal edukacyjny (strona główna)", SITE_URL, "Nr.3", "#1a4b8c"),
    ("Poland HUB (polska przestrzeń)", "https://kajotte-studio.pl", "Nr.2", "#2b5b44"),
    ("Galeria GitHub (galeria i artykuły)", "https://kajotte-studio.github.io", "Nr.1", "#4338ca"),
    ("GitHub (kod źródłowy)", "https://github.com/Kajotte-studio", "GITHUB", "#1e293b"),
    ("PyPI (pakiet kajotte-studio-tools)", "https://pypi.org/user/Kajotte-Studio/", "PYPI", "#0369a1"),
]

SUPPORT_LINKS_PL: list[tuple[str, str, str, str]] = [
    ("Strona wsparcia projektu", f"{SITE_URL}/support_pl.html", "WSPARCIE", "#b45309"),
    ("GitHub Sponsors", "https://github.com/sponsors/Kajotte-studio", "GITHUB", "#9d174d"),
    ("Ko-fi (wsparcie twórcy)", "https://ko-fi.com/kajottestudio", "KO-FI", "#0f766e"),
]

PORTAL_LINKS_EN: list[tuple[str, str, str, str]] = [
    ("Educational portal (main site)", SITE_URL, "No.3", "#1a4b8c"),
    ("Poland HUB (regional showcase)", "https://kajotte-studio.pl", "No.2", "#2b5b44"),
    ("GitHub Gallery (gallery & articles)", "https://kajotte-studio.github.io", "No.1", "#4338ca"),
    ("GitHub (source code)", "https://github.com/Kajotte-studio", "GITHUB", "#1e293b"),
    ("PyPI (kajotte-studio-tools package)", "https://pypi.org/user/Kajotte-Studio/", "PYPI", "#0369a1"),
]

SUPPORT_LINKS_EN: list[tuple[str, str, str, str]] = [
    ("Project support page", f"{SITE_URL}/support_en.html", "SUPPORT", "#b45309"),
    ("GitHub Sponsors", "https://github.com/sponsors/Kajotte-studio", "GITHUB", "#9d174d"),
    ("Ko-fi (creator support)", "https://ko-fi.com/kajottestudio", "KO-FI", "#0f766e"),
]


def _fit_and_center_toplevel(win: tk.Toplevel, min_width: int) -> None:
    """Dopasowuje rozmiar okna do faktycznej zawartości i centruje je na ekranie."""
    win.update_idletasks()
    width = max(min_width, win.winfo_reqwidth())
    height = win.winfo_reqheight() + 4
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _open_links_window(
    parent: tk.Misc,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    portals_heading: str,
    support_heading: str,
    portal_links: list[tuple[str, str, str, str]],
    support_links: list[tuple[str, str, str, str]],
    open_label: str,
    copy_label: str,
    ready_status: str,
    opened_prefix: str,
    copied_prefix: str,
    error_prefix: str,
    close_label: str,
) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width = 690
    hero_height = 112

    # --- Górny baner z animowanym emblematem sieciowym ---
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)
    canvas.create_oval(535, -45, 715, 135, outline="#1f3252", width=2)
    canvas.create_oval(570, -15, 695, 110, outline="#263d63", width=1)

    cx, cy = 70, 56
    pulse_ring = canvas.create_oval(
        cx - 38, cy - 38, cx + 38, cy + 38, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 32,
        cy - 32,
        cx + 32,
        cy + 32,
        start=0,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.2,
    )
    arc_inner = canvas.create_arc(
        cx - 25,
        cy - 25,
        cx + 25,
        cy + 25,
        start=180,
        extent=115,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 19,
        cy - 19,
        cx + 19,
        cy + 19,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    # Węzły sieciowe wewnątrz emblematu
    node_coords = [
        (cx - 8, cy - 5),
        (cx + 8, cy - 6),
        (cx, cy + 8),
    ]
    canvas.create_line(*node_coords[0], *node_coords[1], fill="#93c5fd", width=1.6)
    canvas.create_line(*node_coords[1], *node_coords[2], fill="#93c5fd", width=1.6)
    canvas.create_line(*node_coords[2], *node_coords[0], fill="#93c5fd", width=1.6)
    for nx, ny in node_coords:
        canvas.create_oval(nx - 3, ny - 3, nx + 3, ny + 3, fill="#f8fafc", outline="#38bdf8", width=1)

    # Orbita z krążącym punktem sygnału
    orbit_dot = canvas.create_oval(cx + 29, cy - 3, cx + 35, cy + 3, fill="#38bdf8", outline="")

    canvas.create_text(
        132,
        27,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        132,
        52,
        text="",
        width=width - 150,
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(132, 78, 140, 86, fill="#22c55e", outline="")
    canvas.create_text(
        148,
        82,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=20, pady=10)
    body.pack(fill="both", expand=True)

    status_var = tk.StringVar(value=ready_status)
    status_fg_holder: list[tk.Label] = []

    def handle_open(url: str) -> None:
        try:
            webbrowser.open(url, new=2)
            status_var.set(f"{opened_prefix}: {url}")
            if status_fg_holder:
                status_fg_holder[0].configure(fg="#166534")
        except webbrowser.Error as err:
            status_var.set(f"{error_prefix}: {err}")
            if status_fg_holder:
                status_fg_holder[0].configure(fg="#991b1b")

    def handle_copy(url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(url)
        win.update()
        status_var.set(f"{copied_prefix}: {url}")
        if status_fg_holder:
            status_fg_holder[0].configure(fg="#1a4b8c")

    def build_section(heading_text: str, items: list[tuple[str, str, str, str]]) -> None:
        sec_header = tk.Frame(body, bg="#f5f1e8")
        sec_header.pack(fill="x", pady=(0, 3))

        tk.Label(
            sec_header,
            text=heading_text,
            bg="#f5f1e8",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            sec_header,
            text=f"{len(items)}",
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=6,
            pady=1,
        ).pack(side="right")

        card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=4,
        )
        card.pack(fill="x", pady=(0, 8))

        for idx, (label, url, tag_text, tag_bg) in enumerate(items):
            if idx > 0:
                tk.Frame(card, bg="#ede7dc", height=1).pack(fill="x", pady=1)

            row = tk.Frame(card, bg="#fffdf9", padx=4, pady=2)
            row.pack(fill="x")

            badge = tk.Label(
                row,
                text=tag_text,
                bg=tag_bg,
                fg="#ffffff",
                font=("Consolas", 7, "bold"),
                width=9,
                pady=2,
            )
            badge.pack(side="left", padx=(0, 8))

            text_col = tk.Frame(row, bg="#fffdf9")
            text_col.pack(side="left", fill="x", expand=True)

            title_lbl = tk.Label(
                text_col,
                text=label,
                bg="#fffdf9",
                fg="#141e30",
                font=("TkDefaultFont", 9, "bold"),
                anchor="w",
            )
            title_lbl.pack(anchor="w")

            url_lbl = tk.Label(
                text_col,
                text=url,
                bg="#fffdf9",
                fg="#475569",
                font=("Consolas", 8),
                anchor="w",
            )
            url_lbl.pack(anchor="w")

            btn_open = tk.Button(
                row,
                text=open_label,
                width=8,
                bg="#1a4b8c",
                fg="#ffffff",
                activebackground="#143a6d",
                activeforeground="#ffffff",
                font=("TkDefaultFont", 8, "bold"),
                cursor="hand2",
                command=lambda u=url: handle_open(u),
            )
            btn_open.pack(side="left", padx=(6, 4))
            btn_open.bind("<Enter>", lambda _e, b=btn_open: b.configure(bg="#235ea8"))
            btn_open.bind("<Leave>", lambda _e, b=btn_open: b.configure(bg="#1a4b8c"))

            btn_copy = tk.Button(
                row,
                text=copy_label,
                width=8,
                bg="#e7e0d2",
                activebackground="#dcd3c2",
                font=("TkDefaultFont", 8),
                cursor="hand2",
                command=lambda u=url: handle_copy(u),
            )
            btn_copy.pack(side="left")

            # Subtelne podświetlenie wiersza po najechaniu kursorem
            hover_targets = (row, text_col, title_lbl, url_lbl)

            def on_enter(_e: tk.Event, targets: tuple[tk.Widget, ...] = hover_targets) -> None:
                for w in targets:
                    w.configure(bg="#f3efe6")

            def on_leave(_e: tk.Event, targets: tuple[tk.Widget, ...] = hover_targets) -> None:
                for w in targets:
                    w.configure(bg="#fffdf9")

            for widget in hover_targets:
                widget.bind("<Enter>", on_enter)
                widget.bind("<Leave>", on_leave)

    build_section(portals_heading, portal_links)
    build_section(support_heading, support_links)

    # --- Pasek statusu i przycisk zamknięcia ---
    footer = tk.Frame(body, bg="#f5f1e8")
    footer.pack(fill="x", pady=(2, 0))

    status_box = tk.Frame(
        footer,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=8,
        pady=4,
    )
    status_box.pack(side="left", fill="x", expand=True, padx=(0, 10))

    status_lbl = tk.Label(
        status_box,
        textvariable=status_var,
        bg="#fffdf9",
        fg="#334155",
        font=("Consolas", 8),
        anchor="w",
    )
    status_lbl.pack(fill="x")
    status_fg_holder.append(status_lbl)

    anim_state = {"phase": 0.0, "chars": 0, "running": True}

    def stop_animation() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_animation)

    tk.Button(
        footer,
        text=close_label,
        width=13,
        bg="#e7e0d2",
        activebackground="#dcd3c2",
        font=("TkDefaultFont", 9, "bold"),
        cursor="hand2",
        command=stop_animation,
    ).pack(side="right")

    # Automatyczne dopasowanie wysokości okna do pełnej zawartości i wyśrodkowanie
    _fit_and_center_toplevel(win, width)

    # --- Pętla animacji banera ---
    def animate() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            pulse_r = 37 + 2.5 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            canvas.itemconfigure(arc_outer, start=(phase * 42) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 56) % 360)

            orbit_rad = phase * 1.15
            ox = cx + 32 * math.cos(orbit_rad)
            oy = cy - 32 * math.sin(orbit_rad)
            canvas.coords(orbit_dot, ox - 3, oy - 3, ox + 3, oy + 3)

            dot_color = "#22c55e" if math.sin(phase * 1.6) > -0.3 else "#15803d"
            canvas.itemconfigure(status_dot, fill=dot_color)

            if anim_state["chars"] < len(banner_subtitle):
                anim_state["chars"] += 2
                canvas.itemconfigure(
                    subtitle_item, text=banner_subtitle[: anim_state["chars"]]
                )

            win.after(33, animate)
        except tk.TclError:
            anim_state["running"] = False

    animate()


def open_links_pl(parent: tk.Misc) -> None:
    """Otwiera okno z linkami do stron projektu Kajotte Studio (PL)."""
    _open_links_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Informacje i strony projektu",
        banner_title="STRONY I REPOZYTORIA KAJOTTE STUDIO",
        banner_subtitle="Oficjalne portale edukacyjne, kod źródłowy oraz kanały wsparcia",
        badge_status="EKOSYSTEM • KAJOTTE STUDIO",
        portals_heading="Portale, galeria i repozytoria kodu",
        support_heading="Wsparcie rozwoju projektu",
        portal_links=PORTAL_LINKS_PL,
        support_links=SUPPORT_LINKS_PL,
        open_label="Otwórz",
        copy_label="Kopiuj",
        ready_status="Kliknij przycisk Otwórz lub Kopiuj przy wybranej pozycji.",
        opened_prefix="Otwarto",
        copied_prefix="Skopiowano",
        error_prefix="Błąd przeglądarki",
        close_label="Zamknij",
    )


def open_links_en(parent: tk.Misc) -> None:
    """Opens the window with Kajotte Studio project links (EN)."""
    _open_links_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Project Info & Links",
        banner_title="KAJOTTE STUDIO WEBSITES & REPOSITORIES",
        banner_subtitle="Official educational portals, open-source code, and support channels",
        badge_status="ECOSYSTEM • KAJOTTE STUDIO",
        portals_heading="Portals, gallery & code repositories",
        support_heading="Project support & sponsorship",
        portal_links=PORTAL_LINKS_EN,
        support_links=SUPPORT_LINKS_EN,
        open_label="Open",
        copy_label="Copy",
        ready_status="Click Open or Copy next to any item.",
        opened_prefix="Opened",
        copied_prefix="Copied",
        error_prefix="Browser error",
        close_label="Close",
    )