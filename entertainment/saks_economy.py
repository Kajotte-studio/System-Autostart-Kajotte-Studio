#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki: SAKS Imperium Ekonomiczne
Entertainment Module: SAKS Economic Empire (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import json
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
SAVE_DIR = BASE_DIR / "data" / "entertainment"
SAVE_FILE = SAVE_DIR / "saks_economy_save.json"

MONTH_SECONDS = 60  # Czas trwania 1 miesiąca w sekundach (odliczanie na żywo)

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _guard = tk.Tk()
    _guard.withdraw()
    if messagebox.askyesno("SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror("SAKS Beta", "Nie znaleziono login.py / Could not find login.py.")
    _guard.destroy()
    sys.exit()

DIFFICULTIES = {
    "normal": {"cash": 18000.0, "tax": 0.06, "upkeep_mult": 1.0, "rate_base": 0.05, "prop_tax": 0.004},
    "hard": {"cash": 12000.0, "tax": 0.10, "upkeep_mult": 1.25, "rate_base": 0.08, "prop_tax": 0.007},
    "hardcore": {"cash": 8000.0, "tax": 0.14, "upkeep_mult": 1.55, "rate_base": 0.11, "prop_tax": 0.011},
}

REGIONS = [
    {"id": "center", "transport": 0.0, "mult": {"grain": 1.0, "wood": 1.0, "iron": 1.0, "coal": 1.0, "oil": 1.0, "steel": 1.0, "chem": 1.0, "cloth": 1.0, "power": 1.0, "food": 1.0, "furn": 1.0, "mach": 1.0, "elec": 1.0, "meds": 1.0, "gold": 1.0, "lux": 1.0}},
    {"id": "agro", "transport": 22.0, "mult": {"grain": 0.78, "wood": 0.86, "food": 0.84, "mach": 1.20, "elec": 1.16, "lux": 1.14}},
    {"id": "mining", "transport": 28.0, "mult": {"iron": 0.76, "coal": 0.74, "steel": 0.88, "power": 0.88, "food": 1.20, "meds": 1.16}},
    {"id": "port", "transport": 32.0, "mult": {"oil": 0.80, "cloth": 0.82, "gold": 0.95, "lux": 0.88, "grain": 1.14, "wood": 1.12}},
    {"id": "tech", "transport": 36.0, "mult": {"elec": 0.84, "chem": 0.85, "meds": 0.86, "power": 1.12, "grain": 1.22, "coal": 1.18}},
    {"id": "metro", "transport": 26.0, "mult": {"lux": 1.28, "food": 1.18, "meds": 1.22, "furn": 1.20, "elec": 1.14, "gold": 1.05}},
]

COMMODITIES = {
    "grain": {"cat": "raw", "base": 24.0, "vol": 0.14, "perish": 0.08, "storage": 0.4, "liq": 120},
    "wood": {"cat": "raw", "base": 32.0, "vol": 0.11, "perish": 0.0, "storage": 0.5, "liq": 100},
    "iron": {"cat": "raw", "base": 48.0, "vol": 0.13, "perish": 0.0, "storage": 0.6, "liq": 90},
    "coal": {"cat": "raw", "base": 38.0, "vol": 0.15, "perish": 0.0, "storage": 0.5, "liq": 110},
    "oil": {"cat": "raw", "base": 72.0, "vol": 0.19, "perish": 0.0, "storage": 0.9, "liq": 75},
    "steel": {"cat": "inter", "base": 115.0, "vol": 0.14, "perish": 0.0, "storage": 0.8, "liq": 65},
    "chem": {"cat": "inter", "base": 135.0, "vol": 0.16, "perish": 0.01, "storage": 1.0, "liq": 60},
    "cloth": {"cat": "inter", "base": 88.0, "vol": 0.12, "perish": 0.01, "storage": 0.6, "liq": 80},
    "power": {"cat": "inter", "base": 62.0, "vol": 0.22, "perish": 0.35, "storage": 0.2, "liq": 140},
    "food": {"cat": "cons", "base": 78.0, "vol": 0.12, "perish": 0.10, "storage": 0.8, "liq": 85},
    "furn": {"cat": "cons", "base": 165.0, "vol": 0.13, "perish": 0.0, "storage": 1.4, "liq": 50},
    "mach": {"cat": "adv", "base": 340.0, "vol": 0.15, "perish": 0.0, "storage": 1.8, "liq": 35},
    "elec": {"cat": "adv", "base": 460.0, "vol": 0.20, "perish": 0.0, "storage": 1.2, "liq": 35},
    "meds": {"cat": "adv", "base": 390.0, "vol": 0.17, "perish": 0.03, "storage": 1.1, "liq": 40},
    "gold": {"cat": "safe", "base": 620.0, "vol": 0.09, "perish": 0.0, "storage": 0.5, "liq": 25},
    "lux": {"cat": "adv", "base": 780.0, "vol": 0.24, "perish": 0.0, "storage": 1.5, "liq": 25},
}
COMM_ORDER = list(COMMODITIES.keys())

FACTORIES = {
    "mill": {"cost": 3500.0, "upkeep": 140.0, "staff": 8, "in": {"wood": 6}, "out": {"furn": 3}},
    "bakery": {"cost": 3200.0, "upkeep": 120.0, "staff": 10, "in": {"grain": 8, "power": 2}, "out": {"food": 5}},
    "powerplant": {"cost": 5200.0, "upkeep": 190.0, "staff": 12, "in": {"coal": 6}, "out": {"power": 10}},
    "steelworks": {"cost": 7400.0, "upkeep": 280.0, "staff": 18, "in": {"iron": 6, "coal": 4, "power": 3}, "out": {"steel": 5}},
    "refinery": {"cost": 8800.0, "upkeep": 330.0, "staff": 16, "in": {"oil": 6, "power": 3}, "out": {"chem": 5}},
    "machines": {"cost": 11500.0, "upkeep": 420.0, "staff": 22, "in": {"steel": 4, "power": 3}, "out": {"mach": 3}},
    "electronics": {"cost": 15000.0, "upkeep": 520.0, "staff": 24, "in": {"steel": 2, "chem": 3, "power": 4}, "out": {"elec": 3}},
    "pharma": {"cost": 13500.0, "upkeep": 460.0, "staff": 20, "in": {"chem": 4, "grain": 2, "power": 2}, "out": {"meds": 3}},
}

STOCKS = {
    "AGRO": {"price": 45.0, "div": 0.008, "sector": "food"},
    "MINX": {"price": 68.0, "div": 0.010, "sector": "iron"},
    "ENER": {"price": 82.0, "div": 0.012, "sector": "power"},
    "CHIP": {"price": 124.0, "div": 0.004, "sector": "elec"},
    "MEDI": {"price": 96.0, "div": 0.009, "sector": "meds"},
    "GOLD": {"price": 150.0, "div": 0.003, "sector": "gold"},
}

RD_DEFS = {
    "logistics": {"base_cost": 2500.0, "max": 5},
    "automation": {"base_cost": 4000.0, "max": 5},
    "intel": {"base_cost": 3200.0, "max": 5},
    "tax_opt": {"base_cost": 4500.0, "max": 4},
    "cold_chain": {"base_cost": 2800.0, "max": 4},
}

AI_CORPS_INIT = [
    {"name": "Vanguard Agro", "focus": ["grain", "food", "wood"], "cash": 22000.0, "aggro": 1.0},
    {"name": "Helios Heavy Ind.", "focus": ["iron", "coal", "steel", "oil"], "cash": 28000.0, "aggro": 1.25},
    {"name": "Apex Tech & Lux", "focus": ["chem", "elec", "meds", "lux"], "cash": 34000.0, "aggro": 1.35},
]

CYCLES = ["recovery", "boom", "overheat", "recession", "crisis"]

TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — SAKS Imperium Ekonomiczne (Hardcore 4X Tycoon)",
        "banner_title": "SAKS IMPERIUM EKONOMICZNE",
        "banner_sub": "Strategia rynkowa: odliczanie dostaw i miesięcy na żywo, limity płynności, fabryki, futures i AI",
        "month": "Miesiąc",
        "cash": "Gotówka",
        "net_worth": "Majątek",
        "debt": "Dług",
        "cycle": "Koniunktura",
        "rate": "Stopy",
        "staff": "Kadra",
        "timer_fmt": "Następny mies. za: {t}",
        "timer_paused": "PAUZA ({t})",
        "pause": "Pauza",
        "resume": "Wznów",
        "next_month": "Następny miesiąc (Teraz)",
        "save": "Zapisz",
        "load": "Wczytaj",
        "new_game": "Nowa gra",
        "diff": "Poziom",
        "diff_normal": "Standard",
        "diff_hard": "Trudny",
        "diff_hardcore": "Kryzys (Hardcore)",
        "close": "Zamknij",
        "tab_market": "Rynek i Handel",
        "tab_prod": "Fabryki i Magazyn",
        "tab_fin": "Bank, Giełda i R&D",
        "tab_fut": "Kontrakty i Rywale",
        "tab_rep": "Raport i Dziennik",
        "region": "Rynek regionalny",
        "reg_center": "Centrum Handlowe (0$ baza transp.)",
        "reg_agro": "Strefa Rolna (tanie zboże/żywność)",
        "reg_mining": "Zagłębie Górnicze (tania ruda/węgiel)",
        "reg_port": "Port Morski (tania ropa/tkaniny)",
        "reg_tech": "Dolina Technologiczna (tania elektronika/chemia)",
        "reg_metro": "Metropolia (wysokie ceny końcowe)",
        "col_item": "Towar",
        "col_cat": "Klasa",
        "col_own": "Stan (Tr.)",
        "col_avg": "Śr. zakup",
        "col_price": "Kup / Sprz.",
        "col_liq": "Limit m.",
        "col_chg": "Zmiana",
        "cat_raw": "Surowiec",
        "cat_inter": "Półprodukt",
        "cat_cons": "Konsumpc.",
        "cat_adv": "Zaawans.",
        "cat_safe": "Kruszec",
        "c_grain": "Zboże",
        "c_wood": "Drewno",
        "c_iron": "Ruda żelaza",
        "c_coal": "Węgiel",
        "c_oil": "Ropa naftowa",
        "c_steel": "Stal",
        "c_chem": "Chemikalia",
        "c_cloth": "Tkaniny",
        "c_power": "Energia",
        "c_food": "Żywność",
        "c_furn": "Meble",
        "c_mach": "Maszyny",
        "c_elec": "Elektronika",
        "c_meds": "Leki",
        "c_gold": "Złoto",
        "c_lux": "Dobra luksusowe",
        "cyc_recovery": "Ożywienie",
        "cyc_boom": "Boom",
        "cyc_overheat": "Przegrzanie",
        "cyc_recession": "Recesja",
        "cyc_crisis": "Kryzys",
        "buy": "Kup (dostawa: 1 mies.)",
        "sell": "Sprzedaj (z magaz.)",
        "qty": "Ilość",
        "chart_title": "Historia cen (24 mies.) i analiza",
        "wh_status": "Magazyn: {used}+{tr}/{cap}  |  Czynsz: {cost}$/mies.",
        "wh_upgrade": "Rozbuduj magazyn (+200 poj. za {cost}$)",
        "fac_build": "Zbuduj ({cost}$)",
        "fac_toggle": "Włącz / Wstrzymaj",
        "fac_active": "AKTYWNA",
        "fac_paused": "WSTRZYMANA",
        "f_mill": "Tartak / Stolarnia",
        "f_bakery": "Zakład Spożywczy",
        "f_powerplant": "Elektrownia Węglowa",
        "f_steelworks": "Huta Stali",
        "f_refinery": "Rafineria Chemiczna",
        "f_machines": "Fabryka Maszyn",
        "f_electronics": "Fabryka Elektroniki",
        "f_pharma": "Laboratorium Farmaceutyczne",
        "bank_box": "Bankowość i Kredyty",
        "borrow": "Weź kredyt (+2500$)",
        "repay": "Spłać dług (-2500$)",
        "deposit_add": "Wpłać na lokatę (+2000$)",
        "deposit_wd": "Wypłać lokatę",
        "stocks_box": "Giełda Spółek",
        "rd_box": "Badania i Rozwój (R&D)",
        "rd_logistics": "Logistyka (-15% transp./poz.)",
        "rd_automation": "Automatyzacja (-10% kosztów i kadr/poz.)",
        "rd_intel": "Wywiad rynkowy (prognozy cen)",
        "rd_tax_opt": "Optymalizacja podatkowa (-1.5% podatku/poz.)",
        "rd_cold_chain": "Łańcuch chłodniczy (-20% psucia/poz.)",
        "upgrade": "Ulepsz ({cost}$)",
        "maxed": "MAX",
        "fut_box": "Kontrakty Terminowe (Futures — Depozyt 25%)",
        "fut_open_long": "Otwórz LONG (Kupno)",
        "fut_open_short": "Otwórz SHORT (Sprzedaż)",
        "fut_term": "Termin (mies.)",
        "fut_active": "Aktywne kontrakty",
        "fut_settled": "Rozliczono kontrakt {side} {comm} x{qty}: {pnl:+.2f}$",
        "rivals_box": "Ranking Korporacji (Ty vs Rywale AI)",
        "ai_move": "{corp} agresywnie skupuje {comm}!",
        "ai_dump": "{corp} wyprzedaje zapasy {comm}!",
        "intel_low": "Wywiad poz. 0: Zbadaj Wywiad rynkowy, aby widzieć sygnały.",
        "intel_cheap": "Sygnał: Cena wyraźnie poniżej średniej — okazja do zakupu.",
        "intel_exp": "Sygnał: Cena wyraźnie powyżej średniej — rozważ sprzedaż.",
        "intel_mid": "Sygnał: Rynek w równowadze wokół średniej.",
        "err_cash": "Za mało gotówki!",
        "err_space": "Brak miejsca w magazynie (licząc z towarem w drodze)!",
        "err_stock": "Za mało towaru w magazynie (kupiony towar dotrze po odliczeniu czasu do końca miesiąca)!",
        "err_liquidity": "Przekroczono miesięczny limit płynności tego regionu dla tego towaru!",
        "err_loan": "Przekroczono limit kredytowy (zależny od majątku)!",
        "saved_ok": "Zapisano stan imperium.",
        "loaded_ok": "Wczytano zapis imperium.",
        "no_save": "Brak zapisu gry.",
        "bankrupt": "BANKRUCTWO! Twoje zobowiązania przekroczyły majątek w miesiącu {m}.",
        "ev_delivered": "Dostawa dotarła do magazynu: {items}",
        "ev_produced": "Produkcja fabryk: zużyto [{inp}] → wytworzono [{out}]",
        "ev_spoiled": "Straty magazynowe (psucie starszych zapasów): {items}",
        "ev_drought": "Susza! Ceny Zboża i Żywności gwałtownie rosną.",
        "ev_strike": "Strajk w kopalniach! Ruda i Węgiel drożeją.",
        "ev_oil": "Kryzys naftowy! Ropa i Chemikalia skaczą w górę.",
        "ev_tech": "Przełom technologiczny! Popyt na Elektronikę i Maszyny rośnie.",
        "ev_crash": "Krach giełdowy! Akcje tanieją, Złoto drożeje.",
        "ev_boom": "Fala inwestycji! Spółki wypłacają dodatkową premię.",
        "pnl_hdr": "Bilans ostatniego miesiąca (P&L)",
        "log_hdr": "Dziennik operacji i rynku",
    },
    "en": {
        "win_title": "SAKS Beta — SAKS Economic Empire (Hardcore 4X Tycoon)",
        "banner_title": "SAKS ECONOMIC EMPIRE",
        "banner_sub": "Market strategy: live countdown & delivery transit, liquidity caps, factories, futures & AI",
        "month": "Month",
        "cash": "Cash",
        "net_worth": "Net Worth",
        "debt": "Debt",
        "cycle": "Economy",
        "rate": "Rate",
        "staff": "Staff",
        "timer_fmt": "Next mo. in: {t}",
        "timer_paused": "PAUSED ({t})",
        "pause": "Pause",
        "resume": "Resume",
        "next_month": "Next Month (Now)",
        "save": "Save",
        "load": "Load",
        "new_game": "New Game",
        "diff": "Difficulty",
        "diff_normal": "Standard",
        "diff_hard": "Hard",
        "diff_hardcore": "Crisis (Hardcore)",
        "close": "Close",
        "tab_market": "Market & Trade",
        "tab_prod": "Factories & Storage",
        "tab_fin": "Bank, Stocks & R&D",
        "tab_fut": "Futures & Rivals",
        "tab_rep": "Report & Log",
        "region": "Regional Market",
        "reg_center": "Trade Center ($0 base transp.)",
        "reg_agro": "Agro Belt (cheap grain/food)",
        "reg_mining": "Mining Basin (cheap ore/coal)",
        "reg_port": "Sea Port (cheap oil/cloth)",
        "reg_tech": "Tech Valley (cheap elec/chem)",
        "reg_metro": "Metropolis (high retail prices)",
        "col_item": "Commodity",
        "col_cat": "Class",
        "col_own": "Owned (Tr.)",
        "col_avg": "Avg Buy",
        "col_price": "Ask / Bid",
        "col_liq": "Mo. Cap",
        "col_chg": "Change",
        "cat_raw": "Raw",
        "cat_inter": "Interm.",
        "cat_cons": "Consumer",
        "cat_adv": "Advanced",
        "cat_safe": "Bullion",
        "c_grain": "Grain",
        "c_wood": "Wood",
        "c_iron": "Iron Ore",
        "c_coal": "Coal",
        "c_oil": "Crude Oil",
        "c_steel": "Steel",
        "c_chem": "Chemicals",
        "c_cloth": "Textiles",
        "c_power": "Power",
        "c_food": "Food",
        "c_furn": "Furniture",
        "c_mach": "Machinery",
        "c_elec": "Electronics",
        "c_meds": "Medicine",
        "c_gold": "Gold",
        "c_lux": "Luxury Goods",
        "cyc_recovery": "Recovery",
        "cyc_boom": "Boom",
        "cyc_overheat": "Overheat",
        "cyc_recession": "Recession",
        "cyc_crisis": "Crisis",
        "buy": "Buy (1 mo. transit)",
        "sell": "Sell (from stock)",
        "qty": "Qty",
        "chart_title": "Price History (24 mo.) & Analysis",
        "wh_status": "Warehouse: {used}+{tr}/{cap}  |  Rent: ${cost}/mo.",
        "wh_upgrade": "Expand Warehouse (+200 cap for ${cost})",
        "fac_build": "Build (${cost})",
        "fac_toggle": "Enable / Pause",
        "fac_active": "ACTIVE",
        "fac_paused": "PAUSED",
        "f_mill": "Timber & Furniture Mill",
        "f_bakery": "Food Processing Plant",
        "f_powerplant": "Coal Power Plant",
        "f_steelworks": "Steelworks",
        "f_refinery": "Chemical Refinery",
        "f_machines": "Machinery Factory",
        "f_electronics": "Electronics Fab",
        "f_pharma": "Pharma Lab",
        "bank_box": "Banking & Credit",
        "borrow": "Borrow (+$2,500)",
        "repay": "Repay Debt (-$2,500)",
        "deposit_add": "Deposit (+$2,000)",
        "deposit_wd": "Withdraw Deposit",
        "stocks_box": "Stock Exchange",
        "rd_box": "Research & Development (R&D)",
        "rd_logistics": "Logistics (-15% transp./lvl)",
        "rd_automation": "Automation (-10% upkeep & staff/lvl)",
        "rd_intel": "Market Intel (price signals)",
        "rd_tax_opt": "Tax Optimization (-1.5% tax/lvl)",
        "rd_cold_chain": "Cold Chain (-20% spoilage/lvl)",
        "upgrade": "Upgrade (${cost})",
        "maxed": "MAX",
        "fut_box": "Futures Contracts (25% Margin Deposit)",
        "fut_open_long": "Open LONG (Buy)",
        "fut_open_short": "Open SHORT (Sell)",
        "fut_term": "Term (mo.)",
        "fut_active": "Active Contracts",
        "fut_settled": "Settled {side} {comm} x{qty}: {pnl:+.2f}$",
        "rivals_box": "Corporate Leaderboard (You vs AI Rivals)",
        "ai_move": "{corp} aggressively buys {comm}!",
        "ai_dump": "{corp} dumps {comm} inventory!",
        "intel_low": "Intel lvl 0: Research Market Intel to unlock price signals.",
        "intel_cheap": "Signal: Price well below moving average — buying opportunity.",
        "intel_exp": "Signal: Price well above moving average — consider selling.",
        "intel_mid": "Signal: Market trading near equilibrium.",
        "err_cash": "Insufficient cash!",
        "err_space": "Warehouse full (including goods in transit)!",
        "err_stock": "Not enough inventory (purchased goods arrive when month timer hits 00:00)!",
        "err_liquidity": "Monthly regional liquidity cap exceeded for this commodity!",
        "err_loan": "Credit limit exceeded (depends on net worth)!",
        "saved_ok": "Empire saved.",
        "loaded_ok": "Empire loaded.",
        "no_save": "No saved game found.",
        "bankrupt": "BANKRUPTCY! Liabilities exceeded assets in month {m}.",
        "ev_delivered": "Delivery arrived at warehouse: {items}",
        "ev_produced": "Factory production: used [{inp}] → produced [{out}]",
        "ev_spoiled": "Warehouse spoilage (older stock): {items}",
        "ev_drought": "Drought! Grain and Food prices surge.",
        "ev_strike": "Miners' strike! Iron Ore and Coal spike.",
        "ev_oil": "Oil shock! Crude Oil and Chemicals jump.",
        "ev_tech": "Tech breakthrough! Electronics and Machinery demand rises.",
        "ev_crash": "Market crash! Stocks tumble while Gold rallies.",
        "ev_boom": "Investment wave! Corporations pay extra bonuses.",
        "pnl_hdr": "Last Month P&L",
        "log_hdr": "Operations & Market Log",
    },
}


