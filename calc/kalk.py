#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Rozbudowany kalkulator naukowy z pamięcią współdzieloną / Scientific Calculator (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ast
from datetime import datetime
import json
import math
import operator
import os
from pathlib import Path
import re
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog
import webbrowser

CALC_DIR = Path(__file__).resolve().parent
BASE_DIR = CALC_DIR.parent
DATA_CALC_DIR = BASE_DIR / "data" / "calc"
MEMORY_FILE = DATA_CALC_DIR / "calc_memory.json"

ONLINE_CALC_URL_PL = "https://kajotte-studio.com/index_kalk_pl.html"
ONLINE_CALC_URL_EN = "https://kajotte-studio.com/index_kalk_en.html"

MEMORY_SLOTS = ("M1", "M2", "M3", "M4")
MAX_HISTORY_ITEMS = 100

PHI = (1.0 + math.sqrt(5.0)) / 2.0


def _detect_initial_lang() -> str:
    """Ustala język startowy z argumentu --lang lub zmiennej środowiskowej SAKS_LANG."""
    for idx, arg in enumerate(sys.argv[1:], start=1):
        lowered = arg.strip().lower()
        if lowered in ("--lang=en", "-en", "en"):
            return "en"
        if lowered in ("--lang=pl", "-pl", "pl"):
            return "pl"
        if lowered == "--lang" and idx + 1 < len(sys.argv):
            nxt = sys.argv[idx + 1].strip().lower()
            if nxt.startswith("en"):
                return "en"
            if nxt.startswith("pl"):
                return "pl"

    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


# ==============================================================================
# PUBLICZNE API PAMIĘCI WSPÓŁDZIELONEJ DLA INNYCH MODUŁÓW SAKS BETA
# Przykład użycia w innym module:
#   from calc.kalk import get_last_result, get_memory_slot, set_memory_slot, load_calc_memory
# ==============================================================================
def get_memory_file_path() -> Path:
    """Zwraca ścieżkę do współdzielonego pliku pamięci kalkulatora (JSON)."""
    return MEMORY_FILE


def _default_memory_payload() -> dict:
    """Tworzy domyślną strukturę pamięci kalkulatora."""
    return {
        "schema_version": 1,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "last_expression": "",
        "last_result": 0,
        "settings": {
            "angle_mode": "DEG",
        },
        "slots": {
            slot: {"value": 0, "note": "", "updated_at": ""}
            for slot in MEMORY_SLOTS
        },
        "history": [],
    }


def load_calc_memory() -> dict:
    """Wczytuje pamięć kalkulatora z dysku (bezpiecznie uzupełniając brakujące pola)."""
    default_data = _default_memory_payload()
    if not MEMORY_FILE.is_file():
        return default_data

    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            return default_data

        default_data["updated_at"] = loaded.get("updated_at", default_data["updated_at"])
        default_data["last_expression"] = str(loaded.get("last_expression", ""))
        default_data["last_result"] = loaded.get("last_result", 0)

        if isinstance(loaded.get("settings"), dict):
            angle = loaded["settings"].get("angle_mode")
            if angle in ("DEG", "RAD"):
                default_data["settings"]["angle_mode"] = angle

        loaded_slots = loaded.get("slots")
        if isinstance(loaded_slots, dict):
            for slot in MEMORY_SLOTS:
                entry = loaded_slots.get(slot)
                if isinstance(entry, dict):
                    default_data["slots"][slot] = {
                        "value": entry.get("value", 0),
                        "note": str(entry.get("note", "")),
                        "updated_at": str(entry.get("updated_at", "")),
                    }
                elif isinstance(entry, (int, float)):
                    default_data["slots"][slot]["value"] = entry

        if isinstance(loaded.get("history"), list):
            default_data["history"] = loaded["history"][:MAX_HISTORY_ITEMS]

        return default_data
    except (OSError, json.JSONDecodeError, ValueError):
        return default_data


