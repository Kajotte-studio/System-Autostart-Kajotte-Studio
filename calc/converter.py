#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł obliczeniowy (katalog calc/): Rozbudowany przelicznik jednostek
Calculation Module (calc/): Advanced Unit Converter (PL / EN)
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
from tkinter import messagebox, ttk

CALC_DIR = Path(__file__).resolve().parent
BASE_DIR = CALC_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_CALC_DIR = BASE_DIR / "data" / "calc"
CONV_HISTORY_FILE = DATA_CALC_DIR / "converter_history.json"
MAX_HISTORY_ITEMS = 50

# Opcjonalna integracja ze współdzieloną pamięcią kalkulatora calc/kalk.py
try:
    from calc.kalk import (
        MEMORY_SLOTS,
        get_last_result,
        get_memory_slot,
        load_calc_memory,
        set_memory_slot,
    )
    HAS_KALK_API = True
except ImportError:
    MEMORY_SLOTS = ("M1", "M2", "M3", "M4")
    HAS_KALK_API = False


def _detect_initial_lang() -> str:
    """Wykrywa język startowy z argumentów --lang lub zmiennej środowiskowej SAKS_LANG."""
    args = [arg.strip().lower() for arg in sys.argv[1:]]
    for idx, arg in enumerate(args):
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            val = arg.split("=", 1)[1]
            return "en" if val.startswith("en") else "pl"
        if arg in ("--lang", "-l") and idx + 1 < len(args):
            return "en" if args[idx + 1].startswith("en") else "pl"

    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


