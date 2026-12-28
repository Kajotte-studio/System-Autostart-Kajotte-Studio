#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł Centrum Pobierania / Download Center Module (PL / EN)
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

from version_data import SHORT_NAME, APP_VERSION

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

DOWNLOAD_CENTER_URL_PL = "https://kajotte-studio.com/index_download_pl.html"
SAKS_MIT_URL_PL = "https://kajotte-studio.com/saks_download_pl.html"

DOWNLOAD_CENTER_URL_EN = "https://kajotte-studio.com/index_download_en.html"
SAKS_MIT_URL_EN = "https://kajotte-studio.com/saks_download_en.html"


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _open_download_window(
    parent: tk.Misc,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    cards: list[tuple[str, str, str, str]],
    open_btn_label: str,
    copy_btn_label: str,
    close_btn_label: str,
    opened_prefix: str,
    copied_prefix: str,
    error_prefix: str,
) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 560, 495
    _center_toplevel(win, width, height)

    # --- Górny baner z animacją ---
    hero_height = 136
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)
    canvas.create_oval(410, -45, 595, 140, outline="#1f3252", width=2)
    canvas.create_oval(445, -15, 575, 115, outline="#263d63", width=1)

    cx, cy = 76, 68
    pulse_ring = canvas.create_oval(
        cx - 44, cy - 44, cx + 44, cy + 44, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 38,
        cy - 38,
        cx + 38,
        cy + 38,
        start=45,
        extent=120,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 38,
        cy - 38,
        cx + 38,
        cy + 38,
        start=225,
        extent=120,
        style=tk.ARC,
        outline="#f4a261",
        width=2.5,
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

    # Zasobnik (tacka) pobierania wewnątrz odznaki
    canvas.create_line(
        cx - 10, cy + 6, cx - 10, cy + 11, cx + 10, cy + 11, cx + 10, cy + 6,
        fill="#f4a261",
        width=2,
    )
    # Ruchoma strzałka pobierania
    arrow_shaft = canvas.create_line(
        cx, cy - 11, cx, cy + 3, fill="#f8fafc", width=2.5
    )
    arrow_head = canvas.create_polygon(
        cx - 6, cy - 2, cx + 6, cy - 2, cx, cy + 5, fill="#38bdf8", outline=""
    )

    canvas.create_text(
        144,
        32,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        144,
        60,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(144, 92, 152, 100, fill="#22c55e", outline="")
    canvas.create_text(
        160,
        96,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna i karty pobierania ---
    body = tk.Frame(win, bg="#f5f1e8", padx=22, pady=14)
    body.pack(fill="both", expand=True)

    status_var = tk.StringVar(value="")

    def handle_open(target_url: str) -> None:
        try:
            webbrowser.open(target_url, new=2)
            status_var.set(f"{opened_prefix}: {target_url}")
        except webbrowser.Error as err:
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy(target_url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(target_url)
        win.update()
        status_var.set(f"{copied_prefix}: {target_url}")

    for idx, (badge_text, card_title, card_desc, url) in enumerate(cards):
        card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        card.pack(fill="x", pady=(0, 10))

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
            text=badge_text,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=6,
            pady=1,
        ).pack(side="right")

        tk.Label(
            card,
            text=card_desc,
            bg="#fffdf9",
            fg="#334155",
            font=("TkDefaultFont", 9),
            justify="left",
            wraplength=480,
            anchor="w",
        ).pack(fill="x", pady=(4, 6))

        action_row = tk.Frame(card, bg="#fffdf9")
        action_row.pack(fill="x")

        url_lbl = tk.Label(
            action_row,
            text=url,
            bg="#fffdf9",
            fg="#475569",
            font=("Consolas", 8),
            anchor="w",
        )
        url_lbl.pack(side="left")

        btn_primary = idx == 0
        btn_bg = "#1a4b8c" if btn_primary else "#2b5b44"
        btn_hover = "#235ea8" if btn_primary else "#357054"

        tk.Button(
            action_row,
            text=copy_btn_label,
            width=9,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            cursor="hand2",
            command=lambda u=url: handle_copy(u),
        ).pack(side="right")

        open_btn = tk.Button(
            action_row,
            text=open_btn_label,
            width=10,
            bg=btn_bg,
            fg="#ffffff",
            activebackground=btn_hover,
            activeforeground="#ffffff",
            cursor="hand2",
            font=("TkDefaultFont", 9, "bold"),
            command=lambda u=url: handle_open(u),
        )
        open_btn.pack(side="right", padx=(8, 4))
        open_btn.bind("<Enter>", lambda _e, b=open_btn, c=btn_hover: b.configure(bg=c))
        open_btn.bind("<Leave>", lambda _e, b=open_btn, c=btn_bg: b.configure(bg=c))

    tk.Label(
        body,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    ).pack(fill="x", pady=(0, 8))

    anim_state = {"phase": 0.0, "chars": 0, "running": True}

    def stop_animation() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_animation)

    tk.Button(
        body,
        text=close_btn_label,
        width=18,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_animation,
    ).pack()

    def animate() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            # Pulsowanie zewnętrznego pierścienia
            pulse_r = 43 + 3.0 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            # Obrót łuków zewnętrznych
            rot = (phase * 42) % 360
            canvas.itemconfigure(arc_outer, start=(45 + rot) % 360)
            canvas.itemconfigure(arc_inner, start=(225 + rot) % 360)

            # Płynny ruch strzałki pobierania góra-dół
            offset_y = 2.5 * math.sin(phase * 1.5)
            canvas.coords(
                arrow_shaft,
                cx,
                cy - 11 + offset_y,
                cx,
                cy + 3 + offset_y,
            )
            canvas.coords(
                arrow_head,
                cx - 6,
                cy - 2 + offset_y,
                cx + 6,
                cy - 2 + offset_y,
                cx,
                cy + 5 + offset_y,
            )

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


def open_download_pl(parent: tk.Misc) -> None:
    """Otwiera okno Centrum pobierania dla wersji polskiej."""
    _open_download_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Centrum pobierania",
        banner_title="CENTRUM POBIERANIA KAJOTTE STUDIO",
        banner_subtitle="Darmowe programy, narzędzia i niezależne moduły Python",
        badge_status="ONLINE • DARMOWE WYDANIA",
        cards=[
            (
                "PORTAL GŁÓWNY",
                "Centrum Pobierania — moduły na licencji MIT",
                (
                    "Pełny katalog oprogramowania, narzędzi systemowych, skryptów "
                    "oraz zasobów edukacyjnych udostępnianych bezpłatnie w projekcie."
                ),
                DOWNLOAD_CENTER_URL_PL,
            ),
            (
                "PORTAL GŁÓWNY",
                f"{SHORT_NAME} — moduły na licencji MIT",
                (
                    f"Niezależnie działające, pojedyncze moduły projektu {SHORT_NAME} "
                    "do pobrania osobno i swobodnego wykorzystania na otwartej licencji MIT."
                ),
                SAKS_MIT_URL_PL,
            ),
        ],
        open_btn_label="Otwórz",
        copy_btn_label="Kopiuj",
        close_btn_label="Zamknij",
        opened_prefix="Otwarto w przeglądarce",
        copied_prefix="Skopiowano adres",
        error_prefix="Błąd otwierania przeglądarki",
    )


def open_download_en(parent: tk.Misc) -> None:
    """Opens the Download Center window for the English version."""
    _open_download_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Download Center",
        banner_title="KAJOTTE STUDIO DOWNLOAD CENTER",
        banner_subtitle="Free utilities, tools, and standalone Python modules",
        badge_status="ONLINE • FREE RELEASES",
        cards=[
            (
                "MAIN PORTAL",
                "Download Center — MIT-licensed modules",
                (
                    "Complete catalog of free software, system utilities, scripts, "
                    "and educational resources published by Kajotte Studio."
                ),
                DOWNLOAD_CENTER_URL_EN,
            ),
            (
                "MAIN PORTAL",
                f"{SHORT_NAME} — MIT-licensed modules",
                (
                    f"Standalone, independently working {SHORT_NAME} modules available "
                    "for individual download under the permissive MIT license."
                ),
                SAKS_MIT_URL_EN,
            ),
        ],
        open_btn_label="Open",
        copy_btn_label="Copy",
        close_btn_label="Close",
        opened_prefix="Opened in browser",
        copied_prefix="Copied URL",
        error_prefix="Browser error",
    )