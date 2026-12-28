#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł Struktura projektu i dokumentacja / Project Structure & Docs Explorer (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from datetime import datetime
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Optional


def _detect_base_dir() -> Path:
    """Wykrywa katalog główny SAKS Beta (szuka login.py w górę drzewa)."""
    current = Path(__file__).resolve().parent
    for candidate in (current, current.parent, current.parent.parent):
        if (candidate / "login.py").exists():
            return candidate
    if current.name.lower() in {"narzedzia", "narzędzia", "tools"}:
        return current.parent
    return current


BASE_DIR = _detect_base_dir()

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

# Stałe wymiary i limity / Window dimensions and limits
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700
MIN_WIDTH = 840
MIN_HEIGHT = 500
MAX_PREVIEW_BYTES = 128 * 1024

BINARY_EXTS = {
    ".pyc", ".pyo", ".pyd", ".dll", ".so", ".exe", ".bin",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".tiff",
    ".zip", ".7z", ".rar", ".tar", ".gz", ".xz",
    ".db", ".sqlite", ".sqlite3", ".pdf",
    ".wav", ".mp3", ".ogg", ".flac", ".mp4", ".avi", ".mkv", ".mov",
    ".ttf", ".otf", ".woff", ".woff2",
}

# Paleta kolorów (Obsidian Slate) / Color palette
PALETTE = {
    "bg_main": "#11151c",
    "bg_panel": "#181e29",
    "bg_editor": "#0c0f14",
    "bg_btn": "#202736",
    "bg_btn_hover": "#283246",
    "border": "#2a3344",
    "accent": "#38bdf8",
    "accent_soft": "#1e3a5f",
    "ok": "#4ade80",
    "warn": "#fbbf24",
    "danger": "#f87171",
    "text_primary": "#e6edf3",
    "text_secondary": "#cbd5e1",
    "text_muted": "#8b949e",
}

DOC_BADGES = {
    "full": "✓",
    "partial": "◐",
    "none": "✗",
    "error": "!",
}

UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Struktura i dokumentacja",
        "badge": "STRUKTURA",
        "search_label": "Filtr:",
        "clear_btn": "×",
        "show_cache": "Pokaż __pycache__ / .pyc",
        "only_py": "Tylko .py",
        "legend": "✓ pełna   ◐ częściowa   ✗ brak   ! błąd",
        "col_name": "Nazwa",
        "col_size": "Rozmiar",
        "col_doc": "Doc",
        "btn_refresh": "Odśwież",
        "btn_expand": "Rozwiń wszystko",
        "btn_collapse": "Zwiń podkatalogi",
        "btn_copy_tree": "Kopiuj drzewo",
        "btn_copy_doc": "Kopiuj podgląd",
        "btn_close": "Zamknij",
        "copy_tree_ok": "Drzewo katalogów skopiowane do schowka.",
        "copy_doc_ok": "Treść podglądu skopiowana do schowka.",
        "copy_empty": "Brak treści do skopiowania.",
        "status_fmt": "Widoczne — pliki: {files}, katalogi: {dirs}  |  Wybrano: {selected}",
        "root_label": "Katalog główny",
        "dir_label": "Katalog",
        "file_label": "Plik",
        "sec_meta": "METADANE",
        "sec_state_all": "STAN FAKTYCZNY (Z __pycache__ I .pyc)",
        "sec_state_work": "ROBOCZE (BEZ __pycache__ I .pyc)",
        "sec_py_audit": "AUDYT DOKUMENTACJI PYTHON (.py)",
        "sec_missing_docs": "MODUŁY Z BRAKUJĄCĄ LUB NIEPEŁNĄ DOKUMENTACJĄ",
        "sec_direct_items": "BEZPOŚREDNIA ZAWARTOŚĆ",
        "sec_module_doc": "DOKUMENTACJA MODUŁU",
        "sec_classes": "KLASY I METODY",
        "sec_functions": "FUNKCJE MODUŁU",
        "sec_content": "ZAWARTOŚĆ PLIKU",
        "sec_error": "BŁĄD ANALIZY PLIKU",
        "lbl_path": "Ścieżka względna",
        "lbl_full_path": "Pełna ścieżka",
        "lbl_size": "Rozmiar",
        "lbl_lines": "Liczba linii",
        "lbl_lines_short": "linie",
        "lbl_modified": "Modyfikacja",
        "lbl_type": "Typ",
        "lbl_doc_status": "Dokumentacja",
        "lbl_files_dirs": "Zawartość",
        "lbl_cache": "Pamięć podręczna Pythona",
        "lbl_py_count": "Moduły .py",
        "lbl_py_full": "Pełna dokumentacja (✓)",
        "lbl_py_partial": "Częściowa dokumentacja (◐)",
        "lbl_py_none": "Brak dokumentacji (✗)",
        "lbl_py_err": "Błąd składni / odczytu (!)",
        "lbl_classes_funcs": "Struktura kodu",
        "lbl_no_module_doc": "(brak docstringa modułu)",
        "lbl_no_doc": "(brak docstringa)",
        "lbl_no_defs": "Brak klas i funkcji najwyższego poziomu.",
        "lbl_all_documented": "Wszystkie moduły .py w tym zakresie mają pełną dokumentację.",
        "lbl_binary": "Plik binarny — podgląd tekstowy jest niedostępny.",
        "lbl_empty_file": "(plik jest pusty)",
        "lbl_truncated": "\n\n... [Podgląd ograniczony do pierwszych {limit} — pełny plik: {size}] ...",
        "lbl_read_error": "Nie udało się odczytać pliku",
        "lbl_syntax_err": "Błąd składni Pythona",
        "lbl_line": "linia",
        "lbl_col": "kol.",
        "lbl_methods_short": "metody",
        "lbl_classes_short": "klasy",
        "lbl_funcs_short": "funkcje",
        "lbl_files_short": "pliki",
        "lbl_dirs_short": "katalogi",
        "lbl_empty_dir": "(katalog jest pusty)",
        "status_full": "pełna",
        "status_partial": "częściowa",
        "status_none": "brak",
        "status_error": "błąd",
        "type_py": "Moduł Python (.py)",
        "type_bin": "Plik binarny",
        "type_text": "Plik tekstowy / konfiguracyjny",
        "type_cache": "Plik pamięci podręcznej Pythona",
        "no_match": "Brak plików pasujących do bieżącego filtra.",
    },
    "en": {
        "title": "SAKS Beta — Structure & documentation",
        "badge": "STRUCTURE",
        "search_label": "Filter:",
        "clear_btn": "×",
        "show_cache": "Show __pycache__ / .pyc",
        "only_py": "Only .py",
        "legend": "✓ full   ◐ partial   ✗ missing   ! error",
        "col_name": "Name",
        "col_size": "Size",
        "col_doc": "Doc",
        "btn_refresh": "Refresh",
        "btn_expand": "Expand all",
        "btn_collapse": "Collapse folders",
        "btn_copy_tree": "Copy tree",
        "btn_copy_doc": "Copy preview",
        "btn_close": "Close",
        "copy_tree_ok": "Directory tree copied to clipboard.",
        "copy_doc_ok": "Preview text copied to clipboard.",
        "copy_empty": "Nothing to copy.",
        "status_fmt": "Visible — files: {files}, dirs: {dirs}  |  Selected: {selected}",
        "root_label": "Root directory",
        "dir_label": "Directory",
        "file_label": "File",
        "sec_meta": "METADATA",
        "sec_state_all": "ACTUAL STATE (WITH __pycache__ & .pyc)",
        "sec_state_work": "WORKING (WITHOUT __pycache__ & .pyc)",
        "sec_py_audit": "PYTHON DOCUMENTATION AUDIT (.py)",
        "sec_missing_docs": "MODULES WITH MISSING OR PARTIAL DOCS",
        "sec_direct_items": "DIRECT CONTENTS",
        "sec_module_doc": "MODULE DOCUMENTATION",
        "sec_classes": "CLASSES & METHODS",
        "sec_functions": "MODULE FUNCTIONS",
        "sec_content": "FILE CONTENT",
        "sec_error": "FILE ANALYSIS ERROR",
        "lbl_path": "Relative path",
        "lbl_full_path": "Full path",
        "lbl_size": "Size",
        "lbl_lines": "Line count",
        "lbl_lines_short": "lines",
        "lbl_modified": "Modified",
        "lbl_type": "Type",
        "lbl_doc_status": "Documentation",
        "lbl_files_dirs": "Contents",
        "lbl_cache": "Python cache",
        "lbl_py_count": ".py modules",
        "lbl_py_full": "Fully documented (✓)",
        "lbl_py_partial": "Partially documented (◐)",
        "lbl_py_none": "No documentation (✗)",
        "lbl_py_err": "Syntax / read error (!)",
        "lbl_classes_funcs": "Code structure",
        "lbl_no_module_doc": "(no module docstring)",
        "lbl_no_doc": "(no docstring)",
        "lbl_no_defs": "No top-level classes or functions.",
        "lbl_all_documented": "All .py modules in this scope are fully documented.",
        "lbl_binary": "Binary file — text preview is unavailable.",
        "lbl_empty_file": "(file is empty)",
        "lbl_truncated": "\n\n... [Preview capped at first {limit} — full file: {size}] ...",
        "lbl_read_error": "Failed to read file",
        "lbl_syntax_err": "Python syntax error",
        "lbl_line": "line",
        "lbl_col": "col.",
        "lbl_methods_short": "methods",
        "lbl_classes_short": "classes",
        "lbl_funcs_short": "functions",
        "lbl_files_short": "files",
        "lbl_dirs_short": "dirs",
        "lbl_empty_dir": "(directory is empty)",
        "status_full": "full",
        "status_partial": "partial",
        "status_none": "missing",
        "status_error": "error",
        "type_py": "Python module (.py)",
        "type_bin": "Binary file",
        "type_text": "Text / config file",
        "type_cache": "Python cache file",
        "no_match": "No files match the current filter.",
    },
}


