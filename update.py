#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł aktualizacji / Update Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import math
import os
from pathlib import Path
import queue
import re
import subprocess  # nosec B404
import sys
import threading
import tkinter as tk
from tkinter import messagebox
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

from version_data import (
    SHORT_NAME,
    APP_VERSION,
    APP_CORRECTION,
    SETUP_VERSION,
    SITE_URL,
)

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
            subprocess.Popen(  # nosec B603
                [sys.executable, str(_login)],
                cwd=str(_login.parent),
            )
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

REPO_URL = "https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio"

# Pełna lokalna wersja zgodna z version_data.py (np. "1.1.3")
_CLEAN_CORRECTION = APP_CORRECTION.strip().lstrip(".")
LOCAL_FULL_VERSION = (
    f"{APP_VERSION}.{_CLEAN_CORRECTION}"
    if _CLEAN_CORRECTION
    else APP_VERSION
)

# Dwa niezależne kanały aktualizacji:
# 1. Domena .com (moduły MIT): wyłącznie ver.txt
# 2. GitHub (pełny GPLv3): ver.txt + ver_correction.txt
COM_VERSION_URL = "https://kajotte-studio.com/saks-beta/ver.txt"
GITHUB_VERSION_URL = (
    "https://raw.githubusercontent.com/Kajotte-studio/"
    "System-Autostart-Kajotte-Studio/main/saks-beta/ver.txt"
)
GITHUB_CORRECTION_URL = (
    "https://raw.githubusercontent.com/Kajotte-studio/"
    "System-Autostart-Kajotte-Studio/main/saks-beta/ver_correction.txt"
)


def _parse_version(ver_str: str) -> tuple[int, ...]:
    """Zamienia ciąg wersji (np. 'v1.1.3' lub 'setup 1.1.0') na krotkę."""
    cleaned = ver_str.strip().lstrip("vV")
    parts = [int(part) for part in re.findall(r"\d+", cleaned)]
    return tuple(parts) if parts else (0,)


def _compare_versions(local_str: str, remote_str: str) -> int:
    """
    Porównuje wersję lokalną i zdalną:
    1 = nowsza dostępna, 0 = aktualna, -1 = lokalna nowsza.
    """
    loc = list(_parse_version(local_str))
    rem = list(_parse_version(remote_str))
    max_len = max(len(loc), len(rem))
    loc.extend([0] * (max_len - len(loc)))
    rem.extend([0] * (max_len - len(rem)))

    if rem > loc:
        return 1
    if rem < loc:
        return -1
    return 0