# ==============================================================================
# DEFINICJE KATEGORII I JEDNOSTEK
# Dla kategorii liniowych każda jednostka ma współczynnik przeliczeniowy
# względem jednostki bazowej kategorii (value_in_base = value * factor).
# ==============================================================================
CATEGORIES: list[dict[str, object]] = [
    {
        "id": "length",
        "pl": "Długość",
        "en": "Length",
        "info_pl": "Jednostki metryczne (SI) oraz anglosaskie (cal, stopa, jard, mila). 1 mila lądowa = 1609,344 m.",
        "info_en": "Metric (SI) and imperial units (inch, foot, yard, mile). 1 statute mile = 1,609.344 m.",
        "units": [
            {"id": "mm", "pl": "Milimetr (mm)", "en": "Millimeter (mm)", "factor": 0.001},
            {"id": "cm", "pl": "Centymetr (cm)", "en": "Centimeter (cm)", "factor": 0.01},
            {"id": "m", "pl": "Metr (m)", "en": "Meter (m)", "factor": 1.0},
            {"id": "km", "pl": "Kilometr (km)", "en": "Kilometer (km)", "factor": 1000.0},
            {"id": "in", "pl": "Cal (in)", "en": "Inch (in)", "factor": 0.0254},
            {"id": "ft", "pl": "Stopa (ft)", "en": "Foot (ft)", "factor": 0.3048},
            {"id": "yd", "pl": "Jard (yd)", "en": "Yard (yd)", "factor": 0.9144},
            {"id": "mi", "pl": "Mila lądowa (mi)", "en": "Statute Mile (mi)", "factor": 1609.344},
            {"id": "nmi", "pl": "Mila morska (nmi)", "en": "Nautical Mile (nmi)", "factor": 1852.0},
        ],
    },
    {
        "id": "astro",
        "pl": "Astronomia",
        "en": "Astronomy",
        "info_pl": "Odległości kosmiczne: 1 AU (Ziemia–Słońce) ≈ 149,6 mln km, 1 rok świetlny (ly) ≈ 9,461 bln km, 1 pc ≈ 3,2616 ly.",
        "info_en": "Cosmic distances: 1 AU ≈ 149.6M km, 1 light-year (ly) ≈ 9.461T km, 1 parsec (pc) ≈ 3.2616 ly.",
        "units": [
            {"id": "km", "pl": "Kilometr (km)", "en": "Kilometer (km)", "factor": 1.0},
            {"id": "AU", "pl": "Jednostka astronomiczna (AU)", "en": "Astronomical Unit (AU)", "factor": 149_597_870.7},
            {"id": "ly", "pl": "Rok świetlny (ly)", "en": "Light-Year (ly)", "factor": 9_460_730_472_580.8},
            {"id": "pc", "pl": "Parsek (pc)", "en": "Parsec (pc)", "factor": 30_856_775_814_913.67},
        ],
    },
    {
        "id": "mass",
        "pl": "Masa i jubilerstwo",
        "en": "Mass & Jewelry",
        "info_pl": "Oprócz jednostek SI zawiera uncję międzynarodową (1 oz = 28,3495 g), funt (lb) oraz karat jubilerski (1 ct = 0,2 g).",
        "info_en": "Includes SI mass units, international ounce (1 oz = 28.3495 g), pound (lb), and metric carat (1 ct = 0.2 g).",
        "units": [
            {"id": "mg", "pl": "Miligram (mg)", "en": "Milligram (mg)", "factor": 0.001},
            {"id": "ct", "pl": "Karat (ct)", "en": "Carat (ct)", "factor": 0.2},
            {"id": "g", "pl": "Gram (g)", "en": "Gram (g)", "factor": 1.0},
            {"id": "dag", "pl": "Dekagram (dag)", "en": "Decagram (dag)", "factor": 10.0},
            {"id": "oz", "pl": "Uncja (oz)", "en": "Ounce (oz)", "factor": 28.349523125},
            {"id": "lb", "pl": "Funt (lb)", "en": "Pound (lb)", "factor": 453.59237},
            {"id": "kg", "pl": "Kilogram (kg)", "en": "Kilogram (kg)", "factor": 1000.0},
            {"id": "t", "pl": "Tona (t)", "en": "Metric Ton (t)", "factor": 1_000_000.0},
        ],
    },
    {
        "id": "temp",
        "pl": "Temperatura",
        "en": "Temperature",
        "info_pl": "Zero bezwzględne = 0 K = −273,15 °C = −459,67 °F. Woda zamarza przy 0 °C (32 °F) i wrze przy 100 °C (212 °F).",
        "info_en": "Absolute zero = 0 K = −273.15 °C = −459.67 °F. Water freezes at 0 °C (32 °F) and boils at 100 °C (212 °F).",
        "units": [
            {"id": "C", "pl": "Celsjusz (°C)", "en": "Celsius (°C)", "factor": 1.0},
            {"id": "K", "pl": "Kelwin (K)", "en": "Kelvin (K)", "factor": 1.0},
            {"id": "F", "pl": "Fahrenheit (°F)", "en": "Fahrenheit (°F)", "factor": 1.0},
        ],
    },
    {
        "id": "speed",
        "pl": "Prędkość",
        "en": "Speed",
        "info_pl": "1 m/s = 3,6 km/h. 1 węzeł (kn) = 1 mila morska na godzinę = 1,852 km/h.",
        "info_en": "1 m/s = 3.6 km/h. 1 knot (kn) = 1 nautical mile per hour = 1.852 km/h.",
        "units": [
            {"id": "m/s", "pl": "Metr na sekundę (m/s)", "en": "Meters per second (m/s)", "factor": 1.0},
            {"id": "km/h", "pl": "Kilometr na godzinę (km/h)", "en": "Kilometers per hour (km/h)", "factor": 1.0 / 3.6},
            {"id": "mph", "pl": "Mila na godzinę (mph)", "en": "Miles per hour (mph)", "factor": 0.44704},
            {"id": "kn", "pl": "Węzeł (kn)", "en": "Knot (kn)", "factor": 1852.0 / 3600.0},
        ],
    },
    {
        "id": "volume",
        "pl": "Objętość",
        "en": "Volume",
        "info_pl": "1 litr = 1 dm³ = 1000 ml. Galon amerykański (US) = 3,78541 l, galon brytyjski (UK) = 4,54609 l.",
        "info_en": "1 liter = 1 dm³ = 1,000 ml. 1 US gallon = 3.78541 L, 1 Imperial (UK) gallon = 4.54609 L.",
        "units": [
            {"id": "ml", "pl": "Mililitr (ml)", "en": "Milliliter (ml)", "factor": 0.001},
            {"id": "fl_oz", "pl": "Uncja płynna US (fl oz)", "en": "US Fluid Ounce (fl oz)", "factor": 0.0295735295625},
            {"id": "l", "pl": "Litr (l)", "en": "Liter (L)", "factor": 1.0},
            {"id": "gal_us", "pl": "Galon US (gal)", "en": "US Gallon (gal)", "factor": 3.785411784},
            {"id": "gal_uk", "pl": "Galon UK (imp gal)", "en": "Imperial Gallon (UK)", "factor": 4.54609},
            {"id": "m3", "pl": "Metr sześcienny (m³)", "en": "Cubic Meter (m³)", "factor": 1000.0},
        ],
    },
    {
        "id": "pressure",
        "pl": "Ciśnienie",
        "en": "Pressure",
        "info_pl": "1 bar = 100 000 Pa = 1000 hPa ≈ 14,5038 PSI. Standardowe ciśnienie atmosferyczne 1 atm = 1013,25 hPa.",
        "info_en": "1 bar = 100,000 Pa = 1,000 hPa ≈ 14.5038 PSI. Standard atmosphere 1 atm = 1,013.25 hPa.",
        "units": [
            {"id": "Pa", "pl": "Paskal (Pa)", "en": "Pascal (Pa)", "factor": 1.0},
            {"id": "hPa", "pl": "Hektopaskal (hPa)", "en": "Hectopascal (hPa)", "factor": 100.0},
            {"id": "kPa", "pl": "Kilopaskal (kPa)", "en": "Kilopascal (kPa)", "factor": 1000.0},
            {"id": "psi", "pl": "Funt na cal kw. (PSI)", "en": "PSI (lbf/in²)", "factor": 6894.757293168},
            {"id": "mmHg", "pl": "Milimetr słupa rtęci (mmHg)", "en": "Millimeter of mercury (mmHg)", "factor": 133.322387415},
            {"id": "bar", "pl": "Bar (bar)", "en": "Bar (bar)", "factor": 100_000.0},
            {"id": "atm", "pl": "Atmosfera fizyczna (atm)", "en": "Standard Atmosphere (atm)", "factor": 101_325.0},
        ],
    },
    {
        "id": "data_si",
        "pl": "Dane (SI · 1000)",
        "en": "Data (SI · 1000)",
        "info_pl": "System dziesiętny SI (mnożnik 1000 — stosowany przez producentów dysków SSD/HDD): 1 KB = 1000 B, 1 MB = 1000 KB.",
        "info_en": "Decimal SI prefixes (base 1000 — used by storage manufacturers): 1 KB = 1,000 B, 1 MB = 1,000 KB.",
        "units": [
            {"id": "bit", "pl": "Bit (b)", "en": "Bit (b)", "factor": 0.125},
            {"id": "B", "pl": "Bajt (B)", "en": "Byte (B)", "factor": 1.0},
            {"id": "KB", "pl": "Kilobajt (KB)", "en": "Kilobyte (KB)", "factor": 1000.0},
            {"id": "MB", "pl": "Megabajt (MB)", "en": "Megabyte (MB)", "factor": 1000.0**2},
            {"id": "GB", "pl": "Gigabajt (GB)", "en": "Gigabyte (GB)", "factor": 1000.0**3},
            {"id": "TB", "pl": "Terabajt (TB)", "en": "Terabyte (TB)", "factor": 1000.0**4},
        ],
    },
    {
        "id": "data_iec",
        "pl": "Dane (IEC · 1024)",
        "en": "Data (IEC · 1024)",
        "info_pl": "System binarny IEC (mnożnik 1024 — stosowany przez pamięć RAM i systemy operacyjne): 1 KiB = 1024 B, 1 MiB = 1024 KiB.",
        "info_en": "Binary IEC prefixes (base 1024 — used for RAM and OS file sizes): 1 KiB = 1,024 B, 1 MiB = 1,024 KiB.",
        "units": [
            {"id": "bit", "pl": "Bit (b)", "en": "Bit (b)", "factor": 0.125},
            {"id": "B", "pl": "Bajt (B)", "en": "Byte (B)", "factor": 1.0},
            {"id": "KiB", "pl": "Kibibajt (KiB)", "en": "Kibibyte (KiB)", "factor": 1024.0},
            {"id": "MiB", "pl": "Mebibajt (MiB)", "en": "Mebibyte (MiB)", "factor": 1024.0**2},
            {"id": "GiB", "pl": "Gibibajt (GiB)", "en": "Gibibyte (GiB)", "factor": 1024.0**3},
            {"id": "TiB", "pl": "Tebibajt (TiB)", "en": "Tebibyte (TiB)", "factor": 1024.0**4},
        ],
    },
    {
        "id": "time",
        "pl": "Czas i [GG:MM:SS]",
        "en": "Time & [HH:MM:SS]",
        "info_pl": "Przelicza sekundy, minuty, godziny i dni. Dla dowolnej wartości w sekundach automatycznie wylicza zegar [GG:MM:SS].",
        "info_en": "Converts milliseconds, seconds, minutes, hours, and days — and displays an automatic [HH:MM:SS] breakdown.",
        "units": [
            {"id": "ms", "pl": "Milisekunda (ms)", "en": "Millisecond (ms)", "factor": 0.001},
            {"id": "s", "pl": "Sekunda (s)", "en": "Second (s)", "factor": 1.0},
            {"id": "min", "pl": "Minuta (min)", "en": "Minute (min)", "factor": 60.0},
            {"id": "h", "pl": "Godzina (h)", "en": "Hour (h)", "factor": 3600.0},
            {"id": "d", "pl": "Dzień (d)", "en": "Day (d)", "factor": 86400.0},
        ],
    },
]