def _normalize_lang(raw: Optional[str]) -> Optional[str]:
    """Normalizuje kod języka (pl / en, również np. en-US, pl_PL, english)."""
    if not raw:
        return None
    token = raw.strip().lower()
    if token.startswith("en"):
        return "en"
    if token.startswith("pl"):
        return "pl"
    return None


def _resolve_lang(argv: list[str]) -> str:
    """Rozpoznaje język z argumentów CLI (en, --lang en, -l en) lub SAKS_LANG."""
    i = 0
    while i < len(argv):
        arg = argv[i].strip()
        low = arg.lower()
        if low in ("--lang", "-l") and i + 1 < len(argv):
            found = _normalize_lang(argv[i + 1])
            if found:
                return found
            i += 2
            continue
        if low.startswith("--lang="):
            found = _normalize_lang(arg.split("=", 1)[1])
            if found:
                return found
        elif not low.startswith("-"):
            found = _normalize_lang(arg)
            if found:
                return found
        i += 1

    env_lang = _normalize_lang(os.environ.get("SAKS_LANG"))
    return env_lang if env_lang else "pl"


def _select_fonts() -> tuple[str, str]:
    """Dobiera czytelne czcionki systemowe dla Windows, macOS i Linux."""
    if sys.platform == "win32":
        return "Segoe UI", "Consolas"
    if sys.platform == "darwin":
        return "Helvetica", "Menlo"
    return "DejaVu Sans", "DejaVu Sans Mono"


@dataclass
class FunctionDoc:
    name: str
    signature: str
    decorators: list[str]
    lineno: int
    end_lineno: int
    docstring: Optional[str]


@dataclass
class ClassDoc:
    name: str
    header: str
    decorators: list[str]
    lineno: int
    end_lineno: int
    docstring: Optional[str]
    methods: list[FunctionDoc] = field(default_factory=list)
    nested_classes: list[ClassDoc] = field(default_factory=list)


@dataclass
class PyFileDoc:
    line_count: int = 0
    module_doc: Optional[str] = None
    classes: list[ClassDoc] = field(default_factory=list)
    functions: list[FunctionDoc] = field(default_factory=list)
    doc_present: int = 0
    doc_total: int = 1
    status: str = "none"  # full | partial | none | error
    error_kind: Optional[str] = None  # syntax | read | parse
    error_message: Optional[str] = None
    error_lineno: Optional[int] = None
    error_offset: Optional[int] = None


@dataclass
class FileEntry:
    path: Path
    rel_path: str
    name: str
    size: int
    mtime: float
    is_cache: bool
    is_py: bool
    py_doc: Optional[PyFileDoc] = None


@dataclass
class DirEntry:
    path: Path
    rel_path: str
    name: str
    is_cache: bool
    subdirs: list[DirEntry] = field(default_factory=list)
    files: list[FileEntry] = field(default_factory=list)
    all_files: int = 0
    all_dirs: int = 0
    all_bytes: int = 0
    work_files: int = 0
    work_dirs: int = 0
    work_bytes: int = 0
    cache_files: int = 0
    cache_dirs: int = 0
    cache_bytes: int = 0
    py_files: int = 0
    py_full: int = 0
    py_partial: int = 0
    py_none: int = 0
    py_error: int = 0
    incomplete_py: list[tuple[str, str, int, int]] = field(default_factory=list)


def _format_size(size_bytes: int) -> str:
    """Formatuje rozmiar w bajtach na czytelną jednostkę."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"
    if size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    return f"{size_bytes / (1024 ** 3):.2f} GB"


def _format_mtime(timestamp: float) -> str:
    """Formatuje znacznik czasu modyfikacji pliku."""
    if timestamp <= 0:
        return "N/A"
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")


def _safe_unparse(node: ast.AST) -> str:
    """Bezpiecznie zamienia węzeł AST na kod źródłowy."""
    if hasattr(ast, "unparse"):
        try:
            return ast.unparse(node)
        except Exception:
            return "..."
    return "..."


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Buduje czytelną sygnaturę funkcji lub metody na podstawie AST."""
    args = node.args
    parts: list[str] = []

    def fmt_arg(arg: ast.arg, default: Optional[ast.expr] = None) -> str:
        text = arg.arg
        if arg.annotation is not None:
            text += f": {_safe_unparse(arg.annotation)}"
        if default is not None:
            sep = " = " if arg.annotation is not None else "="
            text += f"{sep}{_safe_unparse(default)}"
        return text

    pos_all = list(getattr(args, "posonlyargs", [])) + list(args.args)
    defaults_offset = len(pos_all) - len(args.defaults)

    for idx, arg in enumerate(getattr(args, "posonlyargs", [])):
        default = args.defaults[idx - defaults_offset] if idx >= defaults_offset else None
        parts.append(fmt_arg(arg, default))

    if getattr(args, "posonlyargs", []):
        parts.append("/")

    offset_after_posonly = len(getattr(args, "posonlyargs", []))
    for idx, arg in enumerate(args.args):
        full_idx = offset_after_posonly + idx
        default = args.defaults[full_idx - defaults_offset] if full_idx >= defaults_offset else None
        parts.append(fmt_arg(arg, default))

    if args.vararg is not None:
        text = f"*{args.vararg.arg}"
        if args.vararg.annotation is not None:
            text += f": {_safe_unparse(args.vararg.annotation)}"
        parts.append(text)
    elif args.kwonlyargs:
        parts.append("*")

    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        parts.append(fmt_arg(arg, default))

    if args.kwarg is not None:
        text = f"**{args.kwarg.arg}"
        if args.kwarg.annotation is not None:
            text += f": {_safe_unparse(args.kwarg.annotation)}"
        parts.append(text)

    prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
    ret = f" -> {_safe_unparse(node.returns)}" if node.returns is not None else ""
    return f"{prefix}{node.name}({', '.join(parts)}){ret}"


