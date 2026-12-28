#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł Asystenta / Assistant Module (PL / EN)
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

ASSISTANT_URL_PL = "https://kajotte-studio.com/assistant_pl.html"
ASSISTANT_URL_EN = "https://kajotte-studio.com/assistant_en.html"


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _open_assistant_window(
    parent: tk.Misc,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    intro_heading: str,
    intro_body: str,
    features: list[str],
    url: str,
    open_btn_label: str,
    copy_btn_label: str,
    close_btn_label: str,
    opened_msg: str,
    copied_msg: str,
    error_prefix: str,
) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 540, 445
    _center_toplevel(win, width, height)

    # --- Górny baner z animacją ---
    hero_height = 148
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(fill="x")

    # Subtelne linie dekoracyjne w tle banera
    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)
    canvas.create_oval(390, -45, 575, 140, outline="#1f3252", width=2)
    canvas.create_oval(425, -15, 555, 115, outline="#263d63", width=1)

    cx, cy = 78, 74
    # Zewnętrzna pulsująca poświata
    pulse_ring = canvas.create_oval(
        cx - 46, cy - 46, cx + 46, cy + 46, outline="#2b4c7e", width=2
    )
    # Dwa przeciwbieżne łuki orbitalne
    arc_outer = canvas.create_arc(
        cx - 40,
        cy - 40,
        cx + 40,
        cy + 40,
        start=0,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 31,
        cy - 31,
        cx + 31,
        cy + 31,
        start=180,
        extent=95,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    # Rdzeń odznaki
    canvas.create_oval(
        cx - 22,
        cy - 22,
        cx + 22,
        cy + 22,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )
    canvas.create_text(
        cx,
        cy - 4,
        text="SAKS",
        fill="#f8fafc",
        font=("Consolas", 9, "bold"),
    )
    canvas.create_text(
        cx,
        cy + 8,
        text="AI",
        fill="#38bdf8",
        font=("Consolas", 8, "bold"),
    )
    # Krążący punkt na orbicie
    orbit_dot = canvas.create_oval(
        cx + 43, cy - 3, cx + 49, cy + 3, fill="#f4a261", outline=""
    )

    # Teksty banera po prawej stronie odznaki
    canvas.create_text(
        148,
        36,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        148,
        64,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(148, 96, 156, 104, fill="#22c55e", outline="")
    canvas.create_text(
        164,
        100,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=22, pady=16)
    body.pack(fill="both", expand=True)

    tk.Label(
        body,
        text=intro_heading,
        bg="#f5f1e8",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    ).pack(fill="x")

    tk.Label(
        body,
        text=intro_body,
        bg="#f5f1e8",
        fg="#334155",
        font=("TkDefaultFont", 9),
        justify="left",
        wraplength=490,
        anchor="w",
    ).pack(fill="x", pady=(4, 10))

    card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=10,
    )
    card.pack(fill="x", pady=(0, 10))

    for feat in features:
        row = tk.Frame(card, bg="#fffdf9")
        row.pack(fill="x", pady=2)
        tk.Label(
            row,
            text="▸",
            bg="#fffdf9",
            fg="#d97706",
            font=("TkDefaultFont", 10, "bold"),
        ).pack(side="left", padx=(0, 6))
        tk.Label(
            row,
            text=feat,
            bg="#fffdf9",
            fg="#1e293b",
            font=("TkDefaultFont", 9),
            anchor="w",
        ).pack(side="left", fill="x")

    status_var = tk.StringVar(value="")

    def handle_open() -> None:
        try:
            webbrowser.open(url, new=2)
            status_var.set(opened_msg)
        except webbrowser.Error as err:
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy() -> None:
        win.clipboard_clear()
        win.clipboard_append(url)
        win.update()
        status_var.set(copied_msg)

    url_row = tk.Frame(body, bg="#f5f1e8")
    url_row.pack(fill="x", pady=(2, 4))

    url_lbl = tk.Label(
        url_row,
        text=url,
        bg="#f5f1e8",
        fg="#1a4b8c",
        cursor="hand2",
        font=("Consolas", 9, "underline"),
        anchor="w",
    )
    url_lbl.pack(side="left")
    url_lbl.bind("<Button-1>", lambda _e: handle_open())

    tk.Label(
        body,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    ).pack(fill="x", pady=(2, 8))

    # --- Przyciski ---
    btn_row = tk.Frame(body, bg="#f5f1e8")
    btn_row.pack(fill="x")

    btn_open = tk.Button(
        btn_row,
        text=open_btn_label,
        width=20,
        bg="#1a4b8c",
        fg="#ffffff",
        activebackground="#143a6d",
        activeforeground="#ffffff",
        relief=tk.RAISED,
        cursor="hand2",
        font=("TkDefaultFont", 9, "bold"),
        command=handle_open,
    )
    btn_open.pack(side="left", padx=(0, 8))
    btn_open.bind("<Enter>", lambda _e: btn_open.configure(bg="#235ea8"))
    btn_open.bind("<Leave>", lambda _e: btn_open.configure(bg="#1a4b8c"))

    tk.Button(
        btn_row,
        text=copy_btn_label,
        width=15,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=handle_copy,
    ).pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row,
        text=close_btn_label,
        width=14,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=win.destroy,
    ).pack(side="right")

    # --- Pętla animacji ---
    anim_state = {"phase": 0.0, "chars": 0, "running": True}

    def stop_animation() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_animation)

    def animate() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            # Pulsowanie zewnętrznego pierścienia
            pulse_r = 45 + 3.2 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            # Obrót łuków orbitalnych
            canvas.itemconfigure(arc_outer, start=(phase * 48) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 64) % 360)

            # Ruch punktu po orbicie
            orbit_r = 46
            dx = cx + orbit_r * math.cos(phase * 1.35)
            dy = cy + orbit_r * math.sin(phase * 1.35)
            canvas.coords(orbit_dot, dx - 3, dy - 3, dx + 3, dy + 3)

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


