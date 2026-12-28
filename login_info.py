#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł informacji i dokumentacji / Information & Documentation Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import importlib.util
import math
import os
from pathlib import Path
import re
import subprocess  # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox
from urllib.parse import urlparse
import webbrowser

from version_data import SHORT_NAME, APP_VERSION, SITE_URL

BASE_DIR = Path(__file__).resolve().parent
MAX_DOC_BYTES = 2 * 1024 * 1024  # Limit bezpieczeństwa odczytu (2 MB)

GITHUB_REPO_URL = "https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio"
GITHUB_BRANCH = "main"
GITHUB_README_URL = f"{GITHUB_REPO_URL}/blob/{GITHUB_BRANCH}/README.md"
GITHUB_SECURITY_URL = f"{GITHUB_REPO_URL}/blob/{GITHUB_BRANCH}/SECURITY.md"

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent))  # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()


def _load_qr_generator():
    """Ładuje tools/qr_generator.py bezpośrednio ze ścieżki (omija kolizję z tools.py)."""
    qr_module_path = BASE_DIR / "tools" / "qr_generator.py"
    if not qr_module_path.is_file():
        return None, None
    try:
        spec = importlib.util.spec_from_file_location(
            "saks_tools_qr_generator", qr_module_path
        )
        if spec is None or spec.loader is None:
            return None, None
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return (
            getattr(module, "generate_qr", None),
            getattr(module, "render_qr_to_png_bytes", None),
        )
    except Exception:
        return None, None


generate_qr, render_qr_to_png_bytes = _load_qr_generator()

DEFAULT_QR_EXPORT_DIR = BASE_DIR / "data" / "tools"

# (Plakietka, Nagłówek, Pełny adres URL)
INFO_CARDS_PL: list[tuple[str, str, str]] = [
    (
        f"PROJEKT {SHORT_NAME}",
        f"Strona projektu {SHORT_NAME}",
        f"{SITE_URL}/index_saks_pl.html",
    ),
    (
        "KAJOTTE STUDIO",
        "Informacje o Kajotte Studio",
        f"{SITE_URL}/index_info_pl.html",
    ),
    (
        "DOKUMENTACJA",
        "Dokumentacja techniczna",
        f"{SITE_URL}/docs-pl",
    ),
    (
        "DOSTĘPNE ZASOBY",
        "Pełna lista dokumentacji",
        f"{SITE_URL}/docs_list_pl.html",
    ),
    (
        "REJESTR ZMIAN",
        "Dziennik zmian",
        "https://kajotte-studio.github.io/newsletter_pl.html",
    ),
]

INFO_CARDS_EN: list[tuple[str, str, str]] = [
    (
        f"{SHORT_NAME} PROJECT",
        f"{SHORT_NAME} project page",
        f"{SITE_URL}/index_saks_en.html",
    ),
    (
        "KAJOTTE STUDIO",
        "Kajotte Studio overview",
        f"{SITE_URL}/index_info_en.html",
    ),
    (
        "DOCUMENTATION",
        "Technical documentation",
        f"{SITE_URL}/docs",
    ),
    (
        "AVAILABLE RESOURCES",
        "Full documentation list",
        f"{SITE_URL}/docs_list_en.html",
    ),
    (
        "CHANGELOG",
        "Newsletter & changelog",
        "https://kajotte-studio.github.io/newsletter_en.html",
    ),
]

# (Plakietka, Nazwa pliku względna do BASE_DIR, Krótki opis, Adres URL online w GitHub)
LOCAL_DOC_SPECS_PL: list[tuple[str, str, str, str]] = [
    (
        "PRZEGLĄD",
        "README.md",
        "Opis projektu i uruchomienie",
        GITHUB_README_URL,
    ),
    (
        "BEZPIECZEŃSTWO",
        "SECURITY.md",
        "Polityka zgłaszania podatności",
        GITHUB_SECURITY_URL,
    ),
]

LOCAL_DOC_SPECS_EN: list[tuple[str, str, str, str]] = [
    (
        "OVERVIEW",
        "README.md",
        "Project overview & setup",
        GITHUB_README_URL,
    ),
    (
        "SECURITY",
        "SECURITY.md",
        "Vulnerability reporting policy",
        GITHUB_SECURITY_URL,
    ),
]

DOC_VIEWER_LABELS_PL: dict[str, str] = {
    "read_btn": "Czytaj",
    "online_btn": "Czytaj online (GitHub)",
    "copy_link_btn": "Kopiuj link",
    "missing_short": "Brak pliku",
    "too_large_short": "Za duży plik",
    "lines_unit": "linii",
    "raw_btn": "Surowy MD",
    "preview_btn": "Podgląd",
    "reload_btn": "Odśwież",
    "copy_btn": "Kopiuj treść",
    "close_btn": "Zamknij",
    "opened_prefix": "Otwarto w przeglądarce",
    "copied_url": "Skopiowano adres",
    "online_fallback_hint": (
        "Lokalna kopia pliku nie jest dostępna. Możesz otworzyć lub skopiować "
        "wersję online w repozytorium GitHub za pomocą poniższego linku albo przycisków:"
    ),
    "online_only_status": "Otwarto czytnik (dostępna wersja online)",
    "loaded_local": "Wczytano dokument",
    "reloaded": "Przeładowano plik",
    "copied": "Skopiowano treść pliku do schowka",
    "anchor_info": "Link wewnętrzny do sekcji (użyj surowego widoku lub przeglądarki)",
    "blocked_link": "Zablokowano niedozwolony link lub ścieżkę poza projektem",
    "missing_err": "Nie znaleziono pliku",
    "too_large_err": "Plik przekracza limit odczytu (2 MB)",
    "read_err": "Błąd odczytu pliku",
    "browser_err": "Błąd otwierania przeglądarki",
}

DOC_VIEWER_LABELS_EN: dict[str, str] = {
    "read_btn": "Read",
    "online_btn": "Read online (GitHub)",
    "copy_link_btn": "Copy link",
    "missing_short": "Missing file",
    "too_large_short": "File too large",
    "lines_unit": "lines",
    "raw_btn": "Raw MD",
    "preview_btn": "Preview",
    "reload_btn": "Reload",
    "copy_btn": "Copy text",
    "close_btn": "Close",
    "opened_prefix": "Opened in browser",
    "copied_url": "Copied URL",
    "online_fallback_hint": (
        "The local copy of this file is unavailable. You can open or copy "
        "the online version on GitHub using the link or buttons below:"
    ),
    "online_only_status": "Opened reader (online version available)",
    "loaded_local": "Loaded document",
    "reloaded": "Reloaded file",
    "copied": "Copied file contents to clipboard",
    "anchor_info": "Internal section anchor (use raw view or browser)",
    "blocked_link": "Blocked disallowed link or path outside project directory",
    "missing_err": "File not found",
    "too_large_err": "File exceeds read limit (2 MB)",
    "read_err": "Failed to read file",
    "browser_err": "Browser error",
}