def _convert_temperature(value: float, from_id: str, to_id: str) -> float:
    """Przelicza temperaturę pomiędzy °C, K i °F."""
    if from_id == to_id:
        return value
    if from_id == "C":
        celsius = value
    elif from_id == "K":
        celsius = value - 273.15
    elif from_id == "F":
        celsius = (value - 32.0) * 5.0 / 9.0
    else:
        raise ValueError(f"Unknown temperature unit: {from_id}")

    if to_id == "C":
        return celsius
    if to_id == "K":
        return celsius + 273.15
    if to_id == "F":
        return celsius * 9.0 / 5.0 + 32.0
    raise ValueError(f"Unknown temperature unit: {to_id}")


def convert_value(category_id: str, value: float, from_id: str, to_id: str) -> float:
    """Przelicza wartość w ramach wybranej kategorii."""
    if category_id == "temp":
        return _convert_temperature(value, from_id, to_id)

    cat = next(c for c in CATEGORIES if c["id"] == category_id)
    units: list[dict[str, object]] = cat["units"]  # type: ignore[assignment]
    from_factor = float(next(u["factor"] for u in units if u["id"] == from_id))  # type: ignore[arg-type]
    to_factor = float(next(u["factor"] for u in units if u["id"] == to_id))  # type: ignore[arg-type]
    return (value * from_factor) / to_factor


def _format_num(value: float) -> str:
    """Formatuje wynik do czytelnej postaci (eliminuje artefakty zmiennoprzecinkowe)."""
    if math.isnan(value) or math.isinf(value):
        return "∞"
    if abs(value) < 1e-15:
        return "0"
    rounded = round(value)
    if abs(value - rounded) < 1e-11 and abs(rounded) < 10**14:
        return str(int(rounded))
    if abs(value) >= 1e12 or (0 < abs(value) < 1e-6):
        return f"{value:.10g}"
    return f"{value:.10f}".rstrip("0").rstrip(".")