def open_assistant_pl(parent: tk.Misc) -> None:
    """Otwiera okno modułu Asystenta dla wersji polskiej."""
    _open_assistant_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Asystent Kajotte Studio",
        banner_title="ASYSTENT KAJOTTE STUDIO",
        banner_subtitle="Interaktywne wsparcie i baza wiedzy dla projektu SAKS",
        badge_status="ONLINE • GOTOWY DO POMOCY",
        intro_heading="Potrzebujesz wskazówek lub szybkiej odpowiedzi?",
        intro_body=(
            "Asystent na stronie Kajotte Studio przeprowadzi Cię przez konfigurację "
            f"{SHORT_NAME} {APP_VERSION}, wyjaśni działanie poszczególnych modułów i pomoże rozwiązać "
            "problemy techniczne."
        ),
        features=[
            f"Przewodnik po funkcjach, rejestrach i konfiguracji {SHORT_NAME} {APP_VERSION}",
            "Pytania i odpowiedzi (Q&A) dotyczące Pythona oraz narzędzi webowych",
            "Bezpośrednie odnośniki do dokumentacji i aktualizacji projektu",
        ],
        url=ASSISTANT_URL_PL,
        open_btn_label="Otwórz Asystenta",
        copy_btn_label="Kopiuj link",
        close_btn_label="Zamknij",
        opened_msg="Otwarto stronę Asystenta w przeglądarce.",
        copied_msg="Skopiowano adres Asystenta do schowka.",
        error_prefix="Błąd otwierania przeglądarki",
    )


def open_assistant_en(parent: tk.Misc) -> None:
    """Opens the Assistant module window for the English version."""
    _open_assistant_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Kajotte Studio Assistant",
        banner_title="KAJOTTE STUDIO ASSISTANT",
        banner_subtitle="Interactive guidance and knowledge base for SAKS",
        badge_status="ONLINE • READY TO HELP",
        intro_heading="Need guidance or a quick answer?",
        intro_body=(
            f"The Assistant on Kajotte Studio helps you configure {SHORT_NAME} {APP_VERSION}, "
            "understand individual modules, and troubleshoot technical questions."
        ),
        features=[
            f"Step-by-step help with {SHORT_NAME} {APP_VERSION} features, registries, and setup",
            "Interactive Q&A covering Python and web technologies",
            "Direct access to Kajotte Studio documentation and updates",
        ],
        url=ASSISTANT_URL_EN,
        open_btn_label="Open Assistant",
        copy_btn_label="Copy link",
        close_btn_label="Close",
        opened_msg="Opened the Assistant page in your browser.",
        copied_msg="Assistant URL copied to clipboard.",
        error_prefix="Browser error",
    )