def _detect_initial_lang() -> str:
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
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    w = min(width, max(920, sw - 50))
    h = min(height, max(650, sh - 70))
    px = max(0, (sw // 2) - (w // 2))
    py = max(0, (sh // 2) - (h // 2))
    win.geometry(f"{w}x{h}+{px}+{py}")


class EconomyEngine:
    """Silnik symulacji ekonomicznej z tranzytem dostaw, limitami płynności i AI."""

    SPREAD = 0.035  # +/- 3.5% spreadu kupna/sprzedaży

    def __init__(self, diff_key: str = "normal") -> None:
        self.diff_key = diff_key if diff_key in DIFFICULTIES else "normal"
        self.new_game(self.diff_key)

    def new_game(self, diff_key: str | None = None) -> None:
        if diff_key and diff_key in DIFFICULTIES:
            self.diff_key = diff_key
        d = DIFFICULTIES[self.diff_key]
        self.month = 1
        self.cash = d["cash"]
        self.debt = 0.0
        self.deposit = 0.0
        self.wh_cap = 250
        self.wh_level = 1
        self.cycle = "recovery"
        self.cycle_left = 8
        self.interest_rate = d["rate_base"]
        self.inflation = 1.0
        self.bankrupt = False

        self.inv: dict[str, int] = {k: 0 for k in COMM_ORDER}
        self.in_transit: dict[str, int] = {k: 0 for k in COMM_ORDER}
        self.transit_cost: dict[str, float] = {k: 0.0 for k in COMM_ORDER}
        self.avg_cost: dict[str, float] = {k: 0.0 for k in COMM_ORDER}
        self.prices: dict[str, float] = {}
        self.history: dict[str, list[float]] = {}
        self.impact: dict[str, float] = {k: 0.0 for k in COMM_ORDER}
        self.reg_liq: dict[str, dict[str, int]] = {}
        self._refresh_liquidity()

        for k, info in COMMODITIES.items():
            p = round(info["base"] * random.uniform(0.92, 1.08), 2)
            self.prices[k] = p
            self.history[k] = [round(p * random.uniform(0.95, 1.05), 2) for _ in range(11)] + [p]

        self.factories: dict[str, dict] = {k: {"count": 0, "active": True} for k in FACTORIES}
        self.stocks_owned: dict[str, int] = {k: 0 for k in STOCKS}
        self.stock_prices: dict[str, float] = {k: v["price"] for k, v in STOCKS.items()}
        self.rd: dict[str, int] = {k: 0 for k in RD_DEFS}
        self.futures: list[dict] = []
        self.ai_corps: list[dict] = [dict(c) for c in AI_CORPS_INIT]
        self.last_pnl: dict[str, float] = {
            "upkeep": 0.0,
            "wages": 0.0,
            "prop_tax": 0.0,
            "interest": 0.0,
            "div": 0.0,
            "futures": 0.0,
            "net": 0.0,
        }

    def _refresh_liquidity(self) -> None:
        self.reg_liq = {
            r["id"]: {
                k: max(10, int(COMMODITIES[k]["liq"] * random.uniform(0.8, 1.2)))
                for k in COMM_ORDER
            }
            for r in REGIONS
        }

    def inv_used(self) -> int:
        return sum(self.inv.values())

    def transit_used(self) -> int:
        return sum(self.in_transit.values())

    def tax_rate(self) -> float:
        base = DIFFICULTIES[self.diff_key]["tax"]
        return max(0.02, base - self.rd["tax_opt"] * 0.015)

    def total_staff(self) -> int:
        auto_red = max(0.5, 1.0 - self.rd["automation"] * 0.10)
        fac_staff = sum(
            int(self.factories[fk]["count"] * FACTORIES[fk]["staff"] * auto_red)
            for fk in FACTORIES
        )
        return 4 * self.wh_level + fac_staff

    def region_spot(self, comm: str, region_id: str) -> float:
        reg = next((r for r in REGIONS if r["id"] == region_id), REGIONS[0])
        mult = reg["mult"].get(comm, 1.0)
        return self.prices[comm] * mult

    def buy_price(self, comm: str, region_id: str) -> float:
        return round(self.region_spot(comm, region_id) * (1.0 + self.SPREAD), 2)

    def sell_price(self, comm: str, region_id: str) -> float:
        return round(self.region_spot(comm, region_id) * (1.0 - self.SPREAD), 2)

    def transport_fee(self, comm: str, region_id: str, qty: int) -> float:
        reg = next((r for r in REGIONS if r["id"] == region_id), REGIONS[0])
        disc = max(0.25, 1.0 - self.rd["logistics"] * 0.15)
        per_unit = COMMODITIES[comm]["storage"] * (2.2 if region_id != "center" else 0.8)
        return round((reg["transport"] + qty * per_unit) * disc, 2)

    def property_value(self) -> float:
        fac_val = sum(self.factories[k]["count"] * FACTORIES[k]["cost"] * 0.7 for k in FACTORIES)
        wh_val = self.wh_level * 1800.0
        return round(fac_val + wh_val, 2)

    def net_worth(self) -> float:
        inv_val = sum((self.inv[k] + self.in_transit[k]) * self.prices[k] for k in COMM_ORDER)
        stk_val = sum(self.stocks_owned[k] * self.stock_prices[k] for k in STOCKS)
        fut_margin = sum(f["margin"] for f in self.futures)
        return round(self.cash + inv_val + self.property_value() + stk_val + self.deposit + fut_margin - self.debt, 2)

    def max_loan(self) -> float:
        return max(5000.0, round(self.net_worth() * 0.65, 2))

    def buy_commodity(self, comm: str, qty: int, region_id: str) -> tuple[bool, str]:
        if qty <= 0:
            return False, "err_stock"
        if self.reg_liq[region_id][comm] < qty:
            return False, "err_liquidity"
        if self.inv_used() + self.transit_used() + qty > self.wh_cap:
            return False, "err_space"

        unit_p = self.buy_price(comm, region_id)
        fee = self.transport_fee(comm, region_id, qty)
        total = round(unit_p * qty * (1.0 + self.tax_rate() * 0.5) + fee, 2)
        if self.cash < total:
            return False, "err_cash"

        self.in_transit[comm] += qty
        self.transit_cost[comm] += unit_p * qty
        self.reg_liq[region_id][comm] -= qty
        self.cash = round(self.cash - total, 2)
        self.prices[comm] = round(self.prices[comm] * (1.0 + min(0.08, qty * 0.0005)), 2)
        self.impact[comm] = min(0.25, self.impact[comm] + qty * 0.0010)
        return True, ""

    def sell_commodity(self, comm: str, qty: int, region_id: str) -> tuple[bool, str, float]:
        if qty <= 0 or self.inv[comm] < qty:
            return False, "err_stock", 0.0
        if self.reg_liq[region_id][comm] < qty:
            return False, "err_liquidity", 0.0

        unit_p = self.sell_price(comm, region_id)
        fee = self.transport_fee(comm, region_id, qty)
        gross = unit_p * qty
        net = round(gross * (1.0 - self.tax_rate()) - fee, 2)
        self.inv[comm] -= qty
        self.reg_liq[region_id][comm] -= qty
        if self.inv[comm] == 0:
            self.avg_cost[comm] = 0.0
        self.cash = round(self.cash + net, 2)
        self.prices[comm] = round(max(5.0, self.prices[comm] * (1.0 - min(0.08, qty * 0.0005))), 2)
        self.impact[comm] = max(-0.25, self.impact[comm] - qty * 0.0010)
        return True, "", net

    def open_future(self, comm: str, side: str, qty: int, term: int) -> tuple[bool, str]:
        if qty <= 0:
            return False, "err_stock"
        strike = self.prices[comm]
        margin = round(strike * qty * 0.25, 2)
        if self.cash < margin:
            return False, "err_cash"
        self.cash = round(self.cash - margin, 2)
        self.futures.append({
            "comm": comm,
            "side": side,
            "qty": qty,
            "strike": strike,
            "margin": margin,
            "months_left": term,
        })
        return True, ""

    def next_month(self) -> list[tuple[str, dict]]:
        if self.bankrupt:
            return []
        events: list[tuple[str, dict]] = []
        d_cfg = DIFFICULTIES[self.diff_key]
        upkeep_mult = d_cfg["upkeep_mult"]

        # 0. Dostarczenie towarów z tranzytu do magazynu
        delivered: dict[str, int] = {}
        for k in COMM_ORDER:
            tr_q = self.in_transit[k]
            if tr_q > 0:
                old_q = self.inv[k]
                new_q = old_q + tr_q
                self.avg_cost[k] = round(((old_q * self.avg_cost[k]) + self.transit_cost[k]) / new_q, 2)
                self.inv[k] = new_q
                self.in_transit[k] = 0
                self.transit_cost[k] = 0.0
                delivered[k] = tr_q
        if delivered:
            events.append(("ev_delivered", {"items": delivered}))

        # 1. Cykl koniunkturalny
        self.cycle_left -= 1
        if self.cycle_left <= 0:
            idx = (CYCLES.index(self.cycle) + 1) % len(CYCLES)
            self.cycle = CYCLES[idx]
            self.cycle_left = random.randint(5, 11)
            base_r = d_cfg["rate_base"]
            cyc_r = {"recovery": 0.0, "boom": 0.02, "overheat": 0.05, "recession": 0.03, "crisis": -0.01}[self.cycle]
            self.interest_rate = max(0.02, round(base_r + cyc_r + random.uniform(-0.01, 0.01), 3))

        # 2. Produkcja w fabrykach
        fac_upkeep = 0.0
        auto_disc = max(0.45, 1.0 - self.rd["automation"] * 0.10)
        consumed: dict[str, int] = {}
        produced: dict[str, int] = {}
        for fk, fdata in self.factories.items():
            cnt = fdata["count"]
            if cnt <= 0:
                continue
            fdef = FACTORIES[fk]
            fac_upkeep += fdef["upkeep"] * cnt * upkeep_mult * auto_disc * (1.0 if fdata["active"] else 0.30)
            if not fdata["active"]:
                continue
            for _ in range(cnt):
                if all(self.inv[ik] >= iv for ik, iv in fdef["in"].items()):
                    for ik, iv in fdef["in"].items():
                        self.inv[ik] -= iv
                        consumed[ik] = consumed.get(ik, 0) + iv
                    for ok, ov in fdef["out"].items():
                        if self.inv_used() + ov <= self.wh_cap:
                            self.inv[ok] += ov
                            produced[ok] = produced.get(ok, 0) + ov
        if produced:
            events.append(("ev_produced", {"inp": consumed, "out": produced}))

        # 3. Pensje, podatek od nieruchomości i psucie starszych zapasów
        wage_mult = {"recovery": 1.0, "boom": 1.15, "overheat": 1.28, "recession": 0.95, "crisis": 0.88}[self.cycle]
        wages = round(self.total_staff() * 24.0 * self.inflation * wage_mult * upkeep_mult, 2)
        prop_tax = round(self.property_value() * d_cfg["prop_tax"], 2)

        cold_disc = max(0.15, 1.0 - self.rd["cold_chain"] * 0.20)
        wh_upkeep = 120.0 * self.wh_level * upkeep_mult
        spoiled: dict[str, int] = {}
        for k in COMM_ORDER:
            if self.inv[k] > 0:
                wh_upkeep += self.inv[k] * COMMODITIES[k]["storage"] * 0.35
                perish = COMMODITIES[k]["perish"] * cold_disc
                if perish > 0:
                    # Świeżo dostarczony towar z tego miesiąca nie psuje się przy odbiorze
                    spoilable = max(0, self.inv[k] - delivered.get(k, 0))
                    lost = int(spoilable * perish)
                    if lost > 0:
                        self.inv[k] -= lost
                        spoiled[k] = lost
        if spoiled:
            events.append(("ev_spoiled", {"items": spoiled}))

        # 4. Odsetki, lokata i dywidendy
        loan_cost = round(self.debt * (self.interest_rate / 12.0), 2)
        dep_gain = round(self.deposit * ((self.interest_rate * 0.6) / 12.0), 2)
        self.deposit = round(self.deposit + dep_gain, 2)

        div_gain = 0.0
        for sk, sdef in STOCKS.items():
            if self.stocks_owned[sk] > 0:
                div_gain += self.stocks_owned[sk] * self.stock_prices[sk] * sdef["div"]
        div_gain = round(div_gain, 2)

        # 5. Konkurencyjne korporacje AI
        cyc_bias = {"recovery": 0.01, "boom": 0.03, "overheat": 0.04, "recession": -0.03, "crisis": -0.05}[self.cycle]
        for corp in self.ai_corps:
            roi = random.uniform(-0.025, 0.048) + cyc_bias * 0.55
            corp["cash"] = round(max(4000.0, corp["cash"] * (1.0 + roi)), 2)
            if random.random() < 0.28:
                tc = random.choice(corp["focus"])
                if random.random() < 0.55:
                    self.impact[tc] = min(0.25, self.impact[tc] + 0.06 * corp["aggro"])
                    events.append(("ai_move", {"corp": corp["name"], "comm": tc}))
                else:
                    self.impact[tc] = max(-0.25, self.impact[tc] - 0.06 * corp["aggro"])
                    events.append(("ai_dump", {"corp": corp["name"], "comm": tc}))

        # 6. Aktualizacja cen rynkowych i akcji
        self.inflation *= 1.0015
        ev_key = None
        if random.random() < 0.16:
            ev_key = random.choice(["ev_drought", "ev_strike", "ev_oil", "ev_tech", "ev_crash", "ev_boom"])
            events.append((ev_key, {}))

        for k, cdef in COMMODITIES.items():
            mean = cdef["base"] * self.inflation
            reversion = (mean - self.prices[k]) / mean * 0.18
            shock = random.gauss(0, cdef["vol"] * 0.55)
            bias = cyc_bias if k != "gold" else -cyc_bias * 0.7
            if ev_key == "ev_drought" and k in ("grain", "food"):
                shock += 0.28
            elif ev_key == "ev_strike" and k in ("iron", "coal", "steel"):
                shock += 0.25
            elif ev_key == "ev_oil" and k in ("oil", "chem"):
                shock += 0.26
            elif ev_key == "ev_tech" and k in ("elec", "mach"):
                shock += 0.24
            elif ev_key == "ev_crash" and k == "gold":
                shock += 0.18

            new_p = self.prices[k] * (1.0 + reversion + shock + bias + self.impact[k])
            new_p = max(mean * 0.35, min(mean * 2.8, new_p))
            self.prices[k] = round(new_p, 2)
            self.history[k] = (self.history[k] + [self.prices[k]])[-24:]
            self.impact[k] *= 0.4

        for sk, sdef in STOCKS.items():
            sec_ratio = self.prices[sdef["sector"]] / COMMODITIES[sdef["sector"]]["base"]
            s_shock = random.gauss(0, 0.06) + cyc_bias * 0.8 + (sec_ratio - 1.0) * 0.05
            if ev_key == "ev_crash" and sk != "GOLD":
                s_shock -= 0.18
            elif ev_key == "ev_boom":
                s_shock += 0.12
            self.stock_prices[sk] = round(max(10.0, self.stock_prices[sk] * (1.0 + s_shock)), 2)

        # 7. Rozliczenie wygasających kontraktów Futures
        fut_pnl_total = 0.0
        remaining_fut = []
        for f in self.futures:
            f["months_left"] -= 1
            if f["months_left"] <= 0:
                cur_p = self.prices[f["comm"]]
                diff = (cur_p - f["strike"]) if f["side"] == "LONG" else (f["strike"] - cur_p)
                pnl = round(diff * f["qty"], 2)
                payout = round(f["margin"] + pnl, 2)
                self.cash = round(self.cash + payout, 2)
                fut_pnl_total = round(fut_pnl_total + pnl, 2)
                events.append(("fut_settled", {"side": f["side"], "comm": f["comm"], "qty": f["qty"], "pnl": pnl}))
            else:
                remaining_fut.append(f)
        self.futures = remaining_fut

        # 8. Księgowanie kosztów stałych i reset płynności regionalnej
        total_out = round(fac_upkeep + wh_upkeep + wages + prop_tax + loan_cost, 2)
        self.cash = round(self.cash + div_gain - total_out, 2)
        if self.cash < 0:
            self.debt = round(self.debt + abs(self.cash), 2)
            self.cash = 0.0

        self.last_pnl = {
            "upkeep": round(fac_upkeep + wh_upkeep, 2),
            "wages": wages,
            "prop_tax": prop_tax,
            "interest": loan_cost,
            "div": round(div_gain + dep_gain, 2),
            "futures": fut_pnl_total,
            "net": round(div_gain + dep_gain + fut_pnl_total - total_out, 2),
        }

        self._refresh_liquidity()
        self.month += 1
        if self.debt > max(10000.0, self.net_worth() * 1.5) and self.net_worth() < 0:
            self.bankrupt = True
            events.append(("bankrupt", {"m": self.month}))
        return events

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    def from_dict(self, data: dict) -> None:
        self.new_game(data.get("diff_key", "normal"))
        self.__dict__.update(data)


class SaksEconomyApp:
    """Interfejs graficzny gry SAKS Imperium Ekonomiczne."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.engine = EconomyEngine("normal")
        self.selected_comm = "grain"
        self.region_id = "center"
        self.logs: list[str] = []
        self.seconds_left = MONTH_SECONDS
        self.timer_paused = False

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(1000, 660)
        _fit_and_center(self.root, 1220, 770)

        self._build_ui()
        self._refresh_all()
        self.root.after(1000, self._tick_timer)

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _fmt_time(self, secs: int) -> str:
        m, s = divmod(max(0, secs), 60)
        return f"{m:02d}:{s:02d}"

    def _fmt_items(self, items: dict[str, int]) -> str:
        return ", ".join(f"{v}×{self._t('c_' + k)}" for k, v in items.items())

    def _tick_timer(self) -> None:
        if not self.timer_paused and not self.engine.bankrupt:
            self.seconds_left -= 1
            if self.seconds_left <= 0:
                self.seconds_left = MONTH_SECONDS
                self._next_month()
            else:
                self._update_timer_ui()
        self.root.after(1000, self._tick_timer)

    def _update_timer_ui(self) -> None:
        t_str = self._fmt_time(self.seconds_left)
        if self.timer_paused:
            self.timer_var.set(self._t("timer_paused").format(t=t_str))
            self.timer_lbl.configure(fg="#f59e0b")
        else:
            self.timer_var.set(self._t("timer_fmt").format(t=t_str))
            self.timer_lbl.configure(fg="#38bdf8")

    def _toggle_pause(self) -> None:
        self.timer_paused = not self.timer_paused
        self.pause_btn.configure(text=self._t("resume") if self.timer_paused else self._t("pause"))
        self._update_timer_ui()

    def _add_log(self, msg: str) -> None:
        self.logs.insert(0, f"[M{self.engine.month}] {msg}")
        self.logs = self.logs[:80]
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert("1.0", "\n".join(self.logs))
        self.log_box.configure(state="disabled")

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=48, padx=14)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text=self._t("banner_title"), bg="#141e30", fg="#f8fafc", font=("TkDefaultFont", 12, "bold")).pack(side="left", pady=8)
        tk.Label(banner, text="  —  " + self._t("banner_sub"), bg="#141e30", fg="#cbd5e1", font=("TkDefaultFont", 8)).pack(side="left", pady=10)

        hud = tk.Frame(self.root, bg="#1e2f4d", padx=14, pady=5)
        hud.pack(side="top", fill="x")
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        self.hud_var = tk.StringVar(value="")
        tk.Label(hud, textvariable=self.hud_var, bg="#1e2f4d", fg="#fde68a", font=("Consolas", 9, "bold"), anchor="w").pack(side="left", fill="x", expand=True)

        self.timer_var = tk.StringVar(value="")
        self.timer_lbl = tk.Label(hud, textvariable=self.timer_var, bg="#1e2f4d", fg="#38bdf8", font=("Consolas", 9, "bold"), anchor="e")
        self.timer_lbl.pack(side="right")

        bottom = tk.Frame(self.root, bg="#ebe5d8", padx=12, pady=6)
        bottom.pack(side="bottom", fill="x")

        tk.Button(bottom, text=self._t("next_month"), bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 9, "bold"), padx=12, command=self._next_month_now).pack(side="left")
        self.pause_btn = tk.Button(bottom, text=self._t("resume") if self.timer_paused else self._t("pause"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._toggle_pause)
        self.pause_btn.pack(side="left", padx=(6, 4))

        tk.Button(bottom, text=self._t("save"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._save_game).pack(side="left", padx=(8, 4))
        tk.Button(bottom, text=self._t("load"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._load_game).pack(side="left", padx=4)

        tk.Label(bottom, text=self._t("diff") + ":", bg="#ebe5d8", fg="#141e30", font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(10, 4))
        self.diff_var = tk.StringVar(value=self._t("diff_" + self.engine.diff_key))
        ttk.Combobox(bottom, textvariable=self.diff_var, values=[self._t("diff_normal"), self._t("diff_hard"), self._t("diff_hardcore")], state="readonly", width=16).pack(side="left", padx=2)
        tk.Button(bottom, text=self._t("new_game"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._new_game).pack(side="left", padx=4)

        tk.Button(bottom, text=self._t("close"), bg="#e7e0d2", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=10, command=self.root.destroy).pack(side="right")
        tk.Button(bottom, text="EN" if self.lang == "pl" else "PL", bg="#e8eef7", fg="#1a4b8c", font=("Consolas", 8, "bold"), padx=8, command=self._toggle_lang).pack(side="right", padx=6)

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=10, pady=8)

        self.tab_market = tk.Frame(nb, bg="#f5f1e8", padx=8, pady=8)
        self.tab_prod = tk.Frame(nb, bg="#f5f1e8", padx=8, pady=8)
        self.tab_fin = tk.Frame(nb, bg="#f5f1e8", padx=8, pady=8)
        self.tab_fut = tk.Frame(nb, bg="#f5f1e8", padx=8, pady=8)
        self.tab_rep = tk.Frame(nb, bg="#f5f1e8", padx=8, pady=8)

        nb.add(self.tab_market, text=self._t("tab_market"))
        nb.add(self.tab_prod, text=self._t("tab_prod"))
        nb.add(self.tab_fin, text=self._t("tab_fin"))
        nb.add(self.tab_fut, text=self._t("tab_fut"))
        nb.add(self.tab_rep, text=self._t("tab_rep"))

        self._build_market_tab()
        self._build_prod_tab()
        self._build_fin_tab()
        self._build_fut_tab()
        self._build_rep_tab()

    def _build_market_tab(self) -> None:
        top = tk.Frame(self.tab_market, bg="#f5f1e8")
        top.pack(fill="x", pady=(0, 6))
        tk.Label(top, text=self._t("region") + ":", bg="#f5f1e8", font=("TkDefaultFont", 9, "bold")).pack(side="left")
        self.reg_var = tk.StringVar(value=self._t("reg_" + self.region_id))
        reg_cb = ttk.Combobox(top, textvariable=self.reg_var, values=[self._t("reg_" + r["id"]) for r in REGIONS], state="readonly", width=42)
        reg_cb.pack(side="left", padx=8)
        reg_cb.bind("<<ComboboxSelected>>", self._on_region_change)

        self.wh_lbl = tk.Label(top, text="", bg="#f5f1e8", fg="#1a4b8c", font=("Consolas", 9, "bold"))
        self.wh_lbl.pack(side="right")

        body = tk.Frame(self.tab_market, bg="#f5f1e8")
        body.pack(fill="both", expand=True)

        cols = ("item", "cat", "own", "avg", "price", "liq", "chg")
        self.tree = ttk.Treeview(body, columns=cols, show="headings", height=16)
        col_cfg = [
            ("item", "col_item", 130, "w"),
            ("cat", "col_cat", 78, "w"),
            ("own", "col_own", 76, "e"),
            ("avg", "col_avg", 68, "e"),
            ("price", "col_price", 118, "e"),
            ("liq", "col_liq", 56, "e"),
            ("chg", "col_chg", 66, "e"),
        ]
        for cid, key, w, anc in col_cfg:
            self.tree.heading(cid, text=self._t(key))
            self.tree.column(cid, width=w, anchor=anc)
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        right = tk.Frame(body, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, width=390, padx=10, pady=8)
        right.pack(side="right", fill="y", padx=(10, 0))
        right.pack_propagate(False)

        tk.Label(right, text=self._t("chart_title"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        self.chart = tk.Canvas(right, width=365, height=195, bg="#0f172a", highlightthickness=0)
        self.chart.pack(pady=6)

        self.intel_var = tk.StringVar(value="")
        tk.Label(right, textvariable=self.intel_var, bg="#fffdf9", fg="#334155", font=("Consolas", 8), wraplength=360, justify="left", anchor="w").pack(fill="x", pady=(2, 8))

        qty_row = tk.Frame(right, bg="#fffdf9")
        qty_row.pack(fill="x", pady=4)
        tk.Label(qty_row, text=self._t("qty") + ":", bg="#fffdf9", font=("TkDefaultFont", 9, "bold")).pack(side="left")
        self.qty_var = tk.StringVar(value="10")
        tk.Entry(qty_row, textvariable=self.qty_var, width=8, font=("Consolas", 9)).pack(side="left", padx=6)
        for q in (1, 10, 50, 100):
            tk.Button(qty_row, text=str(q), width=4, bg="#e7e0d2", command=lambda v=q: self.qty_var.set(str(v))).pack(side="left", padx=2)

        btn_row = tk.Frame(right, bg="#fffdf9")
        btn_row.pack(fill="x", pady=8)
        tk.Button(btn_row, text=self._t("buy"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), width=19, command=self._buy_action).pack(side="left", padx=(0, 6))
        tk.Button(btn_row, text=self._t("sell"), bg="#b45309", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), width=17, command=self._sell_action).pack(side="left")

    def _build_prod_tab(self) -> None:
        wh_bar = tk.Frame(self.tab_prod, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        wh_bar.pack(fill="x", pady=(0, 8))
        self.wh_prod_lbl = tk.Label(wh_bar, text="", bg="#fffdf9", font=("TkDefaultFont", 9, "bold"))
        self.wh_prod_lbl.pack(side="left")
        self.wh_upg_btn = tk.Button(wh_bar, text="", bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._upgrade_wh)
        self.wh_upg_btn.pack(side="right")

        self.fac_frame = tk.Frame(self.tab_prod, bg="#f5f1e8")
        self.fac_frame.pack(fill="both", expand=True)

    def _build_fin_tab(self) -> None:
        top = tk.Frame(self.tab_fin, bg="#f5f1e8")
        top.pack(fill="x", pady=(0, 8))

        bank = tk.Frame(top, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        bank.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tk.Label(bank, text=self._t("bank_box"), bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        self.bank_lbl = tk.Label(bank, text="", bg="#fffdf9", font=("Consolas", 8), justify="left", anchor="w")
        self.bank_lbl.pack(fill="x", pady=4)
        brow = tk.Frame(bank, bg="#fffdf9")
        brow.pack(fill="x")
        tk.Button(brow, text=self._t("borrow"), bg="#b45309", fg="#ffffff", font=("TkDefaultFont", 8), command=self._borrow).pack(side="left", padx=2)
        tk.Button(brow, text=self._t("repay"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8), command=self._repay).pack(side="left", padx=2)
        tk.Button(brow, text=self._t("deposit_add"), bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 8), command=self._deposit_add).pack(side="left", padx=2)
        tk.Button(brow, text=self._t("deposit_wd"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=self._deposit_wd).pack(side="left", padx=2)

        self.rd_box = tk.Frame(top, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        self.rd_box.pack(side="right", fill="both", expand=True, padx=(6, 0))

        self.stocks_box = tk.Frame(self.tab_fin, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        self.stocks_box.pack(fill="both", expand=True)

    def _build_fut_tab(self) -> None:
        fut_card = tk.Frame(self.tab_fut, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        fut_card.pack(fill="x", pady=(0, 8))
        tk.Label(fut_card, text=self._t("fut_box"), bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 6))

        ctrl = tk.Frame(fut_card, bg="#fffdf9")
        ctrl.pack(fill="x", pady=(0, 6))
        self.fut_comm_var = tk.StringVar(value=self._t("c_grain"))
        ttk.Combobox(ctrl, textvariable=self.fut_comm_var, values=[self._t("c_" + k) for k in COMM_ORDER], state="readonly", width=18).pack(side="left", padx=(0, 8))

        tk.Label(ctrl, text=self._t("qty") + ":", bg="#fffdf9", font=("TkDefaultFont", 8, "bold")).pack(side="left")
        self.fut_qty_var = tk.StringVar(value="25")
        tk.Entry(ctrl, textvariable=self.fut_qty_var, width=7, font=("Consolas", 8)).pack(side="left", padx=6)

        tk.Label(ctrl, text=self._t("fut_term") + ":", bg="#fffdf9", font=("TkDefaultFont", 8, "bold")).pack(side="left")
        self.fut_term_var = tk.StringVar(value="3")
        ttk.Combobox(ctrl, textvariable=self.fut_term_var, values=["3", "6"], state="readonly", width=4).pack(side="left", padx=6)

        tk.Button(ctrl, text=self._t("fut_open_long"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=lambda: self._open_future("LONG")).pack(side="left", padx=4)
        tk.Button(ctrl, text=self._t("fut_open_short"), bg="#b45309", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=lambda: self._open_future("SHORT")).pack(side="left", padx=4)

        tk.Label(fut_card, text=self._t("fut_active"), bg="#fffdf9", fg="#334155", font=("TkDefaultFont", 8, "bold"), anchor="w").pack(fill="x")
        self.fut_list = tk.Label(fut_card, text="—", bg="#fffdf9", font=("Consolas", 8), justify="left", anchor="w")
        self.fut_list.pack(fill="x", pady=4)

        self.rivals_box = tk.Frame(self.tab_fut, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        self.rivals_box.pack(fill="both", expand=True)

    def _build_rep_tab(self) -> None:
        self.pnl_lbl = tk.Label(self.tab_rep, text="", bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8, font=("Consolas", 9), justify="left", anchor="w")
        self.pnl_lbl.pack(fill="x", pady=(0, 8))
        tk.Label(self.tab_rep, text=self._t("log_hdr"), bg="#f5f1e8", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        self.log_box = tk.Text(self.tab_rep, bg="#fffdf9", font=("Consolas", 8), state="disabled", wrap="word")
        self.log_box.pack(fill="both", expand=True, pady=(4, 0))

    def _refresh_all(self) -> None:
        e = self.engine
        self.hud_var.set(
            f"{self._t('month')}: {e.month}  |  "
            f"{self._t('cash')}: {e.cash:,.0f}$  |  "
            f"{self._t('net_worth')}: {e.net_worth():,.0f}$  |  "
            f"{self._t('debt')}: {e.debt:,.0f}$  |  "
            f"{self._t('staff')}: {e.total_staff()}  |  "
            f"{self._t('cycle')}: {self._t('cyc_' + e.cycle)}  |  "
            f"{self._t('rate')}: {e.interest_rate * 100:.1f}%"
        )
        self._update_timer_ui()
        wh_txt = self._t("wh_status").format(
            used=e.inv_used(),
            tr=e.transit_used(),
            cap=e.wh_cap,
            cost=int(120 * e.wh_level * DIFFICULTIES[e.diff_key]["upkeep_mult"]),
        )
        self.wh_lbl.configure(text=wh_txt)
        self.wh_prod_lbl.configure(text=wh_txt)
        wh_cost = int(2000 * (1.6 ** (e.wh_level - 1)))
        self.wh_upg_btn.configure(text=self._t("wh_upgrade").format(cost=wh_cost))

        self._refresh_market_tree()
        self._draw_chart()
        self._refresh_prod_tab()
        self._refresh_fin_tab()
        self._refresh_fut_tab()
        self._refresh_rep_tab()

    def _refresh_market_tree(self) -> None:
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        for k in COMM_ORDER:
            bp = self.engine.buy_price(k, self.region_id)
            sp = self.engine.sell_price(k, self.region_id)
            hist = self.engine.history[k]
            prev = hist[-2] if len(hist) >= 2 else self.engine.prices[k]
            pct = ((self.engine.prices[k] - prev) / prev * 100.0) if prev else 0.0
            arrow = "▲" if pct >= 0 else "▼"
            tr_q = self.engine.in_transit[k]
            own_str = f"{self.engine.inv[k]}" + (f" (+{tr_q})" if tr_q > 0 else "")
            self.tree.insert(
                "",
                "end",
                iid=k,
                values=(
                    self._t("c_" + k),
                    self._t("cat_" + COMMODITIES[k]["cat"]),
                    own_str,
                    f"{self.engine.avg_cost[k]:.1f}$" if self.engine.inv[k] else "—",
                    f"{bp:.1f} / {sp:.1f}$",
                    self.engine.reg_liq[self.region_id][k],
                    f"{arrow}{abs(pct):.1f}%",
                ),
            )
        if self.tree.exists(self.selected_comm):
            self.tree.selection_set(self.selected_comm)

    def _draw_chart(self) -> None:
        c = self.chart
        c.delete("all")
        hist = self.engine.history.get(self.selected_comm, [])
        if len(hist) < 2:
            return
        w, h, pad = 365, 195, 22
        lo, hi = min(hist), max(hist)
        span = max(1.0, hi - lo)
        avg = sum(hist) / len(hist)

        avg_y = h - pad - ((avg - lo) / span) * (h - 2 * pad)
        c.create_line(pad, avg_y, w - pad, avg_y, fill="#475569", dash=(4, 3))

        pts = []
        for idx, val in enumerate(hist):
            x = pad + idx * (w - 2 * pad) / max(1, len(hist) - 1)
            y = h - pad - ((val - lo) / span) * (h - 2 * pad)
            pts.extend([x, y])
        c.create_line(*pts, fill="#38bdf8", width=2.2)
        c.create_text(pad, 10, text=f"{self._t('c_' + self.selected_comm)}  Max: {hi:.1f}$", fill="#e2e8f0", anchor="w", font=("Consolas", 8, "bold"))
        c.create_text(pad, h - 10, text=f"Min: {lo:.1f}$   Avg: {avg:.1f}$", fill="#94a3b8", anchor="w", font=("Consolas", 8))

        if self.engine.rd["intel"] <= 0:
            self.intel_var.set(self._t("intel_low"))
        else:
            cur = self.engine.prices[self.selected_comm]
            if cur < avg * 0.90:
                self.intel_var.set(self._t("intel_cheap"))
            elif cur > avg * 1.10:
                self.intel_var.set(self._t("intel_exp"))
            else:
                self.intel_var.set(self._t("intel_mid"))

    def _refresh_prod_tab(self) -> None:
        for w in self.fac_frame.winfo_children():
            w.destroy()
        for idx, (fk, fdef) in enumerate(FACTORIES.items()):
            fdata = self.engine.factories[fk]
            card = tk.Frame(self.fac_frame, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=8, pady=6)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            in_str = ", ".join(f"{v}×{self._t('c_' + k)}" for k, v in fdef["in"].items())
            out_str = ", ".join(f"{v}×{self._t('c_' + k)}" for k, v in fdef["out"].items())
            st = self._t("fac_active") if fdata["active"] else self._t("fac_paused")
            tk.Label(card, text=f"{self._t('f_' + fk)}  [{fdata['count']}] — {st}", bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
            tk.Label(card, text=f"{in_str}  →  {out_str}  |  -{fdef['upkeep']:.0f}$/m  |  {fdef['staff']} os.", bg="#fffdf9", fg="#334155", font=("Consolas", 8), anchor="w").pack(fill="x", pady=2)
            row = tk.Frame(card, bg="#fffdf9")
            row.pack(fill="x")
            tk.Button(row, text=self._t("fac_build").format(cost=int(fdef["cost"])), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8), command=lambda k=fk: self._build_factory(k)).pack(side="left")
            tk.Button(row, text=self._t("fac_toggle"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=lambda k=fk: self._toggle_factory(k)).pack(side="left", padx=6)
        self.fac_frame.columnconfigure(0, weight=1)
        self.fac_frame.columnconfigure(1, weight=1)

    def _refresh_fin_tab(self) -> None:
        e = self.engine
        self.bank_lbl.configure(
            text=f"{self._t('debt')}: {e.debt:,.2f}$ / Limit: {e.max_loan():,.0f}$\n"
                 f"Deposit: {e.deposit:,.2f}$  |  {self._t('rate')}: {e.interest_rate * 100:.1f}%"
        )

        for w in self.rd_box.winfo_children():
            w.destroy()
        tk.Label(self.rd_box, text=self._t("rd_box"), bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        for rk, rdef in RD_DEFS.items():
            lvl = e.rd[rk]
            cost = int(rdef["base_cost"] * (1.7 ** lvl))
            row = tk.Frame(self.rd_box, bg="#fffdf9")
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"{self._t('rd_' + rk)} ({lvl}/{rdef['max']})", bg="#fffdf9", font=("Consolas", 8), anchor="w").pack(side="left")
            btn_txt = self._t("maxed") if lvl >= rdef["max"] else self._t("upgrade").format(cost=cost)
            tk.Button(row, text=btn_txt, bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 7, "bold"), state="disabled" if lvl >= rdef["max"] else "normal", command=lambda k=rk, c=cost: self._upgrade_rd(k, c)).pack(side="right")

        for w in self.stocks_box.winfo_children():
            w.destroy()
        tk.Label(self.stocks_box, text=self._t("stocks_box"), bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        for sk, sdef in STOCKS.items():
            row = tk.Frame(self.stocks_box, bg="#fffdf9")
            row.pack(fill="x", pady=2)
            sp = e.stock_prices[sk]
            tk.Label(row, text=f"{sk} ({self._t('c_' + sdef['sector'])})  |  {sp:.2f}$  |  Div: {sdef['div']*100:.1f}%/m  |  Own: {e.stocks_owned[sk]}", bg="#fffdf9", font=("Consolas", 8), anchor="w").pack(side="left")
            tk.Button(row, text="+10", bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8), command=lambda k=sk: self._trade_stock(k, 10)).pack(side="right", padx=2)
            tk.Button(row, text="-10", bg="#b45309", fg="#ffffff", font=("TkDefaultFont", 8), command=lambda k=sk: self._trade_stock(k, -10)).pack(side="right", padx=2)

    def _refresh_fut_tab(self) -> None:
        if not self.engine.futures:
            self.fut_list.configure(text="—")
        else:
            lines = []
            for f in self.engine.futures[:8]:
                cur = self.engine.prices[f["comm"]]
                est = ((cur - f["strike"]) if f["side"] == "LONG" else (f["strike"] - cur)) * f["qty"]
                lines.append(
                    f"{f['side']} {self._t('c_' + f['comm'])} x{f['qty']} @ {f['strike']:.2f}$ "
                    f"(Now: {cur:.2f}$ | Est: {est:+.1f}$ | {f['months_left']}m)"
                )
            self.fut_list.configure(text="\n".join(lines))

        for w in self.rivals_box.winfo_children():
            w.destroy()
        tk.Label(self.rivals_box, text=self._t("rivals_box"), bg="#fffdf9", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 6))
        board = [("SAKS (You)", self.engine.net_worth())] + [(c["name"], c["cash"]) for c in self.engine.ai_corps]
        board.sort(key=lambda x: x[1], reverse=True)
        for rank, (name, val) in enumerate(board, 1):
            fg = "#1a4b8c" if "SAKS" in name else "#1e293b"
            tk.Label(self.rivals_box, text=f"#{rank}  {name:<22}  {val:>12,.2f}$", bg="#fffdf9", fg=fg, font=("Consolas", 9, "bold" if "SAKS" in name else "normal"), anchor="w").pack(fill="x", pady=2)

    def _refresh_rep_tab(self) -> None:
        p = self.engine.last_pnl
        self.pnl_lbl.configure(
            text=f"{self._t('pnl_hdr')}:\n"
                 f"Upkeep: -{p['upkeep']:,.2f}$  |  Wages: -{p['wages']:,.2f}$  |  PropTax: -{p['prop_tax']:,.2f}$  |  Interest: -{p['interest']:,.2f}$\n"
                 f"Div/Dep: +{p['div']:,.2f}$  |  Futures: {p['futures']:+,.2f}$  |  Net: {p['net']:+,.2f}$"
        )

    def _on_region_change(self, _e=None) -> None:
        val = self.reg_var.get()
        for r in REGIONS:
            if self._t("reg_" + r["id"]) == val:
                self.region_id = r["id"]
                break
        self._refresh_all()

    def _on_tree_select(self, _e=None) -> None:
        sel = self.tree.selection()
        if sel:
            self.selected_comm = sel[0]
            self._draw_chart()

    def _get_qty(self) -> int:
        try:
            return max(1, int(self.qty_var.get().strip()))
        except ValueError:
            return 1

    def _buy_action(self) -> None:
        qty = self._get_qty()
        ok, err = self.engine.buy_commodity(self.selected_comm, qty, self.region_id)
        if not ok:
            messagebox.showwarning("SAKS Economy", self._t(err), parent=self.root)
            return
        self._refresh_all()

    def _sell_action(self) -> None:
        ok, err, net = self.engine.sell_commodity(self.selected_comm, self._get_qty(), self.region_id)
        if not ok:
            messagebox.showwarning("SAKS Economy", self._t(err), parent=self.root)
            return
        self._add_log(f"+{net:.2f}$ ({self._t('c_' + self.selected_comm)})")
        self._refresh_all()

    def _open_future(self, side: str) -> None:
        label = self.fut_comm_var.get()
        comm = next((k for k in COMM_ORDER if self._t("c_" + k) == label), "grain")
        try:
            qty = max(1, int(self.fut_qty_var.get().strip()))
            term = int(self.fut_term_var.get().strip())
        except ValueError:
            qty, term = 10, 3
        ok, err = self.engine.open_future(comm, side, qty, term)
        if not ok:
            messagebox.showwarning("SAKS Economy", self._t(err), parent=self.root)
            return
        self._refresh_all()

    def _upgrade_wh(self) -> None:
        cost = 2000.0 * (1.6 ** (self.engine.wh_level - 1))
        if self.engine.cash < cost:
            messagebox.showwarning("SAKS Economy", self._t("err_cash"), parent=self.root)
            return
        self.engine.cash = round(self.engine.cash - cost, 2)
        self.engine.wh_level += 1
        self.engine.wh_cap += 200
        self._refresh_all()

    def _build_factory(self, fk: str) -> None:
        cost = FACTORIES[fk]["cost"]
        if self.engine.cash < cost:
            messagebox.showwarning("SAKS Economy", self._t("err_cash"), parent=self.root)
            return
        self.engine.cash = round(self.engine.cash - cost, 2)
        self.engine.factories[fk]["count"] += 1
        self._refresh_all()

    def _toggle_factory(self, fk: str) -> None:
        self.engine.factories[fk]["active"] = not self.engine.factories[fk]["active"]
        self._refresh_all()

    def _borrow(self) -> None:
        if self.engine.debt + 2500.0 > self.engine.max_loan():
            messagebox.showwarning("SAKS Economy", self._t("err_loan"), parent=self.root)
            return
        self.engine.debt += 2500.0
        self.engine.cash += 2500.0
        self._refresh_all()

    def _repay(self) -> None:
        amt = min(2500.0, self.engine.debt, self.engine.cash)
        self.engine.debt = round(self.engine.debt - amt, 2)
        self.engine.cash = round(self.engine.cash - amt, 2)
        self._refresh_all()

    def _deposit_add(self) -> None:
        if self.engine.cash < 2000.0:
            messagebox.showwarning("SAKS Economy", self._t("err_cash"), parent=self.root)
            return
        self.engine.cash -= 2000.0
        self.engine.deposit += 2000.0
        self._refresh_all()

    def _deposit_wd(self) -> None:
        self.engine.cash = round(self.engine.cash + self.engine.deposit, 2)
        self.engine.deposit = 0.0
        self._refresh_all()

    def _upgrade_rd(self, rk: str, cost: int) -> None:
        if self.engine.cash < cost:
            messagebox.showwarning("SAKS Economy", self._t("err_cash"), parent=self.root)
            return
        self.engine.cash -= cost
        self.engine.rd[rk] += 1
        self._refresh_all()

    def _trade_stock(self, sk: str, delta: int) -> None:
        p = self.engine.stock_prices[sk]
        if delta > 0:
            cost = round(p * delta, 2)
            if self.engine.cash < cost:
                messagebox.showwarning("SAKS Economy", self._t("err_cash"), parent=self.root)
                return
            self.engine.cash = round(self.engine.cash - cost, 2)
            self.engine.stocks_owned[sk] += delta
        else:
            qty = min(abs(delta), self.engine.stocks_owned[sk])
            if qty <= 0:
                return
            self.engine.stocks_owned[sk] -= qty
            self.engine.cash = round(self.engine.cash + p * qty, 2)
        self._refresh_all()

    def _next_month_now(self) -> None:
        self.seconds_left = MONTH_SECONDS
        self._next_month()

    def _next_month(self) -> None:
        events = self.engine.next_month()
        for ev, data in events:
            if ev == "bankrupt":
                msg = self._t("bankrupt").format(m=data["m"])
                self._add_log(msg)
                messagebox.showerror("SAKS Economy", msg, parent=self.root)
            elif ev == "ev_delivered":
                self._add_log(self._t("ev_delivered").format(items=self._fmt_items(data["items"])))
            elif ev == "ev_produced":
                self._add_log(self._t("ev_produced").format(
                    inp=self._fmt_items(data["inp"]),
                    out=self._fmt_items(data["out"]),
                ))
            elif ev == "ev_spoiled":
                self._add_log(self._t("ev_spoiled").format(items=self._fmt_items(data["items"])))
            elif ev == "fut_settled":
                self._add_log(self._t("fut_settled").format(
                    side=data["side"], comm=self._t("c_" + data["comm"]), qty=data["qty"], pnl=data["pnl"]
                ))
            elif ev in ("ai_move", "ai_dump"):
                self._add_log(self._t(ev).format(corp=data["corp"], comm=self._t("c_" + data["comm"])))
            else:
                self._add_log(self._t(ev))
        self._refresh_all()

    def _save_game(self) -> None:
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps(self.engine.to_dict(), indent=2), encoding="utf-8")
            messagebox.showinfo("SAKS Economy", self._t("saved_ok"), parent=self.root)
        except OSError as err:
            messagebox.showerror("SAKS Economy", str(err), parent=self.root)

    def _load_game(self) -> None:
        if not SAVE_FILE.is_file():
            messagebox.showwarning("SAKS Economy", self._t("no_save"), parent=self.root)
            return
        try:
            self.engine.from_dict(json.loads(SAVE_FILE.read_text(encoding="utf-8")))
            self.seconds_left = MONTH_SECONDS
            self._add_log(self._t("loaded_ok"))
            self._refresh_all()
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as err:
            messagebox.showerror("SAKS Economy", str(err), parent=self.root)

    def _new_game(self) -> None:
        lbl = self.diff_var.get()
        key = "normal"
        for k in ("normal", "hard", "hardcore"):
            if self._t("diff_" + k) == lbl:
                key = k
                break
        self.engine.new_game(key)
        self.seconds_left = MONTH_SECONDS
        self.logs.clear()
        self._refresh_all()

    def _toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self._refresh_all()


if __name__ == "__main__":
    _app_root = tk.Tk()
    SaksEconomyApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()