def _format_hms(total_seconds: float) -> str:
    """Formatuje sekundy do postaci [GG:MM:SS] (oraz dni, jeśli >= 24h)."""
    sign = "-" if total_seconds < 0 else ""
    sec = abs(total_seconds)
    days, rem = divmod(int(sec), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    frac = sec - int(sec)
    sec_str = f"{seconds:02d}" if frac < 0.001 else f"{seconds + frac:05.2f}"
    if days > 0:
        return f"{sign}{days}d {hours:02d}:{minutes:02d}:{sec_str}"
    return f"{sign}{hours:02d}:{minutes:02d}:{sec_str}"


def _load_conv_history() -> list[dict]:
    if not CONV_HISTORY_FILE.is_file():
        return []
    try:
        data = json.loads(CONV_HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_conv_history(items: list[dict]) -> None:
    try:
        DATA_CALC_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONV_HISTORY_FILE.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(items[:MAX_HISTORY_ITEMS], indent=4, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(CONV_HISTORY_FILE)
    except OSError:
        pass


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    px = max(0, (sw // 2) - (width // 2))
    py = max(0, (sh // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")


class UnitConverterApp:
    """Interfejs graficzny Przelicznika Jednostek dla SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.active_cat_id = "length"

        self.width = 980
        self.height = 670
        _fit_and_center(self.root, self.width, self.height)
        self.root.resizable(False, False)
        self.root.configure(bg="#f5f1e8")

        self.running = True
        self.anim_phase = 0.0
        self.root.protocol("WM_DELETE_WINDOW", self._close)

        self.input_var = tk.StringVar(value="1")
        self.from_var = tk.StringVar()
        self.to_var = tk.StringVar()
        self.result_var = tk.StringVar(value="0")
        self.hms_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="")

        self.history_items = _load_conv_history()
        self.last_numeric_result: float | None = None
        self._unit_label_to_id: dict[str, str] = {}
        self._unit_id_to_label: dict[str, str] = {}

        self._build_ui()
        self._select_category("length")
        self.input_var.trace_add("write", lambda *_: self._recalculate())
        self._animate()

    def t(self, pl_txt: str, en_txt: str) -> str:
        return pl_txt if self.lang == "pl" else en_txt

    def _close(self) -> None:
        self.running = False
        self.root.destroy()

    def _build_ui(self) -> None:
        # --- Górny baner SAKS ---
        self.hero = tk.Canvas(
            self.root, width=self.width, height=78, bg="#141e30", highlightthickness=0
        )
        self.hero.pack(side="top", fill="x")
        self.hero.create_line(0, 76, self.width, 76, fill="#e09f3e", width=2)

        cx, cy = 46, 39
        self.banner_ring = self.hero.create_oval(
            cx - 24, cy - 24, cx + 24, cy + 24, outline="#38bdf8", width=2
        )
        self.hero.create_oval(
            cx - 17, cy - 17, cx + 17, cy + 17, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero.create_text(
            cx, cy, text="⇄", fill="#f8fafc", font=("Consolas", 14, "bold")
        )

        self.banner_title_id = self.hero.create_text(
            86, 22, text="", anchor="w", fill="#f8fafc", font=("TkDefaultFont", 13, "bold")
        )
        self.banner_sub_id = self.hero.create_text(
            86, 44, text="", anchor="w", fill="#cbd5e1", font=("TkDefaultFont", 9)
        )
        self.hero.create_text(
            86,
            62,
            text="SAKS BETA • CONVKS NEXT • CALC MODULE",
            anchor="w",
            fill="#86efac",
            font=("Consolas", 8, "bold"),
        )

        banner_btns = tk.Frame(self.hero, bg="#141e30")
        self.btn_open_kalk = tk.Button(
            banner_btns,
            text="",
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#7dd3fc",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._launch_kalk,
        )
        self.btn_open_kalk.pack(side="left", padx=(0, 6))

        self.btn_lang = tk.Button(
            banner_btns,
            text="",
            width=7,
            bg="#e09f3e",
            fg="#141e30",
            font=("Consolas", 9, "bold"),
            pady=3,
            cursor="hand2",
            command=self._toggle_lang,
        )
        self.btn_lang.pack(side="left")

        self.hero.create_window(self.width - 16, 39, window=banner_btns, anchor="e")

        # --- Dolny pasek (pakowany pierwszy, aby nigdy nie zniknął) ---
        bottom_bar = tk.Frame(
            self.root,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=6,
        )
        bottom_bar.pack(side="bottom", fill="x", padx=14, pady=(0, 10))

        self.lbl_status = tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#fffdf9",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            bottom_bar,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            padx=14,
            pady=2,
            cursor="hand2",
            command=self._close,
        )
        self.btn_close.pack(side="right")

        # --- Główny obszar ---
        main = tk.Frame(self.root, bg="#f5f1e8", padx=14, pady=10)
        main.pack(fill="both", expand=True)

        # Lewa kolumna: Kategorie
        left_col = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            width=210,
            padx=8,
            pady=8,
        )
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        self.lbl_cats = tk.Label(
            left_col,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_cats.pack(fill="x", pady=(0, 6))

        self.cat_buttons: dict[str, tk.Button] = {}
        for cat in CATEGORIES:
            cid = str(cat["id"])
            btn = tk.Button(
                left_col,
                text="",
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 9, "bold"),
                anchor="w",
                padx=8,
                pady=5,
                relief="flat",
                cursor="hand2",
                command=lambda c_id=cid: self._select_category(c_id),
            )
            btn.pack(fill="x", pady=2)
            self.cat_buttons[cid] = btn

        # Środkowa kolumna: Konwerter + Tabela wszystkich jednostek
        mid_col = tk.Frame(main, bg="#f5f1e8")
        mid_col.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Karta przelicznika głównego
        conv_card = tk.Frame(
            mid_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        conv_card.pack(fill="x", pady=(0, 8))

        row_inputs = tk.Frame(conv_card, bg="#fffdf9")
        row_inputs.pack(fill="x")

        self.lbl_val = tk.Label(
            row_inputs, text="", bg="#fffdf9", fg="#475569", font=("TkDefaultFont", 8, "bold")
        )
        self.lbl_val.grid(row=0, column=0, sticky="w")

        self.lbl_from = tk.Label(
            row_inputs, text="", bg="#fffdf9", fg="#475569", font=("TkDefaultFont", 8, "bold")
        )
        self.lbl_from.grid(row=0, column=1, sticky="w", padx=(8, 0))

        self.lbl_to = tk.Label(
            row_inputs, text="", bg="#fffdf9", fg="#475569", font=("TkDefaultFont", 8, "bold")
        )
        self.lbl_to.grid(row=0, column=3, sticky="w")

        self.entry_val = tk.Entry(
            row_inputs,
            textvariable=self.input_var,
            width=14,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 12, "bold"),
            relief="solid",
            bd=1,
        )
        self.entry_val.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.entry_val.focus_set()

        self.combo_from = ttk.Combobox(
            row_inputs, textvariable=self.from_var, state="readonly", width=18
        )
        self.combo_from.grid(row=1, column=1, sticky="ew", padx=(8, 4), pady=(2, 0))
        self.combo_from.bind("<<ComboboxSelected>>", lambda _e: self._recalculate())

        self.btn_swap = tk.Button(
            row_inputs,
            text="⇄",
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 11, "bold"),
            padx=6,
            cursor="hand2",
            command=self._swap_units,
        )
        self.btn_swap.grid(row=1, column=2, padx=4, pady=(2, 0))

        self.combo_to = ttk.Combobox(
            row_inputs, textvariable=self.to_var, state="readonly", width=18
        )
        self.combo_to.grid(row=1, column=3, sticky="ew", pady=(2, 0))
        self.combo_to.bind("<<ComboboxSelected>>", lambda _e: self._recalculate())

        row_inputs.columnconfigure(1, weight=1)
        row_inputs.columnconfigure(3, weight=1)

        # Wiersz wyniku
        res_box = tk.Frame(conv_card, bg="#f8f5ee", padx=10, pady=8)
        res_box.pack(fill="x", pady=(10, 6))

        tk.Label(
            res_box, text="=", bg="#f8f5ee", fg="#1a4b8c", font=("Consolas", 16, "bold")
        ).pack(side="left", padx=(0, 8))

        self.entry_res = tk.Entry(
            res_box,
            textvariable=self.result_var,
            state="readonly",
            readonlybackground="#f8f5ee",
            fg="#141e30",
            font=("Consolas", 16, "bold"),
            relief="flat",
        )
        self.entry_res.pack(side="left", fill="x", expand=True)

        self.btn_save_hist = tk.Button(
            res_box,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            cursor="hand2",
            command=self._save_to_history,
        )
        self.btn_save_hist.pack(side="right", padx=(4, 0))

        self.btn_copy = tk.Button(
            res_box,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            cursor="hand2",
            command=self._copy_result,
        )
        self.btn_copy.pack(side="right", padx=(6, 0))

        # Pasek [GG:MM:SS] dla czasu + nota informacyjna kategorii
        self.lbl_hms = tk.Label(
            conv_card,
            textvariable=self.hms_var,
            bg="#fffdf9",
            fg="#1a4b8c",
            font=("Consolas", 9, "bold"),
            anchor="w",
        )

        self.lbl_cat_info = tk.Label(
            conv_card,
            text="",
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 8),
            justify="left",
            wraplength=400,
            anchor="w",
        )
        self.lbl_cat_info.pack(fill="x", pady=(2, 0))

        # Karta: Tabela wszystkich jednostek w kategorii naraz
        all_card = tk.Frame(
            mid_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        all_card.pack(fill="both", expand=True)

        self.lbl_all_head = tk.Label(
            all_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_all_head.pack(fill="x", pady=(0, 4))

        tree_wrap = tk.Frame(all_card, bg="#fffdf9")
        tree_wrap.pack(fill="both", expand=True)

        tree_scroll = tk.Scrollbar(tree_wrap, orient="vertical")
        self.tree_all = ttk.Treeview(
            tree_wrap,
            columns=("unit", "value"),
            show="headings",
            height=9,
            yscrollcommand=tree_scroll.set,
        )
        tree_scroll.configure(command=self.tree_all.yview)
        self.tree_all.column("unit", width=210, anchor="w")
        self.tree_all.column("value", width=170, anchor="e")
        self.tree_all.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        # Prawa kolumna: Integracja z calc/kalk.py + Historia
        right_col = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            width=285,
            padx=10,
            pady=8,
        )
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        self.lbl_mem_head = tk.Label(
            right_col,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
            justify="left",
            wraplength=260,
        )
        self.lbl_mem_head.pack(fill="x", pady=(0, 4))

        mem_load_frame = tk.Frame(right_col, bg="#f8f5ee", padx=6, pady=6)
        mem_load_frame.pack(fill="x", pady=(0, 6))

        self.lbl_load_from_kalk = tk.Label(
            mem_load_frame,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            justify="left",
            wraplength=248,
        )
        self.lbl_load_from_kalk.pack(fill="x", pady=(0, 4))

        load_row = tk.Frame(mem_load_frame, bg="#f8f5ee")
        load_row.pack(fill="x")

        tk.Button(
            load_row,
            text="ANS",
            bg="#e6f4ea",
            fg="#166534",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self._load_ans_from_kalk,
        ).pack(side="left", padx=(0, 3))

        for slot in MEMORY_SLOTS:
            tk.Button(
                load_row,
                text=slot,
                bg="#e0f2fe",
                fg="#0369a1",
                font=("Consolas", 8, "bold"),
                cursor="hand2",
                command=lambda s=slot: self._load_slot_from_kalk(s),
            ).pack(side="left", padx=2)

        mem_save_frame = tk.Frame(right_col, bg="#f8f5ee", padx=6, pady=6)
        mem_save_frame.pack(fill="x", pady=(0, 8))

        self.lbl_send_to_kalk = tk.Label(
            mem_save_frame,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            justify="left",
            wraplength=248,
        )
        self.lbl_send_to_kalk.pack(fill="x", pady=(0, 4))

        send_row = tk.Frame(mem_save_frame, bg="#f8f5ee")
        send_row.pack(fill="x")

        for slot in MEMORY_SLOTS:
            tk.Button(
                send_row,
                text=f"→{slot}",
                bg="#1a4b8c",
                fg="#ffffff",
                font=("Consolas", 8, "bold"),
                cursor="hand2",
                command=lambda s=slot: self._send_result_to_kalk(s),
            ).pack(side="left", padx=2, expand=True, fill="x")

        # Historia przeliczeń
        self.lbl_hist_head = tk.Label(
            right_col,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_hist_head.pack(fill="x", pady=(2, 4))

        self.btn_clear_hist = tk.Button(
            right_col,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._clear_history,
        )
        self.btn_clear_hist.pack(side="bottom", fill="x", pady=(6, 0))

        hist_wrap = tk.Frame(right_col, bg="#fffdf9")
        hist_wrap.pack(fill="both", expand=True)

        hist_scroll_y = tk.Scrollbar(hist_wrap, orient="vertical")
        hist_scroll_x = tk.Scrollbar(hist_wrap, orient="horizontal")
        self.hist_list = tk.Listbox(
            hist_wrap,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 8),
            relief="solid",
            bd=1,
            yscrollcommand=hist_scroll_y.set,
            xscrollcommand=hist_scroll_x.set,
        )
        hist_scroll_y.configure(command=self.hist_list.yview)
        hist_scroll_x.configure(command=self.hist_list.xview)
        hist_scroll_y.pack(side="right", fill="y")
        hist_scroll_x.pack(side="bottom", fill="x")
        self.hist_list.pack(side="left", fill="both", expand=True)
        self.hist_list.bind("<<ListboxSelect>>", self._on_history_select)

        self._update_texts()
        self._refresh_history_listbox()

    def _update_texts(self) -> None:
        self.root.title(
            self.t(
                "SAKS Beta — Przelicznik jednostek (Convks Next)",
                "SAKS Beta — Unit Converter (Convks Next)",
            )
        )
        self.hero.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "PRZELICZNIK JEDNOSTEK SAKS BETA",
                "SAKS BETA UNIT CONVERTER",
            ),
        )
        self.hero.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Długość, astronomia, masa, temperatura, dane (SI/IEC), ciśnienie i pamięć kalkulatora",
                "Length, astronomy, mass, temperature, data (SI/IEC), pressure & calculator memory",
            ),
        )
        self.btn_open_kalk.configure(text=self.t("Kalkulator (kalk.py)", "Calculator (kalk.py)"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.configure(text=self.t("Zamknij", "Close"))

        self.lbl_cats.configure(text=self.t("KATEGORIE", "CATEGORIES"))
        self.lbl_val.configure(text=self.t("Wartość:", "Value:"))
        self.lbl_from.configure(text=self.t("Z jednostki:", "From unit:"))
        self.lbl_to.configure(text=self.t("Na jednostkę:", "To unit:"))
        self.btn_copy.configure(text=self.t("Kopiuj", "Copy"))
        self.btn_save_hist.configure(text=self.t("Zapisz", "Save"))
        self.lbl_all_head.configure(
            text=self.t(
                "Wszystkie jednostki w kategorii naraz:",
                "All units in this category at once:",
            )
        )
        self.tree_all.heading("unit", text=self.t("Jednostka", "Unit"))
        self.tree_all.heading("value", text=self.t("Wartość", "Value"))

        self.lbl_mem_head.configure(
            text=self.t("PAMIĘĆ KALKULATORA (calc/kalk.py)", "CALCULATOR MEMORY (calc/kalk.py)")
        )
        self.lbl_load_from_kalk.configure(
            text=self.t("Wczytaj wartość do przelicznika:", "Load value into converter:")
        )
        self.lbl_send_to_kalk.configure(
            text=self.t("Wyślij wynik do banku pamięci:", "Send result to memory slot:")
        )
        self.lbl_hist_head.configure(text=self.t("HISTORIA PRZELICZEŃ", "CONVERSION HISTORY"))
        self.btn_clear_hist.configure(text=self.t("Wyczyść historię", "Clear history"))

        for cat in CATEGORIES:
            cid = str(cat["id"])
            is_act = cid == self.active_cat_id
            self.cat_buttons[cid].configure(
                text=str(cat["pl"] if self.lang == "pl" else cat["en"]),
                bg="#1a4b8c" if is_act else "#f8f5ee",
                fg="#ffffff" if is_act else "#141e30",
            )

        if not self.status_var.get():
            self.status_var.set(
                self.t(
                    "Gotowy • Pamięć współdzielona z calc/kalk.py",
                    "Ready • Shared memory with calc/kalk.py",
                )
            )

    def _select_category(self, category_id: str, keep_ids: tuple[str, str] | None = None) -> None:
        self.active_cat_id = category_id
        self._update_texts()

        cat = next(c for c in CATEGORIES if c["id"] == category_id)
        self.lbl_cat_info.configure(
            text=str(cat["info_pl"] if self.lang == "pl" else cat["info_en"])
        )

        units: list[dict[str, object]] = cat["units"]  # type: ignore[assignment]
        self._unit_label_to_id.clear()
        self._unit_id_to_label.clear()

        labels: list[str] = []
        for u in units:
            uid = str(u["id"])
            lbl = str(u["pl"] if self.lang == "pl" else u["en"])
            labels.append(lbl)
            self._unit_label_to_id[lbl] = uid
            self._unit_id_to_label[uid] = lbl

        self.combo_from["values"] = labels
        self.combo_to["values"] = labels

        if keep_ids and keep_ids[0] in self._unit_id_to_label and keep_ids[1] in self._unit_id_to_label:
            self.from_var.set(self._unit_id_to_label[keep_ids[0]])
            self.to_var.set(self._unit_id_to_label[keep_ids[1]])
        else:
            default_from = 0
            default_to = min(1, len(labels) - 1)
            if category_id == "length" and len(labels) > 7:
                default_from, default_to = 7, 3  # mila -> km
            elif category_id == "astro" and len(labels) > 2:
                default_from, default_to = 2, 1  # ly -> AU
            elif category_id == "mass" and len(labels) > 2:
                default_from, default_to = 1, 2  # ct -> g
            self.from_var.set(labels[default_from])
            self.to_var.set(labels[default_to])

        if category_id == "time":
            self.lbl_hms.pack(fill="x", pady=(0, 4), before=self.lbl_cat_info)
        else:
            self.lbl_hms.pack_forget()

        self._recalculate()

    def _swap_units(self) -> None:
        f_lbl = self.from_var.get()
        t_lbl = self.to_var.get()
        self.from_var.set(t_lbl)
        self.to_var.set(f_lbl)
        self._recalculate()

    def _parse_input_float(self) -> float | None:
        raw = self.input_var.get().strip().replace(",", ".").replace(" ", "")
        if not raw or raw in ("-", "+", "."):
            return None
        try:
            val = float(raw)
            return val if math.isfinite(val) else None
        except ValueError:
            return None

    def _recalculate(self) -> None:
        from_id = self._unit_label_to_id.get(self.from_var.get())
        to_id = self._unit_label_to_id.get(self.to_var.get())
        if not from_id or not to_id:
            return

        val = self._parse_input_float()
        if val is None:
            self.last_numeric_result = None
            self.result_var.set("—")
            self.hms_var.set("")
            for row in self.tree_all.get_children():
                self.tree_all.delete(row)
            return

        res = convert_value(self.active_cat_id, val, from_id, to_id)
        self.last_numeric_result = res
        self.result_var.set(_format_num(res))

        if self.active_cat_id == "time":
            secs = convert_value("time", val, from_id, "s")
            self.hms_var.set(f"[ GG:MM:SS ] = {_format_hms(secs)}")
        else:
            self.hms_var.set("")

        # Aktualizacja tabeli wszystkich jednostek
        for row in self.tree_all.get_children():
            self.tree_all.delete(row)

        cat = next(c for c in CATEGORIES if c["id"] == self.active_cat_id)
        for u in cat["units"]:  # type: ignore[attr-defined]
            uid = str(u["id"])
            ulbl = str(u["pl"] if self.lang == "pl" else u["en"])
            uval = convert_value(self.active_cat_id, val, from_id, uid)
            self.tree_all.insert("", "end", values=(ulbl, _format_num(uval)))

    def _copy_result(self) -> None:
        txt = self.result_var.get()
        if txt in ("", "—"):
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(txt)
        self.root.update()
        self.lbl_status.configure(fg="#166534")
        self.status_var.set(self.t(f"Skopiowano do schowka: {txt}", f"Copied to clipboard: {txt}"))

    def _save_to_history(self) -> None:
        val = self._parse_input_float()
        from_id = self._unit_label_to_id.get(self.from_var.get())
        to_id = self._unit_label_to_id.get(self.to_var.get())
        if val is None or not from_id or not to_id or self.last_numeric_result is None:
            return

        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cat": self.active_cat_id,
            "val": _format_num(val),
            "from": from_id,
            "to": to_id,
            "res": _format_num(self.last_numeric_result),
        }
        self.history_items.insert(0, record)
        self.history_items = self.history_items[:MAX_HISTORY_ITEMS]
        _save_conv_history(self.history_items)
        self._refresh_history_listbox()
        self.lbl_status.configure(fg="#166534")
        self.status_var.set(self.t("Zapisano przeliczenie w historii.", "Saved conversion to history."))

    def _refresh_history_listbox(self) -> None:
        self.hist_list.delete(0, tk.END)
        for item in self.history_items:
            self.hist_list.insert(
                tk.END,
                f"{item.get('val', '')} {item.get('from', '')} → {item.get('res', '')} {item.get('to', '')}",
            )

    def _on_history_select(self, _event: tk.Event) -> None:
        sel = self.hist_list.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.history_items):
            item = self.history_items[idx]
            cid = str(item.get("cat", "length"))
            if any(c["id"] == cid for c in CATEGORIES):
                self._select_category(
                    cid, keep_ids=(str(item.get("from", "")), str(item.get("to", "")))
                )
                self.input_var.set(str(item.get("val", "1")))

    def _clear_history(self) -> None:
        self.history_items = []
        _save_conv_history(self.history_items)
        self._refresh_history_listbox()
        self.lbl_status.configure(fg="#166534")
        self.status_var.set(self.t("Wyczyszczono historię przeliczeń.", "Conversion history cleared."))

    # --- Integracja z calc/kalk.py ---
    def _load_ans_from_kalk(self) -> None:
        if not HAS_KALK_API:
            self.lbl_status.configure(fg="#b45309")
            self.status_var.set(self.t("Brak pliku calc/kalk.py", "Missing calc/kalk.py"))
            return
        val = get_last_result(0)
        self.input_var.set(_format_num(float(val)))
        self.lbl_status.configure(fg="#166534")
        self.status_var.set(
            self.t(f"Wczytano ANS z kalkulatora: {val}", f"Loaded ANS from calculator: {val}")
        )

    def _load_slot_from_kalk(self, slot: str) -> None:
        if not HAS_KALK_API:
            self.lbl_status.configure(fg="#b45309")
            self.status_var.set(self.t("Brak pliku calc/kalk.py", "Missing calc/kalk.py"))
            return
        mem = load_calc_memory()
        note = mem.get("slots", {}).get(slot, {}).get("note", "")
        val = get_memory_slot(slot, 0)
        self.input_var.set(_format_num(float(val)))
        self.lbl_status.configure(fg="#166534")
        extra = f" ({note})" if note else ""
        self.status_var.set(
            self.t(f"Wczytano {slot} = {val}{extra}", f"Loaded {slot} = {val}{extra}")
        )

    def _send_result_to_kalk(self, slot: str) -> None:
        if not HAS_KALK_API:
            self.lbl_status.configure(fg="#b45309")
            self.status_var.set(self.t("Brak pliku calc/kalk.py", "Missing calc/kalk.py"))
            return
        if self.last_numeric_result is None:
            return
        to_id = self._unit_label_to_id.get(self.to_var.get(), "")
        val_to_store: float | int = (
            int(round(self.last_numeric_result))
            if abs(self.last_numeric_result - round(self.last_numeric_result)) < 1e-11
            and abs(self.last_numeric_result) < 10**14
            else round(self.last_numeric_result, 10)
        )
        set_memory_slot(slot, val_to_store, note=f"unit: {to_id}")
        self.lbl_status.configure(fg="#166534")
        self.status_var.set(
            self.t(
                f"Zapisano {_format_num(self.last_numeric_result)} [{to_id}] do {slot} w kalk.py",
                f"Stored {_format_num(self.last_numeric_result)} [{to_id}] in {slot} (kalk.py)",
            )
        )

    def _launch_kalk(self) -> None:
        kalk_path = CALC_DIR / "kalk.py"
        if not kalk_path.is_file():
            self.lbl_status.configure(fg="#b45309")
            self.status_var.set(self.t("Nie znaleziono calc/kalk.py", "calc/kalk.py not found"))
            return
        env = os.environ.copy()
        env["SAKS_LANG"] = self.lang
        subprocess.Popen([sys.executable, str(kalk_path), f"--lang={self.lang}"], cwd=str(CALC_DIR), env=env) # nosec B603

    def _toggle_lang(self) -> None:
        f_id = self._unit_label_to_id.get(self.from_var.get(), "")
        t_id = self._unit_label_to_id.get(self.to_var.get(), "")
        self.lang = "en" if self.lang == "pl" else "pl"
        self._select_category(self.active_cat_id, keep_ids=(f_id, t_id))

    def _animate(self) -> None:
        if not self.running:
            return
        try:
            if not self.root.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 23.0 + 1.8 * math.sin(self.anim_phase)
            self.hero.coords(self.banner_ring, 46 - r, 39 - r, 46 + r, 39 + r)
            self.root.after(55, self._animate)
        except tk.TclError:
            self.running = False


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

    _root = tk.Tk()
    UnitConverterApp(_root, lang=_detect_initial_lang())
    _root.mainloop()