# (Plakietka domeny, Krótka etykieta, Pełny adres URL, Domyślna nazwa pliku PNG)
DOMAIN_QR_SPECS_PL: list[tuple[str, str, str, str]] = [
    (
        "PORTAL GŁÓWNY",
        "kajotte-studio.com",
        SITE_URL,
        "qr_kajotte-studio.com.png",
    ),
    (
        "POLAND HUB",
        "kajotte-studio.pl",
        "https://kajotte-studio.pl",
        "qr_kajotte-studio.pl.png",
    ),
    (
        "GALERIA GITHUB",
        "kajotte-studio.github.io",
        "https://kajotte-studio.github.io",
        "qr_kajotte-studio.github.io.png",
    ),
]

DOMAIN_QR_SPECS_EN: list[tuple[str, str, str, str]] = [
    (
        "MAIN PORTAL",
        "kajotte-studio.com",
        SITE_URL,
        "qr_kajotte-studio.com.png",
    ),
    (
        "POLAND HUB",
        "kajotte-studio.pl",
        "https://kajotte-studio.pl",
        "qr_kajotte-studio.pl.png",
    ),
    (
        "GITHUB GALLERY",
        "kajotte-studio.github.io",
        "https://kajotte-studio.github.io",
        "qr_kajotte-studio.github.io.png",
    ),
]

# Wyrażenia regularne lekkiego parsera Markdown (bez zewnętrznych bibliotek)
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_UL_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_OL_RE = re.compile(r"^(\s*)(\d+[.)])\s+(.*)$")
_QUOTE_RE = re.compile(r"^>\s?(.*)$")
_TABLE_SEP_RE = re.compile(
    r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$"
)
_INLINE_MD_RE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<badge_link>\[!\[(?P<bl_alt>[^\]]*)\]\([^)\s]+\)\]\((?P<bl_url>[^)\s]+)\))"
    r"|(?P<image>!\[(?P<img_alt>[^\]]*)\]\([^)\s]+\))"
    r"|(?P<link>\[(?P<link_text>[^\]]+)\]\((?P<link_url>[^)\s]+)\))"
    r"|(?P<bold_italic>\*\*\*[^*]+\*\*\*)"
    r"|(?P<bold>\*\*[^*]+\*\*|__[^_]+__)"
    r"|(?P<italic>(?<!\w)\*(?!\s)[^*]+(?<!\s)\*(?!\w)|(?<!\w)_(?!\s)[^_]+(?<!\s)_(?!\w))"
)


