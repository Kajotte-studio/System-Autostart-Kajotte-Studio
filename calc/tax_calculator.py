#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł obliczeniowy (katalog calc/): VAT, akcyza, inne podatki i podział między inwestorami/wspólnikami
Calculation Module (calc/): Editable VAT/Sales Tax, Excise, Custom Taxes & Investor/Partner Split (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_HALF_UP
import json
import os
from pathlib import Path
import subprocess  # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, simpledialog, ttk
from urllib.parse import quote
import webbrowser

CALC_DIR = Path(__file__).resolve().parent
BASE_DIR = CALC_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_DIR = BASE_DIR / "data"
CALC_DATA_DIR = DATA_DIR / "calc"
MEMORY_FILE = CALC_DATA_DIR / "tax_split_memory.json"

CENT = Decimal("0.01")
MAX_HISTORY = 200
MAX_MAILTO_LEN = 1900

# Paleta SAKS Beta (wysoki kontrast, spójna z notatnikiem)
C_NAVY = "#0f172a"
C_NAVY_SOFT = "#1e293b"
C_NAVY_HOVER = "#334155"
C_AMBER = "#e09f3e"
C_BG = "#f3efe6"
C_BAR = "#e7e0d2"
C_CARD = "#ffffff"
C_CARD_ALT = "#f8f5ef"
C_BORDER = "#d1c9ba"
C_TEXT = "#141e30"
C_MUTED = "#475569"
C_GREEN = "#1e5c45"
C_GREEN_HOVER = "#174936"
C_BLUE = "#1a4b8c"
C_BLUE_HOVER = "#143b70"
C_RED = "#991b1b"
C_RED_SOFT = "#fee2e2"
C_WARN = "#7c2d12"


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


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    w = min(width, max(640, sw - 40))
    h = min(height, max(480, sh - 80))
    px = max(0, (sw // 2) - (w // 2))
    py = max(0, (sh // 2) - (h // 2))
    win.geometry(f"{w}x{h}+{px}+{py}")


def _pick_mono_font(root: tk.Tk) -> str:
    families = set(tkfont.families(root))
    for candidate in ("Consolas", "DejaVu Sans Mono", "Menlo", "Courier New", "Courier"):
        if candidate in families:
            return candidate
    return "TkFixedFont"


def _pick_ui_font(root: tk.Tk) -> str:
    families = set(tkfont.families(root))
    for candidate in ("Segoe UI", "Noto Sans", "DejaVu Sans", "Helvetica"):
        if candidate in families:
            return candidate
    return "TkDefaultFont"


def _read_json_safe(path: Path) -> dict | list | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_json_atomic(path: Path, payload: dict | list) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return True
    except OSError:
        return False


def _now_str() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")


def _parse_decimal(raw: str, default: Decimal | None = None) -> Decimal:
    cleaned = str(raw).strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    if not cleaned:
        if default is not None:
            return default
        raise ValueError("Empty value / Pusta wartość.")
    try:
        val = Decimal(cleaned)
    except InvalidOperation as err:
        raise ValueError(f"Invalid number / Nieprawidłowa liczba: {raw}") from err
    if not val.is_finite():
        raise ValueError(f"Non-finite number / Nieprawidłowa wartość: {raw}")
    return val


def _money(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def _fmt_money(val: Decimal, currency: str) -> str:
    return f"{_money(val):.2f} {currency}".strip()


def _fmt_pct(val: Decimal) -> str:
    return f"{val.quantize(CENT, rounding=ROUND_HALF_UP):.2f}%"


def _md_cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", "")


def _default_profiles() -> dict[str, dict]:
    """Edytowalne szablony profili podatkowych zapisywane do data/calc/tax_split_memory.json."""
    return {
        "PL": {
            "label": "Polska (PLN) — szablon edytowalny",
            "currency": "PLN",
            "vat_rates": [
                {"name": "Stawka podstawowa", "rate": "23"},
                {"name": "Stawka obniżona 1", "rate": "8"},
                {"name": "Stawka obniżona 2", "rate": "5"},
                {"name": "Stawka 0% (eksport / WDT)", "rate": "0"},
                {"name": "Zwolnione (ZW — edytowalne)", "rate": "0"},
            ],
            "excise_presets": [
                {"name": "Akcyza procentowa (wzór)", "mode": "percent", "rate": "18.6", "unit": "%"},
                {"name": "Akcyza kwotowa na jedn. (wzór)", "mode": "fixed_unit", "rate": "1.50", "unit": "PLN/u"},
            ],
            "other_taxes": [
                {"name": "Podatek dochodowy A (wzór)", "rate": "19"},
                {"name": "Podatek dochodowy B (wzór)", "rate": "12"},
                {"name": "CIT / mały podatek (wzór)", "rate": "9"},
                {"name": "Ryczałt (wzór)", "rate": "8.5"},
            ],
            "default_vat_on_excise": True,
        },
        "INT_EUR": {
            "label": "EU / International (EUR) — editable preset",
            "currency": "EUR",
            "vat_rates": [
                {"name": "Standard (example)", "rate": "20"},
                {"name": "Reduced (example)", "rate": "10"},
                {"name": "Super-reduced (example)", "rate": "5"},
                {"name": "Zero-rated (export / IC supply)", "rate": "0"},
                {"name": "Exempt (no deduction)", "rate": "0"},
            ],
            "excise_presets": [
                {"name": "Excise ad valorem (example)", "mode": "percent", "rate": "10", "unit": "%"},
                {"name": "Excise per unit (example)", "mode": "fixed_unit", "rate": "0.50", "unit": "EUR/u"},
            ],
            "other_taxes": [
                {"name": "Income / Corporate tax (example)", "rate": "20"},
                {"name": "Reserve / Fee (example)", "rate": "10"},
            ],
            "default_vat_on_excise": True,
        },
        "INT_USD": {
            "label": "Global / Sales Tax (USD) — editable preset",
            "currency": "USD",
            "vat_rates": [
                {"name": "Sales tax A (example)", "rate": "8.25"},
                {"name": "Sales tax B (example)", "rate": "6"},
                {"name": "Zero / Tax-exempt", "rate": "0"},
            ],
            "excise_presets": [
                {"name": "Excise % (example)", "mode": "percent", "rate": "5", "unit": "%"},
                {"name": "Per-unit duty (example)", "mode": "fixed_unit", "rate": "1.00", "unit": "USD/u"},
            ],
            "other_taxes": [
                {"name": "Income / Profit tax (example)", "rate": "21"},
                {"name": "Local fee (example)", "rate": "5"},
            ],
            "default_vat_on_excise": False,
        },
    }


def load_memory() -> dict:
    default_mem = {
        "schema_version": 1,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "active_profile": "PL",
        "settings": {"auto_save_calculations": True},
        "profiles": _default_profiles(),
        "partners": [
            {"name": "Inwestor A", "value": "60"},
            {"name": "Inwestor B", "value": "40"},
        ],
        "history": [],
    }
    loaded = _read_json_safe(MEMORY_FILE)
    if not isinstance(loaded, dict):
        return default_mem

    profiles = loaded.get("profiles")
    if isinstance(profiles, dict) and profiles:
        default_mem["profiles"] = profiles
    active = loaded.get("active_profile")
    if isinstance(active, str) and active in default_mem["profiles"]:
        default_mem["active_profile"] = active
    else:
        default_mem["active_profile"] = next(iter(default_mem["profiles"]))

    if isinstance(loaded.get("settings"), dict):
        default_mem["settings"].update(loaded["settings"])

    if isinstance(loaded.get("partners"), list) and loaded["partners"]:
        cleaned = []
        for item in loaded["partners"]:
            if isinstance(item, dict):
                cleaned.append({
                    "name": str(item.get("name", "Partner"))[:60],
                    "value": str(item.get("value", "0")),
                })
        if cleaned:
            default_mem["partners"] = cleaned

    if isinstance(loaded.get("history"), list):
        default_mem["history"] = [h for h in loaded["history"][:MAX_HISTORY] if isinstance(h, dict)]

    default_mem["updated_at"] = loaded.get("updated_at", default_mem["updated_at"])
    return default_mem


def save_memory(mem: dict) -> bool:
    mem["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    mem["history"] = mem.get("history", [])[:MAX_HISTORY]
    return _write_json_atomic(MEMORY_FILE, mem)


# ---------------------------------------------------------------------------
# Logika obliczeniowa (Decimal — bez błędów groszowych)
# ---------------------------------------------------------------------------

def calculate_vat(amount: Decimal, rate_pct: Decimal, direction: str, qty: Decimal) -> dict:
    if amount < 0 or rate_pct < 0 or qty <= 0:
        raise ValueError("Invalid negative amount/rate or non-positive quantity.")
    factor = Decimal("1") + (rate_pct / Decimal("100"))
    if direction == "net_to_gross":
        total_net = _money(amount * qty)
        total_vat = _money(total_net * (rate_pct / Decimal("100")))
        total_gross = total_net + total_vat
    else:
        total_gross = _money(amount * qty)
        total_net = _money(total_gross / factor)
        total_vat = total_gross - total_net

    return {
        "direction": direction,
        "qty": qty,
        "rate_pct": rate_pct,
        "total_net": total_net,
        "total_vat": total_vat,
        "total_gross": total_gross,
        "unit_net": _money(total_net / qty),
        "unit_vat": _money(total_vat / qty),
        "unit_gross": _money(total_gross / qty),
    }


def calculate_excise(
    unit_base: Decimal,
    qty: Decimal,
    excise_mode: str,
    excise_val: Decimal,
    other_pct: Decimal,
    other_on_excise: bool,
    vat_pct: Decimal,
    vat_on_excise: bool,
) -> dict:
    if unit_base < 0 or qty <= 0 or excise_val < 0 or other_pct < 0 or vat_pct < 0:
        raise ValueError("Values cannot be negative and quantity must be positive.")

    base_total = _money(unit_base * qty)
    if excise_mode == "percent":
        excise_amt = _money(base_total * (excise_val / Decimal("100")))
    elif excise_mode == "fixed_unit":
        excise_amt = _money(qty * excise_val)
    else:
        excise_amt = Decimal("0.00")

    other_base = base_total + excise_amt if other_on_excise else base_total
    other_amt = _money(other_base * (other_pct / Decimal("100")))

    vat_base = base_total + excise_amt + other_amt if vat_on_excise else base_total
    vat_amt = _money(vat_base * (vat_pct / Decimal("100")))

    total_taxes = excise_amt + other_amt + vat_amt
    grand_total = base_total + total_taxes
    eff_rate = (total_taxes / base_total * Decimal("100")) if base_total > 0 else Decimal("0.00")

    return {
        "base_total": base_total,
        "qty": qty,
        "excise_mode": excise_mode,
        "excise_val": excise_val,
        "excise_amt": excise_amt,
        "other_base": other_base,
        "other_pct": other_pct,
        "other_amt": other_amt,
        "vat_base": vat_base,
        "vat_pct": vat_pct,
        "vat_amt": vat_amt,
        "total_taxes": total_taxes,
        "grand_total": grand_total,
        "effective_rate": eff_rate,
    }


def allocate_amount(total: Decimal, weights: list[Decimal]) -> list[Decimal]:
    """Dzieli kwotę metodą największej reszty — suma wypłat zawsze równa się puli."""
    total_q = _money(total)
    w_sum = sum(weights, Decimal("0"))
    if w_sum <= 0 or not weights:
        raise ValueError("Sum of weights must be positive.")

    total_cents = int((total_q * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    sign = -1 if total_cents < 0 else 1
    abs_cents = abs(total_cents)

    floors: list[int] = []
    rems: list[tuple[Decimal, int]] = []
    for idx, w in enumerate(weights):
        if w < 0:
            raise ValueError("Negative weight is not allowed.")
        exact = (Decimal(abs_cents) * w) / w_sum
        fl = int(exact.to_integral_value(rounding=ROUND_FLOOR))
        floors.append(fl)
        rems.append((exact - Decimal(fl), idx))

    leftover = abs_cents - sum(floors)
    rems.sort(key=lambda item: (-item[0], item[1]))
    for i in range(leftover):
        floors[rems[i][1]] += 1

    return [(Decimal(c * sign) / Decimal("100")).quantize(CENT) for c in floors]


def calculate_split(
    gross_amount: Decimal,
    deduction_pct: Decimal,
    mode: str,
    normalize_pct: bool,
    partners: list[dict],
) -> dict:
    if gross_amount < 0:
        raise ValueError("Amount cannot be negative.")
    if deduction_pct < 0 or deduction_pct >= Decimal("100"):
        raise ValueError("Deduction must be between 0% and less than 100%.")
    if not partners:
        raise ValueError("At least one partner is required.")

    weights = [_parse_decimal(p["value"]) for p in partners]
    if any(w < 0 for w in weights):
        raise ValueError("Partner values cannot be negative.")
    w_sum = sum(weights, Decimal("0"))
    if w_sum <= 0:
        raise ValueError("Sum of partner values must be greater than zero.")
    if mode == "percent" and not normalize_pct and abs(w_sum - Decimal("100")) > Decimal("0.001"):
        raise ValueError(f"PCT_SUM:{w_sum:.2f}")

    ded_amt = _money(gross_amount * (deduction_pct / Decimal("100")))
    net_pool = _money(gross_amount - ded_amt)
    payouts = allocate_amount(net_pool, weights)

    rows = []
    for p, w, payout in zip(partners, weights, payouts):
        share_pct = (w / w_sum) * Decimal("100")
        raw_payout = _money(net_pool * (w / w_sum))
        rows.append({
            "name": p["name"],
            "input_val": w,
            "share_pct": share_pct,
            "payout": payout,
            "rounding_adj": payout - raw_payout,
        })

    return {
        "gross_amount": _money(gross_amount),
        "deduction_pct": deduction_pct,
        "deduction_amt": ded_amt,
        "net_pool": net_pool,
        "mode": mode,
        "weight_sum": w_sum,
        "rows": rows,
        "payout_sum": sum(payouts, Decimal("0.00")),
    }


# ---------------------------------------------------------------------------
# Słownik interfejsu (PL / EN)
# ---------------------------------------------------------------------------

TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Podatki, akcyza i podział udziałów",
        "banner_title": "KALKULATOR PODATKÓW, AKCYZY I PODZIAŁU — SAKS BETA",
        "banner_sub": "Edytowalne stawki PL / międzynarodowe, podział udziałów oraz raporty JSON / CSV / TXT / MD / E-mail",
        "profile_lbl": "Profil:",
        "currency_lbl": "Waluta:",
        "auto_save_lbl": "Auto-zapis do JSON",
        "lang_btn": "EN",
        "close_btn": "Zamknij",
        "disclaimer": "Uwaga: domyślne stawki to edytowalne szablony — przed rozliczeniem sprawdź aktualne przepisy.",
        "ready": "Gotowy | Pamięć: data/calc/tax_split_memory.json",
        "err_title": "SAKS Beta — Błąd",
        "info_title": "SAKS Beta",
        "saved_json": "Zapisano do JSON: data/calc/tax_split_memory.json ({n} wpisów)",
        "saved_err": "Nie udało się zapisać pliku w katalogu data/calc/.",
        "copied_ok": "Skopiowano do schowka.",
        "sent_to_split": "Przekazano kwotę {amt} do zakładki 3. Podział.",
        "no_result_yet": "Najpierw wykonaj obliczenie.",
        "export_ok": "Zapisano plik: {name}",
        "del_confirm": "Usunąć zaznaczony wpis?",
        "unsaved_prof_q": "W zakładce Profile są niezapisane zmiany. Zamknąć bez zapisywania?",
        "note_lbl": "Opis (opcjonalnie):",
        # Zakładki (krótkie, zawsze widoczne w 100%)
        "tab_vat": "1. VAT",
        "tab_excise": "2. Akcyza",
        "tab_split": "3. Podział",
        "tab_profiles": "4. Profile",
        "tab_history": "5. Historia JSON",
        # Przyciski
        "btn_calc": "Oblicz",
        "btn_save_json": "Do JSON",
        "btn_copy": "Kopiuj",
        "btn_txt": ".TXT",
        "btn_md": ".MD",
        "btn_email": "E-mail",
        "btn_send_net": "Netto → Podział",
        "btn_send_gross": "Brutto → Podział",
        "btn_send_base": "Podstawa → Podział",
        "btn_send_grand": "Końcowa → Podział",
        "btn_add": "Dodaj",
        "btn_update": "Zaktualizuj",
        "btn_remove": "Usuń",
        "btn_new_prof": "Nowy profil",
        "btn_del_prof": "Usuń profil",
        "btn_save_prof": "Zapisz profile i stawki do JSON",
        "btn_export_json": "Eksport .JSON",
        "btn_export_csv": "Eksport .CSV",
        "btn_export_txt": "Eksport .TXT",
        "btn_export_md": "Eksport .MD",
        "btn_send_email": "Wyślij e-mail",
        "btn_clear_hist": "Wyczyść historię",
        "btn_del_hist": "Usuń wpis",
        "btn_reload_json": "Odśwież z JSON",
        # VAT
        "vat_amount": "Kwota jednostkowa:",
        "vat_qty": "Ilość:",
        "vat_dir": "Kierunek:",
        "vat_n2g": "Netto → Brutto",
        "vat_g2n": "Brutto → Netto",
        "vat_preset": "Szablon stawki:",
        "vat_rate": "Stawka VAT (%):",
        "vat_col_item": "Pozycja",
        "vat_col_total": "Razem",
        "vat_col_unit": "Na jednostkę",
        "row_net": "Kwota netto",
        "row_vat": "Podatek VAT",
        "row_gross": "Kwota brutto",
        # Akcyza
        "ex_base": "Podstawa jednostkowa:",
        "ex_qty": "Ilość jednostek:",
        "ex_preset": "Szablon akcyzy:",
        "ex_mode": "Tryb akcyzy:",
        "ex_mode_none": "Brak akcyzy",
        "ex_mode_pct": "Procentowa (%)",
        "ex_mode_unit": "Kwotowa (na jedn.)",
        "ex_val": "Wartość akcyzy:",
        "ex_other_preset": "Inny podatek (szablon):",
        "ex_other_pct": "Inny podatek / opłata (%):",
        "ex_other_on_ex": "Licz inny podatek również od akcyzy",
        "ex_vat_preset": "Szablon VAT:",
        "ex_vat_pct": "Stawka VAT (%):",
        "ex_vat_on_ex": "VAT liczony od (podstawa + akcyza + opłata)",
        "ex_col_item": "Składnik",
        "ex_col_base": "Podstawa",
        "ex_col_amt": "Kwota",
        "ex_row_base": "Podstawa bazowa",
        "ex_row_excise": "Akcyza",
        "ex_row_other": "Inny podatek / opłata",
        "ex_row_vat": "Podatek VAT",
        "ex_row_total_tax": "Suma podatków i opłat",
        "ex_row_grand": "Kwota końcowa (Brutto)",
        "ex_row_eff": "Efektywne obciążenie (%)",
        # Podział
        "sp_amount": "Kwota do podziału:",
        "sp_ded_preset": "Odliczenie (szablon):",
        "sp_ded_pct": "Odliczenie przed podziałem (%):",
        "sp_mode": "Metoda podziału:",
        "sp_mode_pct": "Udziały (%)",
        "sp_mode_contrib": "Wkład kwotowy",
        "sp_mode_weight": "Wagi (np. 3 : 2 : 1)",
        "sp_norm_chk": "Normalizuj udziały %, gdy suma ≠ 100%",
        "sp_partner_name": "Wspólnik:",
        "sp_partner_val": "Wartość:",
        "sp_col_name": "Nazwa",
        "sp_col_in": "Wpisano",
        "sp_col_share": "Udział %",
        "sp_col_payout": "Wypłata",
        "sp_col_adj": "Korekta gr.",
        "sp_ded_row": "Odliczenie przed podziałem",
        "sp_pool_row": "Pula netto do podziału",
        "sp_sum_row": "SUMA WYPŁAT",
        "sp_err_pct_sum": "Suma udziałów wynosi {s}% zamiast 100%. Popraw wartości albo zaznacz normalizację.",
        # Profile
        "pf_hint": "Edytuj dowolne stawki (np. zmień VAT z 8 na 9 albo dodaj własny profil PL_2027 / DE) i kliknij przycisk zapisu na dole.",
        "pf_code": "Kod profilu:",
        "pf_label": "Nazwa profilu:",
        "pf_cur": "Waluta:",
        "pf_vat_on_ex": "Domyślnie: VAT liczony także od akcyzy",
        "pf_sec_vat": "Stawki VAT / Sales Tax",
        "pf_sec_ex": "Szablony akcyzy",
        "pf_sec_other": "Inne podatki i opłaty",
        "pf_name": "Nazwa:",
        "pf_rate": "Stawka:",
        "pf_mode": "Tryb:",
        "pf_unit": "Jedn.:",
        "pf_new_prompt": "Podaj krótki kod nowego profilu (np. PL_2027, DE, UK):",
        "pf_err_last": "Nie można usunąć jedynego profilu.",
        "pf_saved_ok": "Zapisano profile i stawki w data/calc/tax_split_memory.json.",
        "pf_dirty_badge": "● niezapisane zmiany",
        # Historia
        "hi_path_lbl": "Plik JSON: {path}",
        "hi_count_fmt": "Liczba wpisów: {n}",
        "hi_col_time": "Czas",
        "hi_col_type": "Moduł",
        "hi_col_prof": "Profil",
        "hi_col_sum": "Podsumowanie",
        "hi_detail_lbl": "Podgląd rekordu JSON (wybrany wpis):",
        "hi_clear_q": "Wyczyścić całą historię obliczeń z pliku JSON?",
        "hi_empty_sel": "Wybierz wpis na liście.",
        "hi_no_hist": "Historia jest pusta — najpierw wykonaj obliczenie.",
        # E-mail
        "em_title": "Wyślij raport e-mail (mailto:)",
        "em_to": "Odbiorca (opcjonalnie):",
        "em_subject": "Temat:",
        "em_scope": "Zakres:",
        "em_scope_sel": "Zaznaczony wpis",
        "em_scope_all": "Cała historia",
        "em_body_lbl": "Treść wiadomości (możesz edytować przed wysłaniem):",
        "em_send_btn": "Otwórz w programie pocztowym",
        "em_copy_btn": "Kopiuj treść",
        "em_cancel_btn": "Anuluj",
        "em_opened": "Otwarto domyślny program pocztowy.",
        "em_truncated": "Raport był zbyt długi dla mailto: — otwarto skróconą wersję, a pełną treść skopiowano do schowka (Ctrl+V).",
        "em_open_err": "Nie udało się otworzyć programu pocztowego. Użyj przycisku 'Kopiuj treść'.",
        "em_bad_email": "Nieprawidłowy format adresu e-mail.",
        # Raporty
        "rep_title_single": "SAKS Beta — Raport obliczeń",
        "rep_title_hist": "SAKS Beta — Historia obliczeń",
        "rep_generated": "Wygenerowano",
        "rep_profile": "Profil",
        "rep_currency": "Waluta",
        "rep_note": "Opis",
        "rep_inputs": "Dane wejściowe",
        "rep_results": "Wyniki",
        "rep_field": "Parametr",
        "rep_value": "Wartość",
        "rep_empty": "Brak zapisanych obliczeń.",
        "rep_payouts": "Podział wypłat",
    },
    "en": {
        "win_title": "SAKS Beta — Taxes, Excise & Investor Split",
        "banner_title": "TAX, EXCISE & SPLIT CALCULATOR — SAKS BETA",
        "banner_sub": "Editable PL / international rates, partner split & JSON / CSV / TXT / MD / E-mail reports",
        "profile_lbl": "Profile:",
        "currency_lbl": "Currency:",
        "auto_save_lbl": "Auto-save to JSON",
        "lang_btn": "PL",
        "close_btn": "Close",
        "disclaimer": "Note: default rates are editable templates — verify current tax laws before filing.",
        "ready": "Ready | Memory: data/calc/tax_split_memory.json",
        "err_title": "SAKS Beta — Error",
        "info_title": "SAKS Beta",
        "saved_json": "Saved to JSON: data/calc/tax_split_memory.json ({n} entries)",
        "saved_err": "Could not write file inside data/calc/.",
        "copied_ok": "Copied to clipboard.",
        "sent_to_split": "Sent {amt} to tab 3. Split.",
        "no_result_yet": "Run a calculation first.",
        "export_ok": "Saved file: {name}",
        "del_confirm": "Delete selected entry?",
        "unsaved_prof_q": "There are unsaved changes in Profiles. Close without saving?",
        "note_lbl": "Description (optional):",
        # Tabs (short, always 100% visible)
        "tab_vat": "1. VAT",
        "tab_excise": "2. Excise",
        "tab_split": "3. Split",
        "tab_profiles": "4. Profiles",
        "tab_history": "5. JSON History",
        # Buttons
        "btn_calc": "Calculate",
        "btn_save_json": "To JSON",
        "btn_copy": "Copy",
        "btn_txt": ".TXT",
        "btn_md": ".MD",
        "btn_email": "E-mail",
        "btn_send_net": "Net → Split",
        "btn_send_gross": "Gross → Split",
        "btn_send_base": "Base → Split",
        "btn_send_grand": "Final → Split",
        "btn_add": "Add",
        "btn_update": "Update",
        "btn_remove": "Remove",
        "btn_new_prof": "New profile",
        "btn_del_prof": "Delete profile",
        "btn_save_prof": "Save profiles & rates to JSON",
        "btn_export_json": "Export .JSON",
        "btn_export_csv": "Export .CSV",
        "btn_export_txt": "Export .TXT",
        "btn_export_md": "Export .MD",
        "btn_send_email": "Send e-mail",
        "btn_clear_hist": "Clear history",
        "btn_del_hist": "Delete entry",
        "btn_reload_json": "Reload JSON",
        # VAT
        "vat_amount": "Unit amount:",
        "vat_qty": "Quantity:",
        "vat_dir": "Direction:",
        "vat_n2g": "Net → Gross",
        "vat_g2n": "Gross → Net",
        "vat_preset": "Rate preset:",
        "vat_rate": "VAT / Tax rate (%):",
        "vat_col_item": "Item",
        "vat_col_total": "Total",
        "vat_col_unit": "Per unit",
        "row_net": "Net amount",
        "row_vat": "VAT / Sales tax",
        "row_gross": "Gross amount",
        # Excise
        "ex_base": "Unit base amount:",
        "ex_qty": "Quantity:",
        "ex_preset": "Excise preset:",
        "ex_mode": "Excise mode:",
        "ex_mode_none": "No excise",
        "ex_mode_pct": "Percent (%)",
        "ex_mode_unit": "Fixed per unit",
        "ex_val": "Excise value:",
        "ex_other_preset": "Other tax (preset):",
        "ex_other_pct": "Other tax / fee (%):",
        "ex_other_on_ex": "Apply other tax on excise too",
        "ex_vat_preset": "VAT preset:",
        "ex_vat_pct": "VAT / Sales tax (%):",
        "ex_vat_on_ex": "Apply VAT on (base + excise + other)",
        "ex_col_item": "Component",
        "ex_col_base": "Base",
        "ex_col_amt": "Amount",
        "ex_row_base": "Base total",
        "ex_row_excise": "Excise",
        "ex_row_other": "Other tax / fee",
        "ex_row_vat": "VAT / Sales tax",
        "ex_row_total_tax": "Total taxes & fees",
        "ex_row_grand": "Final total (Gross)",
        "ex_row_eff": "Effective tax rate (%)",
        # Split
        "sp_amount": "Amount to split:",
        "sp_ded_preset": "Deduction (preset):",
        "sp_ded_pct": "Pre-split deduction (%):",
        "sp_mode": "Split method:",
        "sp_mode_pct": "Shares (%)",
        "sp_mode_contrib": "Capital contribution",
        "sp_mode_weight": "Weights (e.g. 3 : 2 : 1)",
        "sp_norm_chk": "Normalize % shares if sum ≠ 100%",
        "sp_partner_name": "Partner:",
        "sp_partner_val": "Value:",
        "sp_col_name": "Name",
        "sp_col_in": "Input",
        "sp_col_share": "Share %",
        "sp_col_payout": "Payout",
        "sp_col_adj": "Rounding adj.",
        "sp_ded_row": "Pre-split deduction",
        "sp_pool_row": "Net pool to split",
        "sp_sum_row": "TOTAL PAYOUTS",
        "sp_err_pct_sum": "Share sum is {s}% instead of 100%. Adjust values or enable normalization.",
        # Profiles
        "pf_hint": "Edit any rate (e.g. change VAT from 8 to 9 or add a custom PL_2027 / DE profile) and click Save below.",
        "pf_code": "Profile code:",
        "pf_label": "Profile label:",
        "pf_cur": "Currency:",
        "pf_vat_on_ex": "Default: VAT also applies on excise",
        "pf_sec_vat": "VAT / Sales Tax rates",
        "pf_sec_ex": "Excise presets",
        "pf_sec_other": "Other taxes & fees",
        "pf_name": "Name:",
        "pf_rate": "Rate:",
        "pf_mode": "Mode:",
        "pf_unit": "Unit:",
        "pf_new_prompt": "Enter short code for new profile (e.g. PL_2027, DE, UK):",
        "pf_err_last": "Cannot delete the only remaining profile.",
        "pf_saved_ok": "Saved profiles and rates to data/calc/tax_split_memory.json.",
        "pf_dirty_badge": "● unsaved changes",
        # History
        "hi_path_lbl": "JSON file: {path}",
        "hi_count_fmt": "Entries: {n}",
        "hi_col_time": "Time",
        "hi_col_type": "Module",
        "hi_col_prof": "Profile",
        "hi_col_sum": "Summary",
        "hi_detail_lbl": "JSON record preview (selected entry):",
        "hi_clear_q": "Clear entire calculation history from JSON file?",
        "hi_empty_sel": "Select an entry from the list.",
        "hi_no_hist": "History is empty — run a calculation first.",
        # E-mail
        "em_title": "Send Report via E-mail (mailto:)",
        "em_to": "Recipient (optional):",
        "em_subject": "Subject:",
        "em_scope": "Scope:",
        "em_scope_sel": "Selected entry",
        "em_scope_all": "Entire history",
        "em_body_lbl": "Message body (editable before opening mail client):",
        "em_send_btn": "Open in mail client",
        "em_copy_btn": "Copy body",
        "em_cancel_btn": "Cancel",
        "em_opened": "Opened default mail client.",
        "em_truncated": "Report exceeded mailto: URL limit — opened shortened body and copied the full text to clipboard (Ctrl+V).",
        "em_open_err": "Could not open mail client. Use the 'Copy body' button instead.",
        "em_bad_email": "Invalid e-mail address format.",
        # Reports
        "rep_title_single": "SAKS Beta — Calculation Report",
        "rep_title_hist": "SAKS Beta — Calculation History",
        "rep_generated": "Generated",
        "rep_profile": "Profile",
        "rep_currency": "Currency",
        "rep_note": "Description",
        "rep_inputs": "Inputs",
        "rep_results": "Results",
        "rep_field": "Field",
        "rep_value": "Value",
        "rep_empty": "No saved calculations.",
        "rep_payouts": "Payout breakdown",
    },
}


# ---------------------------------------------------------------------------
# Formatory raportów (TXT i Markdown)
# ---------------------------------------------------------------------------

def format_record_text(record: dict, lang: str = "pl") -> str:
    t = TEXTS[lang]
    lines = [
        f"{t['rep_title_single']} ({str(record.get('type', '')).upper()})",
        "=" * 54,
        f"{t['rep_generated']}: {record.get('timestamp', _now_str())}",
        f"{t['rep_profile']}: {record.get('profile', '-')}",
        f"{t['rep_currency']}: {record.get('currency', '-')}",
    ]
    note = str(record.get("note", "")).strip()
    if note:
        lines.append(f"{t['rep_note']}: {note}")
    lines.append(f"\n[{t['rep_inputs']}]")
    for k, v in record.get("inputs", {}).items():
        if isinstance(v, list):
            parts = ", ".join(f"{p.get('name', '?')}={p.get('value', '?')}" for p in v if isinstance(p, dict))
            lines.append(f"  - {k}: {parts}")
        else:
            lines.append(f"  - {k}: {v}")

    lines.append(f"\n[{t['rep_results']}]")
    for k, v in record.get("results", {}).items():
        if k == "payouts" and isinstance(v, list):
            lines.append(f"  {t['rep_payouts']}:")
            for p in v:
                if isinstance(p, dict):
                    lines.append(
                        f"    * {p.get('name', '?')}: {p.get('payout', '0.00')} {record.get('currency', '')} "
                        f"({p.get('share_pct', '0.00')}%, adj {p.get('rounding_adj', '+0.00')})"
                    )
        else:
            lines.append(f"  - {k}: {v}")

    lines.append("")
    lines.append(f"Summary: {record.get('summary', '')}")
    lines.append("— SAKS Beta (Kajotte Studio)")
    return "\n".join(lines)


def format_history_text(records: list[dict], profile: str, lang: str = "pl") -> str:
    t = TEXTS[lang]
    if not records:
        return t["rep_empty"]
    header = [
        t["rep_title_hist"],
        "=" * 54,
        f"{t['rep_generated']}: {_now_str()}",
        f"{t['rep_profile']}: {profile}",
        f"{t['hi_count_fmt'].format(n=len(records))}",
        "",
    ]
    blocks = []
    for idx, rec in enumerate(records, start=1):
        blocks.append(f"--- #{idx} ---\n{format_record_text(rec, lang=lang)}")
    return "\n".join(header) + "\n\n".join(blocks) + "\n"


def format_record_markdown(record: dict, lang: str = "pl") -> str:
    t = TEXTS[lang]
    rec_type = str(record.get("type", "")).upper()
    lines = [
        f"# {t['rep_title_single']} ({rec_type})",
        "",
        f"- **{t['rep_generated']}:** {_md_cell(record.get('timestamp', _now_str()))}",
        f"- **{t['rep_profile']}:** `{_md_cell(record.get('profile', '-'))}`",
        f"- **{t['rep_currency']}:** `{_md_cell(record.get('currency', '-'))}`",
    ]
    note = str(record.get("note", "")).strip()
    if note:
        lines.append(f"- **{t['rep_note']}:** {_md_cell(note)}")

    lines.extend(["", f"## {t['rep_inputs']}", "", f"| {t['rep_field']} | {t['rep_value']} |", "| --- | --- |"])
    for k, v in record.get("inputs", {}).items():
        if isinstance(v, list):
            val_txt = ", ".join(f"{p.get('name', '?')}={p.get('value', '?')}" for p in v if isinstance(p, dict))
        else:
            val_txt = str(v)
        lines.append(f"| `{_md_cell(k)}` | {_md_cell(val_txt)} |")

    lines.extend(["", f"## {t['rep_results']}", "", f"| {t['rep_field']} | {t['rep_value']} |", "| --- | --- |"])
    payouts_list = None
    for k, v in record.get("results", {}).items():
        if k == "payouts" and isinstance(v, list):
            payouts_list = v
        else:
            lines.append(f"| `{_md_cell(k)}` | `{_md_cell(v)}` |")

    if payouts_list:
        cur = _md_cell(record.get("currency", ""))
        lines.extend([
            "",
            f"### {t['rep_payouts']}",
            "",
            f"| {t['sp_col_name']} | {t['sp_col_share']} | {t['sp_col_payout']} | {t['sp_col_adj']} |",
            "| --- | ---: | ---: | ---: |",
        ])
        for p in payouts_list:
            if isinstance(p, dict):
                lines.append(
                    f"| {_md_cell(p.get('name', '?'))} | {_md_cell(p.get('share_pct', '0.00'))}% "
                    f"| **{_md_cell(p.get('payout', '0.00'))} {cur}** | {_md_cell(p.get('rounding_adj', '+0.00'))} |"
                )

    lines.extend(["", f"> {_md_cell(record.get('summary', ''))}", "", "*SAKS Beta — Kajotte Studio (GNU GPLv3)*"])
    return "\n".join(lines) + "\n"


def format_history_markdown(records: list[dict], profile: str, lang: str = "pl") -> str:
    t = TEXTS[lang]
    if not records:
        return f"# {t['rep_title_hist']}\n\n{t['rep_empty']}\n"
    lines = [
        f"# {t['rep_title_hist']}",
        "",
        f"- **{t['rep_generated']}:** {_now_str()}",
        f"- **{t['rep_profile']}:** `{_md_cell(profile)}`",
        f"- **{t['hi_count_fmt'].format(n=len(records))}**",
        "",
        f"| # | {t['hi_col_time']} | {t['hi_col_type']} | {t['hi_col_prof']} | {t['hi_col_sum']} |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for idx, rec in enumerate(records, start=1):
        lines.append(
            f"| {idx} | {_md_cell(rec.get('timestamp', ''))} | `{_md_cell(rec.get('type', ''))}` "
            f"| `{_md_cell(rec.get('profile', ''))}` | {_md_cell(rec.get('summary', ''))} |"
        )
    lines.append("")
    for idx, rec in enumerate(records, start=1):
        sub = format_record_markdown(rec, lang=lang).replace("# ", "### ", 1).replace("\n## ", "\n#### ")
        lines.append(f"---\n\n## #{idx}\n\n{sub}")
    return "\n".join(lines)


class SAKSTaxSplitApp:
    """Moduł obliczeniowy SAKS Beta: podatki, akcyza, podział udziałów oraz zapis do JSON/CSV/TXT/MD/E-mail."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.mem = load_memory()
        self.active_profile_code: str = self.mem["active_profile"]
        self.current_tab_idx = 0
        self.profile_dirty = False

        self.ui_font = _pick_ui_font(self.root)
        self.mono_font = _pick_mono_font(self.root)

        self.last_vat_res: dict | None = None
        self.last_ex_res: dict | None = None
        self.last_sp_res: dict | None = None
        self.last_vat_record: dict | None = None
        self.last_ex_record: dict | None = None
        self.last_sp_record: dict | None = None

        self.root.title(self._t("win_title"))
        self.root.configure(bg=C_BG)
        self.root.minsize(880, 620)
        self.root.protocol("WM_DELETE_WINDOW", self._close_app)
        _fit_and_center(self.root, 1100, 740)

        self._init_styles()
        self._init_vars()
        self._build_ui()
        self._refresh_profile_selectors(preserve_inputs=False)
        self._load_profile_editor()
        self._refresh_partners_tree()
        self._refresh_history_tree(auto_select_first=True)
        self._select_tab(0)
        self._bind_shortcuts()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _active_profile(self) -> dict:
        return self.mem["profiles"][self.active_profile_code]

    def _currency(self) -> str:
        return self.currency_var.get().strip() or self._active_profile().get("currency", "PLN")

    def _make_btn(
        self,
        parent: tk.Misc,
        text: str,
        cmd,
        bg: str = C_BAR,
        fg: str = C_TEXT,
        active_bg: str | None = None,
        bold: bool = False,
        padx: int = 10,
        pady: int = 4,
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            activebackground=active_bg or bg,
            activeforeground=fg,
            font=(self.ui_font, 8, "bold" if bold else "normal"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=C_BORDER if bg in (C_BAR, C_CARD) else bg,
            padx=padx,
            pady=pady,
            cursor="hand2",
            command=cmd,
        )

    def _init_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "SAKS.Treeview",
            background=C_CARD,
            foreground=C_TEXT,
            fieldbackground=C_CARD,
            rowheight=26,
            font=(self.ui_font, 9),
            bordercolor=C_BORDER,
            borderwidth=1,
        )
        style.configure(
            "SAKS.Treeview.Heading",
            background=C_NAVY_SOFT,
            foreground="#f8fafc",
            font=(self.ui_font, 9, "bold"),
            padding=(6, 6),
            relief="flat",
        )
        style.map("SAKS.Treeview.Heading", background=[("active", C_NAVY_HOVER)])
        style.map(
            "SAKS.Treeview",
            background=[("selected", "#dbeafe")],
            foreground=[("selected", C_NAVY)],
        )
        style.configure("SAKS.TCombobox", fieldbackground=C_CARD, background=C_BAR, padding=3)

    def _init_vars(self) -> None:
        prof = self._active_profile()
        self.profile_var = tk.StringVar(value=self.active_profile_code)
        self.currency_var = tk.StringVar(value=prof.get("currency", "PLN"))
        self.auto_save_var = tk.BooleanVar(value=bool(self.mem.get("settings", {}).get("auto_save_calculations", True)))
        self.status_var = tk.StringVar(value=self._t("ready"))

        # VAT
        self.vat_note_var = tk.StringVar(value="")
        self.vat_amount_var = tk.StringVar(value="1000")
        self.vat_qty_var = tk.StringVar(value="1")
        self.vat_dir_var = tk.StringVar(value="net_to_gross")
        self.vat_preset_var = tk.StringVar(value="")
        self.vat_rate_var = tk.StringVar(value="23")

        # Akcyza i inne podatki
        self.ex_note_var = tk.StringVar(value="")
        self.ex_base_var = tk.StringVar(value="100")
        self.ex_qty_var = tk.StringVar(value="10")
        self.ex_preset_var = tk.StringVar(value="")
        self.ex_mode_var = tk.StringVar(value="percent")
        self.ex_val_var = tk.StringVar(value="18.6")
        self.ex_other_preset_var = tk.StringVar(value="")
        self.ex_other_pct_var = tk.StringVar(value="0")
        self.ex_other_on_ex_var = tk.BooleanVar(value=False)
        self.ex_vat_preset_var = tk.StringVar(value="")
        self.ex_vat_pct_var = tk.StringVar(value="23")
        self.ex_vat_on_ex_var = tk.BooleanVar(value=bool(prof.get("default_vat_on_excise", True)))

        # Podział
        self.sp_note_var = tk.StringVar(value="")
        self.sp_amount_var = tk.StringVar(value="10000")
        self.sp_ded_preset_var = tk.StringVar(value="")
        self.sp_ded_pct_var = tk.StringVar(value="0")
        self.sp_mode_var = tk.StringVar(value="percent")
        self.sp_norm_var = tk.BooleanVar(value=True)
        self.sp_partner_name_var = tk.StringVar(value="")
        self.sp_partner_val_var = tk.StringVar(value="")

        # Edytor profili
        self.pf_label_var = tk.StringVar(value="")
        self.pf_cur_var = tk.StringVar(value="")
        self.pf_vat_on_ex_var = tk.BooleanVar(value=True)
        self.pf_vat_name_var = tk.StringVar(value="")
        self.pf_vat_rate_var = tk.StringVar(value="")
        self.pf_ex_name_var = tk.StringVar(value="")
        self.pf_ex_mode_var = tk.StringVar(value="percent")
        self.pf_ex_rate_var = tk.StringVar(value="")
        self.pf_ex_unit_var = tk.StringVar(value="%")
        self.pf_oth_name_var = tk.StringVar(value="")
        self.pf_oth_rate_var = tk.StringVar(value="")

    def _bind_shortcuts(self) -> None:
        for i in range(5):
            self.root.bind(f"<Control-Key-{i + 1}>", lambda _e, idx=i: self._select_tab(idx))

    def _close_app(self) -> None:
        if self.profile_dirty:
            if not messagebox.askyesno(self._t("info_title"), self._t("unsaved_prof_q"), parent=self.root):
                return
        self.root.destroy()

    def _build_ui(self) -> None:
        # 1. Baner (bez sztywnego height — bezpieczny przy skalowaniu DPI)
        banner = tk.Frame(self.root, bg=C_NAVY, padx=16, pady=10)
        banner.pack(side="top", fill="x")

        title_box = tk.Frame(banner, bg=C_NAVY)
        title_box.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_box,
            text=self._t("banner_title"),
            bg=C_NAVY,
            fg="#f8fafc",
            font=(self.ui_font, 12, "bold"),
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text=self._t("banner_sub"),
            bg=C_NAVY,
            fg="#cbd5e1",
            font=(self.ui_font, 8),
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        right_ctrl = tk.Frame(banner, bg=C_NAVY)
        right_ctrl.pack(side="right", padx=(12, 0))
        self._make_btn(
            right_ctrl, self._t("lang_btn"), self._toggle_language,
            bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, bold=True, padx=12, pady=5,
        ).pack(side="left", padx=(0, 8))
        self._make_btn(
            right_ctrl, self._t("close_btn"), self._close_app,
            bg=C_RED, fg="#ffffff", active_bg="#7f1d1d", bold=True, padx=14, pady=5,
        ).pack(side="left")

        # Cienki bursztynowy pasek akcentujący
        tk.Frame(self.root, bg=C_AMBER, height=3).pack(side="top", fill="x")

        # 2. Pasek globalny (profil, waluta, auto-zapis)
        topbar = tk.Frame(self.root, bg=C_BAR, padx=14, pady=6)
        topbar.pack(side="top", fill="x")

        tk.Label(topbar, text=self._t("profile_lbl"), bg=C_BAR, fg=C_TEXT, font=(self.ui_font, 9, "bold")).pack(side="left")
        self.profile_cb = ttk.Combobox(topbar, textvariable=self.profile_var, state="readonly", width=14, style="SAKS.TCombobox")
        self.profile_cb.pack(side="left", padx=(5, 14))
        self.profile_cb.bind("<<ComboboxSelected>>", self._on_profile_changed)

        tk.Label(topbar, text=self._t("currency_lbl"), bg=C_BAR, fg=C_TEXT, font=(self.ui_font, 9, "bold")).pack(side="left")
        tk.Entry(
            topbar, textvariable=self.currency_var, width=7, bg=C_CARD, fg=C_TEXT,
            relief="solid", bd=1, font=(self.mono_font, 9),
        ).pack(side="left", padx=(5, 16))

        tk.Checkbutton(
            topbar, text=self._t("auto_save_lbl"), variable=self.auto_save_var,
            bg=C_BAR, fg=C_TEXT, activebackground=C_BAR, selectcolor=C_CARD,
            font=(self.ui_font, 9), command=self._on_auto_save_toggle,
        ).pack(side="left")

        tk.Label(
            topbar, text="Ctrl+1 … Ctrl+5", bg=C_BAR, fg=C_MUTED, font=(self.mono_font, 8),
        ).pack(side="right")

        # 3. Własny pasek zakładek — 5 równych przycisków, 100% widocznych na każdym OS i DPI
        tab_bar = tk.Frame(self.root, bg=C_NAVY_SOFT, padx=10, pady=0)
        tab_bar.pack(side="top", fill="x")
        tab_labels = [
            self._t("tab_vat"),
            self._t("tab_excise"),
            self._t("tab_split"),
            self._t("tab_profiles"),
            self._t("tab_history"),
        ]
        self.tab_buttons: list[tuple[tk.Button, tk.Frame]] = []
        for idx, lbl in enumerate(tab_labels):
            tab_bar.columnconfigure(idx, weight=1, uniform="saks_tabs")
            cell = tk.Frame(tab_bar, bg=C_NAVY_SOFT)
            cell.grid(row=0, column=idx, sticky="ew", padx=(0, 2 if idx < len(tab_labels) - 1 else 0), pady=(4, 0))
            btn = tk.Button(
                cell,
                text=lbl,
                relief="flat",
                bd=0,
                cursor="hand2",
                font=(self.ui_font, 9, "bold"),
                pady=8,
                command=lambda i=idx: self._select_tab(i),
            )
            btn.pack(fill="x")
            indicator = tk.Frame(cell, height=3, bg=C_NAVY_SOFT)
            indicator.pack(fill="x")
            self.tab_buttons.append((btn, indicator))

        # 4. Pasek statusu na dole
        footer = tk.Frame(self.root, bg=C_BAR, padx=14, pady=6)
        footer.pack(side="bottom", fill="x")
        tk.Frame(self.root, bg=C_BORDER, height=1).pack(side="bottom", fill="x")

        tk.Label(footer, textvariable=self.status_var, bg=C_BAR, fg=C_TEXT, font=(self.mono_font, 8), anchor="w").pack(side="left")
        tk.Label(footer, text=self._t("disclaimer"), bg=C_BAR, fg=C_WARN, font=(self.ui_font, 7), anchor="e").pack(side="right")

        # 5. Obszar treści dla zakładek
        self.content_area = tk.Frame(self.root, bg=C_BG)
        self.content_area.pack(fill="both", expand=True, padx=12, pady=10)
        self.content_area.rowconfigure(0, weight=1)
        self.content_area.columnconfigure(0, weight=1)

        self.tab_vat = tk.Frame(self.content_area, bg=C_BG)
        self.tab_ex = tk.Frame(self.content_area, bg=C_BG)
        self.tab_sp = tk.Frame(self.content_area, bg=C_BG)
        self.tab_pf = tk.Frame(self.content_area, bg=C_BG)
        self.tab_hi = tk.Frame(self.content_area, bg=C_BG)

        self.tab_frames = [self.tab_vat, self.tab_ex, self.tab_sp, self.tab_pf, self.tab_hi]
        for frame in self.tab_frames:
            frame.grid(row=0, column=0, sticky="nsew")

        self._build_vat_tab()
        self._build_excise_tab()
        self._build_split_tab()
        self._build_profiles_tab()
        self._build_history_tab()

    def _select_tab(self, idx: int) -> None:
        self.current_tab_idx = max(0, min(len(self.tab_frames) - 1, idx))
        for i, (btn, ind) in enumerate(self.tab_buttons):
            if i == self.current_tab_idx:
                btn.config(bg=C_CARD, fg=C_NAVY, activebackground=C_CARD, activeforeground=C_NAVY)
                ind.config(bg=C_AMBER)
            else:
                btn.config(bg=C_NAVY_SOFT, fg="#e2e8f0", activebackground=C_NAVY_HOVER, activeforeground="#ffffff")
                ind.config(bg=C_NAVY_SOFT)
        self.tab_frames[self.current_tab_idx].tkraise()
        if self.current_tab_idx == 4:
            self._refresh_history_tree(auto_select_first=True)

    def _configure_tree_tags(self, tree: ttk.Treeview) -> None:
        tree.tag_configure("even", background=C_CARD, foreground=C_TEXT)
        tree.tag_configure("odd", background=C_CARD_ALT, foreground=C_TEXT)
        tree.tag_configure("total", background="#fef3c7", foreground=C_NAVY, font=(self.ui_font, 9, "bold"))
        tree.tag_configure("meta", background="#eef2ff", foreground=C_NAVY_SOFT)

    # --- Zakładka 1: VAT ---
    def _build_vat_tab(self) -> None:
        form = tk.Frame(self.tab_vat, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=14, pady=12)
        form.pack(fill="x", pady=(0, 8))
        form.columnconfigure(5, weight=1)

        tk.Label(form, text=self._t("vat_amount"), bg=C_CARD, fg=C_TEXT, font=(self.ui_font, 9)).grid(row=0, column=0, sticky="w", pady=4)
        tk.Entry(form, textvariable=self.vat_amount_var, width=15, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=0, column=1, sticky="w", padx=(6, 16))

        tk.Label(form, text=self._t("vat_qty"), bg=C_CARD, fg=C_TEXT, font=(self.ui_font, 9)).grid(row=0, column=2, sticky="w")
        tk.Entry(form, textvariable=self.vat_qty_var, width=9, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=0, column=3, sticky="w", padx=(6, 16))

        dir_box = tk.Frame(form, bg=C_CARD)
        dir_box.grid(row=0, column=4, columnspan=2, sticky="w")
        tk.Label(dir_box, text=self._t("vat_dir"), bg=C_CARD, fg=C_TEXT, font=(self.ui_font, 9)).pack(side="left", padx=(0, 6))
        tk.Radiobutton(dir_box, text=self._t("vat_n2g"), variable=self.vat_dir_var, value="net_to_gross", bg=C_CARD, selectcolor=C_CARD).pack(side="left", padx=(0, 8))
        tk.Radiobutton(dir_box, text=self._t("vat_g2n"), variable=self.vat_dir_var, value="gross_to_net", bg=C_CARD, selectcolor=C_CARD).pack(side="left")

        tk.Label(form, text=self._t("vat_preset"), bg=C_CARD, fg=C_TEXT, font=(self.ui_font, 9)).grid(row=1, column=0, sticky="w", pady=5)
        self.vat_preset_cb = ttk.Combobox(form, textvariable=self.vat_preset_var, state="readonly", width=34, style="SAKS.TCombobox")
        self.vat_preset_cb.grid(row=1, column=1, columnspan=3, sticky="we", padx=(6, 16))
        self.vat_preset_cb.bind("<<ComboboxSelected>>", self._on_vat_preset_selected)

        tk.Label(form, text=self._t("vat_rate"), bg=C_CARD, fg=C_TEXT, font=(self.ui_font, 9)).grid(row=1, column=4, sticky="w")
        tk.Entry(form, textvariable=self.vat_rate_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=1, column=5, sticky="w", padx=6)

        tk.Label(form, text=self._t("note_lbl"), bg=C_CARD, fg=C_MUTED, font=(self.ui_font, 8)).grid(row=2, column=0, sticky="w", pady=(4, 0))
        tk.Entry(form, textvariable=self.vat_note_var, relief="solid", bd=1, font=(self.ui_font, 9)).grid(row=2, column=1, columnspan=5, sticky="ew", padx=(6, 0), pady=(4, 0))

        btns = tk.Frame(self.tab_vat, bg=C_BG)
        btns.pack(fill="x", pady=(0, 8))
        self._make_btn(btns, self._t("btn_calc"), self._calc_vat, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, padx=14, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_save_json"), lambda: self._manual_save("vat"), bg=C_AMBER, fg=C_NAVY, active_bg="#d08c2b", bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_copy"), lambda: self._copy_last("vat"), pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_txt"), lambda: self._export_single_text("vat"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_md"), lambda: self._export_single_md("vat"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_email"), lambda: self._open_email_dialog(single_kind="vat"), bg=C_NAVY_SOFT, fg="#ffffff", active_bg=C_NAVY_HOVER, pady=5).pack(side="left", padx=(0, 10))
        self._make_btn(btns, self._t("btn_send_gross"), lambda: self._send_to_split("vat_gross"), bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, pady=5).pack(side="right")
        self._make_btn(btns, self._t("btn_send_net"), lambda: self._send_to_split("vat_net"), bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, pady=5).pack(side="right", padx=(0, 5))

        tbl_wrap = tk.Frame(self.tab_vat, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        tbl_wrap.pack(fill="both", expand=True)
        self.vat_tree = ttk.Treeview(tbl_wrap, columns=("item", "total", "unit"), show="headings", style="SAKS.Treeview")
        self.vat_tree.heading("item", text=self._t("vat_col_item"))
        self.vat_tree.heading("total", text=self._t("vat_col_total"))
        self.vat_tree.heading("unit", text=self._t("vat_col_unit"))
        self.vat_tree.column("item", width=340, anchor="w")
        self.vat_tree.column("total", width=220, anchor="e")
        self.vat_tree.column("unit", width=220, anchor="e")
        self._configure_tree_tags(self.vat_tree)
        sc = ttk.Scrollbar(tbl_wrap, orient="vertical", command=self.vat_tree.yview)
        self.vat_tree.configure(yscrollcommand=sc.set)
        self.vat_tree.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")

    # --- Zakładka 2: Akcyza i inne podatki ---
    def _build_excise_tab(self) -> None:
        form = tk.Frame(self.tab_ex, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=14, pady=10)
        form.pack(fill="x", pady=(0, 8))
        form.columnconfigure(2, weight=1)

        tk.Label(form, text=self._t("ex_base"), bg=C_CARD).grid(row=0, column=0, sticky="w", pady=3)
        tk.Entry(form, textvariable=self.ex_base_var, width=14, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=0, column=1, sticky="w", padx=(6, 14))
        qty_box = tk.Frame(form, bg=C_CARD)
        qty_box.grid(row=0, column=2, columnspan=3, sticky="w")
        tk.Label(qty_box, text=self._t("ex_qty"), bg=C_CARD).pack(side="left")
        tk.Entry(qty_box, textvariable=self.ex_qty_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).pack(side="left", padx=(6, 16))
        tk.Label(qty_box, text=self._t("ex_mode"), bg=C_CARD).pack(side="left", padx=(0, 4))
        tk.Radiobutton(qty_box, text=self._t("ex_mode_none"), variable=self.ex_mode_var, value="none", bg=C_CARD, selectcolor=C_CARD).pack(side="left")
        tk.Radiobutton(qty_box, text=self._t("ex_mode_pct"), variable=self.ex_mode_var, value="percent", bg=C_CARD, selectcolor=C_CARD).pack(side="left")
        tk.Radiobutton(qty_box, text=self._t("ex_mode_unit"), variable=self.ex_mode_var, value="fixed_unit", bg=C_CARD, selectcolor=C_CARD).pack(side="left")

        tk.Label(form, text=self._t("ex_preset"), bg=C_CARD).grid(row=1, column=0, sticky="w", pady=3)
        self.ex_preset_cb = ttk.Combobox(form, textvariable=self.ex_preset_var, state="readonly", width=34, style="SAKS.TCombobox")
        self.ex_preset_cb.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 12))
        self.ex_preset_cb.bind("<<ComboboxSelected>>", self._on_ex_preset_selected)
        tk.Label(form, text=self._t("ex_val"), bg=C_CARD).grid(row=1, column=3, sticky="w")
        tk.Entry(form, textvariable=self.ex_val_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=1, column=4, sticky="w", padx=6)

        tk.Label(form, text=self._t("ex_other_preset"), bg=C_CARD).grid(row=2, column=0, sticky="w", pady=3)
        self.ex_other_cb = ttk.Combobox(form, textvariable=self.ex_other_preset_var, state="readonly", width=34, style="SAKS.TCombobox")
        self.ex_other_cb.grid(row=2, column=1, columnspan=2, sticky="ew", padx=(6, 12))
        self.ex_other_cb.bind("<<ComboboxSelected>>", self._on_ex_other_selected)
        tk.Label(form, text=self._t("ex_other_pct"), bg=C_CARD).grid(row=2, column=3, sticky="w")
        tk.Entry(form, textvariable=self.ex_other_pct_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=2, column=4, sticky="w", padx=6)
        tk.Checkbutton(form, text=self._t("ex_other_on_ex"), variable=self.ex_other_on_ex_var, bg=C_CARD, selectcolor=C_CARD).grid(row=3, column=0, columnspan=4, sticky="w")

        tk.Label(form, text=self._t("ex_vat_preset"), bg=C_CARD).grid(row=4, column=0, sticky="w", pady=3)
        self.ex_vat_cb = ttk.Combobox(form, textvariable=self.ex_vat_preset_var, state="readonly", width=34, style="SAKS.TCombobox")
        self.ex_vat_cb.grid(row=4, column=1, columnspan=2, sticky="ew", padx=(6, 12))
        self.ex_vat_cb.bind("<<ComboboxSelected>>", self._on_ex_vat_selected)
        tk.Label(form, text=self._t("ex_vat_pct"), bg=C_CARD).grid(row=4, column=3, sticky="w")
        tk.Entry(form, textvariable=self.ex_vat_pct_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=4, column=4, sticky="w", padx=6)
        tk.Checkbutton(form, text=self._t("ex_vat_on_ex"), variable=self.ex_vat_on_ex_var, bg=C_CARD, selectcolor=C_CARD).grid(row=5, column=0, columnspan=4, sticky="w")

        tk.Label(form, text=self._t("note_lbl"), bg=C_CARD, fg=C_MUTED, font=(self.ui_font, 8)).grid(row=6, column=0, sticky="w", pady=(4, 0))
        tk.Entry(form, textvariable=self.ex_note_var, relief="solid", bd=1, font=(self.ui_font, 9)).grid(row=6, column=1, columnspan=4, sticky="ew", padx=(6, 0), pady=(4, 0))

        btns = tk.Frame(self.tab_ex, bg=C_BG)
        btns.pack(fill="x", pady=(0, 8))
        self._make_btn(btns, self._t("btn_calc"), self._calc_excise, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, padx=14, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_save_json"), lambda: self._manual_save("excise"), bg=C_AMBER, fg=C_NAVY, active_bg="#d08c2b", bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_copy"), lambda: self._copy_last("excise"), pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_txt"), lambda: self._export_single_text("excise"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_md"), lambda: self._export_single_md("excise"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_email"), lambda: self._open_email_dialog(single_kind="excise"), bg=C_NAVY_SOFT, fg="#ffffff", active_bg=C_NAVY_HOVER, pady=5).pack(side="left")
        self._make_btn(btns, self._t("btn_send_grand"), lambda: self._send_to_split("ex_grand"), bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, pady=5).pack(side="right")
        self._make_btn(btns, self._t("btn_send_base"), lambda: self._send_to_split("ex_base"), bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, pady=5).pack(side="right", padx=(0, 5))

        tbl_wrap = tk.Frame(self.tab_ex, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        tbl_wrap.pack(fill="both", expand=True)
        self.ex_tree = ttk.Treeview(tbl_wrap, columns=("item", "base", "amt"), show="headings", style="SAKS.Treeview")
        self.ex_tree.heading("item", text=self._t("ex_col_item"))
        self.ex_tree.heading("base", text=self._t("ex_col_base"))
        self.ex_tree.heading("amt", text=self._t("ex_col_amt"))
        self.ex_tree.column("item", width=340, anchor="w")
        self.ex_tree.column("base", width=220, anchor="e")
        self.ex_tree.column("amt", width=220, anchor="e")
        self._configure_tree_tags(self.ex_tree)
        sc = ttk.Scrollbar(tbl_wrap, orient="vertical", command=self.ex_tree.yview)
        self.ex_tree.configure(yscrollcommand=sc.set)
        self.ex_tree.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")

    # --- Zakładka 3: Podział między inwestorami/wspólnikami ---
    def _build_split_tab(self) -> None:
        top = tk.Frame(self.tab_sp, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=14, pady=10)
        top.pack(fill="x", pady=(0, 8))
        top.columnconfigure(3, weight=1)

        tk.Label(top, text=self._t("sp_amount"), bg=C_CARD).grid(row=0, column=0, sticky="w", pady=3)
        tk.Entry(top, textvariable=self.sp_amount_var, width=16, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=0, column=1, sticky="w", padx=(6, 16))
        tk.Label(top, text=self._t("sp_ded_preset"), bg=C_CARD).grid(row=0, column=2, sticky="w")
        self.sp_ded_cb = ttk.Combobox(top, textvariable=self.sp_ded_preset_var, state="readonly", width=28, style="SAKS.TCombobox")
        self.sp_ded_cb.grid(row=0, column=3, sticky="ew", padx=(6, 0))
        self.sp_ded_cb.bind("<<ComboboxSelected>>", self._on_sp_ded_selected)

        tk.Label(top, text=self._t("sp_mode"), bg=C_CARD).grid(row=1, column=0, sticky="w", pady=3)
        mode_box = tk.Frame(top, bg=C_CARD)
        mode_box.grid(row=1, column=1, sticky="w")
        tk.Radiobutton(mode_box, text=self._t("sp_mode_pct"), variable=self.sp_mode_var, value="percent", bg=C_CARD, selectcolor=C_CARD).pack(side="left", padx=(0, 4))
        tk.Radiobutton(mode_box, text=self._t("sp_mode_contrib"), variable=self.sp_mode_var, value="contrib", bg=C_CARD, selectcolor=C_CARD).pack(side="left", padx=(0, 4))
        tk.Radiobutton(mode_box, text=self._t("sp_mode_weight"), variable=self.sp_mode_var, value="weight", bg=C_CARD, selectcolor=C_CARD).pack(side="left")

        tk.Label(top, text=self._t("sp_ded_pct"), bg=C_CARD).grid(row=1, column=2, sticky="w")
        tk.Entry(top, textvariable=self.sp_ded_pct_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=1, column=3, sticky="w", padx=6)

        tk.Checkbutton(top, text=self._t("sp_norm_chk"), variable=self.sp_norm_var, bg=C_CARD, selectcolor=C_CARD).grid(row=2, column=0, columnspan=4, sticky="w")

        tk.Label(top, text=self._t("note_lbl"), bg=C_CARD, fg=C_MUTED, font=(self.ui_font, 8)).grid(row=3, column=0, sticky="w", pady=(4, 0))
        tk.Entry(top, textvariable=self.sp_note_var, relief="solid", bd=1, font=(self.ui_font, 9)).grid(row=3, column=1, columnspan=3, sticky="ew", padx=(6, 0), pady=(4, 0))

        edit_row = tk.Frame(self.tab_sp, bg=C_BAR, highlightbackground=C_BORDER, highlightthickness=1, padx=10, pady=6)
        edit_row.pack(fill="x", pady=(0, 6))
        tk.Label(edit_row, text=self._t("sp_partner_name"), bg=C_BAR).pack(side="left")
        tk.Entry(edit_row, textvariable=self.sp_partner_name_var, width=22, relief="solid", bd=1).pack(side="left", padx=(4, 12))
        tk.Label(edit_row, text=self._t("sp_partner_val"), bg=C_BAR).pack(side="left")
        tk.Entry(edit_row, textvariable=self.sp_partner_val_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).pack(side="left", padx=(4, 12))
        self._make_btn(edit_row, self._t("btn_add"), self._add_partner, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True).pack(side="left", padx=2)
        self._make_btn(edit_row, self._t("btn_update"), self._update_partner).pack(side="left", padx=2)
        self._make_btn(edit_row, self._t("btn_remove"), self._remove_partner, bg=C_RED_SOFT, fg=C_RED).pack(side="left", padx=2)

        btns = tk.Frame(self.tab_sp, bg=C_BG)
        btns.pack(fill="x", pady=(0, 6))
        self._make_btn(btns, self._t("btn_calc"), self._calc_split, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, padx=14, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_save_json"), lambda: self._manual_save("split"), bg=C_AMBER, fg=C_NAVY, active_bg="#d08c2b", bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_copy"), lambda: self._copy_last("split"), pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(btns, self._t("btn_txt"), lambda: self._export_single_text("split"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_md"), lambda: self._export_single_md("split"), pady=5).pack(side="left", padx=(0, 4))
        self._make_btn(btns, self._t("btn_email"), lambda: self._open_email_dialog(single_kind="split"), bg=C_NAVY_SOFT, fg="#ffffff", active_bg=C_NAVY_HOVER, pady=5).pack(side="left")

        tbl_wrap = tk.Frame(self.tab_sp, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        tbl_wrap.pack(fill="both", expand=True)
        self.sp_tree = ttk.Treeview(tbl_wrap, columns=("name", "input", "share", "payout", "adj"), show="headings", style="SAKS.Treeview")
        for col, lbl, w, anc in [
            ("name", self._t("sp_col_name"), 260, "w"),
            ("input", self._t("sp_col_in"), 120, "e"),
            ("share", self._t("sp_col_share"), 110, "e"),
            ("payout", self._t("sp_col_payout"), 180, "e"),
            ("adj", self._t("sp_col_adj"), 120, "e"),
        ]:
            self.sp_tree.heading(col, text=lbl)
            self.sp_tree.column(col, width=w, anchor=anc)
        self._configure_tree_tags(self.sp_tree)
        sc = ttk.Scrollbar(tbl_wrap, orient="vertical", command=self.sp_tree.yview)
        self.sp_tree.configure(yscrollcommand=sc.set)
        self.sp_tree.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")
        self.sp_tree.bind("<<TreeviewSelect>>", self._on_partner_selected)

    # --- Zakładka 4: Edycja profili i stawek ---
    def _build_profiles_tab(self) -> None:
        tk.Label(self.tab_pf, text=self._t("pf_hint"), bg=C_BG, fg=C_TEXT, font=(self.ui_font, 8, "italic"), anchor="w").pack(fill="x", pady=(0, 6))

        hdr = tk.Frame(self.tab_pf, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=12, pady=8)
        hdr.pack(fill="x", pady=(0, 8))
        hdr.columnconfigure(3, weight=1)

        tk.Label(hdr, text=self._t("pf_code"), bg=C_CARD, font=(self.ui_font, 8, "bold")).grid(row=0, column=0, sticky="w")
        self.pf_code_lbl = tk.Label(hdr, text=self.active_profile_code, bg=C_CARD, fg=C_BLUE, font=(self.mono_font, 9, "bold"))
        self.pf_code_lbl.grid(row=0, column=1, sticky="w", padx=(6, 16))

        tk.Label(hdr, text=self._t("pf_label"), bg=C_CARD).grid(row=0, column=2, sticky="w")
        tk.Entry(hdr, textvariable=self.pf_label_var, relief="solid", bd=1).grid(row=0, column=3, sticky="ew", padx=(6, 14))
        tk.Label(hdr, text=self._t("pf_cur"), bg=C_CARD).grid(row=0, column=4, sticky="w")
        tk.Entry(hdr, textvariable=self.pf_cur_var, width=7, relief="solid", bd=1, font=(self.mono_font, 9)).grid(row=0, column=5, sticky="w", padx=(6, 0))

        tk.Checkbutton(
            hdr, text=self._t("pf_vat_on_ex"), variable=self.pf_vat_on_ex_var,
            bg=C_CARD, selectcolor=C_CARD, command=self._mark_profile_dirty,
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))

        self.pf_dirty_lbl = tk.Label(hdr, text="", bg=C_CARD, fg=C_WARN, font=(self.ui_font, 8, "bold"))
        self.pf_dirty_lbl.grid(row=1, column=3, sticky="e", padx=(0, 10), pady=(6, 0))

        act = tk.Frame(hdr, bg=C_CARD)
        act.grid(row=1, column=4, columnspan=2, sticky="e", pady=(6, 0))
        self._make_btn(act, self._t("btn_new_prof"), self._new_profile).pack(side="left", padx=(0, 4))
        self._make_btn(act, self._t("btn_del_prof"), self._delete_profile, bg=C_RED_SOFT, fg=C_RED).pack(side="left")

        grid = tk.Frame(self.tab_pf, bg=C_BG)
        grid.pack(fill="both", expand=True)
        for i in range(3):
            grid.columnconfigure(i, weight=1, uniform="pf_cols")
        grid.rowconfigure(0, weight=1)

        # Kolumna 1: VAT
        f_vat = tk.LabelFrame(grid, text=f" {self._t('pf_sec_vat')} ", bg=C_CARD, fg=C_NAVY, font=(self.ui_font, 9, "bold"), padx=8, pady=6)
        f_vat.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        vat_lwrap = tk.Frame(f_vat, bg=C_CARD)
        vat_lwrap.pack(fill="both", expand=True)
        self.pf_vat_lb = tk.Listbox(vat_lwrap, bg=C_CARD_ALT, fg=C_TEXT, selectbackground=C_BLUE, font=(self.mono_font, 8), relief="solid", bd=1)
        vat_sc = ttk.Scrollbar(vat_lwrap, orient="vertical", command=self.pf_vat_lb.yview)
        self.pf_vat_lb.configure(yscrollcommand=vat_sc.set)
        self.pf_vat_lb.pack(side="left", fill="both", expand=True)
        vat_sc.pack(side="right", fill="y")
        self.pf_vat_lb.bind("<<ListboxSelect>>", self._on_pf_vat_select)

        r1a = tk.Frame(f_vat, bg=C_CARD)
        r1a.pack(fill="x", pady=(6, 2))
        tk.Label(r1a, text=self._t("pf_name"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        tk.Entry(r1a, textvariable=self.pf_vat_name_var, relief="solid", bd=1).pack(side="left", fill="x", expand=True)
        r1b = tk.Frame(f_vat, bg=C_CARD)
        r1b.pack(fill="x", pady=2)
        tk.Label(r1b, text=self._t("pf_rate"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        tk.Entry(r1b, textvariable=self.pf_vat_rate_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).pack(side="left")
        tk.Label(r1b, text="%", bg=C_CARD, fg=C_MUTED).pack(side="left", padx=4)
        b1 = tk.Frame(f_vat, bg=C_CARD)
        b1.pack(fill="x", pady=(4, 0))
        self._make_btn(b1, self._t("btn_add"), lambda: self._pf_edit("vat", "add"), bg=C_GREEN, fg="#ffffff").pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b1, self._t("btn_update"), lambda: self._pf_edit("vat", "upd")).pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b1, self._t("btn_remove"), lambda: self._pf_edit("vat", "del"), bg=C_RED_SOFT, fg=C_RED).pack(side="left", expand=True, fill="x", padx=1)

        # Kolumna 2: Akcyza
        f_ex = tk.LabelFrame(grid, text=f" {self._t('pf_sec_ex')} ", bg=C_CARD, fg=C_NAVY, font=(self.ui_font, 9, "bold"), padx=8, pady=6)
        f_ex.grid(row=0, column=1, sticky="nsew", padx=5)
        ex_lwrap = tk.Frame(f_ex, bg=C_CARD)
        ex_lwrap.pack(fill="both", expand=True)
        self.pf_ex_lb = tk.Listbox(ex_lwrap, bg=C_CARD_ALT, fg=C_TEXT, selectbackground=C_BLUE, font=(self.mono_font, 8), relief="solid", bd=1)
        ex_sc = ttk.Scrollbar(ex_lwrap, orient="vertical", command=self.pf_ex_lb.yview)
        self.pf_ex_lb.configure(yscrollcommand=ex_sc.set)
        self.pf_ex_lb.pack(side="left", fill="both", expand=True)
        ex_sc.pack(side="right", fill="y")
        self.pf_ex_lb.bind("<<ListboxSelect>>", self._on_pf_ex_select)

        r2a = tk.Frame(f_ex, bg=C_CARD)
        r2a.pack(fill="x", pady=(6, 2))
        tk.Label(r2a, text=self._t("pf_name"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        tk.Entry(r2a, textvariable=self.pf_ex_name_var, relief="solid", bd=1).pack(side="left", fill="x", expand=True)
        r2b = tk.Frame(f_ex, bg=C_CARD)
        r2b.pack(fill="x", pady=2)
        tk.Label(r2b, text=self._t("pf_mode"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        ttk.Combobox(r2b, textvariable=self.pf_ex_mode_var, values=("percent", "fixed_unit"), state="readonly", width=10, style="SAKS.TCombobox").pack(side="left", padx=(0, 6))
        tk.Label(r2b, text=self._t("pf_rate"), bg=C_CARD).pack(side="left")
        tk.Entry(r2b, textvariable=self.pf_ex_rate_var, width=6, relief="solid", bd=1, font=(self.mono_font, 9)).pack(side="left", padx=(2, 6))
        tk.Label(r2b, text=self._t("pf_unit"), bg=C_CARD).pack(side="left")
        tk.Entry(r2b, textvariable=self.pf_ex_unit_var, width=6, relief="solid", bd=1).pack(side="left", padx=2)
        b2 = tk.Frame(f_ex, bg=C_CARD)
        b2.pack(fill="x", pady=(4, 0))
        self._make_btn(b2, self._t("btn_add"), lambda: self._pf_edit("ex", "add"), bg=C_GREEN, fg="#ffffff").pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b2, self._t("btn_update"), lambda: self._pf_edit("ex", "upd")).pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b2, self._t("btn_remove"), lambda: self._pf_edit("ex", "del"), bg=C_RED_SOFT, fg=C_RED).pack(side="left", expand=True, fill="x", padx=1)

        # Kolumna 3: Inne podatki
        f_ot = tk.LabelFrame(grid, text=f" {self._t('pf_sec_other')} ", bg=C_CARD, fg=C_NAVY, font=(self.ui_font, 9, "bold"), padx=8, pady=6)
        f_ot.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
        ot_lwrap = tk.Frame(f_ot, bg=C_CARD)
        ot_lwrap.pack(fill="both", expand=True)
        self.pf_oth_lb = tk.Listbox(ot_lwrap, bg=C_CARD_ALT, fg=C_TEXT, selectbackground=C_BLUE, font=(self.mono_font, 8), relief="solid", bd=1)
        ot_sc = ttk.Scrollbar(ot_lwrap, orient="vertical", command=self.pf_oth_lb.yview)
        self.pf_oth_lb.configure(yscrollcommand=ot_sc.set)
        self.pf_oth_lb.pack(side="left", fill="both", expand=True)
        ot_sc.pack(side="right", fill="y")
        self.pf_oth_lb.bind("<<ListboxSelect>>", self._on_pf_oth_select)

        r3a = tk.Frame(f_ot, bg=C_CARD)
        r3a.pack(fill="x", pady=(6, 2))
        tk.Label(r3a, text=self._t("pf_name"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        tk.Entry(r3a, textvariable=self.pf_oth_name_var, relief="solid", bd=1).pack(side="left", fill="x", expand=True)
        r3b = tk.Frame(f_ot, bg=C_CARD)
        r3b.pack(fill="x", pady=2)
        tk.Label(r3b, text=self._t("pf_rate"), bg=C_CARD, width=7, anchor="w").pack(side="left")
        tk.Entry(r3b, textvariable=self.pf_oth_rate_var, width=10, relief="solid", bd=1, font=(self.mono_font, 9)).pack(side="left")
        tk.Label(r3b, text="%", bg=C_CARD, fg=C_MUTED).pack(side="left", padx=4)
        b3 = tk.Frame(f_ot, bg=C_CARD)
        b3.pack(fill="x", pady=(4, 0))
        self._make_btn(b3, self._t("btn_add"), lambda: self._pf_edit("oth", "add"), bg=C_GREEN, fg="#ffffff").pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b3, self._t("btn_update"), lambda: self._pf_edit("oth", "upd")).pack(side="left", expand=True, fill="x", padx=1)
        self._make_btn(b3, self._t("btn_remove"), lambda: self._pf_edit("oth", "del"), bg=C_RED_SOFT, fg=C_RED).pack(side="left", expand=True, fill="x", padx=1)

        self._make_btn(
            self.tab_pf, self._t("btn_save_prof"), self._save_profile_editor,
            bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, pady=7,
        ).pack(fill="x", pady=(8, 0))

    # --- Zakładka 5: Historia JSON, raporty i e-mail ---
    def _build_history_tab(self) -> None:
        info_bar = tk.Frame(self.tab_hi, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=10, pady=6)
        info_bar.pack(fill="x", pady=(0, 8))
        tk.Label(
            info_bar,
            text=self._t("hi_path_lbl").format(path=MEMORY_FILE),
            bg=C_CARD, fg=C_BLUE, font=(self.mono_font, 8, "bold"), anchor="w",
        ).pack(side="left")
        self.hi_count_lbl = tk.Label(
            info_bar, text=self._t("hi_count_fmt").format(n=len(self.mem.get("history", []))),
            bg=C_CARD, fg=C_NAVY, font=(self.ui_font, 8, "bold"),
        )
        self.hi_count_lbl.pack(side="right")

        # Rząd 1: eksport i wysyłka
        exp_row = tk.Frame(self.tab_hi, bg=C_BG)
        exp_row.pack(fill="x", pady=(0, 4))
        self._make_btn(exp_row, self._t("btn_export_txt"), self._export_txt, bg=C_NAVY_SOFT, fg="#ffffff", active_bg=C_NAVY_HOVER, bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(exp_row, self._t("btn_export_md"), self._export_md, bg=C_NAVY_SOFT, fg="#ffffff", active_bg=C_NAVY_HOVER, bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(exp_row, self._t("btn_export_json"), self._export_json, bg=C_BLUE, fg="#ffffff", active_bg=C_BLUE_HOVER, bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(exp_row, self._t("btn_export_csv"), self._export_csv, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, pady=5).pack(side="left", padx=(0, 5))
        self._make_btn(exp_row, self._t("btn_send_email"), lambda: self._open_email_dialog(single_kind=None), bg=C_AMBER, fg=C_NAVY, active_bg="#d08c2b", bold=True, pady=5).pack(side="left")

        # Rząd 2: zarządzanie wpisami
        mng_row = tk.Frame(self.tab_hi, bg=C_BG)
        mng_row.pack(fill="x", pady=(0, 8))
        self._make_btn(mng_row, self._t("btn_reload_json"), self._reload_from_json).pack(side="left", padx=(0, 5))
        self._make_btn(mng_row, self._t("btn_del_hist"), self._delete_history_item, bg=C_RED_SOFT, fg=C_RED).pack(side="left", padx=(0, 5))
        self._make_btn(mng_row, self._t("btn_clear_hist"), self._clear_history, bg=C_RED_SOFT, fg=C_RED).pack(side="left")

        paned = tk.PanedWindow(self.tab_hi, orient=tk.VERTICAL, bg=C_BG, sashwidth=6)
        paned.pack(fill="both", expand=True)

        top_f = tk.Frame(paned, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        self.hi_tree = ttk.Treeview(top_f, columns=("time", "type", "prof", "summary"), show="headings", style="SAKS.Treeview")
        for col, lbl, w, anc in [
            ("time", self._t("hi_col_time"), 150, "w"),
            ("type", self._t("hi_col_type"), 80, "center"),
            ("prof", self._t("hi_col_prof"), 90, "center"),
            ("summary", self._t("hi_col_sum"), 620, "w"),
        ]:
            self.hi_tree.heading(col, text=lbl)
            self.hi_tree.column(col, width=w, anchor=anc)
        self._configure_tree_tags(self.hi_tree)
        hi_vsc = ttk.Scrollbar(top_f, orient="vertical", command=self.hi_tree.yview)
        hi_hsc = ttk.Scrollbar(top_f, orient="horizontal", command=self.hi_tree.xview)
        self.hi_tree.configure(yscrollcommand=hi_vsc.set, xscrollcommand=hi_hsc.set)
        hi_vsc.pack(side="right", fill="y")
        hi_hsc.pack(side="bottom", fill="x")
        self.hi_tree.pack(side="left", fill="both", expand=True)
        self.hi_tree.bind("<<TreeviewSelect>>", self._on_history_select)
        paned.add(top_f, stretch="always", minsize=140)

        bot_f = tk.Frame(paned, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        tk.Label(bot_f, text=self._t("hi_detail_lbl"), bg=C_CARD_ALT, fg=C_NAVY, font=(self.ui_font, 8, "bold"), anchor="w", padx=8, pady=4).pack(fill="x")
        det_wrap = tk.Frame(bot_f, bg=C_CARD)
        det_wrap.pack(fill="both", expand=True)
        self.hi_detail_text = tk.Text(det_wrap, height=8, bg="#f8fafc", fg=C_TEXT, font=(self.mono_font, 8), state="disabled", relief="flat", padx=8, pady=6)
        det_sc = ttk.Scrollbar(det_wrap, orient="vertical", command=self.hi_detail_text.yview)
        self.hi_detail_text.configure(yscrollcommand=det_sc.set)
        self.hi_detail_text.pack(side="left", fill="both", expand=True)
        det_sc.pack(side="right", fill="y")
        paned.add(bot_f, minsize=120)

    # --- Synchronizacja profili i presetów ---
    def _refresh_profile_selectors(self, preserve_inputs: bool = False) -> None:
        codes = list(self.mem["profiles"].keys())
        self.profile_cb["values"] = codes
        if self.active_profile_code not in codes:
            self.active_profile_code = codes[0]
        self.profile_var.set(self.active_profile_code)

        prof = self._active_profile()
        if not preserve_inputs:
            self.currency_var.set(prof.get("currency", "PLN"))
            self.ex_vat_on_ex_var.set(bool(prof.get("default_vat_on_excise", True)))

        vat_labels = [f"{item['name']} ({item['rate']}%)" for item in prof.get("vat_rates", [])]
        self.vat_preset_cb["values"] = vat_labels
        self.ex_vat_cb["values"] = vat_labels
        if vat_labels and not preserve_inputs:
            self.vat_preset_var.set(vat_labels[0])
            self.ex_vat_preset_var.set(vat_labels[0])
            self.vat_rate_var.set(str(prof["vat_rates"][0]["rate"]))
            self.ex_vat_pct_var.set(str(prof["vat_rates"][0]["rate"]))

        ex_labels = [f"{item['name']} ({item['rate']} {item.get('unit', '%')})" for item in prof.get("excise_presets", [])]
        self.ex_preset_cb["values"] = ex_labels
        if ex_labels and not preserve_inputs:
            self.ex_preset_var.set(ex_labels[0])
            self.ex_mode_var.set(prof["excise_presets"][0].get("mode", "percent"))
            self.ex_val_var.set(str(prof["excise_presets"][0]["rate"]))

        oth_labels = [f"{item['name']} ({item['rate']}%)" for item in prof.get("other_taxes", [])]
        self.ex_other_cb["values"] = oth_labels
        self.sp_ded_cb["values"] = oth_labels
        if oth_labels and not preserve_inputs:
            self.ex_other_preset_var.set(oth_labels[0])
            self.sp_ded_preset_var.set(oth_labels[0])

    def _on_profile_changed(self, _e=None) -> None:
        self.active_profile_code = self.profile_var.get()
        self.mem["active_profile"] = self.active_profile_code
        save_memory(self.mem)
        self._refresh_profile_selectors(preserve_inputs=False)
        self._load_profile_editor()

    def _on_auto_save_toggle(self) -> None:
        self.mem.setdefault("settings", {})["auto_save_calculations"] = bool(self.auto_save_var.get())
        save_memory(self.mem)

    def _on_vat_preset_selected(self, _e=None) -> None:
        idx = self.vat_preset_cb.current()
        rates = self._active_profile().get("vat_rates", [])
        if 0 <= idx < len(rates):
            self.vat_rate_var.set(str(rates[idx]["rate"]))

    def _on_ex_vat_selected(self, _e=None) -> None:
        idx = self.ex_vat_cb.current()
        rates = self._active_profile().get("vat_rates", [])
        if 0 <= idx < len(rates):
            self.ex_vat_pct_var.set(str(rates[idx]["rate"]))

    def _on_ex_preset_selected(self, _e=None) -> None:
        idx = self.ex_preset_cb.current()
        presets = self._active_profile().get("excise_presets", [])
        if 0 <= idx < len(presets):
            self.ex_mode_var.set(presets[idx].get("mode", "percent"))
            self.ex_val_var.set(str(presets[idx]["rate"]))

    def _on_ex_other_selected(self, _e=None) -> None:
        idx = self.ex_other_cb.current()
        others = self._active_profile().get("other_taxes", [])
        if 0 <= idx < len(others):
            self.ex_other_pct_var.set(str(others[idx]["rate"]))

    def _on_sp_ded_selected(self, _e=None) -> None:
        idx = self.sp_ded_cb.current()
        others = self._active_profile().get("other_taxes", [])
        if 0 <= idx < len(others):
            self.sp_ded_pct_var.set(str(others[idx]["rate"]))

    # --- Zapis obliczeń do data/calc/tax_split_memory.json ---
    def _persist_record(self, record: dict) -> None:
        self.mem.setdefault("history", []).insert(0, record)
        if save_memory(self.mem):
            self._refresh_history_tree(auto_select_first=False)
            self.status_var.set(self._t("saved_json").format(n=len(self.mem["history"])))
        else:
            self.status_var.set(self._t("saved_err"))
            messagebox.showerror(self._t("err_title"), self._t("saved_err"), parent=self.root)

    def _manual_save(self, kind: str) -> None:
        rec = self._get_last_record(kind)
        if not rec:
            messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
            return
        self._persist_record(dict(rec, timestamp=_now_str()))

    def _get_last_record(self, kind: str) -> dict | None:
        return {"vat": self.last_vat_record, "excise": self.last_ex_record, "split": self.last_sp_record}.get(kind)

    # --- Renderowanie tabel wyników ---
    def _render_vat_tree(self) -> None:
        self.vat_tree.delete(*self.vat_tree.get_children())
        res = self.last_vat_res
        if not res:
            return
        cur = self._currency()
        self.vat_tree.insert("", "end", values=(self._t("row_net"), _fmt_money(res["total_net"], cur), _fmt_money(res["unit_net"], cur)), tags=("even",))
        self.vat_tree.insert("", "end", values=(f"{self._t('row_vat')} ({_fmt_pct(res['rate_pct'])})", _fmt_money(res["total_vat"], cur), _fmt_money(res["unit_vat"], cur)), tags=("odd",))
        self.vat_tree.insert("", "end", values=(self._t("row_gross"), _fmt_money(res["total_gross"], cur), _fmt_money(res["unit_gross"], cur)), tags=("total",))

    def _render_excise_tree(self) -> None:
        self.ex_tree.delete(*self.ex_tree.get_children())
        res = self.last_ex_res
        if not res:
            return
        cur = self._currency()
        rows = [
            ((self._t("ex_row_base"), "-", _fmt_money(res["base_total"], cur)), "even"),
            ((f"{self._t('ex_row_excise')} ({res['excise_mode']}: {res['excise_val']})", _fmt_money(res["base_total"], cur), _fmt_money(res["excise_amt"], cur)), "odd"),
            ((f"{self._t('ex_row_other')} ({_fmt_pct(res['other_pct'])})", _fmt_money(res["other_base"], cur), _fmt_money(res["other_amt"], cur)), "even"),
            ((f"{self._t('ex_row_vat')} ({_fmt_pct(res['vat_pct'])})", _fmt_money(res["vat_base"], cur), _fmt_money(res["vat_amt"], cur)), "odd"),
            ((self._t("ex_row_total_tax"), "-", _fmt_money(res["total_taxes"], cur)), "meta"),
            ((self._t("ex_row_grand"), "-", _fmt_money(res["grand_total"], cur)), "total"),
            ((self._t("ex_row_eff"), "-", _fmt_pct(res["effective_rate"])), "even"),
        ]
        for vals, tag in rows:
            self.ex_tree.insert("", "end", values=vals, tags=(tag,))

    # --- Obliczenia ---
    def _calc_vat(self) -> None:
        try:
            amount = _parse_decimal(self.vat_amount_var.get())
            qty = _parse_decimal(self.vat_qty_var.get(), Decimal("1"))
            rate = _parse_decimal(self.vat_rate_var.get())
            direction = self.vat_dir_var.get()
            res = calculate_vat(amount, rate, direction, qty)
        except ValueError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)
            return

        cur = self._currency()
        note = self.vat_note_var.get().strip()[:120]
        self.last_vat_res = res
        self._render_vat_tree()

        dir_lbl = "N->G" if direction == "net_to_gross" else "G->N"
        note_sfx = f" | {note}" if note else ""
        self.last_vat_record = {
            "timestamp": _now_str(),
            "type": "vat",
            "profile": self.active_profile_code,
            "currency": cur,
            "note": note,
            "inputs": {"amount": f"{amount}", "qty": f"{qty}", "rate_pct": f"{rate}", "direction": direction},
            "results": {
                "total_net": f"{res['total_net']:.2f}",
                "total_vat": f"{res['total_vat']:.2f}",
                "total_gross": f"{res['total_gross']:.2f}",
                "unit_net": f"{res['unit_net']:.2f}",
                "unit_vat": f"{res['unit_vat']:.2f}",
                "unit_gross": f"{res['unit_gross']:.2f}",
            },
            "summary": f"VAT {rate}% ({dir_lbl}) | Net={res['total_net']:.2f} | VAT={res['total_vat']:.2f} | Gross={res['total_gross']:.2f} {cur}{note_sfx}",
        }
        if self.auto_save_var.get():
            self._persist_record(self.last_vat_record)

    def _calc_excise(self) -> None:
        try:
            unit_base = _parse_decimal(self.ex_base_var.get())
            qty = _parse_decimal(self.ex_qty_var.get(), Decimal("1"))
            ex_mode = self.ex_mode_var.get()
            ex_val = _parse_decimal(self.ex_val_var.get(), Decimal("0"))
            oth_pct = _parse_decimal(self.ex_other_pct_var.get(), Decimal("0"))
            vat_pct = _parse_decimal(self.ex_vat_pct_var.get(), Decimal("0"))
            res = calculate_excise(
                unit_base, qty, ex_mode, ex_val, oth_pct,
                bool(self.ex_other_on_ex_var.get()), vat_pct, bool(self.ex_vat_on_ex_var.get()),
            )
        except ValueError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)
            return

        cur = self._currency()
        note = self.ex_note_var.get().strip()[:120]
        self.last_ex_res = res
        self._render_excise_tree()

        note_sfx = f" | {note}" if note else ""
        self.last_ex_record = {
            "timestamp": _now_str(),
            "type": "excise",
            "profile": self.active_profile_code,
            "currency": cur,
            "note": note,
            "inputs": {
                "unit_base": f"{unit_base}", "qty": f"{qty}", "excise_mode": ex_mode, "excise_val": f"{ex_val}",
                "other_pct": f"{oth_pct}", "other_on_excise": bool(self.ex_other_on_ex_var.get()),
                "vat_pct": f"{vat_pct}", "vat_on_excise": bool(self.ex_vat_on_ex_var.get()),
            },
            "results": {
                "base_total": f"{res['base_total']:.2f}", "excise_amt": f"{res['excise_amt']:.2f}",
                "other_amt": f"{res['other_amt']:.2f}", "vat_amt": f"{res['vat_amt']:.2f}",
                "total_taxes": f"{res['total_taxes']:.2f}", "grand_total": f"{res['grand_total']:.2f}",
                "effective_rate_pct": f"{res['effective_rate']:.2f}",
            },
            "summary": f"Base={res['base_total']:.2f} | Excise={res['excise_amt']:.2f} | Other={res['other_amt']:.2f} | VAT={res['vat_amt']:.2f} | Total={res['grand_total']:.2f} {cur}{note_sfx}",
        }
        if self.auto_save_var.get():
            self._persist_record(self.last_ex_record)

    def _refresh_partners_tree(self, split_res: dict | None = None) -> None:
        self.sp_tree.delete(*self.sp_tree.get_children())
        cur = self._currency()
        if split_res is None:
            for idx, p in enumerate(self.mem["partners"]):
                tag = "even" if idx % 2 == 0 else "odd"
                self.sp_tree.insert("", "end", iid=str(idx), values=(p["name"], p["value"], "-", "-", "-"), tags=(tag,))
            return

        self.sp_tree.insert("", "end", iid="meta_ded", values=(f"{self._t('sp_ded_row')} ({_fmt_pct(split_res['deduction_pct'])})", "-", "-", _fmt_money(-split_res["deduction_amt"], cur), "-"), tags=("meta",))
        self.sp_tree.insert("", "end", iid="meta_pool", values=(self._t("sp_pool_row"), "-", "-", _fmt_money(split_res["net_pool"], cur), "-"), tags=("meta",))
        for idx, row in enumerate(split_res["rows"]):
            tag = "even" if idx % 2 == 0 else "odd"
            self.sp_tree.insert("", "end", iid=str(idx), values=(
                row["name"], f"{row['input_val']}", _fmt_pct(row["share_pct"]),
                _fmt_money(row["payout"], cur), f"{row['rounding_adj']:+.2f}",
            ), tags=(tag,))
        self.sp_tree.insert("", "end", iid="meta_sum", values=(self._t("sp_sum_row"), f"{split_res['weight_sum']}", "100.00%", _fmt_money(split_res["payout_sum"], cur), "-"), tags=("total",))

    def _on_partner_selected(self, _e=None) -> None:
        sel = self.sp_tree.selection()
        if not sel or not sel[0].isdigit():
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.mem["partners"]):
            p = self.mem["partners"][idx]
            self.sp_partner_name_var.set(p["name"])
            self.sp_partner_val_var.set(p["value"])

    def _add_partner(self) -> None:
        name = self.sp_partner_name_var.get().strip()
        val_raw = self.sp_partner_val_var.get().strip()
        if not name:
            return
        try:
            _parse_decimal(val_raw)
        except ValueError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)
            return
        self.mem["partners"].append({"name": name[:60], "value": val_raw})
        save_memory(self.mem)
        self.last_sp_res = None
        self._refresh_partners_tree()

    def _update_partner(self) -> None:
        sel = self.sp_tree.selection()
        if not sel or not sel[0].isdigit():
            return
        idx = int(sel[0])
        name = self.sp_partner_name_var.get().strip()
        val_raw = self.sp_partner_val_var.get().strip()
        try:
            _parse_decimal(val_raw)
        except ValueError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)
            return
        if 0 <= idx < len(self.mem["partners"]) and name:
            self.mem["partners"][idx] = {"name": name[:60], "value": val_raw}
            save_memory(self.mem)
            self.last_sp_res = None
            self._refresh_partners_tree()

    def _remove_partner(self) -> None:
        sel = self.sp_tree.selection()
        if not sel or not sel[0].isdigit():
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.mem["partners"]):
            self.mem["partners"].pop(idx)
            save_memory(self.mem)
            self.last_sp_res = None
            self._refresh_partners_tree()

    def _calc_split(self) -> None:
        try:
            amt = _parse_decimal(self.sp_amount_var.get())
            ded = _parse_decimal(self.sp_ded_pct_var.get(), Decimal("0"))
            mode = self.sp_mode_var.get()
            res = calculate_split(amt, ded, mode, bool(self.sp_norm_var.get()), self.mem["partners"])
        except ValueError as err:
            msg = str(err)
            if msg.startswith("PCT_SUM:"):
                msg = self._t("sp_err_pct_sum").format(s=msg.split(":", 1)[1])
            messagebox.showerror(self._t("err_title"), msg, parent=self.root)
            return

        cur = self._currency()
        note = self.sp_note_var.get().strip()[:120]
        self.last_sp_res = res
        self._refresh_partners_tree(res)
        short_rows = ", ".join(f"{r['name']}: {r['payout']:.2f}" for r in res["rows"])
        note_sfx = f" | {note}" if note else ""
        self.last_sp_record = {
            "timestamp": _now_str(),
            "type": "split",
            "profile": self.active_profile_code,
            "currency": cur,
            "note": note,
            "inputs": {
                "gross_amount": f"{amt}", "deduction_pct": f"{ded}", "mode": mode,
                "normalize_pct": bool(self.sp_norm_var.get()), "partners": list(self.mem["partners"]),
            },
            "results": {
                "deduction_amt": f"{res['deduction_amt']:.2f}",
                "net_pool": f"{res['net_pool']:.2f}",
                "payout_sum": f"{res['payout_sum']:.2f}",
                "payouts": [
                    {"name": r["name"], "share_pct": f"{r['share_pct']:.2f}", "payout": f"{r['payout']:.2f}", "rounding_adj": f"{r['rounding_adj']:+.2f}"}
                    for r in res["rows"]
                ],
            },
            "summary": f"Pool={res['net_pool']:.2f} {cur} ({len(res['rows'])}) | {short_rows}{note_sfx}",
        }
        if self.auto_save_var.get():
            self._persist_record(self.last_sp_record)

    def _send_to_split(self, target: str) -> None:
        val = None
        if target == "vat_net" and self.last_vat_res:
            val = self.last_vat_res["total_net"]
        elif target == "vat_gross" and self.last_vat_res:
            val = self.last_vat_res["total_gross"]
        elif target == "ex_base" and self.last_ex_res:
            val = self.last_ex_res["base_total"]
        elif target == "ex_grand" and self.last_ex_res:
            val = self.last_ex_res["grand_total"]

        if val is None:
            messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
            return
        self.sp_amount_var.set(f"{val:.2f}")
        self._select_tab(2)
        self.status_var.set(self._t("sent_to_split").format(amt=_fmt_money(val, self._currency())))

    def _copy_last(self, kind: str) -> None:
        rec = self._get_last_record(kind)
        if not rec:
            messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(format_record_text(rec, lang=self.lang))
        self.status_var.set(self._t("copied_ok"))

    # --- Edytor profili ---
    def _mark_profile_dirty(self) -> None:
        self.profile_dirty = True
        self.pf_dirty_lbl.config(text=self._t("pf_dirty_badge"))

    def _load_profile_editor(self) -> None:
        prof = self._active_profile()
        self.pf_code_lbl.config(text=self.active_profile_code)
        self.pf_label_var.set(prof.get("label", self.active_profile_code))
        self.pf_cur_var.set(prof.get("currency", "PLN"))
        self.pf_vat_on_ex_var.set(bool(prof.get("default_vat_on_excise", True)))
        self.pf_dirty_lbl.config(text=self._t("pf_dirty_badge") if self.profile_dirty else "")

        self.pf_vat_lb.delete(0, tk.END)
        for item in prof.get("vat_rates", []):
            self.pf_vat_lb.insert(tk.END, f"{item['name']} — {item['rate']}%")

        self.pf_ex_lb.delete(0, tk.END)
        for item in prof.get("excise_presets", []):
            self.pf_ex_lb.insert(tk.END, f"{item['name']} [{item.get('mode')}] — {item['rate']} {item.get('unit', '')}")

        self.pf_oth_lb.delete(0, tk.END)
        for item in prof.get("other_taxes", []):
            self.pf_oth_lb.insert(tk.END, f"{item['name']} — {item['rate']}%")

    def _on_pf_vat_select(self, _e=None) -> None:
        sel = self.pf_vat_lb.curselection()
        if not sel:
            return
        item = self._active_profile().get("vat_rates", [])[sel[0]]
        self.pf_vat_name_var.set(item["name"])
        self.pf_vat_rate_var.set(str(item["rate"]))

    def _on_pf_ex_select(self, _e=None) -> None:
        sel = self.pf_ex_lb.curselection()
        if not sel:
            return
        item = self._active_profile().get("excise_presets", [])[sel[0]]
        self.pf_ex_name_var.set(item["name"])
        self.pf_ex_mode_var.set(item.get("mode", "percent"))
        self.pf_ex_rate_var.set(str(item["rate"]))
        self.pf_ex_unit_var.set(item.get("unit", "%"))

    def _on_pf_oth_select(self, _e=None) -> None:
        sel = self.pf_oth_lb.curselection()
        if not sel:
            return
        item = self._active_profile().get("other_taxes", [])[sel[0]]
        self.pf_oth_name_var.set(item["name"])
        self.pf_oth_rate_var.set(str(item["rate"]))

    def _pf_edit(self, section: str, action: str) -> None:
        prof = self._active_profile()
        if section == "vat":
            lst = prof.setdefault("vat_rates", [])
            lb = self.pf_vat_lb
            name, rate = self.pf_vat_name_var.get().strip(), self.pf_vat_rate_var.get().strip()
            item_fn = lambda: {"name": name, "rate": str(_parse_decimal(rate))}
        elif section == "ex":
            lst = prof.setdefault("excise_presets", [])
            lb = self.pf_ex_lb
            name, rate = self.pf_ex_name_var.get().strip(), self.pf_ex_rate_var.get().strip()
            mode, unit = self.pf_ex_mode_var.get(), self.pf_ex_unit_var.get().strip() or "%"
            item_fn = lambda: {"name": name, "mode": mode, "rate": str(_parse_decimal(rate)), "unit": unit}
        else:
            lst = prof.setdefault("other_taxes", [])
            lb = self.pf_oth_lb
            name, rate = self.pf_oth_name_var.get().strip(), self.pf_oth_rate_var.get().strip()
            item_fn = lambda: {"name": name, "rate": str(_parse_decimal(rate))}

        sel = lb.curselection()
        if action == "del":
            if sel:
                lst.pop(sel[0])
                self._mark_profile_dirty()
        elif action in ("add", "upd"):
            if not name:
                return
            try:
                obj = item_fn()
            except ValueError as err:
                messagebox.showerror(self._t("err_title"), str(err), parent=self.root)
                return
            if action == "add":
                lst.append(obj)
                self._mark_profile_dirty()
            elif sel:
                lst[sel[0]] = obj
                self._mark_profile_dirty()
        self._load_profile_editor()

    def _new_profile(self) -> None:
        code = simpledialog.askstring(self._t("info_title"), self._t("pf_new_prompt"), parent=self.root)
        if not code:
            return
        clean = code.strip().upper().replace(" ", "_")[:20]
        if not clean or clean in self.mem["profiles"]:
            return
        src = self._active_profile()
        self.mem["profiles"][clean] = json.loads(json.dumps(src))
        self.mem["profiles"][clean]["label"] = f"{clean} — editable preset"
        self.active_profile_code = clean
        self.mem["active_profile"] = clean
        self.profile_dirty = False
        save_memory(self.mem)
        self._refresh_profile_selectors(preserve_inputs=False)
        self._load_profile_editor()

    def _delete_profile(self) -> None:
        if len(self.mem["profiles"]) <= 1:
            messagebox.showinfo(self._t("info_title"), self._t("pf_err_last"), parent=self.root)
            return
        if not messagebox.askyesno(self._t("info_title"), self._t("del_confirm"), parent=self.root):
            return
        self.mem["profiles"].pop(self.active_profile_code, None)
        self.active_profile_code = next(iter(self.mem["profiles"]))
        self.mem["active_profile"] = self.active_profile_code
        self.profile_dirty = False
        save_memory(self.mem)
        self._refresh_profile_selectors(preserve_inputs=False)
        self._load_profile_editor()

    def _save_profile_editor(self) -> None:
        prof = self._active_profile()
        prof["label"] = self.pf_label_var.get().strip() or self.active_profile_code
        prof["currency"] = self.pf_cur_var.get().strip().upper() or "PLN"
        prof["default_vat_on_excise"] = bool(self.pf_vat_on_ex_var.get())
        if save_memory(self.mem):
            self.profile_dirty = False
            self.pf_dirty_lbl.config(text="")
            self._refresh_profile_selectors(preserve_inputs=False)
            self.status_var.set(self._t("pf_saved_ok"))
        else:
            messagebox.showerror(self._t("err_title"), self._t("saved_err"), parent=self.root)

    # --- Historia JSON, eksport (.TXT / .MD / .JSON / .CSV) i e-mail ---
    def _refresh_history_tree(self, auto_select_first: bool = False) -> None:
        hist = self.mem.get("history", [])
        self.hi_count_lbl.config(text=self._t("hi_count_fmt").format(n=len(hist)))
        self.hi_tree.delete(*self.hi_tree.get_children())
        for idx, rec in enumerate(hist):
            tag = "even" if idx % 2 == 0 else "odd"
            self.hi_tree.insert("", "end", iid=str(idx), values=(
                rec.get("timestamp", ""), rec.get("type", ""), rec.get("profile", ""), rec.get("summary", ""),
            ), tags=(tag,))

        self.hi_detail_text.config(state="normal")
        self.hi_detail_text.delete("1.0", "end")
        if auto_select_first and hist:
            self.hi_tree.selection_set("0")
            self.hi_tree.focus("0")
            self.hi_detail_text.insert("1.0", json.dumps(hist[0], indent=4, ensure_ascii=False))
        self.hi_detail_text.config(state="disabled")

    def _selected_history_record(self) -> dict | None:
        sel = self.hi_tree.selection()
        if not sel or not sel[0].isdigit():
            return None
        idx = int(sel[0])
        hist = self.mem.get("history", [])
        if 0 <= idx < len(hist):
            return hist[idx]
        return None

    def _on_history_select(self, _e=None) -> None:
        rec = self._selected_history_record()
        if not rec:
            return
        self.hi_detail_text.config(state="normal")
        self.hi_detail_text.delete("1.0", "end")
        self.hi_detail_text.insert("1.0", json.dumps(rec, indent=4, ensure_ascii=False))
        self.hi_detail_text.config(state="disabled")

    def _reload_from_json(self) -> None:
        self.mem = load_memory()
        self.active_profile_code = self.mem["active_profile"]
        self.profile_dirty = False
        self.auto_save_var.set(bool(self.mem.get("settings", {}).get("auto_save_calculations", True)))
        self._refresh_profile_selectors(preserve_inputs=False)
        self._load_profile_editor()
        self._refresh_partners_tree()
        self._refresh_history_tree(auto_select_first=True)
        self.status_var.set(self._t("ready"))

    def _delete_history_item(self) -> None:
        sel = self.hi_tree.selection()
        if not sel or not sel[0].isdigit():
            messagebox.showinfo(self._t("info_title"), self._t("hi_empty_sel"), parent=self.root)
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.mem.get("history", [])):
            self.mem["history"].pop(idx)
            save_memory(self.mem)
            self._refresh_history_tree(auto_select_first=True)

    def _clear_history(self) -> None:
        if not messagebox.askyesno(self._t("info_title"), self._t("hi_clear_q"), parent=self.root):
            return
        self.mem["history"] = []
        save_memory(self.mem)
        self._refresh_history_tree(auto_select_first=False)

    def _save_plain_file(self, content: str, ext: str, prefix: str, file_label: str) -> None:
        CALC_DATA_DIR.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(CALC_DATA_DIR),
            initialfile=f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}",
            defaultextension=ext,
            filetypes=[(file_label, f"*{ext}"), ("All files", "*.*")],
        )
        if not chosen:
            return
        target = Path(chosen)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            self.status_var.set(self._t("export_ok").format(name=target.name))
        except OSError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)

    def _export_single_text(self, kind: str) -> None:
        rec = self._get_last_record(kind)
        if not rec:
            messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
            return
        self._save_plain_file(format_record_text(rec, lang=self.lang), ".txt", f"saks_{kind}", "TXT")

    def _export_single_md(self, kind: str) -> None:
        rec = self._get_last_record(kind)
        if not rec:
            messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
            return
        self._save_plain_file(format_record_markdown(rec, lang=self.lang), ".md", f"saks_{kind}", "Markdown")

    def _export_txt(self) -> None:
        hist = self.mem.get("history", [])
        if not hist:
            messagebox.showinfo(self._t("info_title"), self._t("hi_no_hist"), parent=self.root)
            return
        self._save_plain_file(format_history_text(hist, self.active_profile_code, lang=self.lang), ".txt", "saks_tax_history", "TXT")

    def _export_md(self) -> None:
        hist = self.mem.get("history", [])
        if not hist:
            messagebox.showinfo(self._t("info_title"), self._t("hi_no_hist"), parent=self.root)
            return
        self._save_plain_file(format_history_markdown(hist, self.active_profile_code, lang=self.lang), ".md", "saks_tax_history", "Markdown")

    def _export_json(self) -> None:
        CALC_DATA_DIR.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(CALC_DATA_DIR),
            initialfile=f"tax_split_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
        )
        if not chosen:
            return
        target = Path(chosen)
        payload = {
            "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "active_profile": self.active_profile_code,
            "calculations": self.mem.get("history", []),
        }
        if _write_json_atomic(target, payload):
            self.status_var.set(self._t("export_ok").format(name=target.name))
        else:
            messagebox.showerror(self._t("err_title"), self._t("saved_err"), parent=self.root)

    def _export_csv(self) -> None:
        CALC_DATA_DIR.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(CALC_DATA_DIR),
            initialfile=f"tax_split_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not chosen:
            return
        target = Path(chosen)
        try:
            with target.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.writer(fh, delimiter=";")
                writer.writerow(["timestamp", "type", "profile", "currency", "note", "summary"])
                for rec in self.mem.get("history", []):
                    writer.writerow([
                        rec.get("timestamp", ""), rec.get("type", ""),
                        rec.get("profile", ""), rec.get("currency", ""),
                        rec.get("note", ""), rec.get("summary", ""),
                    ])
            self.status_var.set(self._t("export_ok").format(name=target.name))
        except OSError as err:
            messagebox.showerror(self._t("err_title"), str(err), parent=self.root)

    def _open_email_dialog(self, single_kind: str | None = None) -> None:
        if single_kind is not None:
            rec = self._get_last_record(single_kind)
            if not rec:
                messagebox.showinfo(self._t("info_title"), self._t("no_result_yet"), parent=self.root)
                return
            initial_body = format_record_text(rec, lang=self.lang)
            default_subject = f"{self._t('rep_title_single')} ({single_kind.upper()})"
            allow_scope = False
            selected_rec = rec
        else:
            hist = self.mem.get("history", [])
            if not hist:
                messagebox.showinfo(self._t("info_title"), self._t("hi_no_hist"), parent=self.root)
                return
            selected_rec = self._selected_history_record()
            if selected_rec:
                initial_body = format_record_text(selected_rec, lang=self.lang)
                default_subject = f"{self._t('rep_title_single')} ({str(selected_rec.get('type', '')).upper()})"
            else:
                initial_body = format_history_text(hist, self.active_profile_code, lang=self.lang)
                default_subject = self._t("rep_title_hist")
            allow_scope = bool(selected_rec)

        dlg = tk.Toplevel(self.root)
        dlg.title(self._t("em_title"))
        dlg.configure(bg=C_BG)
        dlg.minsize(520, 360)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        _fit_and_center(dlg, 660, 520)

        to_var = tk.StringVar(value="")
        subj_var = tk.StringVar(value=default_subject)
        scope_var = tk.StringVar(value="sel" if (allow_scope and selected_rec) else "all")

        # 1. Góra: pola odbiorcy, tematu i ewentualnego zakresu
        form = tk.Frame(dlg, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=12, pady=10)
        form.pack(side="top", fill="x", padx=10, pady=(10, 6))
        form.columnconfigure(1, weight=1)

        tk.Label(form, text=self._t("em_to"), bg=C_CARD).grid(row=0, column=0, sticky="w", pady=3)
        tk.Entry(form, textvariable=to_var, relief="solid", bd=1).grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(form, text=self._t("em_subject"), bg=C_CARD).grid(row=1, column=0, sticky="w", pady=3)
        tk.Entry(form, textvariable=subj_var, relief="solid", bd=1).grid(row=1, column=1, sticky="ew", padx=(8, 0))

        # 2. Dół: pasek przycisków rezerwuje wysokość PRZED polem treści
        btn_row = tk.Frame(dlg, bg=C_BG)
        btn_row.pack(side="bottom", fill="x", padx=10, pady=(6, 10))
        tk.Frame(dlg, bg=C_BORDER, height=1).pack(side="bottom", fill="x", padx=10)

        # 3. Środek: pole treści zajmuje wyłącznie pozostałą przestrzeń
        tk.Label(
            dlg,
            text=self._t("em_body_lbl"),
            bg=C_BG,
            fg=C_TEXT,
            font=(self.ui_font, 8, "bold"),
            anchor="w",
        ).pack(side="top", fill="x", padx=10, pady=(2, 2))
        body_wrap = tk.Frame(dlg, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        body_wrap.pack(side="top", fill="both", expand=True, padx=10, pady=(0, 6))

        body_txt = tk.Text(
            body_wrap,
            height=10,
            bg="#f8fafc",
            fg=C_TEXT,
            font=(self.mono_font, 8),
            wrap="word",
            relief="flat",
            padx=8,
            pady=6,
        )
        b_sc = ttk.Scrollbar(body_wrap, orient="vertical", command=body_txt.yview)
        body_txt.configure(yscrollcommand=b_sc.set)
        body_txt.pack(side="left", fill="both", expand=True)
        b_sc.pack(side="right", fill="y")
        body_txt.insert("1.0", initial_body)

        if allow_scope and selected_rec:
            def _switch_scope() -> None:
                body_txt.delete("1.0", "end")
                if scope_var.get() == "sel":
                    body_txt.insert("1.0", format_record_text(selected_rec, lang=self.lang))
                    subj_var.set(f"{self._t('rep_title_single')} ({str(selected_rec.get('type', '')).upper()})")
                else:
                    body_txt.insert("1.0", format_history_text(self.mem.get("history", []), self.active_profile_code, lang=self.lang))
                    subj_var.set(self._t("rep_title_hist"))

            sc_row = tk.Frame(form, bg=C_CARD)
            sc_row.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
            tk.Label(sc_row, text=self._t("em_scope"), bg=C_CARD).pack(side="left", padx=(0, 6))
            tk.Radiobutton(sc_row, text=self._t("em_scope_sel"), variable=scope_var, value="sel", bg=C_CARD, selectcolor=C_CARD, command=_switch_scope).pack(side="left", padx=(0, 8))
            tk.Radiobutton(sc_row, text=self._t("em_scope_all"), variable=scope_var, value="all", bg=C_CARD, selectcolor=C_CARD, command=_switch_scope).pack(side="left")

        def _copy_body() -> None:
            self.root.clipboard_clear()
            self.root.clipboard_append(body_txt.get("1.0", "end-1c"))
            self.status_var.set(self._t("copied_ok"))

        def _send_mailto() -> None:
            to_addr = to_var.get().strip().replace("\r", "").replace("\n", "")
            subject = subj_var.get().strip().replace("\r", "").replace("\n", "")
            body = body_txt.get("1.0", "end-1c")

            if to_addr and ("@" not in to_addr or "." not in to_addr.split("@")[-1] or " " in to_addr):
                messagebox.showerror(self._t("err_title"), self._t("em_bad_email"), parent=dlg)
                return

            url = f"mailto:{quote(to_addr, safe='@._-+,')}?subject={quote(subject, safe='')}&body={quote(body, safe='')}"
            truncated = False
            if len(url) > MAX_MAILTO_LEN:
                truncated = True
                self.root.clipboard_clear()
                self.root.clipboard_append(body)
                short_body = body[:900] + "\n\n[...full report copied to clipboard / pełny raport w schowku — Ctrl+V...]"
                url = f"mailto:{quote(to_addr, safe='@._-+,')}?subject={quote(subject, safe='')}&body={quote(short_body, safe='')}"
                while len(url) > MAX_MAILTO_LEN and len(short_body) > 100:
                    short_body = short_body[:-100]
                    url = f"mailto:{quote(to_addr, safe='@._-+,')}?subject={quote(subject, safe='')}&body={quote(short_body, safe='')}"

            try:
                opened = webbrowser.open(url, new=1)
            except Exception:
                opened = False

            if not opened:
                self.root.clipboard_clear()
                self.root.clipboard_append(body)
                messagebox.showwarning(self._t("info_title"), self._t("em_open_err"), parent=dlg)
                return

            if truncated:
                self.status_var.set(self._t("em_truncated"))
                messagebox.showinfo(self._t("info_title"), self._t("em_truncated"), parent=dlg)
            else:
                self.status_var.set(self._t("em_opened"))
            dlg.destroy()

        self._make_btn(btn_row, self._t("em_send_btn"), _send_mailto, bg=C_GREEN, fg="#ffffff", active_bg=C_GREEN_HOVER, bold=True, padx=14, pady=6).pack(side="left", padx=(0, 6))
        self._make_btn(btn_row, self._t("em_copy_btn"), _copy_body, pady=6).pack(side="left")
        self._make_btn(btn_row, self._t("em_cancel_btn"), dlg.destroy, bg=C_RED_SOFT, fg=C_RED, pady=6).pack(side="right")

    def _toggle_language(self) -> None:
        tab_idx = self.current_tab_idx
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self._refresh_profile_selectors(preserve_inputs=True)
        self._load_profile_editor()
        self._render_vat_tree()
        self._render_excise_tree()
        self._refresh_partners_tree(self.last_sp_res)
        self._refresh_history_tree(auto_select_first=True)
        self._select_tab(tab_idx)


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno("SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent))  # nosec B603
            else:
                messagebox.showerror("SAKS Beta", "Nie znaleziono login.py / Could not find login.py.")
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    SAKSTaxSplitApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()