def save_calc_memory(data: dict) -> bool:
    """Zapisuje pamięć kalkulatora atomowo do pliku data/calc/calc_memory.json."""
    try:
        DATA_CALC_DIR.mkdir(parents=True, exist_ok=True)
        data["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        tmp_file = MEMORY_FILE.with_suffix(".json.tmp")
        with tmp_file.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        tmp_file.replace(MEMORY_FILE)
        return True
    except OSError:
        return False


def get_last_result(default: float | int = 0) -> float | int:
    """Pobiera ostatni obliczony wynik z kalkulatora."""
    data = load_calc_memory()
    val = data.get("last_result", default)
    return val if isinstance(val, (int, float)) else default


def get_memory_slot(slot: str = "M1", default: float | int = 0) -> float | int:
    """Pobiera wartość zapisaną w wybranym banku pamięci (M1–M4)."""
    key = slot.upper()
    data = load_calc_memory()
    slot_data = data.get("slots", {}).get(key, {})
    val = slot_data.get("value", default)
    return val if isinstance(val, (int, float)) else default


def set_memory_slot(
    slot: str, value: float | int, note: str | None = None
) -> dict:
    """Zapisuje wartość (i opcjonalną etykietę) do banku pamięci M1–M4."""
    key = slot.upper()
    if key not in MEMORY_SLOTS:
        raise ValueError(f"Nieznany bank pamięci: {slot}")

    data = load_calc_memory()
    current_note = data["slots"][key].get("note", "")
    data["slots"][key] = {
        "value": value,
        "note": current_note if note is None else str(note),
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    save_calc_memory(data)
    return data


def append_calc_history(
    expression: str,
    result: float | int,
    angle_mode: str = "DEG",
) -> dict:
    """Dopisuje obliczenie do historii i aktualizuje last_result w pamięci współdzielonej."""
    data = load_calc_memory()
    data["last_expression"] = expression
    data["last_result"] = result
    data["settings"]["angle_mode"] = angle_mode

    record = {
        "timestamp": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        "expression": expression,
        "result": result,
        "angle_mode": angle_mode,
    }
    history = data.get("history", [])
    history.insert(0, record)
    data["history"] = history[:MAX_HISTORY_ITEMS]
    save_calc_memory(data)
    return data


# ==============================================================================
# BEZPIECZNY PARSER WYRAŻEŃ MATEMATYCZNYCH (AST)
# ==============================================================================
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_factorial(n: float | int) -> int:
    if isinstance(n, float):
        if not n.is_integer():
            raise ValueError("Silnia wymaga liczby całkowitej / Factorial requires an integer")
        n = int(n)
    if n < 0:
        raise ValueError("Silnia z liczby ujemnej nie istnieje / Negative factorial")
    if n > 170:
        raise ValueError("Zbyt duża wartość dla silni (maks. 170) / Factorial overflow (>170)")
    return math.factorial(n)


def _safe_cbrt(x: float | int) -> float:
    return math.copysign(abs(float(x)) ** (1.0 / 3.0), float(x))


def _preprocess_expression(raw: str) -> str:
    """Przygotowuje zapis matematyczny użytkownika do parsowania przez AST."""
    expr = raw.strip()
    expr = expr.replace(",", ".")
    expr = expr.replace("×", "*").replace("÷", "/").replace("−", "-")
    expr = expr.replace("^", "**")
    expr = expr.replace("π", "pi").replace("φ", "phi")
    expr = expr.replace("√(", "sqrt(")

    # Zamiana zapisu z sufiksem silni np. 5! lub (2+3)! na fact(...)
    expr = re.sub(r"(\d+(?:\.\d+)?)!", r"fact(\1)", expr)
    expr = re.sub(r"(\([^()]*\))!", r"fact\1", expr)

    # Mnożenie niejawne: 2pi -> 2*pi, 3(4+5) -> 3*(4+5), )2 -> )*2, )( -> )*(
    expr = re.sub(r"(\d)\s*(?=[a-zA-Z(])", r"\1*", expr)
    expr = re.sub(r"\)\s*(?=[0-9a-zA-Z(])", r")*", expr)
    return expr


def evaluate_math_expression(
    raw_expr: str,
    angle_mode: str = "DEG",
    ans_value: float | int = 0,
    slots: dict[str, float | int] | None = None,
) -> float | int:
    """Bezpiecznie oblicza wyrażenie matematyczne bez użycia eval()."""
    prepared = _preprocess_expression(raw_expr)
    if not prepared:
        raise ValueError("Puste wyrażenie / Empty expression")

    use_deg = angle_mode.upper() == "DEG"

    def _trig_in(x: float | int) -> float:
        return math.radians(float(x)) if use_deg else float(x)

    def _trig_out(rad: float) -> float:
        return math.degrees(rad) if use_deg else rad

    allowed_funcs = {
        "sin": lambda x: math.sin(_trig_in(x)),
        "cos": lambda x: math.cos(_trig_in(x)),
        "tan": lambda x: math.tan(_trig_in(x)),
        "asin": lambda x: _trig_out(math.asin(float(x))),
        "acos": lambda x: _trig_out(math.acos(float(x))),
        "atan": lambda x: _trig_out(math.atan(float(x))),
        "sinh": lambda x: math.sinh(float(x)),
        "cosh": lambda x: math.cosh(float(x)),
        "tanh": lambda x: math.tanh(float(x)),
        "sqrt": lambda x: math.sqrt(float(x)),
        "cbrt": _safe_cbrt,
        "ln": lambda x: math.log(float(x)),
        "log": lambda x: math.log10(float(x)),
        "log10": lambda x: math.log10(float(x)),
        "log2": lambda x: math.log2(float(x)),
        "exp": lambda x: math.exp(float(x)),
        "abs": abs,
        "round": round,
        "fact": _safe_factorial,
        "deg": lambda x: math.degrees(float(x)),
        "rad": lambda x: math.radians(float(x)),
    }

    slot_map = slots or {}
    allowed_names: dict[str, float | int] = {
        "pi": math.pi,
        "e": math.e,
        "tau": math.tau,
        "phi": PHI,
        "ans": ans_value,
        "ANS": ans_value,
    }
    for s_key in MEMORY_SLOTS:
        val = slot_map.get(s_key, 0)
        allowed_names[s_key] = val
        allowed_names[s_key.lower()] = val

    tree = ast.parse(prepared, mode="eval")

    def _eval_node(node: ast.AST) -> float | int:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in allowed_names:
                return allowed_names[node.id]
            raise ValueError(f"Nieznany symbol: {node.id}")
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _eval_node(node.left)
            right = _eval_node(node.right)
            if isinstance(node.op, ast.Pow) and isinstance(right, (int, float)) and abs(right) > 10000:
                raise ValueError("Zbyt duży wykładnik potęgi / Exponent too large")
            return _BIN_OPS[type(node.op)](left, right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name not in allowed_funcs:
                raise ValueError(f"Niedozwolona funkcja: {func_name}")
            if node.keywords:
                raise ValueError("Argumenty nazwane nie są obsługiwane")
            args = [_eval_node(arg) for arg in node.args]
            return allowed_funcs[func_name](*args)
        raise ValueError("Niedozwolona składnia wyrażenia")

    raw_result = _eval_node(tree)
    if isinstance(raw_result, float):
        if math.isnan(raw_result) or math.isinf(raw_result):
            raise ValueError("Wynik poza zakresem liczb rzeczywistych")
        # Eliminacja drobnych błędów zaokrągleń zmiennoprzecinkowych (np. sin(30°) = 0.5)
        if abs(raw_result) < 1e-15:
            return 0
        rounded_int = round(raw_result)
        if abs(raw_result - rounded_int) < 1e-12 and abs(rounded_int) < 10**15:
            return int(rounded_int)
        return round(raw_result, 12)
    return raw_result


def _format_number(value: float | int) -> str:
    """Formatuje liczbę do czytelnego wyświetlenia w oknie kalkulatora."""
    if isinstance(value, int):
        return str(value)
    if value.is_integer() and abs(value) < 10**15:
        return str(int(value))
    return f"{value:.12g}"


# ==============================================================================
# INTERFEJS GRAFICZNY KALKULATORA (TKINTER)
# ==============================================================================
TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "win_title": "SAKS Beta — Rozbudowany kalkulator naukowy",
        "banner_title": "KALKULATOR NAUKOWY SAKS BETA",
        "banner_sub": "Obliczenia naukowe oraz pamięć współdzielona z innymi modułami",
        "badge_mem": "PAMIĘĆ • JSON",
        "online_btn": "Kalkulator online",
        "expr_label": "Wyrażenie:",
        "mem_heading": "Pamięć trwała (dostępna dla innych modułów SAKS Beta):",
        "note_btn": "Etykieta",
        "note_prompt": "Podaj opis/etykietę dla banku",
        "history_heading": "Historia zapisana na dysku",
        "history_hint": "kliknij, aby wczytać",
        "clear_hist_btn": "Wyczyść historię",
        "copy_res_btn": "Kopiuj wynik",
        "close_btn": "Zamknij",
        "status_ready": "Gotowy • Zapis pamięci:",
        "status_saved_slot": "Zapisano w pamięci",
        "status_recalled": "Wczytano wartość z",
        "status_cleared_slot": "Wyczyszczono bank",
        "status_copied": "Skopiowano wynik do schowka",
        "status_opened_web": "Otwarto w przeglądarce",
        "status_hist_cleared": "Wyczyszczono historię obliczeń.",
        "status_error": "Błąd obliczeń",
        "zero_div": "Dzielenie przez zero",
    },
    "en": {
        "win_title": "SAKS Beta — Advanced Scientific Calculator",
        "banner_title": "SAKS BETA SCIENTIFIC CALCULATOR",
        "banner_sub": "Scientific calculations with persistent memory shared across modules",
        "badge_mem": "MEMORY • JSON",
        "online_btn": "Online Calc",
        "expr_label": "Expression:",
        "mem_heading": "Persistent Memory (shared with other SAKS Beta modules):",
        "note_btn": "Label",
        "note_prompt": "Enter label/note for slot",
        "history_heading": "Saved Disk History",
        "history_hint": "click to load",
        "clear_hist_btn": "Clear history",
        "copy_res_btn": "Copy result",
        "close_btn": "Close",
        "status_ready": "Ready • Memory file:",
        "status_saved_slot": "Stored in memory",
        "status_recalled": "Recalled value from",
        "status_cleared_slot": "Cleared memory slot",
        "status_copied": "Result copied to clipboard",
        "status_opened_web": "Opened in browser",
        "status_hist_cleared": "Calculation history cleared.",
        "status_error": "Calculation error",
        "zero_div": "Division by zero",
    },
}


class ScientificCalculatorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.memory_data = load_calc_memory()
        self.lang = _detect_initial_lang()

        saved_angle = self.memory_data.get("settings", {}).get("angle_mode", "DEG")
        self.angle_mode = "RAD" if saved_angle == "RAD" else "DEG"

        self.ans_value: float | int = self.memory_data.get("last_result", 0)
        self.history_nav_index = -1

        self.expr_var = tk.StringVar(value=self.memory_data.get("last_expression", ""))
        self.result_var = tk.StringVar(value=_format_number(self.ans_value))
        self.status_var = tk.StringVar(value="")

        self.slot_val_vars: dict[str, tk.StringVar] = {}
        self.slot_note_vars: dict[str, tk.StringVar] = {}
        for slot in MEMORY_SLOTS:
            s_info = self.memory_data["slots"][slot]
            self.slot_val_vars[slot] = tk.StringVar(value=_format_number(s_info["value"]))
            self.slot_note_vars[slot] = tk.StringVar(value=s_info.get("note", ""))

        self._configure_window()
        self._build_ui()
        self._refresh_history_list()
        self._update_texts()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _configure_window(self) -> None:
        width, height = 880, 645
        self.root.update_idletasks()
        sx = self.root.winfo_screenwidth()
        sy = self.root.winfo_screenheight()
        px = max(0, (sx // 2) - (width // 2))
        py = max(0, (sy // 2) - (height // 2))
        self.root.geometry(f"{width}x{height}+{px}+{py}")
        self.root.resizable(False, False)
        self.root.configure(bg="#f5f1e8")

    def _build_ui(self) -> None:
        # --- Górny baner ---
        banner = tk.Frame(self.root, bg="#141e30", height=64, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)

        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        title_box = tk.Frame(banner, bg="#141e30")
        title_box.pack(side="left", fill="y", pady=8)

        self.lbl_banner_title = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
            anchor="w",
        )
        self.lbl_banner_title.pack(anchor="w")

        self.lbl_banner_sub = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
            anchor="w",
        )
        self.lbl_banner_sub.pack(anchor="w")

        controls_box = tk.Frame(banner, bg="#141e30")
        controls_box.pack(side="right", pady=14)

        self.lbl_badge_mem = tk.Label(
            controls_box,
            text="",
            bg="#1e2f4d",
            fg="#86efac",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=4,
        )
        self.lbl_badge_mem.pack(side="left", padx=(0, 6))

        self.btn_angle = tk.Button(
            controls_box,
            text=self.angle_mode,
            width=5,
            bg="#38bdf8",
            fg="#0f172a",
            font=("Consolas", 9, "bold"),
            cursor="hand2",
            command=self._toggle_angle_mode,
        )
        self.btn_angle.pack(side="left", padx=(0, 6))

        self.btn_online = tk.Button(
            controls_box,
            text="",
            bg="#e09f3e",
            fg="#141e30",
            activebackground="#f4a261",
            activeforeground="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=9,
            cursor="hand2",
            command=self._open_online_calc,
        )
        self.btn_online.pack(side="left", padx=(0, 6))

        self.btn_lang = tk.Button(
            controls_box,
            text="PL / EN",
            width=7,
            bg="#e7e0d2",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left")

        # --- Dolny pasek (pakowany pierwszy, aby nigdy nie został przycięty) ---
        bottom_bar = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=8)
        bottom_bar.pack(side="bottom", fill="x")

        self.lbl_status = tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="darkgreen",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            bottom_bar,
            text="",
            width=14,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            command=self.root.destroy,
        )
        self.btn_close.pack(side="right")

        # --- Główny obszar roboczy (2 kolumny: lewa = kalkulator, prawa = historia) ---
        main_area = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=10)
        main_area.pack(side="top", fill="both", expand=True)

        left_col = tk.Frame(main_area, bg="#f5f1e8")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 12))

        right_col = tk.Frame(
            main_area,
            bg="#fffdf9",
            width=265,
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        # ======================================================================
        # 1. WYŚWIETLACZ KALKULATORA
        # ======================================================================
        display_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        display_card.pack(fill="x", pady=(0, 8))

        expr_top = tk.Frame(display_card, bg="#fffdf9")
        expr_top.pack(fill="x")

        self.lbl_expr = tk.Label(
            expr_top,
            text="",
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8, "bold"),
        )
        self.lbl_expr.pack(side="left")

        self.lbl_ans_badge = tk.Label(
            expr_top,
            text=f"ANS = {_format_number(self.ans_value)}",
            bg="#f2ede2",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=6,
        )
        self.lbl_ans_badge.pack(side="right")

        self.entry_expr = tk.Entry(
            display_card,
            textvariable=self.expr_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 13),
            relief="solid",
            bd=1,
        )
        self.entry_expr.pack(fill="x", pady=(4, 6))
        self.entry_expr.focus_set()

        result_row = tk.Frame(display_card, bg="#fffdf9")
        result_row.pack(fill="x")

        tk.Label(
            result_row,
            text="=",
            bg="#fffdf9",
            fg="#1a4b8c",
            font=("Consolas", 18, "bold"),
        ).pack(side="left", padx=(0, 8))

        self.entry_result = tk.Entry(
            result_row,
            textvariable=self.result_var,
            state="readonly",
            readonlybackground="#fffdf9",
            fg="#141e30",
            font=("Consolas", 19, "bold"),
            relief="flat",
            justify="right",
        )
        self.entry_result.pack(side="left", fill="x", expand=True)

        self.btn_copy_res = tk.Button(
            result_row,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._copy_result,
        )
        self.btn_copy_res.pack(side="right", padx=(8, 0))

        # ======================================================================
        # 2. BANKI PAMIĘCI TRWAŁEJ (M1 - M4)
        # ======================================================================
        mem_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        mem_card.pack(fill="x", pady=(0, 8))

        self.lbl_mem_heading = tk.Label(
            mem_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_mem_heading.pack(fill="x", pady=(0, 4))

        slots_grid = tk.Frame(mem_card, bg="#fffdf9")
        slots_grid.pack(fill="x")
        slots_grid.columnconfigure(0, weight=1)
        slots_grid.columnconfigure(1, weight=1)

        self.note_buttons: list[tk.Button] = []

        for idx, slot in enumerate(MEMORY_SLOTS):
            r, c = divmod(idx, 2)
            cell = tk.Frame(
                slots_grid,
                bg="#f8f5ee",
                highlightbackground="#e2dcd0",
                highlightthickness=1,
                padx=6,
                pady=4,
            )
            cell.grid(row=r, column=c, sticky="ew", padx=3, pady=2)

            top_s = tk.Frame(cell, bg="#f8f5ee")
            top_s.pack(fill="x")

            tk.Label(
                top_s,
                text=slot,
                bg="#1a4b8c",
                fg="#ffffff",
                font=("Consolas", 8, "bold"),
                padx=5,
            ).pack(side="left")

            tk.Label(
                top_s,
                textvariable=self.slot_note_vars[slot],
                bg="#f8f5ee",
                fg="#64748b",
                font=("TkDefaultFont", 7, "italic"),
                anchor="w",
            ).pack(side="left", padx=(5, 4), fill="x", expand=True)

            tk.Label(
                top_s,
                textvariable=self.slot_val_vars[slot],
                bg="#f8f5ee",
                fg="#141e30",
                font=("Consolas", 9, "bold"),
                anchor="e",
            ).pack(side="right")

            btns_s = tk.Frame(cell, bg="#f8f5ee")
            btns_s.pack(fill="x", pady=(3, 0))

            for b_label, cmd in (
                ("MS", lambda s=slot: self._mem_store(s)),
                ("MR", lambda s=slot: self._mem_recall(s)),
                ("M+", lambda s=slot: self._mem_add(s)),
                ("M-", lambda s=slot: self._mem_sub(s)),
                ("MC", lambda s=slot: self._mem_clear(s)),
            ):
                tk.Button(
                    btns_s,
                    text=b_label,
                    width=3,
                    bg="#e7e0d2",
                    font=("Consolas", 7, "bold"),
                    command=cmd,
                ).pack(side="left", padx=(0, 2))

            btn_note = tk.Button(
                btns_s,
                text="",
                bg="#f2ede2",
                font=("TkDefaultFont", 7),
                command=lambda s=slot: self._edit_slot_note(s),
            )
            btn_note.pack(side="right")
            self.note_buttons.append(btn_note)

        # ======================================================================
        # 3. KLAWIATURA NAUKOWA I NUMERYCZNA
        # ======================================================================
        keypad_frame = tk.Frame(left_col, bg="#f5f1e8")
        keypad_frame.pack(fill="both", expand=True)

        sci_rows = [
            [
                ("sin", lambda: self._insert_token("sin(")),
                ("cos", lambda: self._insert_token("cos(")),
                ("tan", lambda: self._insert_token("tan(")),
                ("asin", lambda: self._insert_token("asin(")),
                ("acos", lambda: self._insert_token("acos(")),
                ("atan", lambda: self._insert_token("atan(")),
            ],
            [
                ("x²", lambda: self._insert_token("^2")),
                ("x³", lambda: self._insert_token("^3")),
                ("xʸ", lambda: self._insert_token("^")),
                ("√x", lambda: self._insert_token("sqrt(")),
                ("∛x", lambda: self._insert_token("cbrt(")),
                ("n!", lambda: self._insert_token("!")),
            ],
            [
                ("ln", lambda: self._insert_token("ln(")),
                ("log₁₀", lambda: self._insert_token("log10(")),
                ("log₂", lambda: self._insert_token("log2(")),
                ("10ˣ", lambda: self._insert_token("10^(")),
                ("eˣ", lambda: self._insert_token("exp(")),
                ("1/x", lambda: self._wrap_reciprocal()),
            ],
            [
                ("π", lambda: self._insert_token("pi")),
                ("e", lambda: self._insert_token("e")),
                ("φ", lambda: self._insert_token("phi")),
                ("(", lambda: self._insert_token("(")),
                (")", lambda: self._insert_token(")")),
                ("mod", lambda: self._insert_token("%")),
            ],
        ]

        for r_idx, row_items in enumerate(sci_rows):
            keypad_frame.rowconfigure(r_idx, weight=1)
            for c_idx, (label, cmd) in enumerate(row_items):
                keypad_frame.columnconfigure(c_idx, weight=1)
                tk.Button(
                    keypad_frame,
                    text=label,
                    bg="#e8eef7",
                    fg="#141e30",
                    activebackground="#d0dff2",
                    font=("Consolas", 9, "bold"),
                    cursor="hand2",
                    command=cmd,
                ).grid(row=r_idx, column=c_idx, sticky="nsew", padx=2, pady=2)

        num_rows = [
            [
                ("7", "#fffdf9", "#141e30", lambda: self._insert_token("7")),
                ("8", "#fffdf9", "#141e30", lambda: self._insert_token("8")),
                ("9", "#fffdf9", "#141e30", lambda: self._insert_token("9")),
                ("÷", "#f2ede2", "#1a4b8c", lambda: self._insert_token("/")),
                ("⌫", "#fef3c7", "#92400e", self._backspace),
                ("C", "#fee2e2", "#991b1b", self._clear_all),
            ],
            [
                ("4", "#fffdf9", "#141e30", lambda: self._insert_token("4")),
                ("5", "#fffdf9", "#141e30", lambda: self._insert_token("5")),
                ("6", "#fffdf9", "#141e30", lambda: self._insert_token("6")),
                ("×", "#f2ede2", "#1a4b8c", lambda: self._insert_token("*")),
                ("M1", "#e0f2fe", "#0369a1", lambda: self._insert_token("M1")),
                ("M2", "#e0f2fe", "#0369a1", lambda: self._insert_token("M2")),
            ],
            [
                ("1", "#fffdf9", "#141e30", lambda: self._insert_token("1")),
                ("2", "#fffdf9", "#141e30", lambda: self._insert_token("2")),
                ("3", "#fffdf9", "#141e30", lambda: self._insert_token("3")),
                ("−", "#f2ede2", "#1a4b8c", lambda: self._insert_token("-")),
                ("M3", "#e0f2fe", "#0369a1", lambda: self._insert_token("M3")),
                ("M4", "#e0f2fe", "#0369a1", lambda: self._insert_token("M4")),
            ],
            [
                ("0", "#fffdf9", "#141e30", lambda: self._insert_token("0")),
                (".", "#fffdf9", "#141e30", lambda: self._insert_token(".")),
                ("±", "#f2ede2", "#141e30", self._toggle_sign),
                ("+", "#f2ede2", "#1a4b8c", lambda: self._insert_token("+")),
                ("ANS", "#e6f4ea", "#166534", lambda: self._insert_token("ANS")),
                ("=", "#2b5b44", "#ffffff", self._calculate),
            ],
        ]

        offset = len(sci_rows)
        for r_idx, row_items in enumerate(num_rows):
            grid_r = offset + r_idx
            keypad_frame.rowconfigure(grid_r, weight=1)
            for c_idx, (label, bg_col, fg_col, cmd) in enumerate(row_items):
                tk.Button(
                    keypad_frame,
                    text=label,
                    bg=bg_col,
                    fg=fg_col,
                    font=("Consolas", 10, "bold"),
                    cursor="hand2",
                    command=cmd,
                ).grid(row=grid_r, column=c_idx, sticky="nsew", padx=2, pady=2)

        # ======================================================================
        # 4. PRAWA KOLUMNA: HISTORIA ZAPISANA NA DYSKU
        # ======================================================================
        self.lbl_history_heading = tk.Label(
            right_col,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_history_heading.pack(fill="x")

        self.lbl_history_hint = tk.Label(
            right_col,
            text="",
            bg="#fffdf9",
            fg="#64748b",
            font=("Consolas", 7),
            anchor="w",
        )
        self.lbl_history_hint.pack(fill="x", pady=(0, 6))

        self.btn_clear_hist = tk.Button(
            right_col,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            command=self._clear_history,
        )
        self.btn_clear_hist.pack(side="bottom", fill="x", pady=(6, 0))

        hist_frame = tk.Frame(right_col, bg="#fffdf9")
        hist_frame.pack(fill="both", expand=True)

        hist_scroll = tk.Scrollbar(hist_frame, orient="vertical")
        self.history_listbox = tk.Listbox(
            hist_frame,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 8),
            relief="solid",
            bd=1,
            yscrollcommand=hist_scroll.set,
        )
        hist_scroll.configure(command=self.history_listbox.yview)

        self.history_listbox.pack(side="left", fill="both", expand=True)
        hist_scroll.pack(side="right", fill="y")
        self.history_listbox.bind("<<ListboxSelect>>", self._on_history_select)

        # Skróty klawiszowe
        self.root.bind("<Return>", lambda _e: self._calculate())
        self.root.bind("<KP_Enter>", lambda _e: self._calculate())
        self.root.bind("<Escape>", lambda _e: self._clear_all())
        self.entry_expr.bind("<Up>", self._history_prev)
        self.entry_expr.bind("<Down>", self._history_next)

    # ==========================================================================
    # LOGIKA INTERAKCJI I OBLICZEŃ
    # ==========================================================================
    def _update_texts(self) -> None:
        self.root.title(self._t("win_title"))
        self.lbl_banner_title.configure(text=self._t("banner_title"))
        self.lbl_banner_sub.configure(text=self._t("banner_sub"))
        self.lbl_badge_mem.configure(text=self._t("badge_mem"))
        self.btn_online.configure(text=self._t("online_btn"))
        self.lbl_expr.configure(text=self._t("expr_label"))
        self.lbl_mem_heading.configure(text=self._t("mem_heading"))
        self.lbl_history_heading.configure(text=self._t("history_heading"))
        self.lbl_history_hint.configure(text=self._t("history_hint"))
        self.btn_clear_hist.configure(text=self._t("clear_hist_btn"))
        self.btn_copy_res.configure(text=self._t("copy_res_btn"))
        self.btn_close.configure(text=self._t("close_btn"))
        for btn in self.note_buttons:
            btn.configure(text=self._t("note_btn"))

        rel_path = MEMORY_FILE.relative_to(BASE_DIR)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_ready')} {rel_path}")

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self._update_texts()

    def _open_online_calc(self) -> None:
        target_url = ONLINE_CALC_URL_EN if self.lang == "en" else ONLINE_CALC_URL_PL
        try:
            webbrowser.open(target_url, new=2)
            self.lbl_status.configure(fg="darkgreen")
            self.status_var.set(f"{self._t('status_opened_web')}: {target_url}")
        except webbrowser.Error as err:
            self.lbl_status.configure(fg="firebrick")
            self.status_var.set(f"{self._t('status_error')}: {err}")

    def _toggle_angle_mode(self) -> None:
        self.angle_mode = "RAD" if self.angle_mode == "DEG" else "DEG"
        self.btn_angle.configure(text=self.angle_mode)
        self.memory_data["settings"]["angle_mode"] = self.angle_mode
        save_calc_memory(self.memory_data)

    def _insert_token(self, token: str) -> None:
        pos = self.entry_expr.index(tk.INSERT)
        self.entry_expr.insert(pos, token)
        self.entry_expr.focus_set()

    def _backspace(self) -> None:
        pos = self.entry_expr.index(tk.INSERT)
        if pos > 0:
            self.entry_expr.delete(pos - 1, pos)
        self.entry_expr.focus_set()

    def _clear_all(self) -> None:
        self.expr_var.set("")
        self.result_var.set("0")
        self.history_nav_index = -1
        self.entry_expr.focus_set()

    def _toggle_sign(self) -> None:
        text = self.expr_var.get().strip()
        if not text:
            self.expr_var.set("-")
        elif text.startswith("-(") and text.endswith(")"):
            self.expr_var.set(text[2:-1])
        else:
            self.expr_var.set(f"-({text})")

    def _wrap_reciprocal(self) -> None:
        text = self.expr_var.get().strip()
        if text:
            self.expr_var.set(f"1/({text})")
        else:
            self.expr_var.set("1/")

    def _current_slots_dict(self) -> dict[str, float | int]:
        return {
            slot: self.memory_data["slots"][slot]["value"]
            for slot in MEMORY_SLOTS
        }

    def _calculate(self) -> None:
        raw_expr = self.expr_var.get().strip()
        if not raw_expr:
            return

        try:
            result = evaluate_math_expression(
                raw_expr=raw_expr,
                angle_mode=self.angle_mode,
                ans_value=self.ans_value,
                slots=self._current_slots_dict(),
            )
        except ZeroDivisionError:
            self.lbl_status.configure(fg="firebrick")
            self.status_var.set(f"{self._t('status_error')}: {self._t('zero_div')}")
            return
        except Exception as err:
            self.lbl_status.configure(fg="firebrick")
            self.status_var.set(f"{self._t('status_error')}: {err}")
            return

        self.ans_value = result
        formatted = _format_number(result)
        self.result_var.set(formatted)
        self.lbl_ans_badge.configure(text=f"ANS = {formatted}")
        self.history_nav_index = -1

        self.memory_data = append_calc_history(
            expression=raw_expr,
            result=result,
            angle_mode=self.angle_mode,
        )
        self._refresh_history_list()
        rel_path = MEMORY_FILE.relative_to(BASE_DIR)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_ready')} {rel_path}")

    def _copy_result(self) -> None:
        val = self.result_var.get()
        self.root.clipboard_clear()
        self.root.clipboard_append(val)
        self.root.update()
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_copied')}: {val}")

    # --- Operacje na bankach pamięci M1–M4 ---
    def _get_active_numeric_value(self) -> float | int:
        raw = self.expr_var.get().strip()
        if raw:
            try:
                return evaluate_math_expression(
                    raw_expr=raw,
                    angle_mode=self.angle_mode,
                    ans_value=self.ans_value,
                    slots=self._current_slots_dict(),
                )
            except Exception:
                pass
        return self.ans_value

    def _mem_store(self, slot: str) -> None:
        val = self._get_active_numeric_value()
        self.memory_data = set_memory_slot(slot, val)
        self.slot_val_vars[slot].set(_format_number(val))
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_saved_slot')} {slot} = {_format_number(val)}")

    def _mem_recall(self, slot: str) -> None:
        val = self.memory_data["slots"][slot]["value"]
        self._insert_token(_format_number(val))
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_recalled')} {slot} ({_format_number(val)})")

    def _mem_add(self, slot: str) -> None:
        delta = self._get_active_numeric_value()
        current = self.memory_data["slots"][slot]["value"]
        new_val = current + delta
        if isinstance(new_val, float) and new_val.is_integer():
            new_val = int(new_val)
        self.memory_data = set_memory_slot(slot, new_val)
        self.slot_val_vars[slot].set(_format_number(new_val))
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{slot} = {_format_number(new_val)}")

    def _mem_sub(self, slot: str) -> None:
        delta = self._get_active_numeric_value()
        current = self.memory_data["slots"][slot]["value"]
        new_val = current - delta
        if isinstance(new_val, float) and new_val.is_integer():
            new_val = int(new_val)
        self.memory_data = set_memory_slot(slot, new_val)
        self.slot_val_vars[slot].set(_format_number(new_val))
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{slot} = {_format_number(new_val)}")

    def _mem_clear(self, slot: str) -> None:
        self.memory_data = set_memory_slot(slot, 0, note="")
        self.slot_val_vars[slot].set("0")
        self.slot_note_vars[slot].set("")
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_cleared_slot')} {slot}")

    def _edit_slot_note(self, slot: str) -> None:
        current_note = self.memory_data["slots"][slot].get("note", "")
        new_note = simpledialog.askstring(
            f"SAKS Beta — {slot}",
            f"{self._t('note_prompt')} {slot}:",
            initialvalue=current_note,
            parent=self.root,
        )
        if new_note is not None:
            cleaned = new_note.strip()[:24]
            val = self.memory_data["slots"][slot]["value"]
            self.memory_data = set_memory_slot(slot, val, note=cleaned)
            self.slot_note_vars[slot].set(cleaned)

    # --- Historia obliczeń ---
    def _refresh_history_list(self) -> None:
        self.history_listbox.delete(0, tk.END)
        for item in self.memory_data.get("history", []):
            expr = item.get("expression", "")
            res = _format_number(item.get("result", 0))
            mode = item.get("angle_mode", "DEG")
            self.history_listbox.insert(tk.END, f"[{mode}] {expr} = {res}")

    def _on_history_select(self, _event: tk.Event) -> None:
        sel = self.history_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        history = self.memory_data.get("history", [])
        if 0 <= idx < len(history):
            item = history[idx]
            self.expr_var.set(item.get("expression", ""))
            self.result_var.set(_format_number(item.get("result", 0)))

    def _history_prev(self, _event: tk.Event) -> str:
        history = self.memory_data.get("history", [])
        if not history:
            return "break"
        self.history_nav_index = min(len(history) - 1, self.history_nav_index + 1)
        self.expr_var.set(history[self.history_nav_index].get("expression", ""))
        self.entry_expr.icursor(tk.END)
        return "break"

    def _history_next(self, _event: tk.Event) -> str:
        history = self.memory_data.get("history", [])
        if not history:
            return "break"
        self.history_nav_index -= 1
        if self.history_nav_index < 0:
            self.history_nav_index = -1
            self.expr_var.set("")
        else:
            self.expr_var.set(history[self.history_nav_index].get("expression", ""))
            self.entry_expr.icursor(tk.END)
        return "break"

    def _clear_history(self) -> None:
        self.memory_data["history"] = []
        save_calc_memory(self.memory_data)
        self._refresh_history_list()
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(self._t("status_hist_cleared"))


if __name__ == "__main__":
    # Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()

        if messagebox.askyesno(
            "SAKS Beta",
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta",
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    ScientificCalculatorApp(_app_root)
    _app_root.mainloop()