def _fit_and_center_toplevel(win: tk.Toplevel, width: int) -> None:
    """Dopasowuje wysokość okna do zawartości i centruje je z uwzględnieniem paska zadań."""
    win.update_idletasks()
    height = win.winfo_reqheight()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    usable_h = max(300, screen_h - 48)
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(4, (usable_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _format_file_size(num_bytes: int) -> str:
    """Formatuje rozmiar pliku w czytelnej postaci (B / KB / MB)."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def _read_local_markdown(
    file_path: Path,
    labels: dict[str, str],
) -> tuple[str | None, str | None]:
    """Bezpiecznie odczytuje lokalny plik Markdown (limit 2 MB, UTF-8 / UTF-8-SIG)."""
    if not file_path.is_file():
        return None, f"{labels['missing_err']}: {file_path}"
    try:
        file_size = file_path.stat().st_size
        if file_size > MAX_DOC_BYTES:
            return (
                None,
                f"{labels['too_large_err']}: {file_path.name} ({_format_file_size(file_size)})",
            )
        return file_path.read_text(encoding="utf-8-sig", errors="replace"), None
    except OSError as err:
        return None, f"{labels['read_err']}: {err}"


def _open_markdown_viewer(
    parent: tk.Misc,
    doc_path: Path,
    doc_badge: str,
    labels: dict[str, str],
    badge_bg: str,
    badge_fg: str,
    btn_bg: str,
    online_url: str | None = None,
) -> tuple[tk.Toplevel, dict[str, object]]:
    """Otwiera okno podglądu lokalnego pliku Markdown z linkami do wersji online."""
    viewer = tk.Toplevel(parent)
    viewer.transient(parent)
    viewer.configure(bg="#f5f1e8")
    viewer.minsize(680, 380)

    win_w = 780
    screen_w = viewer.winfo_screenwidth()
    screen_h = viewer.winfo_screenheight()
    win_h = min(620, max(420, int(screen_h * 0.72)))
    usable_h = max(360, screen_h - 48)
    pos_x = max(0, (screen_w // 2) - (win_w // 2))
    pos_y = max(4, (usable_h // 2) - (win_h // 2))
    viewer.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")

    state: dict[str, object] = {
        "path": doc_path.resolve(),
        "online_url": online_url or "",
        "has_local": False,
        "raw": False,
        "content": "",
        "link_count": 0,
    }

    # --- Górny pasek czytnika dopasowany do estetyki banera ---
    header = tk.Frame(viewer, bg="#141e30", padx=18, pady=10)
    header.pack(side="top", fill="x")

    tk.Frame(viewer, bg="#e09f3e", height=2).pack(side="top", fill="x")

    header_left = tk.Frame(header, bg="#141e30")
    header_left.pack(side="left", fill="x", expand=True)

    title_lbl = tk.Label(
        header_left,
        text=doc_path.name,
        bg="#141e30",
        fg="#f8fafc",
        font=("TkDefaultFont", 12, "bold"),
        anchor="w",
    )
    title_lbl.pack(anchor="w")

    meta_lbl = tk.Label(
        header_left,
        text="",
        bg="#141e30",
        fg="#cbd5e1",
        font=("Consolas", 8),
        anchor="w",
    )
    meta_lbl.pack(anchor="w", pady=(2, 0))

    tk.Label(
        header,
        text=doc_badge,
        bg=badge_bg,
        fg=badge_fg,
        font=("Consolas", 8, "bold"),
        padx=8,
        pady=3,
    ).pack(side="right", anchor="center")

    # --- Obszar tekstu z paskiem przewijania ---
    content_frame = tk.Frame(
        viewer,
        bg="#f5f1e8",
        padx=14,
        pady=10,
    )
    content_frame.pack(fill="both", expand=True)

    text_border = tk.Frame(
        content_frame,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
    )
    text_border.pack(fill="both", expand=True)

    scrollbar = tk.Scrollbar(text_border, orient="vertical")
    scrollbar.pack(side="right", fill="y")

    base_font = tkfont.Font(font="TkDefaultFont")
    base_family = base_font.actual("family")
    base_size = max(9, int(base_font.actual("size")))

    fixed_font = tkfont.Font(font="TkFixedFont")
    fixed_family = fixed_font.actual("family")
    fixed_size = max(9, base_size)

    fonts: dict[str, tkfont.Font] = {
        "body": tkfont.Font(family=base_family, size=base_size),
        "bold": tkfont.Font(family=base_family, size=base_size, weight="bold"),
        "italic": tkfont.Font(family=base_family, size=base_size, slant="italic"),
        "bold_italic": tkfont.Font(
            family=base_family, size=base_size, weight="bold", slant="italic"
        ),
        "h1": tkfont.Font(family=base_family, size=base_size + 7, weight="bold"),
        "h2": tkfont.Font(family=base_family, size=base_size + 4, weight="bold"),
        "h3": tkfont.Font(family=base_family, size=base_size + 2, weight="bold"),
        "h4": tkfont.Font(family=base_family, size=base_size + 1, weight="bold"),
        "code": tkfont.Font(family=fixed_family, size=max(8, fixed_size - 1)),
        "code_lang": tkfont.Font(
            family=fixed_family, size=max(7, fixed_size - 2), weight="bold"
        ),
        "quote": tkfont.Font(family=base_family, size=base_size, slant="italic"),
    }

    text_widget = tk.Text(
        text_border,
        wrap="word",
        bg="#fffdf9",
        fg="#1e293b",
        font=fonts["body"],
        padx=18,
        pady=14,
        relief="flat",
        borderwidth=0,
        highlightthickness=0,
        yscrollcommand=scrollbar.set,
        state="disabled",
    )
    text_widget.pack(side="left", fill="both", expand=True)
    scrollbar.configure(command=text_widget.yview)

    # Płynne przewijanie kółkiem myszy na Linux X11
    text_widget.bind(
        "<Button-4>",
        lambda _e: text_widget.yview_scroll(-3, "units"),
    )
    text_widget.bind(
        "<Button-5>",
        lambda _e: text_widget.yview_scroll(3, "units"),
    )

    # Konfiguracja stylów znaczników Markdown
    text_widget.tag_configure(
        "md_h1",
        font=fonts["h1"],
        foreground="#141e30",
        spacing1=10,
        spacing3=6,
    )
    text_widget.tag_configure(
        "md_h2",
        font=fonts["h2"],
        foreground="#1a4b8c",
        spacing1=12,
        spacing3=4,
    )
    text_widget.tag_configure(
        "md_h3",
        font=fonts["h3"],
        foreground="#1e293b",
        spacing1=9,
        spacing3=3,
    )
    text_widget.tag_configure(
        "md_h4",
        font=fonts["h4"],
        foreground="#334155",
        spacing1=7,
        spacing3=2,
    )
    text_widget.tag_configure("md_body", spacing3=3)
    text_widget.tag_configure("md_bold", font=fonts["bold"])
    text_widget.tag_configure("md_italic", font=fonts["italic"])
    text_widget.tag_configure("md_bold_italic", font=fonts["bold_italic"])
    text_widget.tag_configure(
        "md_code",
        font=fonts["code"],
        background="#efeae0",
        foreground="#9a3412",
    )
    text_widget.tag_configure(
        "md_code_block",
        font=fonts["code"],
        background="#f1ece2",
        foreground="#141e30",
        lmargin1=16,
        lmargin2=16,
        rmargin=12,
        spacing1=1,
        spacing3=1,
    )
    text_widget.tag_configure(
        "md_code_lang",
        font=fonts["code_lang"],
        background="#e7e0d2",
        foreground="#475569",
        lmargin1=16,
        lmargin2=16,
        spacing1=6,
        spacing3=1,
    )
    text_widget.tag_configure(
        "md_quote",
        font=fonts["quote"],
        foreground="#475569",
        background="#f8f5ee",
        lmargin1=18,
        lmargin2=18,
        rmargin=10,
        spacing1=2,
        spacing3=2,
    )
    text_widget.tag_configure(
        "md_list",
        lmargin1=14,
        lmargin2=28,
        spacing3=2,
    )
    text_widget.tag_configure(
        "md_table",
        font=fonts["code"],
        foreground="#1e293b",
        background="#f8f5ee",
        lmargin1=8,
        lmargin2=8,
    )
    text_widget.tag_configure(
        "md_hr",
        foreground="#d6cfc2",
        spacing1=5,
        spacing3=5,
    )
    text_widget.tag_configure(
        "md_link",
        foreground="#1a4b8c",
        underline=True,
    )
    text_widget.tag_configure(
        "md_img",
        foreground="#64748b",
        font=fonts["italic"],
    )
    text_widget.tag_configure(
        "md_raw",
        font=fonts["code"],
        foreground="#1e293b",
    )
    text_widget.tag_configure("md_spacer", spacing1=2, spacing3=2)

    # Zapewnienie priorytetu dla inline kodu i klikalnych linków
    text_widget.tag_raise("md_code")
    text_widget.tag_raise("md_link")

    # --- Dolny pasek akcji ---
    bottom = tk.Frame(viewer, bg="#f5f1e8", padx=14, pady=8)
    bottom.pack(side="bottom", fill="x")

    status_var = tk.StringVar(value="")
    status_lbl = tk.Label(
        bottom,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 8),
        anchor="w",
    )
    status_lbl.pack(fill="x", pady=(0, 6))

    btn_row = tk.Frame(bottom, bg="#f5f1e8")
    btn_row.pack(fill="x")

    def set_status(msg: str, color: str = "darkgreen") -> None:
        status_lbl.configure(fg=color)
        status_var.set(msg)

    def clear_link_tags() -> None:
        for tag in text_widget.tag_names():
            if tag.startswith("md_link_"):
                text_widget.tag_delete(tag)

    def insert_link(label: str, url: str, base_tags: tuple[str, ...]) -> None:
        idx = int(state["link_count"])
        state["link_count"] = idx + 1
        tag_name = f"md_link_{idx}"
        clean_label = label
        extra_tags: tuple[str, ...] = base_tags
        if (
            clean_label.startswith("**")
            and clean_label.endswith("**")
            and len(clean_label) > 4
        ):
            clean_label = clean_label[2:-2]
            extra_tags = (*extra_tags, "md_bold")

        text_widget.insert("end", clean_label, (*extra_tags, "md_link", tag_name))
        text_widget.tag_bind(
            tag_name,
            "<Button-1>",
            lambda _e, target=url: handle_md_link(target),
        )
        text_widget.tag_bind(
            tag_name,
            "<Enter>",
            lambda _e: text_widget.configure(cursor="hand2")
            if text_widget.winfo_exists()
            else None,
        )
        text_widget.tag_bind(
            tag_name,
            "<Leave>",
            lambda _e: text_widget.configure(cursor="")
            if text_widget.winfo_exists()
            else None,
        )

    def insert_inline(line: str, base_tags: tuple[str, ...]) -> None:
        pos = 0
        for match in _INLINE_MD_RE.finditer(line):
            if match.start() > pos:
                text_widget.insert("end", line[pos : match.start()], base_tags)

            group = match.lastgroup
            if group == "code":
                text_widget.insert(
                    "end", match.group("code")[1:-1], (*base_tags, "md_code")
                )
            elif group == "badge_link":
                b_url = match.group("bl_url")
                b_alt = match.group("bl_alt") or b_url
                insert_link(b_alt, b_url, base_tags)
            elif group == "image":
                i_alt = match.group("img_alt") or "image"
                text_widget.insert("end", f"[{i_alt}]", (*base_tags, "md_img"))
            elif group == "link":
                insert_link(
                    match.group("link_text"),
                    match.group("link_url"),
                    base_tags,
                )
            elif group == "bold_italic":
                text_widget.insert(
                    "end",
                    match.group("bold_italic")[3:-3],
                    (*base_tags, "md_bold_italic"),
                )
            elif group == "bold":
                text_widget.insert(
                    "end", match.group("bold")[2:-2], (*base_tags, "md_bold")
                )
            elif group == "italic":
                text_widget.insert(
                    "end", match.group("italic")[1:-1], (*base_tags, "md_italic")
                )
            pos = match.end()

        if pos < len(line):
            text_widget.insert("end", line[pos:], base_tags)

    def render_markdown(raw_text: str) -> None:
        in_code = False
        fence_char = ""
        fence_len = 0

        for raw_line in raw_text.splitlines():
            fence_match = _FENCE_RE.match(raw_line)
            if fence_match:
                marker = fence_match.group(1)
                lang = fence_match.group(2).strip()
                if not in_code:
                    in_code = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                    if lang:
                        text_widget.insert(
                            "end", f" {lang.upper()} \n", ("md_code_lang",)
                        )
                elif not lang and marker[0] == fence_char and len(marker) >= fence_len:
                    in_code = False
                    fence_char = ""
                    fence_len = 0
                    text_widget.insert("end", "\n", ("md_spacer",))
                else:
                    text_widget.insert("end", f"{raw_line}\n", ("md_code_block",))
                continue

            if in_code:
                text_widget.insert("end", f"{raw_line}\n", ("md_code_block",))
                continue

            stripped = raw_line.strip()
            if not stripped:
                text_widget.insert("end", "\n", ("md_spacer",))
                continue

            if _HR_RE.match(raw_line):
                text_widget.insert("end", f"{'─' * 58}\n", ("md_hr",))
                continue

            h_match = _HEADING_RE.match(raw_line)
            if h_match:
                level = min(4, len(h_match.group(1)))
                insert_inline(h_match.group(2).strip(), (f"md_h{level}",))
                text_widget.insert("end", "\n", (f"md_h{level}",))
                continue

            q_match = _QUOTE_RE.match(raw_line)
            if q_match:
                text_widget.insert("end", "│ ", ("md_quote",))
                insert_inline(q_match.group(1), ("md_quote",))
                text_widget.insert("end", "\n", ("md_quote",))
                continue

            if stripped.startswith("|") and stripped.endswith("|"):
                if _TABLE_SEP_RE.match(stripped):
                    text_widget.insert("end", f"{'─' * 52}\n", ("md_table",))
                else:
                    text_widget.insert("end", f"{raw_line}\n", ("md_table",))
                continue

            ul_match = _UL_RE.match(raw_line)
            if ul_match:
                depth = len(ul_match.group(1)) // 2
                prefix = f"{'  ' * depth}• "
                text_widget.insert("end", prefix, ("md_list",))
                insert_inline(ul_match.group(2), ("md_list",))
                text_widget.insert("end", "\n", ("md_list",))
                continue

            ol_match = _OL_RE.match(raw_line)
            if ol_match:
                depth = len(ol_match.group(1)) // 2
                prefix = f"{'  ' * depth}{ol_match.group(2)} "
                text_widget.insert("end", prefix, ("md_list",))
                insert_inline(ol_match.group(3), ("md_list",))
                text_widget.insert("end", "\n", ("md_list",))
                continue

            insert_inline(raw_line, ("md_body",))
            text_widget.insert("end", "\n", ("md_body",))

    def render_current() -> None:
        text_widget.configure(state="normal")
        clear_link_tags()
        state["link_count"] = 0
        text_widget.delete("1.0", "end")

        content = str(state["content"])
        if bool(state["raw"]):
            text_widget.insert("end", content, ("md_raw",))
            toggle_btn.configure(text=labels["preview_btn"])
        else:
            render_markdown(content)
            toggle_btn.configure(text=labels["raw_btn"])

        text_widget.configure(state="disabled")
        text_widget.yview_moveto(0.0)

    def load_document(
        target_path: Path,
        notice: str | None = None,
        doc_url: str | None = None,
    ) -> bool:
        resolved = target_path.resolve()
        state["path"] = resolved

        if doc_url is not None:
            state["online_url"] = doc_url
        else:
            try:
                rel_posix = resolved.relative_to(BASE_DIR.resolve()).as_posix()
                state["online_url"] = (
                    f"{GITHUB_REPO_URL}/blob/{GITHUB_BRANCH}/{rel_posix}"
                )
            except ValueError:
                state["online_url"] = ""

        has_online = bool(state["online_url"])
        online_btn.configure(state="normal" if has_online else "disabled")
        copy_link_btn.configure(state="normal" if has_online else "disabled")

        content, err = _read_local_markdown(target_path, labels)
        viewer.title(f"{SHORT_NAME} {APP_VERSION} — {resolved.name}")
        title_lbl.configure(text=resolved.name)

        if err is not None or content is None:
            state["content"] = ""
            state["has_local"] = False
            state["raw"] = False
            toggle_btn.configure(text=labels["raw_btn"], state="disabled")
            copy_btn.configure(state="disabled")

            if err and err.startswith(labels["too_large_err"]):
                meta_status = labels["too_large_short"]
            elif not target_path.is_file():
                meta_status = labels["missing_short"]
            else:
                meta_status = labels["read_err"]
            meta_lbl.configure(text=f"{meta_status} • {resolved}")

            text_widget.configure(state="normal")
            clear_link_tags()
            state["link_count"] = 0
            text_widget.delete("1.0", "end")
            text_widget.insert(
                "end",
                f"{err or labels['read_err']}\n\n",
                ("md_h3",),
            )
            if has_online:
                text_widget.insert(
                    "end",
                    f"{labels['online_fallback_hint']}\n\n",
                    ("md_body",),
                )
                insert_link(
                    f"{labels['online_btn']}: {state['online_url']}",
                    str(state["online_url"]),
                    ("md_body",),
                )
                text_widget.insert("end", "\n", ("md_body",))
            text_widget.configure(state="disabled")
            text_widget.yview_moveto(0.0)
            set_status(err or labels["read_err"], color="firebrick")
            return False

        state["content"] = content
        state["has_local"] = True
        toggle_btn.configure(state="normal")
        copy_btn.configure(state="normal")

        line_count = len(content.splitlines())
        byte_size = len(content.encode("utf-8"))
        meta_lbl.configure(
            text=f"{_format_file_size(byte_size)} • {line_count} {labels['lines_unit']} • {resolved}"
        )

        render_current()
        if notice:
            set_status(notice, color="darkgreen")
        else:
            set_status(f"{labels['loaded_local']}: {resolved.name}", color="darkgreen")
        return True

    def handle_md_link(url: str) -> None:
        if url.startswith("#"):
            set_status(labels["anchor_info"], color="#1a4b8c")
            return

        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        if scheme in ("http", "https", "mailto"):
            try:
                webbrowser.open(url, new=2)
                set_status(f"{labels['opened_prefix']}: {url}", color="darkgreen")
            except webbrowser.Error as err:
                set_status(f"{labels['browser_err']}: {err}", color="firebrick")
            return

        if not scheme and not parsed.netloc:
            rel_part = url.split("#", 1)[0]
            current_dir = Path(str(state["path"])).parent
            candidate = (current_dir / rel_part).resolve()
            if (
                candidate.is_relative_to(BASE_DIR.resolve())
                and candidate.suffix.lower() == ".md"
                and candidate.is_file()
            ):
                load_document(
                    candidate,
                    notice=f"{labels['loaded_local']}: {candidate.name}",
                )
                return

        set_status(f"{labels['blocked_link']}: {url}", color="firebrick")

    def toggle_mode() -> None:
        if not state["has_local"]:
            return
        state["raw"] = not bool(state["raw"])
        render_current()

    def handle_reload() -> None:
        target = Path(str(state["path"]))
        current_online = str(state.get("online_url") or "") or None
        load_document(
            target,
            notice=f"{labels['reloaded']}: {target.name}",
            doc_url=current_online,
        )

    def handle_copy_all() -> None:
        if not state["has_local"]:
            return
        viewer.clipboard_clear()
        viewer.clipboard_append(str(state["content"]))
        viewer.update()
        set_status(labels["copied"], color="darkgreen")

    def handle_open_online() -> None:
        url = str(state.get("online_url") or "")
        if not url:
            return
        parsed = urlparse(url)
        if parsed.scheme.lower() not in ("http", "https"):
            set_status(f"{labels['blocked_link']}: {url}", color="firebrick")
            return
        try:
            webbrowser.open(url, new=2)
            set_status(f"{labels['opened_prefix']}: {url}", color="darkgreen")
        except webbrowser.Error as err:
            set_status(f"{labels['browser_err']}: {err}", color="firebrick")

    def handle_copy_online_link() -> None:
        url = str(state.get("online_url") or "")
        if not url:
            return
        viewer.clipboard_clear()
        viewer.clipboard_append(url)
        viewer.update()
        set_status(f"{labels['copied_url']}: {url}", color="darkgreen")

    toggle_btn = tk.Button(
        btn_row,
        text=labels["raw_btn"],
        padx=10,
        bg=btn_bg,
        fg="#ffffff",
        activebackground=btn_bg,
        activeforeground="#ffffff",
        font=("TkDefaultFont", 8, "bold"),
        cursor="hand2",
        command=toggle_mode,
    )
    toggle_btn.pack(side="left", padx=(0, 6))

    tk.Button(
        btn_row,
        text=labels["reload_btn"],
        padx=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        command=handle_reload,
    ).pack(side="left", padx=(0, 6))

    copy_btn = tk.Button(
        btn_row,
        text=labels["copy_btn"],
        padx=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        command=handle_copy_all,
    )
    copy_btn.pack(side="left", padx=(0, 6))

    online_btn = tk.Button(
        btn_row,
        text=labels["online_btn"],
        padx=10,
        bg="#141e30",
        fg="#ffffff",
        activebackground="#243859",
        activeforeground="#ffffff",
        font=("TkDefaultFont", 8, "bold"),
        cursor="hand2",
        command=handle_open_online,
    )
    online_btn.pack(side="left", padx=(0, 6))
    online_btn.bind(
        "<Enter>",
        lambda _e: online_btn.configure(bg="#243859")
        if str(online_btn.cget("state")) == "normal"
        else None,
    )
    online_btn.bind(
        "<Leave>",
        lambda _e: online_btn.configure(bg="#141e30")
        if str(online_btn.cget("state")) == "normal"
        else None,
    )

    copy_link_btn = tk.Button(
        btn_row,
        text=labels["copy_link_btn"],
        padx=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        command=handle_copy_online_link,
    )
    copy_link_btn.pack(side="left")

    tk.Button(
        btn_row,
        text=labels["close_btn"],
        padx=14,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        cursor="hand2",
        command=viewer.destroy,
    ).pack(side="right")

    viewer.bind("<Escape>", lambda _e: viewer.destroy())
    load_document(doc_path, doc_url=online_url)
    viewer.focus_set()

    # Referencja trzyma obiekty Font przy życiu przez cały czas działania okna
    text_widget.bind("<Destroy>", lambda _e, _f=fonts: None, add="+")

    return viewer, state


def _draw_qr_on_canvas(
    canvas: tk.Canvas,
    qr_obj: object,
    margin: int = 2,
    fg_color: str = "#141e30",
    bg_color: str = "#ffffff",
) -> None:
    """Rysuje wektorową macierz kodu QR na płótnie Tkinter Canvas."""
    canvas.delete("all")
    canvas.configure(bg=bg_color)
    size = int(getattr(qr_obj, "size", 0))
    matrix = getattr(qr_obj, "matrix", [])
    if size <= 0 or not matrix:
        return

    cw = int(canvas["width"])
    total_mods = size + 2 * margin
    mod_px = cw / total_mods

    for r in range(size):
        row = matrix[r]
        for c in range(size):
            if row[c]:
                x0 = (c + margin) * mod_px
                y0 = (r + margin) * mod_px
                canvas.create_rectangle(
                    x0,
                    y0,
                    x0 + mod_px + 0.35,
                    y0 + mod_px + 0.35,
                    fill=fg_color,
                    outline="",
                )


def _open_info_window(
    parent: tk.Misc,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    cards: list[tuple[str, str, str]],
    doc_specs: list[tuple[str, str, str, str]],
    doc_section_title: str,
    doc_section_badge: str,
    doc_labels: dict[str, str],
    qr_specs: list[tuple[str, str, str, str]],
    qr_section_title: str,
    qr_section_badge: str,
    save_png_label: str,
    saved_qr_prefix: str,
    qr_missing_msg: str,
    open_label: str,
    copy_label: str,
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

    width = 1040

    anim_state = {"phase": 0.0, "chars": 0, "running": True}
    open_viewers: list[tuple[tk.Toplevel, dict[str, object]]] = []

    def stop_and_close() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_and_close)

    # --- Górny baner (kompaktowa wysokość 94 px pod ekrany panoramiczne) ---
    hero_height = 94
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(side="top", fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)

    # Prawa strona banera: sieć 5 węzłów dokumentacji z przepływem pakietów
    nodes = [
        (770.0, 26.0),
        (855.0, 18.0),
        (980.0, 32.0),
        (805.0, 70.0),
        (930.0, 74.0),
    ]
    edges = [
        (0, 1),
        (1, 2),
        (0, 3),
        (3, 4),
        (4, 2),
        (1, 3),
        (1, 4),
    ]
    for i, j in edges:
        x0, y0 = nodes[i]
        x1, y1 = nodes[j]
        canvas.create_line(x0, y0, x1, y1, fill="#243859", width=1.4)

    packet_specs = [
        (0, 1, 0.0, "#38bdf8"),
        (1, 2, 0.35, "#f4a261"),
        (3, 4, 0.65, "#38bdf8"),
        (1, 3, 0.2, "#86efac"),
    ]
    packets: list[tuple[int, int, int, float]] = []
    for n_from, n_to, shift, p_color in packet_specs:
        px0, py0 = nodes[n_from]
        pkt_id = canvas.create_oval(
            px0 - 2.5, py0 - 2.5, px0 + 2.5, py0 + 2.5, fill=p_color, outline=""
        )
        packets.append((pkt_id, n_from, n_to, shift))

    node_items: list[tuple[int, float, float, float]] = []
    for idx, (nx, ny) in enumerate(nodes):
        n_id = canvas.create_oval(
            nx - 4.0,
            ny - 4.0,
            nx + 4.0,
            ny + 4.0,
            fill="#1e2f4d",
            outline="#60a5fa",
            width=1.4,
        )
        node_items.append((n_id, nx, ny, idx * 1.1))

    # Lewa odznaka: pierścienie orbitalne + otwarta księga dokumentacji
    cx, cy = 68, 47
    pulse_ring = canvas.create_oval(
        cx - 35, cy - 35, cx + 35, cy + 35, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 30,
        cy - 30,
        cx + 30,
        cy + 30,
        start=15,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 25,
        cy - 25,
        cx + 25,
        cy + 25,
        start=195,
        extent=105,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 20,
        cy - 20,
        cx + 20,
        cy + 20,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    # Otwarta księga w centrum odznaki
    canvas.create_polygon(
        cx - 12,
        cy - 5,
        cx,
        cy - 3,
        cx,
        cy + 8,
        cx - 12,
        cy + 6,
        fill="#f8fafc",
        outline="#38bdf8",
        width=1.2,
    )
    canvas.create_polygon(
        cx,
        cy - 3,
        cx + 12,
        cy - 5,
        cx + 12,
        cy + 6,
        cx,
        cy + 8,
        fill="#e2e8f0",
        outline="#38bdf8",
        width=1.2,
    )
    canvas.create_line(cx, cy - 3, cx, cy + 8, fill="#1e2f4d", width=1.4)
    canvas.create_line(cx - 9, cy - 1, cx - 2.5, cy, fill="#64748b", width=1)
    canvas.create_line(cx - 9, cy + 2.5, cx - 2.5, cy + 3.5, fill="#64748b", width=1)
    canvas.create_line(cx + 2.5, cy, cx + 9, cy - 1, fill="#64748b", width=1)
    canvas.create_line(cx + 2.5, cy + 3.5, cx + 9, cy + 2.5, fill="#64748b", width=1)

    spark_dot = canvas.create_oval(
        cx - 2, cy - 12, cx + 2, cy - 8, fill="#f4a261", outline=""
    )

    # Teksty banera
    canvas.create_text(
        126,
        21,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        126,
        45,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(126, 66, 134, 74, fill="#22c55e", outline="")
    canvas.create_text(
        142,
        70,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna: 2 kolumny ---
    body = tk.Frame(win, bg="#f5f1e8", padx=14, pady=8)
    body.pack(fill="both", expand=True)

    status_var = tk.StringVar(value="")

    def handle_open(url: str) -> None:
        try:
            webbrowser.open(url, new=2)
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{opened_prefix}: {url}")
        except webbrowser.Error as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy(url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(url)
        win.update()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{copied_prefix}: {url}")

    def handle_read_doc(
        doc_filename: str,
        doc_badge: str,
        b_bg: str,
        b_fg: str,
        btn_bg: str,
        doc_online_url: str,
    ) -> None:
        doc_path = (BASE_DIR / doc_filename).resolve()

        # Podnieś istniejące okno czytnika, jeśli ten sam plik jest już otwarty
        alive_viewers: list[tuple[tk.Toplevel, dict[str, object]]] = []
        for v_win, v_state in open_viewers:
            if v_win.winfo_exists():
                alive_viewers.append((v_win, v_state))
                if v_state.get("path") == doc_path:
                    v_win.lift()
                    v_win.focus_set()
                    has_local = bool(v_state.get("has_local"))
                    status_lbl.configure(fg="darkgreen" if has_local else "#9a3412")
                    status_var.set(
                        f"{doc_labels['loaded_local']}: {doc_filename}"
                        if has_local
                        else f"{doc_labels['online_only_status']}: {doc_filename}"
                    )
                    open_viewers[:] = alive_viewers
                    return
        open_viewers[:] = alive_viewers

        new_viewer, new_state = _open_markdown_viewer(
            parent=win,
            doc_path=doc_path,
            doc_badge=doc_badge,
            labels=doc_labels,
            badge_bg=b_bg,
            badge_fg=b_fg,
            btn_bg=btn_bg,
            online_url=doc_online_url,
        )
        open_viewers.append((new_viewer, new_state))
        if new_state.get("has_local"):
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{doc_labels['loaded_local']}: {doc_filename}")
        else:
            status_lbl.configure(fg="#9a3412")
            status_var.set(f"{doc_labels['online_only_status']}: {doc_filename}")

    def handle_save_qr_png(qr_obj: object, default_filename: str) -> None:
        if render_qr_to_png_bytes is None or qr_obj is None:
            status_lbl.configure(fg="firebrick")
            status_var.set(qr_missing_msg)
            return

        DEFAULT_QR_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        target = filedialog.asksaveasfilename(
            parent=win,
            initialdir=str(DEFAULT_QR_EXPORT_DIR),
            defaultextension=".png",
            initialfile=default_filename,
            filetypes=[("PNG Image", "*.png")],
        )
        if not target:
            return

        try:
            png_data = render_qr_to_png_bytes(qr_obj, scale=12, margin=4)
            Path(target).write_bytes(png_data)
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{saved_qr_prefix}: {target}")
        except OSError as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    main_grid = tk.Frame(body, bg="#f5f1e8")
    main_grid.pack(side="top", fill="x")
    main_grid.columnconfigure(0, weight=52, minsize=520)
    main_grid.columnconfigure(1, weight=48, minsize=476)
    main_grid.rowconfigure(0, weight=1)

    left_col = tk.Frame(main_grid, bg="#f5f1e8")
    left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    left_col.columnconfigure(0, weight=1)

    right_col = tk.Frame(main_grid, bg="#f5f1e8")
    right_col.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

    # --- Lewa kolumna: karty linków online ---
    card_styles = [
        ("#e8eef7", "#1a4b8c", "#1a4b8c", "#235ea8"),
        ("#e6f4ea", "#166534", "#2b5b44", "#357054"),
        ("#e0f2fe", "#0369a1", "#0284c7", "#0369a1"),
        ("#f3e8ff", "#6b21a8", "#7e22ce", "#6b21a8"),
        ("#fef3c7", "#92400e", "#b45309", "#d97706"),
    ]

    for idx, (card_badge, card_title, card_url) in enumerate(cards):
        left_col.rowconfigure(idx, weight=1)
        badge_bg, badge_fg, btn_bg, btn_hover = card_styles[idx % len(card_styles)]

        card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        card.grid(
            row=idx,
            column=0,
            sticky="nsew",
            pady=(0, 0 if idx == len(cards) - 1 else 5),
        )

        card_inner = tk.Frame(card, bg="#fffdf9")
        card_inner.pack(fill="x", expand=True)

        top_row = tk.Frame(card_inner, bg="#fffdf9")
        top_row.pack(fill="x", pady=(0, 3))

        tk.Label(
            top_row,
            text=card_title,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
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

        actions = tk.Frame(card_inner, bg="#fffdf9")
        actions.pack(fill="x")

        tk.Button(
            actions,
            text=copy_label,
            width=8,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda u=card_url: handle_copy(u),
        ).pack(side="right")

        open_btn = tk.Button(
            actions,
            text=open_label,
            width=8,
            bg=btn_bg,
            fg="#ffffff",
            activebackground=btn_hover,
            activeforeground="#ffffff",
            cursor="hand2",
            font=("TkDefaultFont", 8, "bold"),
            command=lambda u=card_url: handle_open(u),
        )
        open_btn.pack(side="right", padx=(6, 4))
        open_btn.bind("<Enter>", lambda _e, b=open_btn, c=btn_hover: b.configure(bg=c))
        open_btn.bind("<Leave>", lambda _e, b=open_btn, c=btn_bg: b.configure(bg=c))

        tk.Label(
            actions,
            text=card_url,
            bg="#fffdf9",
            fg="#475569",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    # --- Prawa kolumna (góra): dokumenty projektu (otwierane w oknie czytnika) ---
    docs_panel = tk.Frame(
        right_col,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=10,
        pady=6,
    )
    docs_panel.pack(side="top", fill="x", pady=(0, 6))

    docs_header = tk.Frame(docs_panel, bg="#fffdf9")
    docs_header.pack(fill="x", pady=(0, 4))

    tk.Label(
        docs_header,
        text=doc_section_title,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        docs_header,
        text=doc_section_badge,
        bg="#e6f4ea",
        fg="#166534",
        font=("Consolas", 8, "bold"),
        padx=6,
        pady=1,
    ).pack(side="right")

    doc_row_styles = (
        ("#e8eef7", "#1a4b8c", "#1a4b8c", "#235ea8"),
        ("#e6f4ea", "#166534", "#2b5b44", "#357054"),
    )

    for idx, (doc_badge, doc_filename, doc_desc, doc_online_url) in enumerate(doc_specs):
        b_bg, b_fg, d_btn_bg, d_btn_hover = doc_row_styles[idx % len(doc_row_styles)]

        doc_path = BASE_DIR / doc_filename
        if doc_path.is_file():
            try:
                raw_size = doc_path.stat().st_size
                if raw_size > MAX_DOC_BYTES:
                    size_text = doc_labels["too_large_short"]
                    size_fg = "#9a3412"
                else:
                    size_text = _format_file_size(raw_size)
                    size_fg = "#475569"
            except OSError:
                size_text = doc_labels["missing_short"]
                size_fg = "#991b1b"
        else:
            size_text = doc_labels["missing_short"]
            size_fg = "#991b1b"

        d_row = tk.Frame(
            docs_panel,
            bg="#f8f5ee",
            highlightbackground="#e2dbd0",
            highlightthickness=1,
            padx=8,
            pady=4,
        )
        d_row.pack(fill="x", pady=(0, 4 if idx < len(doc_specs) - 1 else 0))

        read_btn = tk.Button(
            d_row,
            text=doc_labels["read_btn"],
            width=8,
            bg=d_btn_bg,
            fg="#ffffff",
            activebackground=d_btn_hover,
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=lambda fn=doc_filename, db=doc_badge, bg=b_bg, fg=b_fg, c=d_btn_bg, u=doc_online_url: handle_read_doc(
                fn, db, bg, fg, c, u
            ),
        )
        read_btn.pack(side="right", padx=(8, 0))
        read_btn.bind("<Enter>", lambda _e, b=read_btn, c=d_btn_hover: b.configure(bg=c))
        read_btn.bind("<Leave>", lambda _e, b=read_btn, c=d_btn_bg: b.configure(bg=c))

        info_col = tk.Frame(d_row, bg="#f8f5ee")
        info_col.pack(side="left", fill="both", expand=True)

        d_top = tk.Frame(info_col, bg="#f8f5ee")
        d_top.pack(fill="x", anchor="w")

        tk.Label(
            d_top,
            text=doc_filename,
            bg="#f8f5ee",
            fg="#141e30",
            font=("Consolas", 9, "bold"),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            d_top,
            text=doc_badge,
            bg=b_bg,
            fg=b_fg,
            font=("Consolas", 7, "bold"),
            padx=5,
            pady=1,
        ).pack(side="left", padx=(8, 0))

        d_meta = tk.Frame(info_col, bg="#f8f5ee")
        d_meta.pack(fill="x", anchor="w", pady=(1, 0))

        tk.Label(
            d_meta,
            text=doc_desc,
            bg="#f8f5ee",
            fg="#475569",
            font=("TkDefaultFont", 8),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            d_meta,
            text=f"• {size_text}",
            bg="#f8f5ee",
            fg=size_fg,
            font=("Consolas", 7),
            anchor="w",
        ).pack(side="left", padx=(6, 0))

    # --- Prawa kolumna (dół): kody QR 3 domen projektu ---
    qr_panel = tk.Frame(
        right_col,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=10,
        pady=6,
    )
    qr_panel.pack(side="top", fill="both", expand=True)

    qr_header = tk.Frame(qr_panel, bg="#fffdf9")
    qr_header.pack(fill="x", pady=(0, 5))

    tk.Label(
        qr_header,
        text=qr_section_title,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        qr_header,
        text=qr_section_badge,
        bg="#e8eef7",
        fg="#1a4b8c",
        font=("Consolas", 8, "bold"),
        padx=6,
        pady=1,
    ).pack(side="right")

    qr_grid = tk.Frame(qr_panel, bg="#fffdf9")
    qr_grid.pack(fill="both", expand=True)
    qr_grid.rowconfigure(0, weight=1)

    qr_col_styles = (
        ("#e8eef7", "#1a4b8c", "#141e30"),
        ("#e6f4ea", "#166534", "#14532d"),
        ("#fef3c7", "#92400e", "#1e293b"),
    )

    for idx, (dom_badge, dom_short, dom_url, png_filename) in enumerate(qr_specs):
        qr_grid.columnconfigure(idx, weight=1, uniform="qr_domains")
        b_bg, b_fg, qr_fg = qr_col_styles[idx % len(qr_col_styles)]

        cell = tk.Frame(
            qr_grid,
            bg="#f8f5ee",
            highlightbackground="#e2dbd0",
            highlightthickness=1,
            padx=4,
            pady=4,
        )
        cell.grid(
            row=0,
            column=idx,
            sticky="nsew",
            padx=(0 if idx == 0 else 3, 0 if idx == len(qr_specs) - 1 else 3),
        )

        tk.Label(
            cell,
            text=dom_badge,
            bg=b_bg,
            fg=b_fg,
            font=("Consolas", 7, "bold"),
            padx=4,
            pady=1,
        ).pack(pady=(0, 3))

        qr_obj = generate_qr(dom_url, ecc="M") if generate_qr is not None else None

        qr_box = tk.Frame(
            cell,
            bg="#ffffff",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=2,
            pady=2,
        )
        qr_box.pack()

        qr_canvas = tk.Canvas(
            qr_box,
            width=88,
            height=88,
            bg="#ffffff",
            highlightthickness=0,
            cursor="hand2",
        )
        qr_canvas.pack()

        if qr_obj is not None:
            _draw_qr_on_canvas(qr_canvas, qr_obj, margin=2, fg_color=qr_fg, bg_color="#ffffff")
        else:
            qr_canvas.create_text(
                44,
                44,
                text="QR N/A",
                fill="#991b1b",
                font=("Consolas", 8, "bold"),
            )

        qr_canvas.bind(
            "<Button-1>",
            lambda _e, q=qr_obj, fn=png_filename: handle_save_qr_png(q, fn),
        )

        tk.Label(
            cell,
            text=dom_short,
            bg="#f8f5ee",
            fg="#475569",
            font=("Consolas", 7),
        ).pack(pady=(3, 3))

        tk.Button(
            cell,
            text=save_png_label,
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            pady=1,
            cursor="hand2",
            command=lambda q=qr_obj, fn=png_filename: handle_save_qr_png(q, fn),
        ).pack()

    # --- Dolny pasek (jednowierszowy: status po lewej, Zamknij po prawej) ---
    bottom_bar = tk.Frame(body, bg="#f5f1e8")
    bottom_bar.pack(side="top", fill="x", pady=(8, 0))

    tk.Button(
        bottom_bar,
        text=close_label,
        width=16,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        cursor="hand2",
        command=stop_and_close,
    ).pack(side="right")

    status_lbl = tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 8),
        anchor="w",
    )
    status_lbl.pack(side="left", fill="x", expand=True, padx=(0, 10))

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

            pulse_r = 35 + 2.0 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )
            canvas.itemconfigure(arc_outer, start=(15 + phase * 42) % 360)
            canvas.itemconfigure(arc_inner, start=(195 - phase * 56) % 360)

            spark_y = cy - 10.5 + 1.8 * math.sin(phase * 1.8)
            spark_r = 2.0 + 0.4 * math.cos(phase * 1.8)
            canvas.coords(
                spark_dot,
                cx - spark_r,
                spark_y - spark_r,
                cx + spark_r,
                spark_y + spark_r,
            )

            for n_id, nx, ny, shift in node_items:
                nr = 3.8 + 1.0 * math.sin(phase * 1.5 + shift)
                canvas.coords(n_id, nx - nr, ny - nr, nx + nr, ny + nr)

            for pkt_id, n_from, n_to, shift in packets:
                x0, y0 = nodes[n_from]
                x1, y1 = nodes[n_to]
                t = ((phase * 0.24) + shift) % 1.0
                px = x0 + (x1 - x0) * t
                py = y0 + (y1 - y0) * t
                canvas.coords(pkt_id, px - 2.6, py - 2.6, px + 2.6, py + 2.6)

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


def open_info_pl(parent: tk.Misc) -> None:
    """Otwiera okno informacji i dokumentacji projektu (PL)."""
    _open_info_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Informacje i dokumentacja",
        banner_title="INFORMACJE I DOKUMENTACJA",
        banner_subtitle="Dokumentacja projektu, baza wiedzy oraz newsletter Kajotte Studio",
        badge_status=f"DOKUMENTACJA • {SHORT_NAME}, DOCS I NEWSLETTER",
        cards=INFO_CARDS_PL,
        doc_specs=LOCAL_DOC_SPECS_PL,
        doc_section_title="Dokumenty projektu (czytnik Markdown)",
        doc_section_badge="MD • CZYTNIK",
        doc_labels=DOC_VIEWER_LABELS_PL,
        qr_specs=DOMAIN_QR_SPECS_PL,
        qr_section_title="Kody QR domen projektu (zeskanuj lub zapisz PNG)",
        qr_section_badge="QR ECC-M • 3 DOMENY",
        save_png_label="Zapisz PNG",
        saved_qr_prefix="Zapisano kod QR (PNG)",
        qr_missing_msg="Brak modułu tools/qr_generator.py.",
        open_label="Otwórz",
        copy_label="Kopiuj",
        opened_prefix="Otwarto w przeglądarce",
        copied_prefix="Skopiowano adres",
        error_prefix="Błąd otwierania przeglądarki",
        close_label="Zamknij",
    )


def open_info_en(parent: tk.Misc) -> None:
    """Opens the project information and documentation window (EN)."""
    _open_info_window(
        parent=parent,
        title=f"{SHORT_NAME} {APP_VERSION} — Information & Documentation",
        banner_title="INFO & DOCUMENTATION",
        banner_subtitle="Project documentation, knowledge base, and Kajotte Studio newsletter",
        badge_status=f"DOCUMENTATION • {SHORT_NAME}, DOCS & NEWSLETTER",
        cards=INFO_CARDS_EN,
        doc_specs=LOCAL_DOC_SPECS_EN,
        doc_section_title="Project Documents (Markdown reader)",
        doc_section_badge="MD • READER",
        doc_labels=DOC_VIEWER_LABELS_EN,
        qr_specs=DOMAIN_QR_SPECS_EN,
        qr_section_title="Project Domain QR Codes (scan or save PNG)",
        qr_section_badge="QR ECC-M • 3 DOMAINS",
        save_png_label="Save PNG",
        saved_qr_prefix="Saved QR code (PNG)",
        qr_missing_msg="Missing module tools/qr_generator.py.",
        open_label="Open",
        copy_label="Copy",
        opened_prefix="Opened in browser",
        copied_prefix="Copied URL",
        error_prefix="Browser error",
        close_label="Close",
    )