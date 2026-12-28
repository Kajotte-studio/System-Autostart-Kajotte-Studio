#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł obliczeniowy (katalog calc/): Geometria — pola, obwody i objętości
Calculation Module (calc/): Geometry — Areas, Perimeters, and Volumes (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

CALC_DIR = Path(__file__).resolve().parent
BASE_DIR = CALC_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_CALC_DIR = BASE_DIR / "data" / "calc"
GEOM_HISTORY_FILE = DATA_CALC_DIR / "geometry_history.json"
MAX_HISTORY_ITEMS = 50

try:
    from calc.kalk import (
        MEMORY_SLOTS,
        get_last_result,
        get_memory_slot,
        set_memory_slot,
    )
    HAS_KALK_API = True
except ImportError:
    MEMORY_SLOTS = ("M1", "M2", "M3", "M4")
    HAS_KALK_API = False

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

def _fmt(val: float) -> str:
    """Formatuje liczbę do czytelnej postaci."""
    if math.isnan(val) or math.isinf(val):
        return "∞"
    if abs(val) < 1e-15:
        return "0"
    rounded = round(val)
    if abs(val - rounded) < 1e-11 and abs(rounded) < 10**14:
        return str(int(rounded))
    if abs(val) >= 1e12 or (0 < abs(val) < 1e-6):
        return f"{val:.8g}"
    return f"{val:.6f}".rstrip("0").rstrip(".")

def _load_geom_history() -> list[dict]:
    if not GEOM_HISTORY_FILE.is_file():
        return []
    try:
        data = json.loads(GEOM_HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []

def _save_geom_history(items: list[dict]) -> None:
    try:
        DATA_CALC_DIR.mkdir(parents=True, exist_ok=True)
        tmp = GEOM_HISTORY_FILE.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(items[:MAX_HISTORY_ITEMS], indent=4, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(GEOM_HISTORY_FILE)
    except OSError:
        pass

def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    px = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    py = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")

SHAPES = [
    {"id": "square", "dim": "2D", "pl": "Kwadrat", "en": "Square",
     "params": [("a", "Bok a", "Side a", "5")],
     "f_pl": "P = a²  |  O = 4a  |  d = a√2",
     "f_en": "A = a²  |  P = 4a  |  d = a√2"},
    {"id": "rectangle", "dim": "2D", "pl": "Prostokąt", "en": "Rectangle",
     "params": [("a", "Bok a", "Side a", "6"), ("b", "Bok b", "Side b", "4")],
     "f_pl": "P = a·b  |  O = 2(a + b)  |  d = √(a² + b²)",
     "f_en": "A = a·b  |  P = 2(a + b)  |  d = √(a² + b²)"},
    {"id": "triangle", "dim": "2D", "pl": "Trójkąt (a, h)", "en": "Triangle (a, h)",
     "params": [("a", "Podstawa a", "Base a", "8"), ("h", "Wysokość h", "Height h", "5")],
     "f_pl": "P = ½·a·h", "f_en": "A = ½·a·h"},
    {"id": "right_tri", "dim": "2D", "pl": "Trójkąt prostokątny", "en": "Right Triangle",
     "params": [("a", "Przyprostokątna a", "Leg a", "3"), ("b", "Przyprostokątna b", "Leg b", "4")],
     "f_pl": "P = ½·a·b  |  c = √(a² + b²)  |  O = a + b + c",
     "f_en": "A = ½·a·b  |  c = √(a² + b²)  |  P = a + b + c"},
    {"id": "trapezoid", "dim": "2D", "pl": "Trapez", "en": "Trapezoid",
     "params": [("a", "Podstawa a", "Base a", "8"), ("b", "Podstawa b", "Base b", "4"), ("h", "Wysokość h", "Height h", "3")],
     "f_pl": "P = ½·(a + b)·h  |  m = (a + b) / 2",
     "f_en": "A = ½·(a + b)·h  |  m = (a + b) / 2"},
    {"id": "circle", "dim": "2D", "pl": "Koło", "en": "Circle",
     "params": [("r", "Promień r", "Radius r", "5")],
     "f_pl": "P = π·r²  |  O = 2π·r  |  d = 2r",
     "f_en": "A = π·r²  |  C = 2π·r  |  d = 2r"},
    {"id": "cube", "dim": "3D", "pl": "Sześcian", "en": "Cube",
     "params": [("a", "Krawędź a", "Edge a", "4")],
     "f_pl": "V = a³  |  Pc = 6a²  |  D = a√3",
     "f_en": "V = a³  |  SA = 6a²  |  D = a√3"},
    {"id": "cuboid", "dim": "3D", "pl": "Prostopadłościan", "en": "Cuboid",
     "params": [("a", "Krawędź a", "Length a", "5"), ("b", "Krawędź b", "Width b", "3"), ("c", "Wysokość c", "Height c", "4")],
     "f_pl": "V = a·b·c  |  Pc = 2(ab + bc + ac)  |  D = √(a² + b² + c²)",
     "f_en": "V = a·b·c  |  SA = 2(ab + bc + ac)  |  D = √(a² + b² + c²)"},
    {"id": "cylinder", "dim": "3D", "pl": "Walec", "en": "Cylinder",
     "params": [("r", "Promień r", "Radius r", "3"), ("h", "Wysokość h", "Height h", "7")],
     "f_pl": "V = π·r²·h  |  Pb = 2π·r·h  |  Pc = 2π·r(r + h)",
     "f_en": "V = π·r²·h  |  LA = 2π·r·h  |  SA = 2π·r(r + h)"},
    {"id": "cone", "dim": "3D", "pl": "Stożek", "en": "Cone",
     "params": [("r", "Promień r", "Radius r", "3"), ("h", "Wysokość h", "Height h", "4")],
     "f_pl": "V = ⅓·π·r²·h  |  l = √(r² + h²)  |  Pc = π·r(r + l)",
     "f_en": "V = ⅓·π·r²·h  |  l = √(r² + h²)  |  SA = π·r(r + l)"},
    {"id": "sphere", "dim": "3D", "pl": "Kula", "en": "Sphere",
     "params": [("r", "Promień r", "Radius r", "4")],
     "f_pl": "V = ⁴⁄₃·π·r³  |  Pc = 4π·r²  |  d = 2r",
     "f_en": "V = ⁴⁄₃·π·r³  |  SA = 4π·r²  |  d = 2r"},
    {"id": "pyramid", "dim": "3D", "pl": "Ostrosłup czworokątny", "en": "Square Pyramid",
     "params": [("a", "Podstawa a", "Base a", "6"), ("h", "Wysokość h", "Height h", "4")],
     "f_pl": "V = ⅓·a²·h  |  hs = √(h² + (a/2)²)  |  Pc = a² + 2a·hs",
     "f_en": "V = ⅓·a²·h  |  hs = √(h² + (a/2)²)  |  SA = a² + 2a·hs"},
]

SHAPES_BY_ID = {s["id"]: s for s in SHAPES}

def compute_shape(shape_id: str, v: dict[str, float], lang: str) -> list[tuple[str, float]]:
    """Oblicza zestaw wielkości dla wybranej figury lub bryły."""
    L = lambda p, e: p if lang == "pl" else e
    if shape_id == "square":
        a = v["a"]
        return [(L("Pole (P)", "Area (A)"), a * a), (L("Obwód (O)", "Perimeter (P)"), 4 * a), (L("Przekątna (d)", "Diagonal (d)"), a * math.sqrt(2))]
    if shape_id == "rectangle":
        a, b = v["a"], v["b"]
        return [(L("Pole (P)", "Area (A)"), a * b), (L("Obwód (O)", "Perimeter (P)"), 2 * (a + b)), (L("Przekątna (d)", "Diagonal (d)"), math.hypot(a, b))]
    if shape_id == "triangle":
        return [(L("Pole (P)", "Area (A)"), 0.5 * v["a"] * v["h"])]
    if shape_id == "right_tri":
        a, b = v["a"], v["b"]
        c = math.hypot(a, b)
        return [(L("Pole (P)", "Area (A)"), 0.5 * a * b), (L("Przeciwprostokątna (c)", "Hypotenuse (c)"), c), (L("Obwód (O)", "Perimeter (P)"), a + b + c)]
    if shape_id == "trapezoid":
        a, b, h = v["a"], v["b"], v["h"]
        return [(L("Pole (P)", "Area (A)"), 0.5 * (a + b) * h), (L("Średnia podstawa (m)", "Midsegment (m)"), 0.5 * (a + b))]
    if shape_id == "circle":
        r = v["r"]
        return [(L("Pole (P)", "Area (A)"), math.pi * r * r), (L("Obwód (O)", "Circumference (C)"), 2 * math.pi * r), (L("Średnica (d)", "Diameter (d)"), 2 * r)]
    if shape_id == "cube":
        a = v["a"]
        return [(L("Objętość (V)", "Volume (V)"), a**3), (L("Pole całkowite (Pc)", "Surface Area (SA)"), 6 * a * a), (L("Przekątna bryły (D)", "Space Diagonal (D)"), a * math.sqrt(3))]
    if shape_id == "cuboid":
        a, b, c = v["a"], v["b"], v["c"]
        return [(L("Objętość (V)", "Volume (V)"), a * b * c), (L("Pole całkowite (Pc)", "Surface Area (SA)"), 2 * (a * b + b * c + a * c)), (L("Przekątna bryły (D)", "Space Diagonal (D)"), math.sqrt(a * a + b * b + c * c))]
    if shape_id == "cylinder":
        r, h = v["r"], v["h"]
        pp, pb = math.pi * r * r, 2 * math.pi * r * h
        return [(L("Objętość (V)", "Volume (V)"), pp * h), (L("Pole całkowite (Pc)", "Surface Area (SA)"), 2 * pp + pb), (L("Pole boczne (Pb)", "Lateral Area (LA)"), pb), (L("Pole podstawy (Pp)", "Base Area (BA)"), pp)]
    if shape_id == "cone":
        r, h = v["r"], v["h"]
        l_val = math.hypot(r, h)
        pp, pb = math.pi * r * r, math.pi * r * l_val
        return [(L("Objętość (V)", "Volume (V)"), (pp * h) / 3), (L("Pole całkowite (Pc)", "Surface Area (SA)"), pp + pb), (L("Pole boczne (Pb)", "Lateral Area (LA)"), pb), (L("Tworząca (l)", "Slant Height (l)"), l_val)]
    if shape_id == "sphere":
        r = v["r"]
        return [(L("Objętość (V)", "Volume (V)"), (4 / 3) * math.pi * r**3), (L("Pole powierzchni (Pc)", "Surface Area (SA)"), 4 * math.pi * r * r), (L("Średnica (d)", "Diameter (d)"), 2 * r)]
    a, h = v["a"], v["h"]
    hs = math.hypot(h, a / 2)
    pp, pb = a * a, 2 * a * hs
    return [(L("Objętość (V)", "Volume (V)"), (pp * h) / 3), (L("Pole całkowite (Pc)", "Surface Area (SA)"), pp + pb), (L("Pole boczne (Pb)", "Lateral Area (LA)"), pb), (L("Wysokość ściany (hs)", "Slant Height (hs)"), hs)]

def draw_shape_preview(canvas: tk.Canvas, sid: str, v: dict[str, float] | None) -> None:
    """Rysuje schemat wybranej figury lub bryły na Canvasie."""
    canvas.delete("all")
    cx, cy = 115, 76
    fc, lc, ac = "#dce8f8", "#1a4b8c", "#dc2626"
    lbl = lambda k: f"{k}={_fmt(v[k])}" if v and k in v else k
    tag = lambda x, y, s, col=ac: canvas.create_text(x, y, text=s, fill=col, font=("Consolas", 8, "bold"))

    if sid in ("square", "rectangle"):
        dx, dy = (40, 40) if sid == "square" else (58, 32)
        canvas.create_rectangle(cx - dx, cy - dy, cx + dx, cy + dy, fill=fc, outline=lc, width=2)
        canvas.create_line(cx - dx, cy + dy, cx + dx, cy - dy, fill="#94a3b8", dash=(4, 3))
        tag(cx, cy + dy + 12, lbl("a"))
        if sid == "rectangle":
            tag(cx + dx + 22, cy, lbl("b"))
    elif sid == "triangle":
        canvas.create_polygon(cx - 56, cy + 38, cx + 56, cy + 38, cx - 10, cy - 42, fill=fc, outline=lc, width=2)
        canvas.create_line(cx - 10, cy - 42, cx - 10, cy + 38, fill=ac, dash=(4, 3), width=1.6)
        tag(cx, cy + 50, lbl("a"), lc)
        tag(cx + 14, cy, lbl("h"))
    elif sid == "right_tri":
        canvas.create_polygon(cx - 48, cy + 38, cx + 48, cy + 38, cx - 48, cy - 38, fill=fc, outline=lc, width=2)
        canvas.create_rectangle(cx - 48, cy + 26, cx - 36, cy + 38, outline=lc)
        tag(cx, cy + 50, lbl("a"))
        tag(cx - 72, cy, lbl("b"))
    elif sid == "trapezoid":
        canvas.create_polygon(cx - 60, cy + 34, cx + 60, cy + 34, cx + 34, cy - 34, cx - 34, cy - 34, fill=fc, outline=lc, width=2)
        canvas.create_line(cx - 34, cy - 34, cx - 34, cy + 34, fill=ac, dash=(4, 3), width=1.5)
        tag(cx, cy + 46, lbl("a"), lc)
        tag(cx, cy - 46, lbl("b"), lc)
        tag(cx - 14, cy, lbl("h"))
    elif sid in ("circle", "sphere"):
        canvas.create_oval(cx - 44, cy - 44, cx + 44, cy + 44, fill=fc, outline=lc, width=2)
        if sid == "sphere":
            canvas.create_oval(cx - 44, cy - 14, cx + 44, cy + 14, outline="#64748b", dash=(4, 3))
        canvas.create_line(cx, cy, cx + 44, cy, fill=ac, width=2)
        tag(cx + 22, cy - 12, lbl("r"))
    elif sid in ("cube", "cuboid"):
        dx, dy = (34, 34) if sid == "cube" else (46, 28)
        canvas.create_rectangle(cx - dx + 14, cy - dy - 14, cx + dx + 14, cy + dy - 14, fill="#eef4fb", outline="#64748b", dash=(3, 2))
        canvas.create_rectangle(cx - dx - 8, cy - dy + 8, cx + dx - 8, cy + dy + 8, fill=fc, outline=lc, width=2)
        tag(cx - 8, cy + dy + 19, lbl("a"))
        if sid == "cuboid":
            tag(cx + dx + 22, cy + dy - 2, lbl("b"))
            tag(cx - dx - 28, cy + 8, lbl("c"))
    elif sid == "cylinder":
        canvas.create_rectangle(cx - 34, cy - 34, cx + 34, cy + 34, fill=fc, outline=lc, width=1.5)
        canvas.create_oval(cx - 34, cy + 22, cx + 34, cy + 46, fill="#c7dbf5", outline=lc, width=2)
        canvas.create_oval(cx - 34, cy - 46, cx + 34, cy - 22, fill="#eef4fb", outline=lc, width=2)
        tag(cx + 16, cy - 44, lbl("r"), lc)
        tag(cx + 56, cy, lbl("h"))
    elif sid == "cone":
        canvas.create_oval(cx - 40, cy + 22, cx + 40, cy + 46, fill="#c7dbf5", outline=lc, width=2)
        canvas.create_polygon(cx - 40, cy + 34, cx + 40, cy + 34, cx, cy - 46, fill=fc, outline=lc, width=2)
        canvas.create_line(cx, cy - 46, cx, cy + 34, fill=ac, dash=(4, 3), width=1.5)
        tag(cx + 18, cy - 6, lbl("h"))
        tag(cx + 20, cy + 46, lbl("r"), lc)
    else:
        canvas.create_polygon(cx - 46, cy + 34, cx + 34, cy + 34, cx, cy - 46, fill=fc, outline=lc, width=2)
        canvas.create_polygon(cx + 34, cy + 34, cx + 52, cy + 16, cx, cy - 46, fill="#c7dbf5", outline=lc, width=1.6)
        canvas.create_line(cx, cy - 46, cx, cy + 26, fill=ac, dash=(4, 3), width=1.5)
        tag(cx - 6, cy + 46, lbl("a"), lc)
        tag(cx + 14, cy - 4, lbl("h"))

TEXTS = {
    "pl": {
        "title": "SAKS Beta — Geometria (2D / 3D)",
        "banner": "KALKULATOR GEOMETRYCZNY SAKS BETA",
        "sub": "Pola, obwody i objętości figur oraz brył z podglądem na żywo",
        "shapes": "Figury i bryły:",
        "params": "Parametry wejściowe:",
        "results": "Wyniki obliczeń:",
        "history": "Ostatnie obliczenia:",
        "calc_btn": "Oblicz",
        "copy_btn": "Kopiuj",
        "save_mem": "Zapisz do pamięci:",
        "import_mem": "Wczytaj z kalk.:",
        "clear_hist": "Wyczyść",
        "close": "Zamknij",
        "err_num": "Wprowadź poprawne liczby dodatnie (> 0).",
        "saved_ok": "Zapisano wynik w pamięci",
        "copied_ok": "Skopiowano wynik do schowka.",
        "lang_btn": "EN (English)",
        "lang_switched": "Zmieniono język na polski.",
    },
    "en": {
        "title": "SAKS Beta — Geometry (2D / 3D)",
        "banner": "SAKS BETA GEOMETRY CALCULATOR",
        "sub": "Areas, perimeters, and volumes of 2D/3D shapes with live preview",
        "shapes": "Shapes & solids:",
        "params": "Input parameters:",
        "results": "Results:",
        "history": "Recent calculations:",
        "calc_btn": "Calculate",
        "copy_btn": "Copy",
        "save_mem": "Save to memory:",
        "import_mem": "Load from calc:",
        "clear_hist": "Clear",
        "close": "Close",
        "err_num": "Please enter valid positive numbers (> 0).",
        "saved_ok": "Saved result to memory",
        "copied_ok": "Result copied to clipboard.",
        "lang_btn": "PL (Polski)",
        "lang_switched": "Language switched to English.",
    },
}

class GeometryApp:
    """Interfejs graficzny modułu Geometria dla SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.active_shape_id = "square"
        self.param_vars: dict[str, tk.StringVar] = {}
        self.active_param_key: str | None = None
        self.last_results: list[tuple[str, float]] = []
        self.history = _load_geom_history()

        self.root.title(self._t("title"))
        self.root.configure(bg="#f5f1e8")
        self.root.resizable(False, False)
        _fit_and_center(self.root, 960, 640)

        self._build_ui()
        self._select_shape(0)
        self._refresh_history()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        saved_params = {k: v.get() for k, v in self.param_vars.items()}
        active_idx = next(
            (i for i, s in enumerate(SHAPES) if s["id"] == self.active_shape_id),
            0,
        )

        for child in self.root.winfo_children():
            child.destroy()

        self.root.title(self._t("title"))
        self._build_ui()
        self._select_shape(active_idx)

        for k, val in saved_params.items():
            if k in self.param_vars:
                self.param_vars[k].set(val)

        self._calculate(save_hist=False)
        self._refresh_history()
        self.status_var.set(self._t("lang_switched"))

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=60, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(banner, text=self._t("banner"), bg="#141e30", fg="#f8fafc", font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(8, 0))
        tk.Label(banner, text=self._t("sub"), bg="#141e30", fg="#cbd5e1", font=("TkDefaultFont", 8)).pack(anchor="w")

        bottom = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=8)
        bottom.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="")
        tk.Label(bottom, textvariable=self.status_var, bg="#f5f1e8", fg="#166534", font=("Consolas", 8), anchor="w").pack(side="left", fill="x", expand=True)
        tk.Button(bottom, text=self._t("close"), width=14, bg="#e7e0d2", command=self.root.destroy).pack(side="right")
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

        left = tk.Frame(main, bg="#fffdf9", width=215, highlightbackground="#d6cfc2", highlightthickness=1, padx=8, pady=8)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        tk.Label(left, text=self._t("shapes"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(0, 6))

        self.shape_list = tk.Listbox(left, bg="#f8fafc", fg="#141e30", selectbackground="#1a4b8c", selectforeground="#ffffff", font=("TkDefaultFont", 9), relief="solid", bd=1)
        self.shape_list.pack(fill="both", expand=True)
        for s in SHAPES:
            self.shape_list.insert(tk.END, f"[{s['dim']}] {s[self.lang]}")
        self.shape_list.bind("<<ListboxSelect>>", self._on_shape_click)

        mid = tk.Frame(main, bg="#fffdf9", width=340, highlightbackground="#d6cfc2", highlightthickness=1, padx=12, pady=10)
        mid.pack(side="left", fill="y", padx=(0, 10))
        mid.pack_propagate(False)

        self.canvas = tk.Canvas(mid, width=230, height=152, bg="#f8fafc", highlightbackground="#e2dcd0", highlightthickness=1)
        self.canvas.pack(pady=(0, 8))

        self.formula_var = tk.StringVar(value="")
        tk.Label(mid, textvariable=self.formula_var, bg="#f2ede2", fg="#1a4b8c", font=("Consolas", 8, "bold"), wraplength=310, pady=6, padx=6).pack(fill="x", pady=(0, 10))

        tk.Label(mid, text=self._t("params"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.params_frame = tk.Frame(mid, bg="#fffdf9")
        self.params_frame.pack(fill="x", pady=(6, 10))

        tk.Button(mid, text=self._t("calc_btn"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 10, "bold"), cursor="hand2", command=lambda: self._calculate(save_hist=True)).pack(fill="x", pady=(0, 8))

        if HAS_KALK_API:
            imp_row = tk.Frame(mid, bg="#fffdf9")
            imp_row.pack(fill="x")
            tk.Label(imp_row, text=self._t("import_mem"), bg="#fffdf9", fg="#475569", font=("TkDefaultFont", 8)).pack(side="left")
            tk.Button(imp_row, text="ANS", width=4, bg="#e6f4ea", font=("Consolas", 8, "bold"), command=lambda: self._import_value(get_last_result())).pack(side="left", padx=2)
            for slot in MEMORY_SLOTS:
                tk.Button(imp_row, text=slot, width=3, bg="#e0f2fe", font=("Consolas", 8, "bold"), command=lambda s=slot: self._import_value(get_memory_slot(s))).pack(side="left", padx=2)

        right = tk.Frame(main, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=12, pady=10)
        right.pack(side="left", fill="both", expand=True)

        tk.Label(right, text=self._t("results"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.results_list = tk.Listbox(right, height=6, bg="#f8fafc", fg="#141e30", selectbackground="#1a4b8c", font=("Consolas", 9, "bold"), relief="solid", bd=1)
        self.results_list.pack(fill="x", pady=(0, 6))

        act_row = tk.Frame(right, bg="#fffdf9")
        act_row.pack(fill="x", pady=(0, 10))
        tk.Button(act_row, text=self._t("copy_btn"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=self._copy_selected_result).pack(side="left")
        if HAS_KALK_API:
            tk.Label(act_row, text=self._t("save_mem"), bg="#fffdf9", fg="#475569", font=("TkDefaultFont", 8)).pack(side="left", padx=(10, 4))
            for slot in MEMORY_SLOTS:
                tk.Button(act_row, text=slot, width=3, bg="#e8eef7", font=("Consolas", 8, "bold"), command=lambda s=slot: self._export_result(s)).pack(side="left", padx=2)

        hist_hdr = tk.Frame(right, bg="#fffdf9")
        hist_hdr.pack(fill="x", pady=(4, 4))
        tk.Label(hist_hdr, text=self._t("history"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")).pack(side="left")
        tk.Button(hist_hdr, text=self._t("clear_hist"), bg="#e7e0d2", font=("TkDefaultFont", 7), command=self._clear_history).pack(side="right")

        self.hist_list = tk.Listbox(right, bg="#f8fafc", fg="#334155", font=("Consolas", 8), relief="solid", bd=1)
        self.hist_list.pack(fill="both", expand=True)

    def _on_shape_click(self, _event: tk.Event) -> None:
        sel = self.shape_list.curselection()
        if sel:
            self._select_shape(next(iter(sel)))

    def _select_shape(self, index: int) -> None:
        shape = SHAPES[index]
        self.active_shape_id = shape["id"]
        self.shape_list.selection_clear(0, tk.END)
        self.shape_list.selection_set(index)
        self.formula_var.set(shape["f_pl"] if self.lang == "pl" else shape["f_en"])

        for w in self.params_frame.winfo_children():
            w.destroy()
        self.param_vars.clear()
        self.active_param_key = None

        for key, lbl_pl, lbl_en, default in shape["params"]:
            row = tk.Frame(self.params_frame, bg="#fffdf9")
            row.pack(fill="x", pady=3)
            tk.Label(row, text=lbl_pl if self.lang == "pl" else lbl_en, width=18, anchor="w", bg="#fffdf9", font=("TkDefaultFont", 9)).pack(side="left")
            var = tk.StringVar(value=default)
            self.param_vars[key] = var
            ent = tk.Entry(row, textvariable=var, font=("Consolas", 10), bg="#f8fafc", relief="solid", bd=1)
            ent.pack(side="right", fill="x", expand=True)
            ent.bind("<FocusIn>", lambda _e, k=key: setattr(self, "active_param_key", k))
            ent.bind("<Return>", lambda _e: self._calculate(save_hist=True))
            if self.active_param_key is None:
                self.active_param_key = key

        self._calculate(save_hist=False)

    def _read_params(self) -> dict[str, float] | None:
        vals: dict[str, float] = {}
        try:
            for key, var in self.param_vars.items():
                val = float(var.get().strip().replace(",", "."))
                if val <= 0 or math.isnan(val) or math.isinf(val):
                    return None
                vals[key] = val
            return vals
        except ValueError:
            return None

    def _calculate(self, save_hist: bool) -> None:
        vals = self._read_params()
        draw_shape_preview(self.canvas, self.active_shape_id, vals)
        self.results_list.delete(0, tk.END)
        if vals is None:
            self.last_results = []
            self.status_var.set(self._t("err_num"))
            return

        self.last_results = compute_shape(self.active_shape_id, vals, self.lang)
        for label, num in self.last_results:
            self.results_list.insert(tk.END, f"{label}: {_fmt(num)}")
        if self.last_results:
            self.results_list.selection_set(0)
        self.status_var.set("")

        if save_hist and self.last_results:
            shape = SHAPES_BY_ID[self.active_shape_id]
            p_str = ", ".join(f"{k}={_fmt(v)}" for k, v in vals.items())
            first_lbl, first_val = next(iter(self.last_results))
            r_str = f"{first_lbl}={_fmt(first_val)}"
            self.history.insert(0, {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "shape": shape[self.lang],
                "params": p_str,
                "result": r_str,
            })
            self.history = self.history[:MAX_HISTORY_ITEMS]
            _save_geom_history(self.history)
            self._refresh_history()

    def _import_value(self, value: float | int) -> None:
        if self.active_param_key and self.active_param_key in self.param_vars:
            self.param_vars[self.active_param_key].set(_fmt(float(value)))
            self._calculate(save_hist=False)

    def _selected_result_value(self) -> float | None:
        if not self.last_results:
            return None
        sel = self.results_list.curselection()
        idx = next(iter(sel), 0)
        if 0 <= idx < len(self.last_results):
            _, val = self.last_results[idx]
            return val
        return None

    def _copy_selected_result(self) -> None:
        val = self._selected_result_value()
        if val is None:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(_fmt(val))
        self.root.update()
        self.status_var.set(self._t("copied_ok"))

    def _export_result(self, slot: str) -> None:
        val = self._selected_result_value()
        if val is None or not HAS_KALK_API:
            return
        shape_name = SHAPES_BY_ID[self.active_shape_id][self.lang]
        set_memory_slot(slot, round(val, 10), note=shape_name[:20])
        self.status_var.set(f"{self._t('saved_ok')} {slot} = {_fmt(val)}")

    def _refresh_history(self) -> None:
        self.hist_list.delete(0, tk.END)
        for item in self.history:
            self.hist_list.insert(tk.END, f"{item.get('shape', '')} ({item.get('params', '')}) -> {item.get('result', '')}")

    def _clear_history(self) -> None:
        self.history = []
        _save_geom_history(self.history)
        self._refresh_history()

if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno("SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
            else:
                messagebox.showerror("SAKS Beta", "Nie znaleziono login.py / Could not find login.py.")
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    GeometryApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()