def _extract_func_doc(node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionDoc:
    """Wyciąga metadane i pełny docstring funkcji lub metody."""
    return FunctionDoc(
        name=node.name,
        signature=_format_signature(node),
        decorators=[f"@{_safe_unparse(d)}" for d in node.decorator_list],
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", node.lineno),
        docstring=ast.get_docstring(node, clean=True),
    )


def _extract_class_doc(node: ast.ClassDef) -> ClassDoc:
    """Wyciąga metadane, docstring klasy oraz jej metody i klasy zagnieżdżone."""
    bases = [_safe_unparse(base) for base in node.bases]
    header = f"class {node.name}({', '.join(bases)}):" if bases else f"class {node.name}:"
    cls_doc = ClassDoc(
        name=node.name,
        header=header,
        decorators=[f"@{_safe_unparse(d)}" for d in node.decorator_list],
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", node.lineno),
        docstring=ast.get_docstring(node, clean=True),
    )

    for child in node.body:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            cls_doc.methods.append(_extract_func_doc(child))
        elif isinstance(child, ast.ClassDef):
            cls_doc.nested_classes.append(_extract_class_doc(child))

    return cls_doc


def _count_class_docs(cls_doc: ClassDoc) -> tuple[int, int]:
    """Zlicza (udokumentowane, wszystkie) elementy wewnątrz klasy."""
    present = 1 if cls_doc.docstring else 0
    total = 1
    for method in cls_doc.methods:
        total += 1
        if method.docstring:
            present += 1
    for nested in cls_doc.nested_classes:
        n_pres, n_tot = _count_class_docs(nested)
        present += n_pres
        total += n_tot
    return present, total


def _extract_py_doc(path: Path) -> PyFileDoc:
    """Parsuje plik .py przez AST i wyciąga całą dokumentację bez wykonywania kodu."""
    try:
        source = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as err:
        return PyFileDoc(status="error", error_kind="read", error_message=str(err))

    line_count = len(source.splitlines())
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as err:
        return PyFileDoc(
            line_count=line_count,
            status="error",
            error_kind="syntax",
            error_message=err.msg,
            error_lineno=err.lineno,
            error_offset=err.offset,
        )
    except ValueError as err:
        return PyFileDoc(
            line_count=line_count,
            status="error",
            error_kind="parse",
            error_message=str(err),
        )

    module_doc = ast.get_docstring(tree, clean=True)
    classes: list[ClassDoc] = []
    functions: list[FunctionDoc] = []

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(_extract_class_doc(node))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_extract_func_doc(node))

    doc_total = 1
    doc_present = 1 if module_doc else 0

    for cls_doc in classes:
        c_pres, c_tot = _count_class_docs(cls_doc)
        doc_present += c_pres
        doc_total += c_tot

    for func_doc in functions:
        doc_total += 1
        if func_doc.docstring:
            doc_present += 1

    if doc_present == doc_total:
        status = "full"
    elif doc_present > 0:
        status = "partial"
    else:
        status = "none"

    return PyFileDoc(
        line_count=line_count,
        module_doc=module_doc,
        classes=classes,
        functions=functions,
        doc_present=doc_present,
        doc_total=doc_total,
        status=status,
    )


def _is_binary_file(path: Path) -> bool:
    """Sprawdza po rozszerzeniu i pierwszych bajtach, czy plik jest binarny."""
    if path.suffix.lower() in BINARY_EXTS:
        return True
    try:
        with path.open("rb") as fh:
            chunk = fh.read(2048)
        return b"\x00" in chunk
    except OSError:
        return True


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _scan_directory(
    directory: Path,
    in_cache_ancestor: bool = False,
) -> tuple[DirEntry, dict[str, DirEntry | FileEntry]]:
    """Rekurencyjnie skanuje strukturę katalogów i buduje mapę ścieżek."""
    rel = "." if directory == BASE_DIR else directory.relative_to(BASE_DIR).as_posix()
    is_cache = in_cache_ancestor or (directory.name == "__pycache__")
    entry = DirEntry(path=directory, rel_path=rel, name=directory.name, is_cache=is_cache)
    index: dict[str, DirEntry | FileEntry] = {str(directory): entry}

    try:
        children = sorted(
            directory.iterdir(),
            key=lambda p: (not _safe_is_dir(p), p.name.lower()),
        )
    except OSError:
        return entry, index

    for child in children:
        if child.is_symlink():
            continue
        if _safe_is_dir(child):
            sub_entry, sub_index = _scan_directory(child, in_cache_ancestor=is_cache)
            entry.subdirs.append(sub_entry)
            index.update(sub_index)

            entry.all_dirs += 1 + sub_entry.all_dirs
            entry.all_files += sub_entry.all_files
            entry.all_bytes += sub_entry.all_bytes

            entry.cache_dirs += (1 if sub_entry.is_cache else 0) + sub_entry.cache_dirs
            entry.cache_files += sub_entry.cache_files
            entry.cache_bytes += sub_entry.cache_bytes

            if not sub_entry.is_cache:
                entry.work_dirs += 1 + sub_entry.work_dirs
            entry.work_files += sub_entry.work_files
            entry.work_bytes += sub_entry.work_bytes

            entry.py_files += sub_entry.py_files
            entry.py_full += sub_entry.py_full
            entry.py_partial += sub_entry.py_partial
            entry.py_none += sub_entry.py_none
            entry.py_error += sub_entry.py_error
            entry.incomplete_py.extend(sub_entry.incomplete_py)
        elif _safe_is_file(child):
            try:
                stat = child.stat()
                size = stat.st_size
                mtime = stat.st_mtime
            except OSError:
                size = 0
                mtime = 0.0

            file_is_cache = is_cache or (child.suffix.lower() == ".pyc")
            is_py = (not file_is_cache) and (child.suffix.lower() == ".py")
            py_doc = _extract_py_doc(child) if is_py else None
            file_rel = child.relative_to(BASE_DIR).as_posix()

            f_entry = FileEntry(
                path=child,
                rel_path=file_rel,
                name=child.name,
                size=size,
                mtime=mtime,
                is_cache=file_is_cache,
                is_py=is_py,
                py_doc=py_doc,
            )
            entry.files.append(f_entry)
            index[str(child)] = f_entry

            entry.all_files += 1
            entry.all_bytes += size
            if file_is_cache:
                entry.cache_files += 1
                entry.cache_bytes += size
            else:
                entry.work_files += 1
                entry.work_bytes += size

            if py_doc is not None:
                entry.py_files += 1
                if py_doc.status == "full":
                    entry.py_full += 1
                elif py_doc.status == "partial":
                    entry.py_partial += 1
                    entry.incomplete_py.append(
                        (file_rel, "partial", py_doc.doc_present, py_doc.doc_total)
                    )
                elif py_doc.status == "none":
                    entry.py_none += 1
                    entry.incomplete_py.append(
                        (file_rel, "none", py_doc.doc_present, py_doc.doc_total)
                    )
                else:
                    entry.py_error += 1
                    entry.incomplete_py.append((file_rel, "error", 0, 0))

    return entry, index