def _fetch_remote_text(url: str, timeout: float = 6.0) -> tuple[str, str]:
    """
    Pobiera surowy tekst z pliku zdalnego (wyłącznie HTTPS).
    Zwraca krotkę (kod_statusu, treść_lub_szczegóły).
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        return ("conn_error", f"Unsupported URL scheme: {url}")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"SAKS-Beta-Updater/{LOCAL_FULL_VERSION}",
            "Accept": "text/plain, */*;q=0.8",
        },
    )
    try:
        # Schemat URL zweryfikowany wyżej (wyłącznie HTTPS).
        with urllib.request.urlopen(  # nosec B310
            req, timeout=timeout
        ) as resp:
            raw = resp.read(256).decode("utf-8", errors="replace").strip()
            lower_raw = raw.lower()
            if "<html" in lower_raw or "<!doctype" in lower_raw:
                return ("invalid_format", "")
            return ("ok", raw)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return ("not_found", "404")
        return ("http_error", str(err.code))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as err:
        reason = getattr(err, "reason", err)
        return ("conn_error", str(reason))


def _fetch_remote_version(
    url: str,
    correction_url: str | None = None,
    timeout: float = 6.0,
) -> tuple[str, str, str]:
    """
    Pobiera ver.txt oraz (opcjonalnie) ver_correction.txt.
    Zwraca (kod_statusu, base_ver_lub_szczegóły, full_ver).
    """
    status, raw = _fetch_remote_text(url, timeout=timeout)
    if status != "ok":
        return (status, raw, "")

    match = re.search(
        r"\b(?:v)?(\d+(?:\.\d+){1,3})\b",
        raw,
        re.IGNORECASE,
    )
    if not match:
        return ("invalid_format", "", "")

    base_ver = match.group(1)
    full_ver = base_ver

    if correction_url:
        c_status, c_raw = _fetch_remote_text(correction_url, timeout=timeout)
        if c_status == "ok" and c_raw:
            c_clean = c_raw.strip().lstrip(".")
            if re.fullmatch(r"\d+(?:\.\d+)*", c_clean):
                full_ver = f"{base_ver}.{c_clean}"

    return ("ok", base_ver, full_ver)


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _bind_auto_wrap(
    container: tk.Widget,
    label: tk.Label,
    pad: int = 24,
    min_wrap: int = 240,
) -> None:
    """Automatycznie dopasowuje wraplength etykiety do szerokości ramki."""
    state = {"wrap": 0}

    def _on_configure(event: tk.Event) -> None:  # type: ignore[type-arg]
        if event.widget is not container:
            return
        new_wrap = max(min_wrap, event.width - pad)
        if new_wrap != state["wrap"]:
            state["wrap"] = new_wrap
            label.configure(wraplength=new_wrap)

    container.bind("<Configure>", _on_configure, add="+")


def _arrow_triangle(
    cx: float,
    cy: float,
    radius: float,
    angle_deg: float,
) -> tuple[float, ...]:
    """Oblicza współrzędne grotu strzałki na okręgu dla zadanego kąta."""
    rad = math.radians(angle_deg)
    tip_x = cx + radius * math.cos(rad)
    tip_y = cy - radius * math.sin(rad)

    tan_x, tan_y = -math.sin(rad), -math.cos(rad)
    rad_x, rad_y = math.cos(rad), -math.sin(rad)

    left_x = tip_x - 5.5 * tan_x + 3.8 * rad_x
    left_y = tip_y - 5.5 * tan_y + 3.8 * rad_y
    right_x = tip_x - 5.5 * tan_x - 3.8 * rad_x
    right_y = tip_y - 5.5 * tan_y - 3.8 * rad_y

    return (tip_x, tip_y, left_x, left_y, right_x, right_y)


def _open_update_window(
    parent: tk.Misc,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    version_label: str,
    intro_heading: str,
    intro_body: str,
    features: list[str],
    com_channel_title: str,
    gh_channel_title: str,
    check_btn_label: str,
    checking_msg: str,
    com_up_to_date_tpl: str,
    com_update_avail_tpl: str,
    com_newer_local_tpl: str,
    com_not_found_msg: str,
    com_conn_err_msg: str,
    gh_up_to_date_tpl: str,
    gh_update_avail_tpl: str,
    gh_newer_local_tpl: str,
    gh_not_found_msg: str,
    gh_conn_err_msg: str,
    setup_ok_label: str,
    setup_new_tpl: str,
    invalid_fmt_msg: str,
    http_err_tpl: str,
    open_gh_btn_label: str,
    open_site_btn_label: str,
    copy_btn_label: str,
    close_btn_label: str,
    opened_gh_msg: str,
    opened_site_msg: str,
    copied_msg: str,
    error_prefix: str,
) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 640, 640
    _center_toplevel(win, width, height)

    # --- Górny baner z animacją ---
    hero_height = 144
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(fill="x")

    canvas.create_line(
        0,
        hero_height - 2,
        width,
        hero_height - 2,
        fill="#e09f3e",
        width=2,
    )
    canvas.create_oval(490, -45, 675, 140, outline="#1f3252", width=2)
    canvas.create_oval(525, -15, 655, 115, outline="#263d63", width=1)

    particles = [
        (
            canvas.create_oval(
                552, 110, 557, 115, fill="#38bdf8", outline=""
            ),
            552,
            5,
            0.0,
        ),
        (
            canvas.create_oval(
                582, 85, 588, 91, fill="#f4a261", outline=""
            ),
            582,
            6,
            38.0,
        ),
        (
            canvas.create_oval(
                610, 120, 614, 124, fill="#60a5fa", outline=""
            ),
            610,
            4,
            72.0,
        ),
    ]

    cx, cy = 78, 72
    pulse_ring = canvas.create_oval(
        cx - 45, cy - 45, cx + 45, cy + 45, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 39,
        cy - 39,
        cx + 39,
        cy + 39,
        start=0,
        extent=110,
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
        extent=110,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 23,
        cy - 23,
        cx + 23,
        cy + 23,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    sync_r = 13
    sync_arc_1 = canvas.create_arc(
        cx - sync_r,
        cy - sync_r,
        cx + sync_r,
        cy + sync_r,
        start=20,
        extent=125,
        style=tk.ARC,
        outline="#f8fafc",
        width=2.2,
    )
    sync_arc_2 = canvas.create_arc(
        cx - sync_r,
        cy - sync_r,
        cx + sync_r,
        cy + sync_r,
        start=200,
        extent=125,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.2,
    )
    sync_head_1 = canvas.create_polygon(
        *_arrow_triangle(cx, cy, sync_r, 145), fill="#f8fafc", outline=""
    )
    sync_head_2 = canvas.create_polygon(
        *_arrow_triangle(cx, cy, sync_r, 325), fill="#38bdf8", outline=""
    )

    canvas.create_text(
        148,
        35,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        148,
        62,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(
        148, 94, 156, 102, fill="#22c55e", outline=""
    )
    canvas.create_text(
        164,
        98,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=22, pady=12)
    body.pack(fill="both", expand=True)

    header_row = tk.Frame(body, bg="#f5f1e8")
    header_row.pack(fill="x")

    tk.Label(
        header_row,
        text=intro_heading,
        bg="#f5f1e8",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        header_row,
        text=f"{version_label}: v{LOCAL_FULL_VERSION} ({SETUP_VERSION})",
        bg="#e8eef7",
        fg="#1a4b8c",
        font=("Consolas", 8, "bold"),
        padx=8,
        pady=2,
    ).pack(side="right")

    intro_lbl = tk.Label(
        body,
        text=intro_body,
        bg="#f5f1e8",
        fg="#334155",
        font=("TkDefaultFont", 9),
        justify="left",
        wraplength=width - 52,
        anchor="w",
    )
    intro_lbl.pack(fill="x", pady=(6, 8))
    _bind_auto_wrap(body, intro_lbl, pad=48)

    card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=8,
    )
    card.pack(fill="x", pady=(0, 9))

    for feat in features:
        row = tk.Frame(card, bg="#fffdf9")
        row.pack(fill="x", pady=1)
        tk.Label(
            row,
            text="▸",
            bg="#fffdf9",
            fg="#d97706",
            font=("TkDefaultFont", 10, "bold"),
        ).pack(side="left", anchor="n", padx=(0, 6))
        feat_lbl = tk.Label(
            row,
            text=feat,
            bg="#fffdf9",
            fg="#1e293b",
            font=("TkDefaultFont", 9),
            justify="left",
            wraplength=width - 106,
            anchor="w",
        )
        feat_lbl.pack(side="left", fill="x", expand=True)
        _bind_auto_wrap(row, feat_lbl, pad=34)

    # --- Sekcja dwóch testów (.com / MIT oraz GitHub / GPLv3) ---
    dual_card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=9,
    )
    dual_card.pack(fill="x", pady=(0, 8))

    initial_box_wrap = width - 110

    com_box = tk.Frame(dual_card, bg="#f8f5ee", padx=10, pady=6)
    com_box.pack(fill="x", pady=(0, 7))

    tk.Label(
        com_box,
        text=com_channel_title,
        bg="#f8f5ee",
        fg="#141e30",
        font=("Consolas", 8, "bold"),
        anchor="w",
    ).pack(fill="x")

    com_result_lbl = tk.Label(
        com_box,
        text=checking_msg,
        bg="#f8f5ee",
        fg="#1a4b8c",
        font=("TkDefaultFont", 8, "bold"),
        justify="left",
        wraplength=initial_box_wrap,
        anchor="w",
    )
    com_result_lbl.pack(fill="x", pady=(3, 0))
    _bind_auto_wrap(com_box, com_result_lbl, pad=24)

    gh_box = tk.Frame(dual_card, bg="#f8f5ee", padx=10, pady=6)
    gh_box.pack(fill="x", pady=(0, 7))

    tk.Label(
        gh_box,
        text=gh_channel_title,
        bg="#f8f5ee",
        fg="#141e30",
        font=("Consolas", 8, "bold"),
        anchor="w",
    ).pack(fill="x")

    gh_result_lbl = tk.Label(
        gh_box,
        text=checking_msg,
        bg="#f8f5ee",
        fg="#1a4b8c",
        font=("TkDefaultFont", 8, "bold"),
        justify="left",
        wraplength=initial_box_wrap,
        anchor="w",
    )
    gh_result_lbl.pack(fill="x", pady=(3, 0))
    _bind_auto_wrap(gh_box, gh_result_lbl, pad=24)

    result_queue: queue.Queue[tuple[str, str, str, str]] = queue.Queue()

    anim_state = {
        "phase": 0.0,
        "chars": 0,
        "running": True,
        "pending": 0,
        "results": {},
        "after_id": None,
        "dot_on": "#38bdf8",
        "dot_off": "#1d4ed8",
    }

    def _refresh_overall_indicator() -> None:
        res_values = list(anim_state["results"].values())
        if any(state == "update_avail" for state in res_values):
            anim_state["dot_on"] = "#f59e0b"
            anim_state["dot_off"] = "#b45309"
        elif any(s in ("up_to_date", "newer_local") for s in res_values):
            anim_state["dot_on"] = "#22c55e"
            anim_state["dot_off"] = "#15803d"
        elif any(state == "not_found" for state in res_values):
            anim_state["dot_on"] = "#f59e0b"
            anim_state["dot_off"] = "#92400e"
        else:
            anim_state["dot_on"] = "#ef4444"
            anim_state["dot_off"] = "#991b1b"

    def apply_channel_result(
        channel: str,
        status_code: str,
        base_ver: str,
        full_ver: str,
    ) -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists():
                return
        except tk.TclError:
            return

        is_com = channel == "com"
        target_lbl = com_result_lbl if is_com else gh_result_lbl
        local_cmp = APP_VERSION if is_com else LOCAL_FULL_VERSION
        remote_cmp = base_ver if is_com else full_ver
        up_to_date_tpl = com_up_to_date_tpl if is_com else gh_up_to_date_tpl
        update_avail_tpl = (
            com_update_avail_tpl if is_com else gh_update_avail_tpl
        )
        newer_local_tpl = (
            com_newer_local_tpl if is_com else gh_newer_local_tpl
        )
        not_found_msg = com_not_found_msg if is_com else gh_not_found_msg
        conn_err_msg = com_conn_err_msg if is_com else gh_conn_err_msg

        if status_code == "ok":
            setup_suffix = ""
            setup_has_update = False
            if not is_com:
                remote_setup = f"setup {base_ver}.0"
                setup_cmp = _compare_versions(SETUP_VERSION, remote_setup)
                if setup_cmp > 0:
                    setup_has_update = True
                    setup_suffix = (
                        f"\n{setup_new_tpl.format(remote=remote_setup)}"
                    )
                else:
                    setup_suffix = (
                        f"\n{setup_ok_label.format(setup=SETUP_VERSION)}"
                    )

            cmp_res = _compare_versions(local_cmp, remote_cmp)
            if cmp_res > 0:
                target_lbl.configure(
                    text=(
                        update_avail_tpl.format(
                            remote=remote_cmp,
                            local=local_cmp,
                        )
                        + setup_suffix
                    ),
                    fg="#b45309",
                )
                anim_state["results"][channel] = "update_avail"
            elif cmp_res == 0:
                target_lbl.configure(
                    text=(
                        up_to_date_tpl.format(version=local_cmp)
                        + setup_suffix
                    ),
                    fg="#b45309" if setup_has_update else "#166534",
                )
                anim_state["results"][channel] = (
                    "update_avail" if setup_has_update else "up_to_date"
                )
            else:
                target_lbl.configure(
                    text=(
                        newer_local_tpl.format(
                            local=local_cmp,
                            remote=remote_cmp,
                        )
                        + setup_suffix
                    ),
                    fg="#b45309" if setup_has_update else "#1a4b8c",
                )
                anim_state["results"][channel] = (
                    "update_avail" if setup_has_update else "newer_local"
                )
        elif status_code == "not_found":
            target_lbl.configure(text=not_found_msg, fg="#92400e")
            anim_state["results"][channel] = "not_found"
        elif status_code == "invalid_format":
            target_lbl.configure(text=invalid_fmt_msg, fg="#92400e")
            anim_state["results"][channel] = "invalid_format"
        elif status_code == "http_error":
            target_lbl.configure(
                text=http_err_tpl.format(code=base_ver), fg="#991b1b"
            )
            anim_state["results"][channel] = "http_error"
        else:
            target_lbl.configure(text=conn_err_msg, fg="#991b1b")
            anim_state["results"][channel] = "conn_error"

        anim_state["pending"] = max(0, anim_state["pending"] - 1)
        if anim_state["pending"] == 0:
            btn_check.configure(state="normal")
            _refresh_overall_indicator()

    def run_version_checks() -> None:
        if anim_state["pending"] > 0 or not anim_state["running"]:
            return

        anim_state["pending"] = 2
        anim_state["results"].clear()
        anim_state["dot_on"] = "#38bdf8"
        anim_state["dot_off"] = "#1d4ed8"

        com_result_lbl.configure(text=checking_msg, fg="#1a4b8c")
        gh_result_lbl.configure(text=checking_msg, fg="#1a4b8c")
        btn_check.configure(state="disabled")

        def worker(
            channel_name: str,
            target_url: str,
            corr_url: str | None = None,
        ) -> None:
            code, base_v, full_v = _fetch_remote_version(
                target_url, corr_url
            )
            if anim_state["running"]:
                result_queue.put((channel_name, code, base_v, full_v))

        threading.Thread(
            target=worker,
            args=("com", COM_VERSION_URL, None),
            daemon=True,
        ).start()
        threading.Thread(
            target=worker,
            args=("github", GITHUB_VERSION_URL, GITHUB_CORRECTION_URL),
            daemon=True,
        ).start()

    check_footer = tk.Frame(dual_card, bg="#fffdf9")
    check_footer.pack(fill="x")

    btn_check = tk.Button(
        check_footer,
        text=check_btn_label,
        bg="#e8eef7",
        fg="#1a4b8c",
        activebackground="#dbeafe",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8, "bold"),
        padx=10,
        pady=3,
        cursor="hand2",
        command=run_version_checks,
    )
    btn_check.pack(side="right")

    status_var = tk.StringVar(value="")

    def handle_open_github() -> None:
        try:
            webbrowser.open(REPO_URL, new=2)
            status_var.set(opened_gh_msg)
        except webbrowser.Error as err:
            status_var.set(f"{error_prefix}: {err}")

    def handle_open_site() -> None:
        try:
            webbrowser.open(SITE_URL, new=2)
            status_var.set(opened_site_msg)
        except webbrowser.Error as err:
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy() -> None:
        win.clipboard_clear()
        win.clipboard_append(REPO_URL)
        win.update()
        status_var.set(copied_msg)

    url_row = tk.Frame(body, bg="#f5f1e8")
    url_row.pack(fill="x", pady=(2, 2))

    url_lbl = tk.Label(
        url_row,
        text=REPO_URL,
        bg="#f5f1e8",
        fg="#1a4b8c",
        cursor="hand2",
        font=("Consolas", 8, "underline"),
        anchor="w",
    )
    url_lbl.pack(side="left")
    url_lbl.bind("<Button-1>", lambda _e: handle_open_github())

    status_lbl = tk.Label(
        body,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 8),
        justify="left",
        wraplength=width - 52,
        anchor="w",
    )
    status_lbl.pack(fill="x", pady=(1, 6))
    _bind_auto_wrap(body, status_lbl, pad=48)

    # --- Przyciski dolne ---
    def cancel_animation() -> None:
        anim_state["running"] = False
        job = anim_state.get("after_id")
        if job is not None:
            try:
                win.after_cancel(job)
            except tk.TclError:
                pass
            anim_state["after_id"] = None

    def stop_animation() -> None:
        cancel_animation()
        try:
            if win.winfo_exists():
                win.destroy()
        except tk.TclError:
            pass

    def on_destroy(event: tk.Event) -> None:  # type: ignore[type-arg]
        if event.widget is win:
            cancel_animation()

    win.protocol("WM_DELETE_WINDOW", stop_animation)
    win.bind("<Destroy>", on_destroy, add="+")

    btn_row = tk.Frame(body, bg="#f5f1e8")
    btn_row.pack(fill="x", pady=(2, 0))

    btn_open = tk.Button(
        btn_row,
        text=open_gh_btn_label,
        width=16,
        bg="#1a4b8c",
        fg="#ffffff",
        activebackground="#143a6d",
        activeforeground="#ffffff",
        relief=tk.RAISED,
        cursor="hand2",
        font=("TkDefaultFont", 9, "bold"),
        command=handle_open_github,
    )
    btn_open.pack(side="left", padx=(0, 8))
    btn_open.bind("<Enter>", lambda _e: btn_open.configure(bg="#235ea8"))
    btn_open.bind("<Leave>", lambda _e: btn_open.configure(bg="#1a4b8c"))

    tk.Button(
        btn_row,
        text=open_site_btn_label,
        width=18,
        bg="#2b5b44",
        fg="#ffffff",
        activebackground="#357054",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 9, "bold"),
        command=handle_open_site,
    ).pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row,
        text=copy_btn_label,
        width=12,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=handle_copy,
    ).pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row,
        text=close_btn_label,
        width=11,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_animation,
    ).pack(side="right")

    # --- Pętla animacji i odbiór wyników z kolejki wątków ---
    def animate() -> None:
        anim_state["after_id"] = None
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            while True:
                try:
                    ch_name, code, base_v, full_v = result_queue.get_nowait()
                except queue.Empty:
                    break
                apply_channel_result(ch_name, code, base_v, full_v)

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            pulse_r = 44 + 3.0 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            canvas.itemconfigure(arc_outer, start=(phase * 44) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 58) % 360)

            sync_angle_1 = (phase * 76) % 360
            sync_angle_2 = (sync_angle_1 + 180) % 360
            canvas.itemconfigure(sync_arc_1, start=sync_angle_1)
            canvas.itemconfigure(sync_arc_2, start=sync_angle_2)
            canvas.coords(
                sync_head_1,
                *_arrow_triangle(cx, cy, sync_r, sync_angle_1 + 125),
            )
            canvas.coords(
                sync_head_2,
                *_arrow_triangle(cx, cy, sync_r, sync_angle_2 + 125),
            )

            for item_id, base_x, size, offset in particles:
                y_pos = 124 - ((phase * 14 + offset) % 104)
                canvas.coords(
                    item_id,
                    base_x,
                    y_pos,
                    base_x + size,
                    y_pos + size,
                )

            dot_color = (
                anim_state["dot_on"]
                if math.sin(phase * 1.6) > -0.3
                else anim_state["dot_off"]
            )
            canvas.itemconfigure(status_dot, fill=dot_color)

            if anim_state["chars"] < len(banner_subtitle):
                anim_state["chars"] += 2
                canvas.itemconfigure(
                    subtitle_item, text=banner_subtitle[: anim_state["chars"]]
                )

            if anim_state["running"] and win.winfo_exists():
                anim_state["after_id"] = win.after(33, animate)
        except tk.TclError:
            anim_state["running"] = False

    animate()
    run_version_checks()


def open_update_pl(parent: tk.Misc) -> None:
    """Otwiera okno aktualizacji projektu SAKS Beta dla wersji polskiej."""
    _open_update_window(
        parent=parent,
        title=f"{SHORT_NAME} {LOCAL_FULL_VERSION} — Aktualizacja systemu",
        banner_title=f"AKTUALIZACJA {SHORT_NAME}",
        banner_subtitle=(
            "Podwójna weryfikacja: kajotte-studio.com oraz GitHub"
        ),
        badge_status="PODWÓJNA KONTROLA • GPLv3 I MIT",
        version_label="Wersja",
        intro_heading=f"Sprawdź dostępność nowej wersji {SHORT_NAME}",
        intro_body=(
            "Program równolegle sprawdza dostępność aktualizacji dla "
            "pojedynczych modułów MIT oraz pełnego wydania GNU GPLv3."
        ),
        features=[
            f"Zainstalowana wersja systemu: v{LOCAL_FULL_VERSION}",
            f"Wersja instalatora: {SETUP_VERSION}",
            (
                "Niezależna weryfikacja źródeł: GitHub (pełny pakiet) "
                "oraz kajotte-studio.com (moduły)"
            ),
        ],
        com_channel_title="1. kajotte-studio.com (moduły MIT)",
        gh_channel_title="2. GitHub (pełne wydanie GNU GPLv3)",
        check_btn_label="Sprawdź aktualizacje",
        checking_msg="Sprawdzanie dostępności aktualizacji...",
        com_up_to_date_tpl=(
            "Serwer aktywny • moduły MIT są aktualne (v{version})"
        ),
        com_update_avail_tpl=(
            "Serwer aktywny • nowsza wersja modułów MIT: v{remote} "
            "(obecna: v{local})"
        ),
        com_newer_local_tpl=(
            "Serwer aktywny • używasz nowszej wersji lokalnej "
            "(v{local}, serwer: v{remote})"
        ),
        com_not_found_msg=(
            "Serwer odpowiada, ale aktualizacje modułów nie są jeszcze "
            "udostępnione."
        ),
        com_conn_err_msg="Brak połączenia z serwerem kajotte-studio.com.",
        gh_up_to_date_tpl=(
            "GitHub aktywny • pełne wydanie GPLv3 jest aktualne (v{version})"
        ),
        gh_update_avail_tpl=(
            "GitHub aktywny • dostępne nowe wydanie GPLv3: v{remote} "
            "(obecna: v{local})"
        ),
        gh_newer_local_tpl=(
            "GitHub aktywny • używasz nowszej wersji lokalnej "
            "(v{local}, GitHub: v{remote})"
        ),
        gh_not_found_msg=(
            "Serwis GitHub odpowiada, ale nie znaleziono informacji o wersji."
        ),
        gh_conn_err_msg="Brak połączenia z serwisem GitHub.",
        setup_ok_label="Instalator: {setup} (aktualny)",
        setup_new_tpl="Instalator: dostępny nowy ({remote})",
        invalid_fmt_msg="Nie udało się odczytać informacji o wersji.",
        http_err_tpl="Błąd serwera (kod {code}).",
        open_gh_btn_label="Otwórz GitHub",
        open_site_btn_label="kajotte-studio.com",
        copy_btn_label="Kopiuj link",
        close_btn_label="Zamknij",
        opened_gh_msg=(
            f"Otwarto stronę projektu {SHORT_NAME} na GitHub w przeglądarce."
        ),
        opened_site_msg="Otwarto stronę kajotte-studio.com w przeglądarce.",
        copied_msg="Skopiowano link do projektu na GitHubie.",
        error_prefix="Błąd otwierania przeglądarki",
    )


def open_update_en(parent: tk.Misc) -> None:
    """Opens the SAKS Beta update window for the English version."""
    _open_update_window(
        parent=parent,
        title=f"{SHORT_NAME} {LOCAL_FULL_VERSION} — System Update",
        banner_title=f"{SHORT_NAME} UPDATE",
        banner_subtitle=(
            "Dual verification: kajotte-studio.com & GitHub"
        ),
        badge_status="DUAL CHECK • GPLv3 & MIT",
        version_label="Version",
        intro_heading=f"Check for a newer version of {SHORT_NAME}",
        intro_body=(
            "The updater checks both standalone MIT modules and the full "
            "GNU GPLv3 release in parallel."
        ),
        features=[
            f"Installed version: v{LOCAL_FULL_VERSION}",
            f"Installer version: {SETUP_VERSION}",
            (
                "Independent verification: GitHub (full release) and "
                "kajotte-studio.com (modules)"
            ),
        ],
        com_channel_title="1. kajotte-studio.com (MIT modules)",
        gh_channel_title="2. GitHub (full GNU GPLv3 release)",
        check_btn_label="Check for updates",
        checking_msg="Checking for updates...",
        com_up_to_date_tpl=(
            "Server online • MIT modules are up to date (v{version})"
        ),
        com_update_avail_tpl=(
            "Server online • newer MIT modules available: v{remote} "
            "(installed: v{local})"
        ),
        com_newer_local_tpl=(
            "Server online • running a newer local build "
            "(v{local}, server: v{remote})"
        ),
        com_not_found_msg=(
            "Server reachable, module updates are not published yet."
        ),
        com_conn_err_msg="Could not connect to kajotte-studio.com server.",
        gh_up_to_date_tpl=(
            "GitHub online • full GPLv3 release is up to date (v{version})"
        ),
        gh_update_avail_tpl=(
            "GitHub online • new GPLv3 release available: v{remote} "
            "(installed: v{local})"
        ),
        gh_newer_local_tpl=(
            "GitHub online • running a newer local build "
            "(v{local}, GitHub: v{remote})"
        ),
        gh_not_found_msg=(
            "GitHub reachable, version information not found."
        ),
        gh_conn_err_msg="Could not connect to GitHub.",
        setup_ok_label="Installer: {setup} (up to date)",
        setup_new_tpl="Installer: new version available ({remote})",
        invalid_fmt_msg="Could not read version information.",
        http_err_tpl="Server error (code {code}).",
        open_gh_btn_label="Open GitHub",
        open_site_btn_label="kajotte-studio.com",
        copy_btn_label="Copy link",
        close_btn_label="Close",
        opened_gh_msg=(
            f"Opened the {SHORT_NAME} project page on GitHub in your browser."
        ),
        opened_site_msg="Opened kajotte-studio.com in your browser.",
        copied_msg="Copied the GitHub project link to clipboard.",
        error_prefix="Browser error",
    )