def _center_window(
    win: tk.Tk | tk.Toplevel,
    parent: Optional[tk.Misc],
    width: int,
    height: int,
) -> None:
    """Ustawia rozmiar okna i centruje je względem okna nadrzędnego lub ekranu."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()

    if parent is not None and parent.winfo_ismapped():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        pos_x = px + (pw - width) // 2
        pos_y = py + (ph - height) // 2
    else:
        pos_x = (screen_w - width) // 2
        pos_y = (screen_h - height) // 2

    pos_x = max(0, min(pos_x, screen_w - width))
    pos_y = max(0, min(pos_y, screen_h - height))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _is_descendant(widget: Any, ancestor: Any) -> bool:
    """Sprawdza, czy wskazany widżet znajduje się wewnątrz kontenera."""
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


class _FlatButton:
    """Wieloplatformowy przycisk ciemnego motywu (spójny na Windows/Linux/macOS)."""

    def __init__(
        self,
        parent: Any,
        text: str,
        command: Callable[[], None],
        ui_font: str,
        primary: bool = False,
        width: int = 16,
        pady: int = 6,
    ) -> None:
        self._command = command
        self._hovered = False
        self._base_bg = PALETTE["accent_soft"] if primary else PALETTE["bg_btn"]
        self._hover_bg = "#254975" if primary else PALETTE["bg_btn_hover"]
        self._fg = PALETTE["accent"] if primary else PALETTE["text_primary"]
        self._border = PALETTE["accent"] if primary else PALETTE["border"]

        self.frame = tk.Frame(
            parent,
            bg=self._base_bg,
            highlightbackground=self._border,
            highlightthickness=1,
            cursor="hand2",
            takefocus=1,
        )
        self.label = tk.Label(
            self.frame,
            text=text,
            width=width,
            bg=self._base_bg,
            fg=self._fg,
            font=(ui_font, 9, "bold"),
            pady=pady,
            cursor="hand2",
        )
        self.label.pack(fill="both", expand=True)

        for widget in (self.frame, self.label):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<ButtonRelease-1>", self._on_release)

        self.frame.bind("<Return>", self._on_key)
        self.frame.bind("<space>", self._on_key)

    def _on_enter(self, _event: Any) -> None:
        self._hovered = True
        if self.frame.winfo_exists():
            self.frame.configure(bg=self._hover_bg)
            self.label.configure(bg=self._hover_bg)

    def _on_leave(self, event: Any) -> None:
        target = self.frame.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(target, self.frame):
            return
        self._hovered = False
        if self.frame.winfo_exists():
            self.frame.configure(bg=self._base_bg)
            self.label.configure(bg=self._base_bg)

    def _on_release(self, event: Any) -> None:
        target = self.frame.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(target, self.frame):
            self._command()

    def _on_key(self, _event: Any) -> str:
        self._command()
        return "break"

    def set_text(self, text: str) -> None:
        if self.label.winfo_exists():
            self.label.configure(text=text)

    def pack(self, **kwargs: Any) -> None:
        self.frame.pack(**kwargs)


class _LangSwitcher:
    """Tekstowy przełącznik języka PL / EN (bez emoji flag)."""

    def __init__(
        self,
        parent: Any,
        initial_lang: str,
        on_change: Callable[[str], None],
        ui_font: str,
    ) -> None:
        self._lang = initial_lang if initial_lang in ("pl", "en") else "pl"
        self._on_change = on_change
        self._buttons: dict[str, tk.Label] = {}

        self.frame = tk.Frame(
            parent,
            bg=PALETTE["bg_panel"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )

        for code, text in (("pl", "PL"), ("en", "EN")):
            lbl = tk.Label(
                self.frame,
                text=text,
                font=(ui_font, 8, "bold"),
                padx=9,
                pady=3,
                cursor="hand2",
            )
            lbl.pack(side="left")
            lbl.bind("<ButtonRelease-1>", lambda _e, c=code: self._select(c))
            lbl.bind("<Enter>", lambda _e, c=code: self._hover(c, True))
            lbl.bind("<Leave>", lambda _e, c=code: self._hover(c, False))
            self._buttons[code] = lbl

        self._apply_colors()

    def _apply_colors(self) -> None:
        for code, lbl in self._buttons.items():
            if not lbl.winfo_exists():
                continue
            if code == self._lang:
                lbl.configure(bg=PALETTE["accent_soft"], fg=PALETTE["accent"])
            else:
                lbl.configure(bg=PALETTE["bg_panel"], fg=PALETTE["text_muted"])

    def _hover(self, code: str, entered: bool) -> None:
        if code == self._lang:
            return
        lbl = self._buttons.get(code)
        if lbl is not None and lbl.winfo_exists():
            lbl.configure(
                bg=PALETTE["bg_btn_hover"] if entered else PALETTE["bg_panel"],
                fg=PALETTE["text_primary"] if entered else PALETTE["text_muted"],
            )

    def _select(self, code: str) -> None:
        if code == self._lang:
            return
        self._lang = code
        self._apply_colors()
        self._on_change(code)

    def pack(self, **kwargs: Any) -> None:
        self.frame.pack(**kwargs)


def _configure_styles(
    win: tk.Tk | tk.Toplevel,
    is_root: bool,
    ui_font: str,
) -> None:
    """Konfiguruje ciemny styl Treeview i pasków przewijania."""
    style = ttk.Style(win)
    if is_root:
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

    style.configure(
        "Saks.Treeview",
        background=PALETTE["bg_editor"],
        fieldbackground=PALETTE["bg_editor"],
        foreground=PALETTE["text_primary"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["bg_editor"],
        darkcolor=PALETTE["bg_editor"],
        rowheight=24,
        font=(ui_font, 9),
        relief="flat",
    )
    style.map(
        "Saks.Treeview",
        background=[("selected", PALETTE["accent_soft"])],
        foreground=[("selected", PALETTE["accent"])],
    )
    style.configure(
        "Saks.Treeview.Heading",
        background=PALETTE["bg_panel"],
        foreground=PALETTE["text_primary"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["bg_panel"],
        darkcolor=PALETTE["bg_panel"],
        font=(ui_font, 9, "bold"),
        relief="flat",
        padding=(6, 4),
    )
    style.map(
        "Saks.Treeview.Heading",
        background=[("active", PALETTE["bg_btn_hover"])],
    )
    style.configure(
        "Saks.Vertical.TScrollbar",
        background=PALETTE["bg_btn"],
        troughcolor=PALETTE["bg_editor"],
        bordercolor=PALETTE["border"],
        arrowcolor=PALETTE["text_muted"],
        darkcolor=PALETTE["bg_btn"],
        lightcolor=PALETTE["bg_btn"],
        relief="flat",
    )
    style.map(
        "Saks.Vertical.TScrollbar",
        background=[("active", PALETTE["bg_btn_hover"])],
    )


def _count_class_nodes(cls_doc: ClassDoc) -> tuple[int, int]:
    """Zwraca łączną liczbę (klas, metod) wraz z klasami zagnieżdżonymi."""
    cls_count = 1
    meth_count = len(cls_doc.methods)
    for nested in cls_doc.nested_classes:
        nc, nm = _count_class_nodes(nested)
        cls_count += nc
        meth_count += nm
    return cls_count, meth_count


def _append_class_segments(
    segments: list[tuple[str, Optional[str]]],
    cls_doc: ClassDoc,
    t: dict[str, str],
    level: int = 0,
) -> None:
    """Dopisuje pełną dokumentację klasy, metod i klas zagnieżdżonych."""
    indent = "    " * level
    doc_indent = indent + "    "

    for dec in cls_doc.decorators:
        segments.append((f"{indent}{dec}\n", "warn"))

    line_info = (
        f"L{cls_doc.lineno}"
        if cls_doc.lineno == cls_doc.end_lineno
        else f"L{cls_doc.lineno}–L{cls_doc.end_lineno}"
    )
    segments.append((f"{indent}{cls_doc.header}", "sig"))
    segments.append((f"   [{line_info}]\n", "muted"))

    if cls_doc.docstring:
        for line in cls_doc.docstring.splitlines():
            segments.append((f"{doc_indent}{line}\n", "doc"))
    else:
        segments.append((f"{doc_indent}{t['lbl_no_doc']}\n", "missing"))

    segments.append(("\n", None))

    for method in cls_doc.methods:
        _append_func_segments(segments, method, t, level=level + 1)

    for nested in cls_doc.nested_classes:
        _append_class_segments(segments, nested, t, level=level + 1)


def _append_func_segments(
    segments: list[tuple[str, Optional[str]]],
    func_doc: FunctionDoc,
    t: dict[str, str],
    level: int = 0,
) -> None:
    """Dopisuje pełną dokumentację pojedynczej funkcji lub metody."""
    indent = "    " * level
    doc_indent = indent + "    "

    for dec in func_doc.decorators:
        segments.append((f"{indent}{dec}\n", "warn"))

    line_info = (
        f"L{func_doc.lineno}"
        if func_doc.lineno == func_doc.end_lineno
        else f"L{func_doc.lineno}–L{func_doc.end_lineno}"
    )
    segments.append((f"{indent}{func_doc.signature}", "sig"))
    segments.append((f"   [{line_info}]\n", "muted"))

    if func_doc.docstring:
        for line in func_doc.docstring.splitlines():
            segments.append((f"{doc_indent}{line}\n", "doc"))
    else:
        segments.append((f"{doc_indent}{t['lbl_no_doc']}\n", "missing"))

    segments.append(("\n", None))


def _build_dir_segments(
    entry: DirEntry,
    t: dict[str, str],
) -> tuple[str, str, list[tuple[str, Optional[str]]]]:
    """Tworzy raport metadanych i audyt dokumentacji dla wybranego katalogu."""
    is_root = entry.path == BASE_DIR
    title = f"[D]  {entry.name}/"
    subtitle = (
        f"{t['root_label']}  •  {_format_size(entry.all_bytes)}"
        if is_root
        else f"{t['dir_label']}: {entry.rel_path}  •  {_format_size(entry.all_bytes)}"
    )

    seg: list[tuple[str, Optional[str]]] = []
    seg.append((f"=== {t['sec_meta']} ===\n", "heading"))
    seg.append((f"{t['lbl_path']}:  {entry.rel_path}\n", "muted"))
    seg.append((f"{t['lbl_full_path']}: {entry.path}\n\n", "muted"))

    seg.append((f"=== {t['sec_state_all']} ===\n", "heading"))
    seg.append(
        (
            f"{t['lbl_files_dirs']}:  {t['lbl_files_short']}: {entry.all_files}, "
            f"{t['lbl_dirs_short']}: {entry.all_dirs}\n",
            "doc",
        )
    )
    seg.append(
        (f"{t['lbl_size']}:    {_format_size(entry.all_bytes)} ({entry.all_bytes} B)\n\n", "doc")
    )

    seg.append((f"=== {t['sec_state_work']} ===\n", "heading"))
    seg.append(
        (
            f"{t['lbl_files_dirs']}:  {t['lbl_files_short']}: {entry.work_files}, "
            f"{t['lbl_dirs_short']}: {entry.work_dirs}\n",
            "doc",
        )
    )
    seg.append(
        (f"{t['lbl_size']}:    {_format_size(entry.work_bytes)} ({entry.work_bytes} B)\n", "doc")
    )
    seg.append(
        (
            f"{t['lbl_cache']}: __pycache__: {entry.cache_dirs}, "
            f"{t['lbl_files_short']}: {entry.cache_files} "
            f"({_format_size(entry.cache_bytes)})\n\n",
            "muted",
        )
    )

    seg.append((f"=== {t['sec_py_audit']} ===\n", "heading"))
    seg.append((f"{t['lbl_py_count']}: {entry.py_files}\n", "doc"))
    seg.append((f"  {t['lbl_py_full']}: {entry.py_full}\n", "ok"))
    seg.append((f"  {t['lbl_py_partial']}: {entry.py_partial}\n", "warn"))
    seg.append((f"  {t['lbl_py_none']}: {entry.py_none}\n", "missing"))
    seg.append((f"  {t['lbl_py_err']}: {entry.py_error}\n\n", "missing"))

    if entry.py_files > 0:
        seg.append((f"=== {t['sec_missing_docs']} ===\n", "heading"))
        if not entry.incomplete_py:
            seg.append((f"{t['lbl_all_documented']}\n\n", "ok"))
        else:
            for rel_path, status, pres, tot in sorted(entry.incomplete_py):
                badge = DOC_BADGES.get(status, "?")
                tag = "warn" if status == "partial" else "missing"
                ratio = f"({pres}/{tot})" if status != "error" else f"({t['status_error']})"
                seg.append((f"  {badge} {rel_path}  {ratio}\n", tag))
            seg.append(("\n", None))

    seg.append((f"=== {t['sec_direct_items']} ===\n", "heading"))
    if not entry.subdirs and not entry.files:
        seg.append((f"{t['lbl_empty_dir']}\n", "muted"))
    else:
        for sub in entry.subdirs:
            tag = "muted" if sub.is_cache else "doc"
            seg.append((f"  [D] {sub.name}/  ({_format_size(sub.all_bytes)})\n", tag))
        for f_entry in entry.files:
            if f_entry.is_cache:
                tag = "muted"
                suffix = ""
                prefix = "  "
            elif f_entry.py_doc is not None:
                badge = DOC_BADGES[f_entry.py_doc.status]
                tag = (
                    "ok"
                    if f_entry.py_doc.status == "full"
                    else "warn"
                    if f_entry.py_doc.status == "partial"
                    else "missing"
                )
                suffix = f"  [{badge} {f_entry.py_doc.doc_present}/{f_entry.py_doc.doc_total}]"
                prefix = "[PY]"
            else:
                tag = "doc"
                suffix = ""
                prefix = "[F]"
            seg.append((f"  {prefix} {f_entry.name}  ({_format_size(f_entry.size)}){suffix}\n", tag))

    return title, subtitle, seg


def _format_py_error(doc: PyFileDoc, t: dict[str, str]) -> str:
    if doc.error_kind == "syntax":
        return (
            f"{t['lbl_syntax_err']}: {doc.error_message} "
            f"({t['lbl_line']} {doc.error_lineno}, {t['lbl_col']} {doc.error_offset})"
        )
    if doc.error_kind == "read":
        return f"{t['lbl_read_error']}: {doc.error_message}"
    return str(doc.error_message or "")


def _build_file_segments(
    entry: FileEntry,
    t: dict[str, str],
) -> tuple[str, str, list[tuple[str, Optional[str]]]]:
    """Tworzy pełny widok dokumentacji pliku .py lub podgląd pozostałych plików."""
    if entry.is_py and entry.py_doc is not None:
        doc = entry.py_doc
        status_text = t.get(f"status_{doc.status}", doc.status)
        badge = DOC_BADGES.get(doc.status, "")
        title = f"[PY]  {entry.name}"
        subtitle = (
            f"{entry.rel_path}  •  {_format_size(entry.size)}  •  "
            f"{t['lbl_lines_short']}: {doc.line_count}  •  "
            f"{badge} {doc.doc_present}/{doc.doc_total} ({status_text})"
        )

        seg: list[tuple[str, Optional[str]]] = []
        seg.append((f"=== {t['sec_meta']} ===\n", "heading"))
        seg.append((f"{t['lbl_type']}:          {t['type_py']}\n", "muted"))
        seg.append((f"{t['lbl_path']}:      {entry.rel_path}\n", "muted"))
        seg.append((f"{t['lbl_size']}:          {_format_size(entry.size)} ({entry.size} B)\n", "muted"))
        seg.append((f"{t['lbl_lines']}:     {doc.line_count}\n", "muted"))
        seg.append((f"{t['lbl_modified']}:      {_format_mtime(entry.mtime)}\n", "muted"))

        if doc.status == "error":
            seg.append((f"{t['lbl_doc_status']}:     ! {t['status_error']}\n\n", "missing"))
            seg.append((f"=== {t['sec_error']} ===\n", "heading"))
            seg.append((f"{_format_py_error(doc, t)}\n", "missing"))
            return title, subtitle, seg

        status_tag = (
            "ok"
            if doc.status == "full"
            else "warn"
            if doc.status == "partial"
            else "missing"
        )
        cls_total = 0
        meth_total = 0
        for cls_doc in doc.classes:
            nc, nm = _count_class_nodes(cls_doc)
            cls_total += nc
            meth_total += nm

        seg.append(
            (
                f"{t['lbl_doc_status']}:     {badge} {doc.doc_present}/{doc.doc_total} ({status_text})\n",
                status_tag,
            )
        )
        seg.append(
            (
                f"{t['lbl_classes_funcs']}:   {t['lbl_classes_short']}: {cls_total}, "
                f"{t['lbl_methods_short']}: {meth_total}, "
                f"{t['lbl_funcs_short']}: {len(doc.functions)}\n\n",
                "muted",
            )
        )

        seg.append((f"=== {t['sec_module_doc']} ===\n", "heading"))
        if doc.module_doc:
            seg.append((f"{doc.module_doc}\n\n", "doc"))
        else:
            seg.append((f"{t['lbl_no_module_doc']}\n\n", "missing"))

        if doc.classes:
            seg.append((f"=== {t['sec_classes']} ===\n", "heading"))
            for cls_doc in doc.classes:
                _append_class_segments(seg, cls_doc, t, level=0)

        if doc.functions:
            seg.append((f"=== {t['sec_functions']} ===\n", "heading"))
            for func_doc in doc.functions:
                _append_func_segments(seg, func_doc, t, level=0)

        if not doc.classes and not doc.functions:
            seg.append((f"{t['lbl_no_defs']}\n", "muted"))

        return title, subtitle, seg

    is_bin = _is_binary_file(entry.path)
    if entry.is_cache:
        file_type = t["type_cache"]
    elif is_bin:
        file_type = t["type_bin"]
    else:
        file_type = t["type_text"]

    title = f"[F]  {entry.name}"
    subtitle = f"{entry.rel_path}  •  {_format_size(entry.size)}  •  {file_type}"

    seg = []
    seg.append((f"=== {t['sec_meta']} ===\n", "heading"))
    seg.append((f"{t['lbl_type']}:          {file_type}\n", "muted"))
    seg.append((f"{t['lbl_path']}:      {entry.rel_path}\n", "muted"))
    seg.append((f"{t['lbl_size']}:          {_format_size(entry.size)} ({entry.size} B)\n", "muted"))
    seg.append((f"{t['lbl_modified']}:      {_format_mtime(entry.mtime)}\n\n", "muted"))

    if is_bin:
        seg.append((f"{t['lbl_binary']}\n", "muted"))
        return title, subtitle, seg

    seg.append((f"=== {t['sec_content']} ===\n", "heading"))
    try:
        with entry.path.open("rb") as fh:
            raw = fh.read(MAX_PREVIEW_BYTES)
        text = raw.decode("utf-8-sig", errors="replace")
        if not text:
            seg.append((f"{t['lbl_empty_file']}\n", "muted"))
        else:
            seg.append((text, "doc"))
            if entry.size > MAX_PREVIEW_BYTES:
                note = t["lbl_truncated"].format(
                    limit=_format_size(MAX_PREVIEW_BYTES),
                    size=_format_size(entry.size),
                )
                seg.append((note, "warn"))
    except OSError as err:
        seg.append((f"{t['lbl_read_error']}:\n{err}\n", "missing"))

    return title, subtitle, seg


def _open_explorer(parent: Optional[tk.Misc], lang: str) -> None:
    """Buduje i wyświetla okno przeglądarki struktury oraz dokumentacji SAKS Beta."""
    initial_lang = _normalize_lang(lang) or "pl"
    ui_font, mono_font = _select_fonts()
    is_root = parent is None

    win: tk.Tk | tk.Toplevel = tk.Tk() if is_root else tk.Toplevel(parent)
    win.configure(bg=PALETTE["bg_main"])
    win.resizable(True, True)
    win.minsize(MIN_WIDTH, MIN_HEIGHT)
    if not is_root and parent is not None:
        win.transient(parent)
    _center_window(win, parent, WINDOW_WIDTH, WINDOW_HEIGHT)
    win.bind("<Escape>", lambda _e: win.destroy())

    _configure_styles(win, is_root=is_root, ui_font=ui_font)

    state: dict[str, Any] = {
        "lang": initial_lang,
        "root_entry": None,
        "index": {},
        "all_expanded": False,
        "current_doc_text": "",
        "visible_files": 0,
        "visible_dirs": 0,
    }

    def tr() -> dict[str, str]:
        return UI_TEXTS[state["lang"]]

    search_var = tk.StringVar()
    show_cache_var = tk.BooleanVar(value=False)
    only_py_var = tk.BooleanVar(value=False)
    status_var = tk.StringVar()
    preview_title_var = tk.StringVar()
    preview_sub_var = tk.StringVar()

    container = tk.Frame(win, bg=PALETTE["bg_main"], padx=16, pady=14)
    container.pack(fill="both", expand=True)

    # Nagłówek okna z przełącznikiem języka PL | EN
    top_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    top_bar.pack(fill="x")

    title_lbl = tk.Label(
        top_bar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=(ui_font, 12, "bold"),
        anchor="w",
    )
    title_lbl.pack(side="left")

    badge_lbl = tk.Label(
        top_bar,
        text="",
        bg=PALETTE["bg_panel"],
        fg=PALETTE["accent"],
        font=(ui_font, 9, "bold"),
        padx=10,
        pady=3,
    )
    badge_lbl.pack(side="right")

    tk.Frame(container, bg=PALETTE["accent"], height=2).pack(fill="x", pady=(8, 10))

    # Pasek filtrów
    toolbar = tk.Frame(container, bg=PALETTE["bg_main"])
    toolbar.pack(fill="x", pady=(0, 10))

    search_lbl = tk.Label(
        toolbar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_muted"],
        font=(ui_font, 9),
    )
    search_lbl.pack(side="left", padx=(0, 6))

    search_entry = tk.Entry(
        toolbar,
        textvariable=search_var,
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        relief="flat",
        bd=0,
        highlightbackground=PALETTE["border"],
        highlightcolor=PALETTE["accent"],
        highlightthickness=1,
        font=(ui_font, 9),
        width=24,
    )
    search_entry.pack(side="left", ipady=3)

    clear_btn = _FlatButton(
        toolbar,
        tr()["clear_btn"],
        lambda: search_var.set(""),
        ui_font,
        width=3,
        pady=2,
    )
    clear_btn.pack(side="left", padx=(4, 14))

    chk_common = {
        "bg": PALETTE["bg_main"],
        "fg": PALETTE["text_secondary"],
        "activebackground": PALETTE["bg_main"],
        "activeforeground": PALETTE["accent"],
        "selectcolor": PALETTE["bg_editor"],
        "font": (ui_font, 9),
        "cursor": "hand2",
        "highlightthickness": 0,
        "bd": 0,
    }
    show_cache_chk = tk.Checkbutton(toolbar, text="", variable=show_cache_var, **chk_common)
    show_cache_chk.pack(side="left", padx=(0, 12))

    only_py_chk = tk.Checkbutton(toolbar, text="", variable=only_py_var, **chk_common)
    only_py_chk.pack(side="left")

    legend_lbl = tk.Label(
        toolbar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_muted"],
        font=(mono_font, 8),
    )
    legend_lbl.pack(side="right")

    # Dolny pasek
    bottom_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom_bar.pack(side="bottom", fill="x", pady=(10, 0))

    tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_muted"],
        font=(ui_font, 8),
        anchor="w",
    ).pack(side="left", fill="x", expand=True)

    btn_row = tk.Frame(bottom_bar, bg=PALETTE["bg_main"])
    btn_row.pack(side="right")

    # Dzielony panel główny
    paned = tk.PanedWindow(
        container,
        orient="horizontal",
        bg=PALETTE["border"],
        sashwidth=6,
        bd=0,
        relief="flat",
        opaqueresize=True,
    )
    paned.pack(fill="both", expand=True)

    # Lewy panel — drzewo plików
    left_frame = tk.Frame(
        paned,
        bg=PALETTE["bg_editor"],
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    tree_scroll = ttk.Scrollbar(
        left_frame,
        orient="vertical",
        style="Saks.Vertical.TScrollbar",
    )
    tree_scroll.pack(side="right", fill="y")

    tree = ttk.Treeview(
        left_frame,
        columns=("size", "doc"),
        show="tree headings",
        selectmode="browse",
        style="Saks.Treeview",
        yscrollcommand=tree_scroll.set,
    )
    tree.column("#0", width=275, minwidth=170, stretch=True)
    tree.column("size", width=86, minwidth=72, stretch=False, anchor="e")
    tree.column("doc", width=50, minwidth=44, stretch=False, anchor="center")
    tree.pack(side="left", fill="both", expand=True)
    tree_scroll.configure(command=tree.yview)

    tree.tag_configure("dir", foreground=PALETTE["text_primary"])
    tree.tag_configure("dir_cache", foreground=PALETTE["text_muted"])
    tree.tag_configure("py_full", foreground=PALETTE["ok"])
    tree.tag_configure("py_partial", foreground=PALETTE["warn"])
    tree.tag_configure("py_none", foreground=PALETTE["danger"])
    tree.tag_configure("py_error", foreground=PALETTE["danger"])
    tree.tag_configure("file", foreground=PALETTE["text_secondary"])
    tree.tag_configure("file_cache", foreground=PALETTE["text_muted"])
    tree.tag_configure("empty", foreground=PALETTE["text_muted"])

    paned.add(left_frame, width=425, minsize=290)

    # Prawy panel — podgląd dokumentacji
    right_frame = tk.Frame(
        paned,
        bg=PALETTE["bg_editor"],
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )

    preview_header = tk.Frame(right_frame, bg=PALETTE["bg_panel"], padx=12, pady=8)
    preview_header.pack(fill="x")

    tk.Label(
        preview_header,
        textvariable=preview_title_var,
        bg=PALETTE["bg_panel"],
        fg=PALETTE["text_primary"],
        font=(ui_font, 10, "bold"),
        anchor="w",
    ).pack(fill="x")

    tk.Label(
        preview_header,
        textvariable=preview_sub_var,
        bg=PALETTE["bg_panel"],
        fg=PALETTE["text_muted"],
        font=(mono_font, 8),
        anchor="w",
    ).pack(fill="x", pady=(2, 0))

    tk.Frame(right_frame, bg=PALETTE["border"], height=1).pack(fill="x")

    doc_wrap = tk.Frame(right_frame, bg=PALETTE["bg_editor"])
    doc_wrap.pack(fill="both", expand=True)

    doc_scroll = ttk.Scrollbar(
        doc_wrap,
        orient="vertical",
        style="Saks.Vertical.TScrollbar",
    )
    doc_scroll.pack(side="right", fill="y")

    doc_text = tk.Text(
        doc_wrap,
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        font=(mono_font, 9),
        wrap="word",
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=12,
        pady=10,
        yscrollcommand=doc_scroll.set,
    )
    doc_text.pack(side="left", fill="both", expand=True)
    doc_scroll.configure(command=doc_text.yview)

    doc_text.tag_configure("heading", foreground=PALETTE["accent"], font=(mono_font, 9, "bold"))
    doc_text.tag_configure("sig", foreground="#7dd3fc", font=(mono_font, 9, "bold"))
    doc_text.tag_configure("doc", foreground=PALETTE["text_primary"])
    doc_text.tag_configure("muted", foreground=PALETTE["text_muted"])
    doc_text.tag_configure("ok", foreground=PALETTE["ok"])
    doc_text.tag_configure("warn", foreground=PALETTE["warn"])
    doc_text.tag_configure("missing", foreground=PALETTE["danger"])
    doc_text.configure(state="disabled")

    paned.add(right_frame, minsize=360)

    def set_doc_view(
        title: str,
        subtitle: str,
        segments: list[tuple[str, Optional[str]]],
        preserve_scroll: bool = False,
    ) -> None:
        y_first = doc_text.yview()[0] if preserve_scroll else 0.0
        preview_title_var.set(title)
        preview_sub_var.set(subtitle)
        doc_text.configure(state="normal")
        doc_text.delete("1.0", "end")
        plain_parts: list[str] = []
        for chunk, tag in segments:
            plain_parts.append(chunk)
            if tag:
                doc_text.insert("end", chunk, tag)
            else:
                doc_text.insert("end", chunk)
        doc_text.yview_moveto(y_first)
        doc_text.configure(state="disabled")
        state["current_doc_text"] = "".join(plain_parts).strip()

    def update_status() -> None:
        t = tr()
        selected = tree.selection()
        index: dict[str, DirEntry | FileEntry] = state["index"]
        if selected and selected[0] in index:
            sel_label = index[selected[0]].rel_path
        else:
            sel_label = "—"
        status_var.set(
            t["status_fmt"].format(
                files=state["visible_files"],
                dirs=state["visible_dirs"],
                selected=sel_label,
            )
        )

    def show_selected(_event: Any = None, preserve_scroll: bool = False) -> None:
        t = tr()
        selection = tree.selection()
        if not selection:
            update_status()
            return
        iid = selection[0]
        if iid == "__empty__":
            set_doc_view(t["title"], "", [(f"{t['no_match']}\n", "muted")])
            update_status()
            return
        item = state["index"].get(iid)
        if item is None:
            return
        if isinstance(item, DirEntry):
            title, sub, segs = _build_dir_segments(item, t)
        else:
            title, sub, segs = _build_file_segments(item, t)
        set_doc_view(title, sub, segs, preserve_scroll=preserve_scroll)
        update_status()

    def filter_node(
        entry: DirEntry,
        query: str,
        show_cache: bool,
        only_py: bool,
    ) -> tuple[bool, list[DirEntry], list[FileEntry]]:
        if entry.is_cache and not show_cache:
            return False, [], []

        dir_matches = bool(query) and (
            query in entry.name.lower() or query in entry.rel_path.lower()
        )
        matched_subdirs: list[DirEntry] = []
        matched_files: list[FileEntry] = []

        for sub in entry.subdirs:
            include_sub, _, _ = filter_node(sub, query, show_cache, only_py)
            if include_sub:
                matched_subdirs.append(sub)

        for f_entry in entry.files:
            if f_entry.is_cache and not show_cache:
                continue
            if only_py and not f_entry.is_py:
                continue
            if query and not (
                query in f_entry.name.lower() or query in f_entry.rel_path.lower()
            ):
                continue
            matched_files.append(f_entry)

        if query:
            if matched_subdirs or matched_files:
                return True, matched_subdirs, matched_files
            if dir_matches and not only_py:
                return True, [], []
            return False, [], []

        if only_py:
            return bool(matched_subdirs or matched_files), matched_subdirs, matched_files

        return True, matched_subdirs, matched_files

    def insert_dir_recursive(
        parent_iid: str,
        entry: DirEntry,
        query: str,
        show_cache: bool,
        only_py: bool,
        auto_expand: bool,
    ) -> tuple[int, int]:
        _, subdirs, files = filter_node(entry, query, show_cache, only_py)
        is_root_dir = entry.path == BASE_DIR
        size_val = entry.all_bytes if show_cache else entry.work_bytes
        label = f"[D] {entry.name}/"
        tag = "dir_cache" if entry.is_cache else "dir"
        iid = str(entry.path)
        tree.insert(
            parent_iid,
            "end",
            iid=iid,
            text=label,
            values=(_format_size(size_val), ""),
            open=(is_root_dir or auto_expand),
            tags=(tag,),
        )

        count_dirs = 0 if is_root_dir else 1
        count_files = 0

        for sub in subdirs:
            sd, sf = insert_dir_recursive(
                iid, sub, query, show_cache, only_py, auto_expand
            )
            count_dirs += sd
            count_files += sf

        for f_entry in files:
            count_files += 1
            if f_entry.is_cache:
                f_label = f"    {f_entry.name}"
                f_doc = ""
                f_tag = "file_cache"
            elif f_entry.py_doc is not None:
                f_label = f"[PY] {f_entry.name}"
                f_doc = DOC_BADGES.get(f_entry.py_doc.status, "")
                f_tag = f"py_{f_entry.py_doc.status}"
            else:
                f_label = f"[F] {f_entry.name}"
                f_doc = ""
                f_tag = "file"

            tree.insert(
                iid,
                "end",
                iid=str(f_entry.path),
                text=f_label,
                values=(_format_size(f_entry.size), f_doc),
                tags=(f_tag,),
            )

        return count_dirs, count_files

    def populate_tree() -> None:
        t = tr()
        root_entry: Optional[DirEntry] = state["root_entry"]
        if root_entry is None:
            return

        prev_selection = tree.selection()
        prev_iid = prev_selection[0] if prev_selection else str(BASE_DIR)

        tree.delete(*tree.get_children())
        query = search_var.get().strip().lower()
        show_cache = show_cache_var.get()
        only_py = only_py_var.get()
        auto_expand = bool(query or only_py or state["all_expanded"])

        include_root, _, _ = filter_node(root_entry, query, show_cache, only_py)
        if not include_root:
            state["visible_dirs"] = 0
            state["visible_files"] = 0
            tree.insert("", "end", iid="__empty__", text=t["no_match"], tags=("empty",))
            set_doc_view(t["title"], "", [(f"{t['no_match']}\n", "muted")])
            update_status()
            return

        vis_dirs, vis_files = insert_dir_recursive(
            "", root_entry, query, show_cache, only_py, auto_expand
        )
        state["visible_dirs"] = vis_dirs
        state["visible_files"] = vis_files

        target_iid = prev_iid if tree.exists(prev_iid) else str(BASE_DIR)
        tree.selection_set(target_iid)
        tree.focus(target_iid)
        tree.see(target_iid)
        show_selected()

    def refresh_scan() -> None:
        root_entry, index = _scan_directory(BASE_DIR)
        state["root_entry"] = root_entry
        state["index"] = index
        populate_tree()

    def toggle_expand() -> None:
        t = tr()
        expanded = not bool(state["all_expanded"])
        state["all_expanded"] = expanded

        def set_open_recursive(iid: str, is_root_node: bool = False) -> None:
            if not tree.exists(iid) or iid == "__empty__":
                return
            children = tree.get_children(iid)
            if children:
                tree.item(iid, open=(True if is_root_node else expanded))
                for child in children:
                    set_open_recursive(child, is_root_node=False)

        for top in tree.get_children(""):
            set_open_recursive(top, is_root_node=True)

        expand_btn.set_text(t["btn_collapse"] if expanded else t["btn_expand"])

    def copy_tree() -> None:
        t = tr()
        lines: list[str] = []
        index: dict[str, DirEntry | FileEntry] = state["index"]

        def walk_iid(
            iid: str,
            prefix: str = "",
            is_last: bool = True,
            is_root_node: bool = False,
        ) -> None:
            if iid == "__empty__":
                return
            item = index.get(iid)
            if item is None:
                return
            if isinstance(item, DirEntry):
                show_cache = show_cache_var.get()
                sz = _format_size(item.all_bytes if show_cache else item.work_bytes)
                node_txt = (
                    f"{item.name}/  ({t['lbl_files_short']}: {state['visible_files']}, "
                    f"{t['lbl_dirs_short']}: {state['visible_dirs']}, {sz})"
                    if is_root_node
                    else f"{item.name}/"
                )
            else:
                if item.py_doc is not None:
                    badge = DOC_BADGES.get(item.py_doc.status, "")
                    node_txt = (
                        f"{item.name}  ({_format_size(item.size)})  "
                        f"[{badge} {item.py_doc.doc_present}/{item.py_doc.doc_total}]"
                    )
                else:
                    node_txt = f"{item.name}  ({_format_size(item.size)})"

            if is_root_node:
                lines.append(node_txt)
                child_prefix = ""
            else:
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}{node_txt}")
                child_prefix = prefix + ("    " if is_last else "│   ")

            children = tree.get_children(iid)
            for idx, child_iid in enumerate(children):
                walk_iid(child_iid, child_prefix, idx == len(children) - 1, False)

        for top in tree.get_children(""):
            walk_iid(top, is_root_node=True)

        output = "\n".join(lines).strip()
        if not output:
            messagebox.showinfo("SAKS Beta", t["copy_empty"], parent=win)
            return
        win.clipboard_clear()
        win.clipboard_append(output)
        win.update()
        messagebox.showinfo("SAKS Beta", t["copy_tree_ok"], parent=win)

    def copy_preview() -> None:
        t = tr()
        header = f"{preview_title_var.get()}\n{preview_sub_var.get()}\n"
        body = str(state["current_doc_text"])
        full_text = f"{header}\n{body}".strip() if body else ""
        if not full_text:
            messagebox.showinfo("SAKS Beta", t["copy_empty"], parent=win)
            return
        win.clipboard_clear()
        win.clipboard_append(full_text)
        win.update()
        messagebox.showinfo("SAKS Beta", t["copy_doc_ok"], parent=win)

    refresh_btn = _FlatButton(btn_row, "", refresh_scan, ui_font, width=12)
    refresh_btn.pack(side="left", padx=(0, 6))
    expand_btn = _FlatButton(btn_row, "", toggle_expand, ui_font, width=16)
    expand_btn.pack(side="left", padx=(0, 6))
    copy_tree_btn = _FlatButton(btn_row, "", copy_tree, ui_font, width=14)
    copy_tree_btn.pack(side="left", padx=(0, 6))
    copy_doc_btn = _FlatButton(btn_row, "", copy_preview, ui_font, width=14)
    copy_doc_btn.pack(side="left", padx=(0, 6))
    close_btn = _FlatButton(btn_row, "", win.destroy, ui_font, primary=True, width=12)
    close_btn.pack(side="left")

    def apply_language(new_lang: str, refresh_view: bool = True) -> None:
        state["lang"] = new_lang
        t = tr()
        win.title(t["title"])
        title_lbl.configure(text=t["title"])
        badge_lbl.configure(text=t["badge"])
        search_lbl.configure(text=t["search_label"])
        show_cache_chk.configure(text=t["show_cache"])
        only_py_chk.configure(text=t["only_py"])
        legend_lbl.configure(text=t["legend"])
        tree.heading("#0", text=t["col_name"], anchor="w")
        tree.heading("size", text=t["col_size"], anchor="e")
        tree.heading("doc", text=t["col_doc"], anchor="center")
        refresh_btn.set_text(t["btn_refresh"])
        expand_btn.set_text(t["btn_collapse"] if state["all_expanded"] else t["btn_expand"])
        copy_tree_btn.set_text(t["btn_copy_tree"])
        copy_doc_btn.set_text(t["btn_copy_doc"])
        close_btn.set_text(t["btn_close"])

        if refresh_view:
            if tree.exists("__empty__"):
                tree.item("__empty__", text=t["no_match"])
                set_doc_view(t["title"], "", [(f"{t['no_match']}\n", "muted")])
                update_status()
            else:
                show_selected(preserve_scroll=True)

    lang_switcher = _LangSwitcher(
        top_bar,
        initial_lang=initial_lang,
        on_change=lambda code: apply_language(code, refresh_view=True),
        ui_font=ui_font,
    )
    lang_switcher.pack(side="right", padx=(0, 8))

    # Zdarzenia i skróty klawiaturowe
    tree.bind("<<TreeviewSelect>>", lambda e: show_selected(e, preserve_scroll=False))
    search_var.trace_add("write", lambda *_args: populate_tree())
    show_cache_var.trace_add("write", lambda *_args: populate_tree())
    only_py_var.trace_add("write", lambda *_args: populate_tree())
    win.bind("<F5>", lambda _e: refresh_scan())
    win.bind("<Control-f>", lambda _e: (search_entry.focus_set(), search_entry.select_range(0, "end")))
    if sys.platform == "darwin":
        win.bind("<Command-f>", lambda _e: (search_entry.focus_set(), search_entry.select_range(0, "end")))

    # Niezależny scroll kółkiem myszy pod kursorem (Windows / macOS / Linux)
    def route_scroll(units: int, event: Any) -> Optional[str]:
        target = win.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(target, tree):
            tree.yview_scroll(units, "units")
            return "break"
        if _is_descendant(target, doc_text):
            doc_text.yview_scroll(units, "units")
            return "break"
        return None

    def on_mousewheel(event: Any) -> Optional[str]:
        if sys.platform == "darwin":
            units = int(-event.delta)
        else:
            units = int(-event.delta / 120)
            if units == 0:
                units = -1 if event.delta > 0 else 1
        return route_scroll(units, event)

    win.bind("<MouseWheel>", on_mousewheel)
    win.bind("<Button-4>", lambda e: route_scroll(-1, e))
    win.bind("<Button-5>", lambda e: route_scroll(1, e))

    apply_language(initial_lang, refresh_view=False)
    refresh_scan()

    if is_root:
        win.mainloop()


def open_structure_pl(parent: tk.Misc) -> None:
    """Otwiera okno struktury i dokumentacji dla wersji polskiej."""
    _open_explorer(parent=parent, lang="pl")


def open_structure_en(parent: tk.Misc) -> None:
    """Opens the structure and documentation explorer for the English version."""
    _open_explorer(parent=parent, lang="en")


if __name__ == "__main__":
    _open_explorer(parent=None, lang=_resolve_lang(sys.argv[1:]))