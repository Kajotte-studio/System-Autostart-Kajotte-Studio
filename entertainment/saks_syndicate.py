#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki (18+): SAKS Syndykat — strategia gangsterska
Entertainment Module (18+): SAKS Syndicate — Gangster Strategy (PL / EN)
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
SAVE_FILE = SAVE_DIR / "saks_syndicate_save.json"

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
    "normal": {"clean": 9500.0, "dirty": 6500.0, "heat_mult": 1.10, "ai_aggro": 1.05, "raid_mult": 1.0},
    "hard": {"clean": 6000.0, "dirty": 4000.0, "heat_mult": 1.35, "ai_aggro": 1.30, "raid_mult": 1.3},
    "hardcore": {"clean": 4000.0, "dirty": 2500.0, "heat_mult": 1.65, "ai_aggro": 1.60, "raid_mult": 1.6},
}

# 9 dzielnic × 9 kwartałów (B1..B9) = 81 kwartałów miejskich w całej metropolii
DISTRICTS = [
    {"id": "port", "gx": 0, "gy": 0, "wealth": 1.35, "police": 0.85, "core_racket": "smuggling", "tint": "#0284c7"},
    {"id": "financial", "gx": 1, "gy": 0, "wealth": 3.40, "police": 1.75, "core_racket": "loanshark", "tint": "#eab308"},
    {"id": "redlight", "gx": 2, "gy": 0, "wealth": 1.65, "police": 1.00, "core_racket": "brothel", "tint": "#db2777"},
    {"id": "industrial", "gx": 0, "gy": 1, "wealth": 1.20, "police": 0.75, "core_racket": "chopshop", "tint": "#d97706"},
    {"id": "downtown", "gx": 1, "gy": 1, "wealth": 2.65, "police": 1.55, "core_racket": "gambling", "tint": "#3b82f6"},
    {"id": "commercial", "gx": 2, "gy": 1, "wealth": 1.95, "police": 1.25, "core_racket": "extortion", "tint": "#8b5cf6"},
    {"id": "railyard_dist", "gx": 0, "gy": 2, "wealth": 1.15, "police": 0.75, "core_racket": "smuggling", "tint": "#b45309"},
    {"id": "oldtown", "gx": 1, "gy": 2, "wealth": 1.50, "police": 1.15, "core_racket": "gambling", "tint": "#10b981"},
    {"id": "suburbs", "gx": 2, "gy": 2, "wealth": 1.25, "police": 1.20, "core_racket": "narcotics", "tint": "#64748b"},
]

BLOCK_IDS = ["B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9"]
BLOCK_GRID_POS = {
    "B1": (0, 0), "B2": (1, 0), "B3": (2, 0),
    "B4": (0, 1), "B5": (1, 1), "B6": (2, 1),
    "B7": (0, 2), "B8": (1, 2), "B9": (2, 2),
}

# Każdy budynek specjalny ma dokładną lokalizację: (dzielnica, kwartał B1..B9, indeks parceli 0..7)
LANDMARKS = [
    {"id": "docks", "dist": "port", "blk": "B1", "idx": 0, "x": 92, "y": 13, "color": "#38bdf8", "icon": "DOK", "public": False},
    {"id": "central_bank", "dist": "financial", "blk": "B1", "idx": 0, "x": 265, "y": 13, "color": "#facc15", "icon": "BNK", "public": False},
    {"id": "stock_exchange", "dist": "financial", "blk": "B3", "idx": 2, "x": 356, "y": 13, "color": "#2dd4bf", "icon": "GIE", "public": False},
    {"id": "casino_row", "dist": "redlight", "blk": "B2", "idx": 1, "x": 486, "y": 13, "color": "#f472b6", "icon": "KLB", "public": False},
    {"id": "precinct", "dist": "downtown", "blk": "B1", "idx": 0, "x": 265, "y": 147, "color": "#60a5fa", "icon": "POL", "public": True},
    {"id": "courthouse", "dist": "downtown", "blk": "B3", "idx": 2, "x": 356, "y": 147, "color": "#a78bfa", "icon": "SĄD", "public": True},
    {"id": "luxury_mall", "dist": "commercial", "blk": "B2", "idx": 1, "x": 486, "y": 147, "color": "#c084fc", "icon": "SAL", "public": False},
    {"id": "railyard", "dist": "railyard_dist", "blk": "B2", "idx": 1, "x": 128, "y": 281, "color": "#fbbf24", "icon": "KOL", "public": False},
    {"id": "hospital", "dist": "oldtown", "blk": "B2", "idx": 1, "x": 308, "y": 281, "color": "#34d399", "icon": "SZP", "public": False},
    {"id": "cemetery", "dist": "suburbs", "blk": "B3", "idx": 2, "x": 486, "y": 281, "color": "#cbd5e1", "icon": "CMN", "public": False},
]

LANDMARK_BY_POS = {(lm["dist"], lm["blk"], lm["idx"]): lm for lm in LANDMARKS}
LANDMARK_BY_BLOCK = {(lm["dist"], lm["blk"]): lm for lm in LANDMARKS}
LANDMARK_BY_ID = {lm["id"]: lm for lm in LANDMARKS}

RING_OFFSETS = [
    (0, 0), (1, 0), (2, 0),
    (0, 1),         (2, 1),
    (0, 2), (1, 2), (2, 2),
]

DISTRICT_LOT_POOLS = {
    "financial": [
        "bank", "grand_hotel", "car_showroom", "jewelry_salon",
        "brokerage", "bank_vault", "penthouse_club", "luxury_boutique",
    ],
    "downtown": [
        "bank", "hotel", "car_showroom", "jewelry_salon",
        "restaurant", "office_tower", "pawnshop", "tailor",
    ],
    "commercial": [
        "hotel", "car_showroom", "jewelry_salon", "luxury_boutique",
        "restaurant", "pawnshop", "bodega", "tailor",
    ],
    "redlight": [
        "hotel", "tavern", "pawnshop", "jewelry_salon",
        "bodega", "tailor", "garage", "bakery",
    ],
    "port": [
        "warehouse", "garage", "tavern", "bodega",
        "pawnshop", "bakery", "office_tower", "tailor",
    ],
    "industrial": [
        "warehouse", "garage", "car_showroom", "bodega",
        "tavern", "bakery", "pawnshop", "office_tower",
    ],
    "railyard_dist": [
        "warehouse", "garage", "tavern", "bodega",
        "pawnshop", "bakery", "office_tower", "tailor",
    ],
    "oldtown": [
        "hotel", "restaurant", "jewelry_salon", "tavern",
        "bakery", "tailor", "pawnshop", "bodega",
    ],
    "suburbs": [
        "bodega", "garage", "bakery", "tavern",
        "car_showroom", "restaurant", "pawnshop", "tailor",
    ],
}

LOT_VALUE_MULT = {
    "bank": 2.40,
    "bank_vault": 2.60,
    "grand_hotel": 2.25,
    "brokerage": 1.95,
    "car_showroom": 1.85,
    "penthouse_club": 1.80,
    "jewelry_salon": 1.75,
    "hotel": 1.65,
    "office_tower": 1.50,
    "luxury_boutique": 1.45,
    "restaurant": 1.30,
    "warehouse": 1.20,
    "garage": 1.15,
    "pawnshop": 1.10,
    "tavern": 1.05,
    "tailor": 1.00,
    "bakery": 0.95,
    "bodega": 0.90,
}

LOT_LAUNDER_BONUS = {
    "bank": 1200.0,
    "bank_vault": 1000.0,
    "grand_hotel": 950.0,
    "hotel": 650.0,
    "car_showroom": 600.0,
    "jewelry_salon": 500.0,
    "brokerage": 700.0,
    "restaurant": 300.0,
}

LANDMARK_LAUNDER_BONUS = {
    "central_bank": 2500.0,
    "stock_exchange": 2200.0,
    "luxury_mall": 1400.0,
    "casino_row": 1300.0,
    "docks": 1100.0,
    "railyard": 1000.0,
    "hospital": 400.0,
    "cemetery": 500.0,
}

# min_ring: liczba wymaganych parceli w danym kwartale (B1..B9), aby otworzyć dany interes w środku ★
RACKETS = {
    "extortion": {"setup": 900.0, "upkeep": 150.0, "dirty": 1250.0, "heat": 3.5, "raid": 0.04, "loyalty_hit": 1, "min_ring": 4},
    "gambling": {"setup": 1800.0, "upkeep": 290.0, "dirty": 2400.0, "heat": 5.0, "raid": 0.06, "loyalty_hit": 0, "min_ring": 8},
    "loanshark": {"setup": 2600.0, "upkeep": 380.0, "dirty": 3100.0, "heat": 6.2, "raid": 0.08, "loyalty_hit": 2, "min_ring": 8},
    "chopshop": {"setup": 3400.0, "upkeep": 480.0, "dirty": 3800.0, "heat": 7.5, "raid": 0.10, "loyalty_hit": 2, "min_ring": 8},
    "brothel": {"setup": 4400.0, "upkeep": 620.0, "dirty": 4700.0, "heat": 8.8, "raid": 0.12, "loyalty_hit": 3, "min_ring": 8},
    "smuggling": {"setup": 5800.0, "upkeep": 840.0, "dirty": 5900.0, "heat": 11.0, "raid": 0.15, "loyalty_hit": 3, "min_ring": 8},
    "narcotics": {"setup": 7500.0, "upkeep": 1100.0, "dirty": 7600.0, "heat": 14.0, "raid": 0.19, "loyalty_hit": 4, "min_ring": 8},
}

FRONTS = {
    "diner": {"cost": 5500.0, "launder": 2200.0, "fee": 0.18, "upkeep": 260.0},
    "club": {"cost": 14000.0, "launder": 5500.0, "fee": 0.15, "upkeep": 580.0},
    "logistics": {"cost": 28000.0, "launder": 11500.0, "fee": 0.12, "upkeep": 980.0},
    "realestate": {"cost": 55000.0, "launder": 24000.0, "fee": 0.09, "upkeep": 1650.0},
}

ROLES = {
    "capo": {"hire": 1500.0, "wage": 480.0, "combat": 6, "cunning": 8},
    "enforcer": {"hire": 1100.0, "wage": 360.0, "combat": 9, "cunning": 4},
    "accountant": {"hire": 1800.0, "wage": 540.0, "combat": 2, "cunning": 9},
    "lawyer": {"hire": 2400.0, "wage": 680.0, "combat": 1, "cunning": 10},
}

ORDERS = [
    "idle",
    "protect",
    "extortion",
    "gambling",
    "brothel",
    "narcotics",
    "turf_raid",
    "heist",
    "bank_heist",
    "assassinate",
    "bombing",
    "launder_boost",
    "bribe_prosecutor",
    "intimidate",
]

AI_SYNDICATES = [
    {"id": "moretti", "name": "Rodzina Moretti", "color": "#dc2626", "cash": 45000.0},
    {"id": "volkov", "name": "Bratva Volkov", "color": "#2563eb", "cash": 38000.0},
    {"id": "vega", "name": "Kartel Vega", "color": "#d97706", "cash": 34000.0},
]

FIRST_NAMES = ["Wiktor", "Marek", "Kamil", "Bruno", "Dante", "Igor", "Roman", "Sandro", "Artur", "Leon"]
ALIASES = ["Brzytwa", "Cichy", "Księgowy", "Buldog", "Krawiec", "Duch", "Młot", "Lis", "Borys", "Szary"]

TEXTS = {
    "pl": {
        "age_title": "Ostrzeżenie +18 / Weryfikacja wieku",
        "age_msg": (
            "UWAGA (+18): Ten moduł to fikcyjna strategia przestępcza dla dorosłych.\n"
            "Zawiera tematykę gangsterską: wymuszenia, napady na banki, zabójstwa na zlecenie, "
            "sabotaż bombowy, agencje towarzyskie oraz handel narkotykami.\n\n"
            "Czy potwierdzasz, że masz ukończone 18 lat i chcesz kontynuować?"
        ),
        "win_title": "SAKS Beta — SAKS Syndykat (+18 strategia gangsterska)",
        "banner_title": "SAKS SYNDYKAT (+18)",
        "banner_sub": "Metropolia (81 kwartałów) → Sektor (36 bloków) → Dzielnica (9 bloków) → Kwartał 3×3",
        "week": "Tydzień",
        "clean": "Czysta kasa",
        "dirty": "Brudna kasa",
        "evidence": "Akta prok.",
        "respect": "Respekt",
        "crew_cnt": "Ekipa",
        "exec_week": "Wykonaj tydzień (tura)",
        "save": "Zapisz",
        "load": "Wczytaj",
        "new_game": "Nowa gra",
        "diff": "Poziom",
        "diff_normal": "Standard",
        "diff_hard": "Trudny",
        "diff_hardcore": "Bezlitosny",
        "close": "Zamknij",
        "tab_city": "Mapa metropolii i dzielnice",
        "tab_crew": "Hierarchia i rozkazy",
        "tab_launder": "Przykrywki i pranie",
        "tab_rivals": "Rywale AI i akta",
        "zoom_out_btn": "← Oddal widok",
        "zoom_metro_hint": "Poziom 1 (Metropolia — 81 kwartałów): kliknij dzielnicę lub obiekt ★.",
        "zoom_sector_hint": "Poziom 2 (Sektor 36 kwartałów): kliknij dzielnicę (PPM = cofnij).",
        "zoom_dist_hint": "Poziom 3 ({dist} — 9 bloków B1–B9): kliknij kwartał (PPM = cofnij).",
        "zoom_block_hint": "Poziom 4 ({dist} — Kwartał {blk}): kliknij lokal #1–#8 lub ★.",
        "block_label": "Kwartał {blk}",
        "lm_docks": "Doki",
        "lm_central_bank": "Bank Centr.",
        "lm_stock_exchange": "Giełda",
        "lm_casino_row": "Aleja kasyn",
        "lm_precinct": "Komisariat",
        "lm_courthouse": "Sąd / prok.",
        "lm_luxury_mall": "Galeria",
        "lm_railyard": "Bocznica kol.",
        "lm_hospital": "Szpital",
        "lm_cemetery": "Cmentarz",
        "lm_full_docks": "Doki przeładunkowe (obiekt specjalny)",
        "lm_full_central_bank": "Bank Centralny (obiekt specjalny)",
        "lm_full_stock_exchange": "Giełda Papierów (obiekt specjalny)",
        "lm_full_casino_row": "Aleja Kasyn (obiekt specjalny)",
        "lm_full_precinct": "Komisariat Główny (instytucja miejska)",
        "lm_full_courthouse": "Sąd i Prokuratura (instytucja miejska)",
        "lm_full_luxury_mall": "Galeria Handlowa (obiekt specjalny)",
        "lm_full_railyard": "Bocznica Kolejowa (obiekt specjalny)",
        "lm_full_hospital": "Szpital Miejski (obiekt specjalny)",
        "lm_full_cemetery": "Cmentarz Komunalny (obiekt specjalny)",
        "lm_info_docks": "Doki [Port B1 #1]: ułatwiają przemyt i dają +1 100$/t limitu prania po wykupie.",
        "lm_info_central_bank": "Bank Centralny [Finansowa B1 #1]: najwyższy dochód i +2 500$/t limitu prania.",
        "lm_info_stock_exchange": "Giełda [Finansowa B3 #3]: daje +2 200$/t limitu prania po przejęciu na własność.",
        "lm_info_casino_row": "Aleja Kasyn [Czerwone latarnie B2 #2]: wysoki zysk nocny i +1 300$/t prania.",
        "lm_info_precinct": "Komisariat Główny [Śródmieście B1 #1]: obiekt publiczny (nie podlega wykupowi).",
        "lm_info_courthouse": "Sąd i Prokuratura [Śródmieście B3 #3]: obecność prawnika w dzielnicy zwiększa zbijanie akt.",
        "lm_info_luxury_mall": "Galeria Handlowa [Handlowa B2 #2]: wysokie wpływy i +1 400$/t limitu prania.",
        "lm_info_railyard": "Bocznica Kolejowa [Magazyny B2 #2]: zaplecze przerzutowe i +1 000$/t prania.",
        "lm_info_hospital": "Szpital Miejski [Stare miasto B2 #2]: kontrola obiektu zmniejsza o 50% spadek lojalności rannych.",
        "lm_info_cemetery": "Cmentarz Komunalny [Przedmieścia B3 #3]: kontrola obiektu zmniejsza o 25% akta z likwidacji.",
        "d_port": "Port i doki",
        "d_financial": "Dzielnica finansowa",
        "d_redlight": "Czerwone latarnie",
        "d_industrial": "Strefa przemysłowa",
        "d_downtown": "Śródmieście",
        "d_commercial": "Dzielnica handlowa",
        "d_railyard_dist": "Magazyny i kolej",
        "d_oldtown": "Stare miasto",
        "d_suburbs": "Przedmieścia",
        "lot_bank": "Bank / oddział bankowy",
        "lot_bank_vault": "Skarbiec depozytowy",
        "lot_grand_hotel": "Grand Hotel 5★",
        "lot_brokerage": "Dom maklerski",
        "lot_car_showroom": "Salon samochodowy",
        "lot_penthouse_club": "Klub biznesowy VIP",
        "lot_jewelry_salon": "Salon jubilerski",
        "lot_hotel": "Hotel miejski",
        "lot_office_tower": "Biurowiec",
        "lot_luxury_boutique": "Butik luksusowy",
        "lot_restaurant": "Restauracja",
        "lot_warehouse": "Magazyn",
        "lot_garage": "Warsztat aut",
        "lot_pawnshop": "Lombard",
        "lot_tavern": "Tawerna / bar",
        "lot_tailor": "Zakład krawiecki",
        "lot_bakery": "Piekarnia / lokal",
        "lot_bodega": "Sklep narożny",
        "lot_state_neutral": "Wolny lokal (nieopanowany)",
        "lot_state_extort": "Haracz (+brudna kasa/tyg.)",
        "lot_state_owned": "Własność syndykatu (+czysta/brudna kasa + bonus prania)",
        "lot_state_public": "Instytucja miejska (obiekt publiczny — nie podlega wykupowi)",
        "lot_state_rival": "Kontrola rywala: {rival}",
        "core_locked": "Środek kwartału {blk}: zablokowany ({cnt}/{req} parceli w tym bloku)",
        "core_unlocked": "Środek kwartału {blk}: wolny ({cnt}/{req}) — wybierz dowolny interes z listy poniżej",
        "core_active": "Środek kwartału {blk}: AKTYWNY — {racket} (+{dirty:.0f}$/tyg.)",
        "btn_extort_lot": "Haracz ({cost}$ brudnej)",
        "btn_buy_lot": "Wykup ({cost}$ czystej)",
        "leg_you_ext": "Haracz",
        "leg_you_own": "Własność",
        "leg_core_on": "Rdzeń aktywny",
        "leg_rival": "Rywal AI",
        "leg_special": "★ Specjalny",
        "dist_hdr_top": "{name} — Kwartał {blk} ({ring_blk}/{req_blk} w bloku)",
        "dist_hdr_sub": "Dzielnica: {ctrl}% ({ring}/72)  |  Zamożność: x{w:.2f}  |  Policja: x{p:.2f}{alarm}",
        "dist_alarm": "  |  ALARM ({t} t.)",
        "dist_rivals": "Rywale w dzielnicy: {rivals}",
        "crew_here_lbl": "Ekipa tutaj: {crew}",
        "crew_here_none": "Ekipa tutaj: brak (wyślij kogoś poniżej)",
        "send_here_btn": "Wyślij tu",
        "crew_sent_ok": "{name} przeniesiony do dzielnicy {dist}.",
        "view_on_map_btn": "Pokaż na mapie",
        "dist_intel_lbl": "Wywiad dzielnicy {dist}: kontrola {ctrl}% ({ring}/72) | aktywne bloki: {cores}/9 | zamożność x{w:.2f} | policja x{p:.2f}{alarm}",
        "rackets_hdr": "Interes dla kwartału {blk} (każdy z 81 bloków ma osobny wybór):",
        "r_extortion": "Sieć haraczy i ochrony",
        "r_gambling": "Nielegalny hazard",
        "r_loanshark": "Lichwa i windykacja",
        "r_chopshop": "Dziupla samochodowa",
        "r_brothel": "Agencje towarzyskie",
        "r_smuggling": "Przemyt broni",
        "r_narcotics": "Dystrybucja narkotyków",
        "r_info_extortion": "Wymaga 4 parceli w tym kwartale. Niskie ryzyko nalotu.",
        "r_info_gambling": "Wymaga opanowania całego kwartału. Podziemne kasyno w środku bloku ★.",
        "r_info_loanshark": "Wymaga opanowania całego kwartału. Wysoki zwrot, obciąża lojalność.",
        "r_info_chopshop": "Wymaga opanowania całego kwartału. Rozbiórka kradzionych aut w bloku ★.",
        "r_info_brothel": "Wymaga opanowania całego kwartału. Bardzo wysoki dochód brudnej gotówki.",
        "r_info_smuggling": "Wymaga opanowania całego kwartału. Przerzut broni i amunicji.",
        "r_info_narcotics": "Wymaga opanowania całego kwartału. Najwyższy zysk, szybko podnosi akta.",
        "r_row": "{name} | +{dirty:.0f}$/t | {setup:.0f}$ (-{up:.0f}$/t) | {raid:.0f}%",
        "on": "AKTYWNY",
        "off": "URUCHOM",
        "switch_btn": "ZMIEŃ",
        "crew_hdr": "Członkowie syndykatu — zaznacz osobę i przypisz rozkaz lub dzielnicę:",
        "col_name": "Ksywa / imię",
        "col_role": "Rola",
        "col_dist": "Dzielnica",
        "col_stats": "Walka / spryt",
        "col_loy": "Lojalność",
        "col_wage": "Żołd",
        "col_order": "Rozkaz na tydzień (pełny opis)",
        "role_capo": "Capo",
        "role_enforcer": "Egzekutor",
        "role_accountant": "Księgowy",
        "role_lawyer": "Prawnik",
        "ord_idle": "Odpoczynek (regeneruje +8% lojalności)",
        "ord_protect": "Ochrona dzielnicy (-22% ryzyko nalotów, +12% zysku)",
        "ord_extortion": "Ściągaj haracze (+brudna kasa i przejmowanie parceli)",
        "ord_gambling": "Prowadź szulernię (+brudna kasa)",
        "ord_brothel": "Nadzoruj agencje (++brudna kasa, +akta)",
        "ord_narcotics": "Rozprowadzaj narkotyki (++brudna kasa, ++akta)",
        "ord_turf_raid": "Przejmuj teren siłą (+parcela / wpływy, ++akta)",
        "ord_heist": "Włamanie do lokalu / salonu (średni łup, ryzyko aresztu)",
        "ord_bank_heist": "Napad na bank / skarbiec (ogromny łup w centrum, +++akta)",
        "ord_assassinate": "Zabójstwo na zlecenie (-rywal lub -akta, ++ryzyko)",
        "ord_bombing": "Zamach bombowy (-3500$, -rywal, alarm w dzielnicy)",
        "ord_launder_boost": "Kreatywna księgowość (+15% limitu prania)",
        "ord_bribe_prosecutor": "Przekup prokuraturę (-2500$ czystej, -akta)",
        "ord_intimidate": "Zastrasz świadków (-akta, -5% lojalności)",
        "order_hint_prefix": "Wybrany rozkaz: ",
        "assign_order": "Przypisz rozkaz",
        "assign_dist": "Wyślij do dzielnicy",
        "hire_hdr": "Rekrutacja nowych ludzi (koszt w czystej lub brudnej kasie):",
        "hire_btn": "Zatrudnij: {role} ({cost}$)",
        "pay_bonus": "Premia (-500$ brudnej, +15 loj.)",
        "bail_hdr": "Ludzie w areszcie (wymagana kaucja w czystej kasie):",
        "bail_btn": "Wpłać kaucję za {name} ({cost}$ czystej)",
        "launder_summary_hdr": "Bilans pralni i przepływ gotówki (połączenie mapy, przykrywek i księgowych):",
        "launder_line1": "Łączny limit prania: {cap:,.0f}$/tyg.  (Przykrywki: {f_cap:,.0f}$  +  Lokale z mapy: {l_cap:,.0f}$  ×  Premia księgowych x{mult:.2f})",
        "launder_line2": "Prowizja pralni: {fee:.1f}%  |  Prognoza w najbliższej turze: wypierze {proj_l:,.0f}$ brudnej → +{proj_c:,.0f}$ czystej kasy",
        "launder_props_hdr": "Wykupione lokale na mapie ({cnt} szt. — generują czystą kasę i zwiększają limit prania):",
        "col_p_dist": "Dzielnica",
        "col_p_blk": "Kwartał",
        "col_p_lot": "Lokal na mapie",
        "col_p_inc": "Bazowy dochód",
        "col_p_bonus": "Bonus do prania",
        "locate_prop_btn": "Pokaż lokal na mapie",
        "no_owned_props": "Brak wykupionych lokali na mapie (wykupuj lokale za czystą kasę na mapie kwartałów).",
        "fronts_hdr": "Legalne przykrywki ogólnomiejskie (kupowane za czystą gotówkę):",
        "f_diner": "Bar / restauracja",
        "f_club": "Klub nocny",
        "f_logistics": "Firma transportowa",
        "f_realestate": "Spółka deweloperska",
        "f_desc": "{name} [Posiadane: {cnt}] | Pranie: {cap:,.0f}$/tyg. (łącznie: {tot:,.0f}$/t) | Prowizja: {fee:.0f}% | Utrzymanie: {up:,.0f}$ czystej",
        "buy_front": "Kup za czystą ({cost}$)",
        "rivals_hdr": "Rywalizujące syndykaty i stan śledztwa",
        "ev_box": "Akta prokuratorskie: {ev:.1f}% / 100%  (Przy 100% — nalot federalny i konfiskata!)",
        "log_hdr": "Raport tygodniowy z miasta",
        "err_clean": "Za mało czystej gotówki!",
        "err_dirty": "Za mało brudnej gotówki!",
        "err_sel": "Wybierz najpierw członka ekipy z listy!",
        "err_prop_sel": "Zaznacz najpierw wykupiony lokal na liście powyżej!",
        "err_lot": "Przybliż kwartał (B1–B9) i kliknij konkretny lokal #1–#8 na mapie!",
        "err_public_lot": "To instytucja publiczna — nie można jej wykupić ani objąć haraczem.",
        "err_block_lock": "W kwartale {blk} musisz opanować min. {req}/{avail} parceli, aby otworzyć ten interes!",
        "lot_extorted_ok": "Objęto haraczem lokal #{idx} ({lot}) w {dist} [{blk}].",
        "lot_bought_ok": "Wykupiono na własność #{idx} ({lot}) w {dist} [{blk}].",
        "core_unlocked_msg": "KWARTAŁ {blk} ZAMKNIĘTY ({req}/{avail}) w {dist} — możesz wybrać dowolny z 7 interesów dla tego bloku!",
        "core_started_msg": "Otwarto interes ({racket}) w kwartale {blk} ({dist}).",
        "core_stopped_msg": "Zamknięto interes w kwartale {blk} ({dist}).",
        "saved_ok": "Zapisano stan syndykatu.",
        "loaded_ok": "Wczytano zapis syndykatu.",
        "no_save": "Brak zapisu gry.",
        "busted": "NALOT FEDERALNY! Akta prokuratorskie osiągnęły 100% w tygodniu {w}. Koniec gry.",
        "mole": "KRET W EKIPIE! {name} przekazał zeznania policji (+15% akt) i uciekł!",
        "raid_win": "{name} przejął lokal w dzielnicy {dist} (+{gain}% wpływów).",
        "raid_fail": "{name} wpadł w zasadzkę w {dist}! (+{heat:.1f}% akt).",
        "heist_ok": "SKOK UDANY! {name} obrobił sejf w {dist} (+{loot:.0f}$ brudnej, +{heat:.1f}% akt).",
        "bank_heist_ok": "NAPAD NA BANK! {name} rozbił skarbiec w {dist} (+{loot:.0f}$ brudnej, +{heat:.1f}% akt)!",
        "heist_fail": "WPADKA PRZY SKOKU! {name} trafił do aresztu w {dist} (+{heat:.1f}% akt).",
        "hit_ok": "ZLECENIE WYKONANE! {name} zlikwidował cel w {dist} (rywal {rival} traci {loss}% wpływów, +{heat:.1f}% akt).",
        "hit_witness": "UCISZONO ŚWIADKA! {name} zlikwidował kluczowego świadka (-{red:.1f}% akt).",
        "hit_fail": "ZAMACH NIEUDANY! {name} został ranny w {dist} (+{heat:.1f}% akt).",
        "bomb_ok": "EKSPLOZJA W {dist}! {name} wysadził lokal {rival} (-{loss}% wpływów rywala, ALARM policyjny, +{heat:.1f}% akt).",
        "police_raid": "NALOT POLICJI w {dist} [{blk}] ({racket})! Skonfiskowano {lost:.0f}$ brudnej, interes zamknięty (+{heat:.1f}% akt).",
        "ai_attack": "{rival} zaatakował Twoje wpływy w {dist} (-{loss}% kontroli)!",
        "week_summary": "Tydzień {w}: +{dirty:.0f}$ brudnej, wyprano {laun:.0f}$ → +{clean:.0f}$ czystej, koszty: -{cost:.0f}$.",
    },
    "en": {
        "age_title": "18+ Content Warning / Age Verification",
        "age_msg": (
            "WARNING (18+): This module is a fictional adult crime strategy game.\n"
            "It depicts organized crime themes: extortion, bank heists, contract killings, "
            "bombings, escort agencies, and narcotics trafficking.\n\n"
            "Do you confirm that you are 18 or older and wish to continue?"
        ),
        "win_title": "SAKS Beta — SAKS Syndicate (18+ Crime Strategy)",
        "banner_title": "SAKS SYNDICATE (18+)",
        "banner_sub": "Metropolis (81 Blocks) → Sector (36 Blocks) → District (9 Blocks) → 3×3 Block",
        "week": "Week",
        "clean": "Clean Cash",
        "dirty": "Dirty Cash",
        "evidence": "Case File",
        "respect": "Respect",
        "crew_cnt": "Crew",
        "exec_week": "Execute Week (End Turn)",
        "save": "Save",
        "load": "Load",
        "new_game": "New Game",
        "diff": "Difficulty",
        "diff_normal": "Standard",
        "diff_hard": "Hard",
        "diff_hardcore": "Ruthless",
        "close": "Close",
        "tab_city": "Metropolis Map & Districts",
        "tab_crew": "Crew & Orders",
        "tab_launder": "Fronts & Laundering",
        "tab_rivals": "AI Rivals & Case File",
        "zoom_out_btn": "← Zoom Out",
        "zoom_metro_hint": "Level 1 (Metropolis — 81 blocks): click a district or ★ landmark.",
        "zoom_sector_hint": "Level 2 (Sector — 36 blocks): click a district (Right-click = back).",
        "zoom_dist_hint": "Level 3 ({dist} — 9 blocks B1–B9): click a block (Right-click = back).",
        "zoom_block_hint": "Level 4 ({dist} — Block {blk}): click lot #1–#8 or ★.",
        "block_label": "Block {blk}",
        "lm_docks": "Docks",
        "lm_central_bank": "Central Bank",
        "lm_stock_exchange": "Exchange",
        "lm_casino_row": "Casino Strip",
        "lm_precinct": "Precinct",
        "lm_courthouse": "Courthouse",
        "lm_luxury_mall": "Luxury Mall",
        "lm_railyard": "Railyard",
        "lm_hospital": "Hospital",
        "lm_cemetery": "Cemetery",
        "lm_full_docks": "Cargo Docks (Special Landmark)",
        "lm_full_central_bank": "Central Bank (Special Landmark)",
        "lm_full_stock_exchange": "Stock Exchange (Special Landmark)",
        "lm_full_casino_row": "Casino Strip (Special Landmark)",
        "lm_full_precinct": "Police Precinct (Municipal Landmark)",
        "lm_full_courthouse": "Courthouse & DA (Municipal Landmark)",
        "lm_full_luxury_mall": "Luxury Mall (Special Landmark)",
        "lm_full_railyard": "Freight Railyard (Special Landmark)",
        "lm_full_hospital": "City Hospital (Special Landmark)",
        "lm_full_cemetery": "Municipal Cemetery (Special Landmark)",
        "lm_info_docks": "Cargo Docks [Harbor B1 #1]: boosts smuggling and adds +$1,100/wk laundering cap when owned.",
        "lm_info_central_bank": "Central Bank [Financial B1 #1]: massive cash flow and +$2,500/wk laundering cap.",
        "lm_info_stock_exchange": "Stock Exchange [Financial B3 #3]: adds +$2,200/wk laundering cap when owned.",
        "lm_info_casino_row": "Casino Strip [Red Light B2 #2]: high nightlife income and +$1,300/wk laundering cap.",
        "lm_info_precinct": "Police Precinct [Downtown B1 #1]: public building (cannot be bought or extorted).",
        "lm_info_courthouse": "Courthouse & DA [Downtown B3 #3]: stationing a lawyer in Downtown improves case reduction.",
        "lm_info_luxury_mall": "Luxury Mall [Commercial B2 #2]: high clean income and +$1,400/wk laundering cap.",
        "lm_info_railyard": "Freight Railyard [Railyard B2 #2]: smuggling hub and +$1,000/wk laundering cap.",
        "lm_info_hospital": "City Hospital [Old Town B2 #2]: controlling it cuts wounded crew loyalty loss by 50%.",
        "lm_info_cemetery": "Municipal Cemetery [Suburbs B3 #3]: controlling it cuts heat from hits/bombings by 25%.",
        "d_port": "Harbor & Docks",
        "d_financial": "Financial District",
        "d_redlight": "Red Light District",
        "d_industrial": "Industrial Zone",
        "d_downtown": "Downtown",
        "d_commercial": "Commercial District",
        "d_railyard_dist": "Railyard & Depots",
        "d_oldtown": "Old Town",
        "d_suburbs": "Suburbs",
        "lot_bank": "Commercial / Private Bank",
        "lot_bank_vault": "Safe Deposit Vault",
        "lot_grand_hotel": "Grand Hotel 5★",
        "lot_brokerage": "Brokerage House",
        "lot_car_showroom": "Luxury Car Showroom",
        "lot_penthouse_club": "VIP Executive Club",
        "lot_jewelry_salon": "Jewelry Salon",
        "lot_hotel": "City Hotel",
        "lot_office_tower": "Office Tower",
        "lot_luxury_boutique": "Luxury Boutique",
        "lot_restaurant": "Fine Restaurant",
        "lot_warehouse": "Warehouse",
        "lot_garage": "Auto Garage",
        "lot_pawnshop": "Pawn Shop",
        "lot_tavern": "Tavern / Bar",
        "lot_tailor": "Tailor Shop",
        "lot_bakery": "Bakery / Diner",
        "lot_bodega": "Corner Store",
        "lot_state_neutral": "Unclaimed Lot",
        "lot_state_extort": "Extorted (+dirty cash/wk)",
        "lot_state_owned": "Syndicate Property (+clean/dirty cash + laundering bonus)",
        "lot_state_public": "Municipal Institution (public building — cannot be purchased)",
        "lot_state_rival": "Rival Control: {rival}",
        "core_locked": "Block {blk} center: locked ({cnt}/{req} lots in this block)",
        "core_unlocked": "Block {blk} center: open ({cnt}/{req}) — pick any racket from the list below",
        "core_active": "Block {blk} center: ACTIVE — {racket} (+${dirty:.0f}/wk)",
        "btn_extort_lot": "Extort (${cost} dirty)",
        "btn_buy_lot": "Buy (${cost} clean)",
        "leg_you_ext": "Extorted",
        "leg_you_own": "Owned",
        "leg_core_on": "Core Active",
        "leg_rival": "AI Rival",
        "leg_special": "★ Landmark",
        "dist_hdr_top": "{name} — Block {blk} ({ring_blk}/{req_blk} in block)",
        "dist_hdr_sub": "District: {ctrl}% ({ring}/72)  |  Wealth: x{w:.2f}  |  Police: x{p:.2f}{alarm}",
        "dist_alarm": "  |  ALERT ({t} wk)",
        "dist_rivals": "Rivals in district: {rivals}",
        "crew_here_lbl": "Crew stationed here: {crew}",
        "crew_here_none": "Crew stationed here: none (dispatch below)",
        "send_here_btn": "Send Here",
        "crew_sent_ok": "{name} dispatched to {dist}.",
        "view_on_map_btn": "View on Map",
        "dist_intel_lbl": "District Intel ({dist}): control {ctrl}% ({ring}/72) | active blocks: {cores}/9 | wealth x{w:.2f} | police x{p:.2f}{alarm}",
        "rackets_hdr": "Racket for Block {blk} (each of 81 blocks has its own racket):",
        "r_extortion": "Extortion & Protection",
        "r_gambling": "Illegal Gambling Den",
        "r_loanshark": "Loan Sharking",
        "r_chopshop": "Chop Shop",
        "r_brothel": "Escort Agencies",
        "r_smuggling": "Arms Smuggling",
        "r_narcotics": "Narcotics Distribution",
        "r_info_extortion": "Requires 4 lots in this block. Low raid risk.",
        "r_info_gambling": "Requires full block lockdown. Underground casino in center ★.",
        "r_info_loanshark": "Requires full block lockdown. High return, strains loyalty.",
        "r_info_chopshop": "Requires full block lockdown. Stolen vehicles stripped in block ★.",
        "r_info_brothel": "Requires full block lockdown. High dirty cash flow.",
        "r_info_smuggling": "Requires full block lockdown. Illicit weapons trafficking.",
        "r_info_narcotics": "Requires full block lockdown. Highest profit, spikes Case File fast.",
        "r_row": "{name} | +${dirty:.0f}/wk | ${setup:.0f} (-${up:.0f}/wk) | {raid:.0f}%",
        "on": "ACTIVE",
        "off": "START",
        "switch_btn": "SWITCH",
        "crew_hdr": "Syndicate crew — select a member to assign an order or district:",
        "col_name": "Name / Alias",
        "col_role": "Role",
        "col_dist": "District",
        "col_stats": "Combat / Cunning",
        "col_loy": "Loyalty",
        "col_wage": "Cut",
        "col_order": "Weekly Order (full description)",
        "role_capo": "Capo",
        "role_enforcer": "Enforcer",
        "role_accountant": "Accountant",
        "role_lawyer": "Lawyer",
        "ord_idle": "Lay Low (recovers +8% loyalty)",
        "ord_protect": "Guard District (-22% raid risk, +12% profit)",
        "ord_extortion": "Run Extortion (+dirty cash & seizes perimeter lots)",
        "ord_gambling": "Run Gambling Den (+dirty cash)",
        "ord_brothel": "Oversee Agencies (++dirty cash, +heat)",
        "ord_narcotics": "Push Narcotics (++dirty cash, ++heat)",
        "ord_turf_raid": "Turf Raid (+lot / control, ++heat)",
        "ord_heist": "Store / Showroom Burglary (medium loot, arrest risk)",
        "ord_bank_heist": "Bank / Vault Heist (massive downtown/financial loot, +++heat)",
        "ord_assassinate": "Contract Hit (-rival or -heat, ++risk)",
        "ord_bombing": "Bombing Sabotage (-$3500, -rival, district alert)",
        "ord_launder_boost": "Creative Accounting (+15% laundering cap)",
        "ord_bribe_prosecutor": "Bribe Prosecutor (-$2500 clean, -heat)",
        "ord_intimidate": "Intimidate Witnesses (-heat, -5% loyalty)",
        "order_hint_prefix": "Selected Order: ",
        "assign_order": "Set Order",
        "assign_dist": "Move to District",
        "hire_hdr": "Recruit new crew (paid from clean or dirty cash):",
        "hire_btn": "Hire: {role} (${cost})",
        "pay_bonus": "Bonus (-$500 dirty, +15 loy.)",
        "bail_hdr": "Arrested crew (bail must be paid in clean cash):",
        "bail_btn": "Post Bail for {name} (${cost} clean)",
        "launder_summary_hdr": "Laundering Ledger & Cash Flow (connecting map properties, fronts & accountants):",
        "launder_line1": "Total Laundering Cap: ${cap:,.0f}/wk  (Fronts: ${f_cap:,.0f}  +  Map Properties: ${l_cap:,.0f}  ×  Accountant Mult x{mult:.2f})",
        "launder_line2": "Effective Fee: {fee:.1f}%  |  Next Turn Projection: launders ${proj_l:,.0f} dirty → +${proj_c:,.0f} clean cash",
        "launder_props_hdr": "Owned Map Properties ({cnt} lots — generate clean cash & boost laundering cap):",
        "col_p_dist": "District",
        "col_p_blk": "Block",
        "col_p_lot": "Map Property",
        "col_p_inc": "Base Income",
        "col_p_bonus": "Launder Bonus",
        "locate_prop_btn": "Locate Property on Map",
        "no_owned_props": "No owned map properties yet (buy lots with clean cash in the block map view).",
        "fronts_hdr": "Citywide Legal Fronts (purchased with clean cash):",
        "f_diner": "Diner / Restaurant",
        "f_club": "Nightclub",
        "f_logistics": "Freight & Logistics",
        "f_realestate": "Real Estate Corp",
        "f_desc": "{name} [Owned: {cnt}] | Cap: ${cap:,.0f}/wk (total: ${tot:,.0f}/wk) | Fee: {fee:.0f}% | Upkeep: ${up:,.0f} clean",
        "buy_front": "Buy w/ Clean (${cost})",
        "rivals_hdr": "Rival syndicates & federal investigation",
        "ev_box": "Prosecutor Case File: {ev:.1f}% / 100%  (At 100% — Federal Raid & Seizure!)",
        "log_hdr": "Weekly city report",
        "err_clean": "Not enough clean cash!",
        "err_dirty": "Not enough dirty cash!",
        "err_sel": "Select a crew member first!",
        "err_prop_sel": "Select an owned property from the table above first!",
        "err_lot": "Zoom into a block (B1–B9) and click a specific lot #1–#8 first!",
        "err_public_lot": "This is a public municipal building — it cannot be bought or extorted.",
        "err_block_lock": "In block {blk} you must control at least {req}/{avail} lots to open this racket!",
        "lot_extorted_ok": "Extorted lot #{idx} ({lot}) in {dist} [{blk}].",
        "lot_bought_ok": "Purchased property #{idx} ({lot}) in {dist} [{blk}].",
        "core_unlocked_msg": "BLOCK {blk} LOCKED DOWN ({req}/{avail}) in {dist} — pick any of the 7 rackets for this block!",
        "core_started_msg": "Opened racket ({racket}) in block {blk} ({dist}).",
        "core_stopped_msg": "Closed racket in block {blk} ({dist}).",
        "saved_ok": "Syndicate saved.",
        "loaded_ok": "Syndicate loaded.",
        "no_save": "No saved game found.",
        "busted": "FEDERAL RAID! Prosecutor case reached 100% in week {w}. Game Over.",
        "mole": "INFORMANT! {name} flipped to the police (+15% case file) and vanished!",
        "raid_win": "{name} seized a lot in {dist} (+{gain}% control).",
        "raid_fail": "{name} was ambushed in {dist}! (+{heat:.1f}% case file).",
        "heist_ok": "HEIST SUCCESS! {name} cracked a safe in {dist} (+${loot:.0f} dirty, +{heat:.1f}% heat).",
        "bank_heist_ok": "BANK HEIST! {name} hit a vault in {dist} (+${loot:.0f} dirty, +{heat:.1f}% heat)!",
        "heist_fail": "BUSTED ON HEIST! {name} was arrested in {dist} (+{heat:.1f}% heat).",
        "hit_ok": "HIT COMPLETE! {name} eliminated target in {dist} ({rival} loses {loss}% control, +{heat:.1f}% heat).",
        "hit_witness": "WITNESS SILENCED! {name} eliminated a key witness (-{red:.1f}% case file).",
        "hit_fail": "HIT FAILED! {name} was wounded in {dist} (+{heat:.1f}% heat).",
        "bomb_ok": "BOMBING IN {dist}! {name} hit {rival} (-{loss}% rival control, police ALERT, +{heat:.1f}% heat).",
        "police_raid": "POLICE RAID in {dist} [{blk}] ({racket})! Seized ${lost:.0f} dirty, racket shut down (+{heat:.1f}% heat).",
        "ai_attack": "{rival} attacked your turf in {dist} (-{loss}% control)!",
        "week_summary": "Week {w}: +${dirty:.0f} dirty, laundered ${laun:.0f} → +${clean:.0f} clean, costs: -${cost:.0f}.",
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
    w = min(width, max(1024, sw - 50))
    h = min(height, max(640, sh - 85))
    px = max(0, (sw // 2) - (w // 2))
    py = max(0, (sh // 2) - (h // 2) - 12)
    win.geometry(f"{w}x{h}+{px}+{py}")


class SyndicateEngine:
    """Turowy silnik strategii gangsterskiej: 9 dzielnic × 9 kwartałów (B1–B9) × siatka 3×3 (81 niezależnych kwartałów)."""

    def __init__(self, diff_key: str = "normal") -> None:
        self.diff_key = diff_key if diff_key in DIFFICULTIES else "normal"
        self.new_game(self.diff_key)

    def new_game(self, diff_key: str | None = None) -> None:
        if diff_key and diff_key in DIFFICULTIES:
            self.diff_key = diff_key
        cfg = DIFFICULTIES[self.diff_key]
        self.week = 1
        self.clean_cash = cfg["clean"]
        self.dirty_cash = cfg["dirty"]
        self.evidence = 10.0
        self.respect = 15
        self.busted = False
        self.next_member_id = 1

        self.district_blocks: dict[str, dict[str, list[dict]]] = {}
        self.block_core_racket: dict[str, dict[str, str | None]] = {}

        rng = random.Random(42018)
        for d in DISTRICTS:
            did = d["id"]
            pool = DISTRICT_LOT_POOLS[did]
            self.district_blocks[did] = {}
            self.block_core_racket[did] = {blk: None for blk in BLOCK_IDS}
            for b_idx, blk in enumerate(BLOCK_IDS):
                lots = []
                for idx in range(8):
                    lm = LANDMARK_BY_POS.get((did, blk, idx))
                    ltype = pool[(idx + b_idx * 3) % len(pool)]
                    v_mult = LOT_VALUE_MULT[ltype]
                    base_val = int((260 + idx * 24 + b_idx * 18) * d["wealth"] * v_mult)

                    if lm:
                        if lm["public"]:
                            owner = "public"
                            base_val = 0
                            buy_cost = 0
                            extort_cost = 0
                        else:
                            base_val = int(base_val * 1.45)
                            buy_cost = int(base_val * 6.5)
                            extort_cost = int(base_val * 2.2)
                            owner = "player_extort" if did == "port" and blk == "B1" and idx == 0 else "neutral"
                    else:
                        buy_cost = int(base_val * (7.8 if did in ("financial", "downtown") else 5.8))
                        extort_cost = int(base_val * (2.6 if did in ("financial", "downtown") else 1.9))

                        if did == "redlight" and blk == "B1" and idx < 4:
                            owner = "player_owned" if idx == 1 else "player_extort"
                        elif did == "port" and blk == "B1" and idx < 2:
                            owner = "player_extort"
                        elif did == "industrial" and blk == "B1" and idx == 0:
                            owner = "player_extort"
                        else:
                            roll = rng.random()
                            if did in ("financial", "downtown"):
                                owner = "moretti" if roll < 0.28 else ("volkov" if roll < 0.42 else ("vega" if roll < 0.52 else "neutral"))
                            elif did in ("port", "railyard_dist"):
                                owner = "volkov" if roll < 0.25 else ("moretti" if roll < 0.36 else ("vega" if roll < 0.44 else "neutral"))
                            else:
                                owner = "vega" if roll < 0.22 else ("moretti" if roll < 0.34 else ("volkov" if roll < 0.44 else "neutral"))

                    lot_entry = {
                        "idx": idx,
                        "type": ltype,
                        "owner": owner,
                        "income": base_val,
                        "buy_cost": buy_cost,
                        "extort_cost": extort_cost,
                    }
                    if lm:
                        lot_entry["landmark"] = lm["id"]
                    lots.append(lot_entry)
                self.district_blocks[did][blk] = lots

        # Startowy interes tylko w jednym konkretnym kwartale: Czerwone latarnie [B1]
        self.block_core_racket["redlight"]["B1"] = "extortion"

        self.district_alert: dict[str, int] = {d["id"]: 0 for d in DISTRICTS}
        self.fronts: dict[str, int] = {fk: (1 if fk == "diner" else 0) for fk in FRONTS}
        self.rivals: list[dict] = [dict(r) for r in AI_SYNDICATES]
        self.crew: list[dict] = []
        self.arrested: list[dict] = []
        self._add_member("capo", "redlight", "protect")
        self._add_member("enforcer", "port", "turf_raid")
        self._add_member("accountant", "financial", "launder_boost")

    def crew_in_district(self, did: str) -> list[dict]:
        return [m for m in self.crew if m["district"] == did]

    def block_available_lots(self, did: str, blk: str) -> int:
        return sum(1 for lot in self.district_blocks[did][blk] if lot["owner"] != "public")

    def block_ring_count(self, did: str, blk: str) -> int:
        return sum(1 for lot in self.district_blocks[did][blk] if lot["owner"] in ("player_extort", "player_owned"))

    def is_block_core_unlocked(self, did: str, blk: str) -> bool:
        return self.block_ring_count(did, blk) >= self.block_available_lots(did, blk)

    def can_run_racket_in_block(self, did: str, blk: str, rk: str) -> bool:
        avail = self.block_available_lots(did, blk)
        req = min(avail, RACKETS[rk]["min_ring"])
        return self.block_ring_count(did, blk) >= req

    def has_landmark_control(self, lm_id: str) -> bool:
        lm = LANDMARK_BY_ID.get(lm_id)
        if not lm:
            return False
        lot = self.district_blocks[lm["dist"]][lm["blk"]][lm["idx"]]
        return lot["owner"] in ("player_extort", "player_owned")

    def district_ring_count(self, did: str) -> int:
        return sum(self.block_ring_count(did, blk) for blk in BLOCK_IDS)

    def district_active_cores(self, did: str) -> int:
        return sum(1 for blk in BLOCK_IDS if self.block_core_racket[did][blk] is not None)

    def district_player_pct(self, did: str) -> int:
        cnt = self.district_ring_count(did)
        active_cores = self.district_active_cores(did)
        return min(100, int(cnt * 1.4) + active_cores * 4)

    def rival_pct(self, did: str, rid: str) -> int:
        cnt = sum(
            1 for blk in BLOCK_IDS for lot in self.district_blocks[did][blk] if lot["owner"] == rid
        )
        return int(cnt * 1.4)

    def _seize_lot_in_district(self, did: str, mode: str = "player_extort") -> bool:
        blocks_sorted = sorted(BLOCK_IDS, key=lambda b: self.block_ring_count(did, b), reverse=True)
        for blk in blocks_sorted:
            cands = [l for l in self.district_blocks[did][blk] if l["owner"] == "neutral"]
            if not cands:
                cands = [
                    l for l in self.district_blocks[did][blk]
                    if l["owner"] not in ("player_extort", "player_owned", "public")
                ]
            if cands:
                target = random.choice(cands)
                target["owner"] = mode
                return True
        return False

    def _add_member(self, role: str, district: str, order: str = "idle") -> dict:
        rdef = ROLES[role]
        name = f"{random.choice(FIRST_NAMES)} '{random.choice(ALIASES)}'"
        m = {
            "id": f"m{self.next_member_id}",
            "name": name,
            "role": role,
            "district": district,
            "combat": rdef["combat"] + random.randint(-1, 2),
            "cunning": rdef["cunning"] + random.randint(-1, 2),
            "loyalty": random.randint(68, 86),
            "wage": rdef["wage"],
            "order": order,
        }
        self.next_member_id += 1
        self.crew.append(m)
        return m

    def launder_breakdown(self) -> dict:
        fronts_cap = sum(self.fronts[fk] * FRONTS[fk]["launder"] for fk in FRONTS)
        lots_cap = 0.0
        owned_props: list[dict] = []
        for did in self.district_blocks:
            for blk in BLOCK_IDS:
                for lot in self.district_blocks[did][blk]:
                    if lot["owner"] == "player_owned":
                        lm_id = lot.get("landmark")
                        bonus = LANDMARK_LAUNDER_BONUS.get(lm_id, 0.0) if lm_id else LOT_LAUNDER_BONUS.get(lot["type"], 0.0)
                        lots_cap += bonus
                        owned_props.append({
                            "did": did,
                            "blk": blk,
                            "idx": lot["idx"],
                            "type": lot["type"],
                            "landmark": lm_id,
                            "income": lot["income"],
                            "bonus": bonus,
                        })

        acc_bonus = sum(1 for m in self.crew if m["role"] == "accountant" or m["order"] == "launder_boost")
        mult = 1.0 + acc_bonus * 0.15
        total_cap = round((fronts_cap + lots_cap) * mult, 2)

        total_w = sum(self.fronts[fk] * FRONTS[fk]["launder"] for fk in FRONTS)
        if total_w > 0:
            avg_fee = sum(self.fronts[fk] * FRONTS[fk]["launder"] * FRONTS[fk]["fee"] for fk in FRONTS) / total_w
        else:
            avg_fee = 0.18
        eff_fee = max(0.04, avg_fee - acc_bonus * 0.01)

        proj_launder = round(min(self.dirty_cash, total_cap), 2)
        proj_clean = round(proj_launder * (1.0 - eff_fee), 2)

        return {
            "fronts_cap": fronts_cap,
            "lots_cap": lots_cap,
            "acc_bonus": acc_bonus,
            "mult": mult,
            "total_cap": total_cap,
            "eff_fee": eff_fee,
            "proj_launder": proj_launder,
            "proj_clean": proj_clean,
            "owned_props": owned_props,
        }

    def launder_capacity(self) -> tuple[float, float]:
        bd = self.launder_breakdown()
        return bd["total_cap"], bd["eff_fee"]

    def execute_week(self) -> list[tuple[str, dict]]:
        if self.busted:
            return []
        events: list[tuple[str, dict]] = []
        cfg = DIFFICULTIES[self.diff_key]
        dirty_in = 0.0
        clean_lot_in = 0.0
        racket_upkeep = 0.0
        heat_add = 0.0

        prot_bonus = {d["id"]: 0 for d in DISTRICTS}
        for m in self.crew:
            if m["order"] == "protect":
                prot_bonus[m["district"]] += 1

        for d in DISTRICTS:
            did = d["id"]
            alarm_mult = 1.65 if self.district_alert[did] > 0 else 1.0
            pol_eff = d["police"] * alarm_mult
            p_mult = 1.0 + prot_bonus[did] * 0.12

            for blk in BLOCK_IDS:
                for lot in self.district_blocks[did][blk]:
                    if lot["owner"] == "player_extort":
                        dirty_in += lot["income"] * p_mult
                        heat_add += 0.22 * pol_eff
                    elif lot["owner"] == "player_owned":
                        clean_lot_in += lot["income"] * 0.68
                        dirty_in += lot["income"] * 0.52 * p_mult

                active_rk = self.block_core_racket[did][blk]
                if active_rk and active_rk in RACKETS:
                    if not self.can_run_racket_in_block(did, blk, active_rk):
                        self.block_core_racket[did][blk] = None
                        continue
                    rdef = RACKETS[active_rk]
                    spec_mult = 1.25 if active_rk == d["core_racket"] else 1.0
                    racket_upkeep += rdef["upkeep"]
                    dirty_in += rdef["dirty"] * d["wealth"] * spec_mult * p_mult * random.uniform(0.90, 1.15)
                    heat_add += rdef["heat"] * pol_eff * 0.26

                    raid_p = rdef["raid"] * pol_eff * cfg["raid_mult"] * max(0.35, 1.0 - prot_bonus[did] * 0.22)
                    if random.random() < raid_p:
                        lost_dirty = round(min(self.dirty_cash, rdef["dirty"] * random.uniform(0.6, 1.2)), 2)
                        self.dirty_cash = round(self.dirty_cash - lost_dirty, 2)
                        self.block_core_racket[did][blk] = None
                        r_heat = rdef["heat"] * 0.9
                        heat_add += r_heat
                        events.append(("police_raid", {"dist": did, "blk": blk, "racket": active_rk, "lost": lost_dirty, "heat": r_heat}))

        self.clean_cash = round(self.clean_cash + clean_lot_in, 2)

        cemetery_active = self.has_landmark_control("cemetery") or self.district_ring_count("suburbs") >= 4
        hospital_active = self.has_landmark_control("hospital") or self.district_ring_count("oldtown") >= 4
        cemetery_bonus = 0.75 if cemetery_active else 1.0
        hospital_bonus = 6 if hospital_active else 12

        for m in list(self.crew):
            ord_k = m["order"]
            d = next(x for x in DISTRICTS if x["id"] == m["district"])
            did = d["id"]
            pol_eff = d["police"] * (1.5 if self.district_alert[did] > 0 else 1.0)

            if ord_k in RACKETS:
                rdef = RACKETS[ord_k]
                mult = 0.75 + (m["cunning"] + m["combat"]) * 0.05
                dirty_in += rdef["dirty"] * 0.60 * d["wealth"] * mult
                heat_add += rdef["heat"] * 0.45 * pol_eff
                m["loyalty"] = max(10, m["loyalty"] - rdef["loyalty_hit"])
                if ord_k == "extortion" and random.random() < 0.42:
                    if self._seize_lot_in_district(did, "player_extort"):
                        events.append(("raid_win", {"name": m["name"], "dist": did, "gain": 2}))
            elif ord_k == "turf_raid":
                chance = 0.54 + (m["combat"] * 0.04) - (pol_eff * 0.12)
                if random.random() < chance and self._seize_lot_in_district(did, "player_extort"):
                    self.respect += 4
                    heat_add += 5.0 * pol_eff
                    events.append(("raid_win", {"name": m["name"], "dist": did, "gain": 2}))
                else:
                    h = 7.0 * pol_eff
                    heat_add += h
                    m["loyalty"] = max(10, m["loyalty"] - 6)
                    events.append(("raid_fail", {"name": m["name"], "dist": did, "heat": h}))
            elif ord_k == "heist":
                chance = 0.42 + (m["cunning"] * 0.045) + (m["combat"] * 0.02) - (pol_eff * 0.13)
                if random.random() < chance:
                    loot = round(random.uniform(4200.0, 9500.0) * d["wealth"], 2)
                    dirty_in += loot
                    h = 9.0 * pol_eff
                    heat_add += h
                    events.append(("heist_ok", {"name": m["name"], "dist": did, "loot": loot, "heat": h}))
                else:
                    h = 11.5 * pol_eff
                    heat_add += h
                    self.crew.remove(m)
                    m["order"] = "idle"
                    self.arrested.append(m)
                    events.append(("heist_fail", {"name": m["name"], "dist": did, "heat": h}))
            elif ord_k == "bank_heist":
                chance = 0.30 + (m["cunning"] * 0.045) + (m["combat"] * 0.03) - (pol_eff * 0.14)
                if random.random() < chance:
                    loot = round(random.uniform(11000.0, 21000.0) * d["wealth"], 2)
                    dirty_in += loot
                    self.respect += 10
                    h = 15.0 * pol_eff
                    heat_add += h
                    events.append(("bank_heist_ok", {"name": m["name"], "dist": did, "loot": loot, "heat": h}))
                else:
                    h = 18.0 * pol_eff
                    heat_add += h
                    self.crew.remove(m)
                    m["order"] = "idle"
                    self.arrested.append(m)
                    events.append(("heist_fail", {"name": m["name"], "dist": did, "heat": h}))
            elif ord_k == "assassinate":
                chance = 0.42 + (m["combat"] * 0.04) + (m["cunning"] * 0.02) - (pol_eff * 0.12)
                if random.random() < chance:
                    riv_lots = [
                        l for blk in BLOCK_IDS for l in self.district_blocks[did][blk]
                        if l["owner"] in ("moretti", "volkov", "vega")
                    ]
                    if riv_lots:
                        target = random.choice(riv_lots)
                        rid = target["owner"]
                        target["owner"] = "neutral"
                        self.respect += 8
                        h = 11.5 * pol_eff * cemetery_bonus
                        heat_add += h
                        r_name = next(r["name"] for r in self.rivals if r["id"] == rid)
                        events.append(("hit_ok", {"name": m["name"], "dist": did, "rival": r_name, "loss": 2, "heat": h}))
                    else:
                        red = 9.0 + m["cunning"] * 0.4
                        self.evidence = max(0.0, self.evidence - red)
                        events.append(("hit_witness", {"name": m["name"], "red": red}))
                else:
                    h = 13.0 * pol_eff * cemetery_bonus
                    heat_add += h
                    m["loyalty"] = max(10, m["loyalty"] - hospital_bonus)
                    events.append(("hit_fail", {"name": m["name"], "dist": did, "heat": h}))
            elif ord_k == "bombing":
                cost = 3500.0
                if self.dirty_cash >= cost or self.clean_cash >= cost:
                    if self.dirty_cash >= cost:
                        self.dirty_cash = round(self.dirty_cash - cost, 2)
                    else:
                        self.clean_cash = round(self.clean_cash - cost, 2)
                    riv_lots = [
                        l for blk in BLOCK_IDS for l in self.district_blocks[did][blk]
                        if l["owner"] in ("moretti", "volkov", "vega")
                    ]
                    rid = riv_lots[0]["owner"] if riv_lots else "moretti"
                    cleared = 0
                    for l in riv_lots[:4]:
                        l["owner"] = "neutral"
                        cleared += 2
                    self.district_alert[did] = 3
                    h = 16.5 * d["police"] * cemetery_bonus
                    heat_add += h
                    r_name = next(r["name"] for r in self.rivals if r["id"] == rid)
                    events.append(("bomb_ok", {"name": m["name"], "dist": did, "rival": r_name, "loss": max(2, cleared), "heat": h}))
            elif ord_k == "bribe_prosecutor":
                if self.clean_cash >= 2500.0:
                    self.clean_cash = round(self.clean_cash - 2500.0, 2)
                    court_mult = 1.30 if did in ("downtown", "financial") else 1.0
                    red = (8.0 + m["cunning"] * 0.6) * court_mult
                    self.evidence = max(0.0, self.evidence - red)
            elif ord_k == "intimidate":
                red = 5.5 + m["combat"] * 0.5
                self.evidence = max(0.0, self.evidence - red)
                m["loyalty"] = max(10, m["loyalty"] - 5)
            elif ord_k == "idle":
                m["loyalty"] = min(100, m["loyalty"] + 8)

            if m in self.crew and m["loyalty"] < 32 and random.random() < 0.28:
                self.evidence = min(100.0, self.evidence + 15.0)
                self.crew.remove(m)
                events.append(("mole", {"name": m["name"]}))

        lawyer_cnt = sum(1 for m in self.crew if m["role"] == "lawyer")
        natural_decay = 1.2 + lawyer_cnt * 2.6
        self.evidence = max(0.0, min(100.0, self.evidence + (heat_add * cfg["heat_mult"]) - natural_decay))
        self.dirty_cash = round(self.dirty_cash + dirty_in, 2)

        cap, fee = self.launder_capacity()
        laundered = min(self.dirty_cash, cap)
        clean_gain = round(laundered * (1.0 - fee), 2)
        self.dirty_cash = round(self.dirty_cash - laundered, 2)
        self.clean_cash = round(self.clean_cash + clean_gain, 2)

        front_upkeep = sum(self.fronts[fk] * FRONTS[fk]["upkeep"] for fk in FRONTS)
        wages = sum(m["wage"] for m in self.crew)
        total_cost = round(front_upkeep + wages + racket_upkeep, 2)
        if self.clean_cash >= total_cost:
            self.clean_cash = round(self.clean_cash - total_cost, 2)
        else:
            rem = total_cost - self.clean_cash
            self.clean_cash = 0.0
            if self.dirty_cash >= rem:
                self.dirty_cash = round(self.dirty_cash - rem, 2)
            else:
                self.dirty_cash = 0.0
                for m in self.crew:
                    m["loyalty"] = max(5, m["loyalty"] - 14)

        for did in self.district_alert:
            if self.district_alert[did] > 0:
                self.district_alert[did] -= 1

        for riv in self.rivals:
            riv["cash"] = round(riv["cash"] * random.uniform(0.97, 1.08), 2)
            if random.random() < 0.35 * cfg["ai_aggro"]:
                td = random.choice(DISTRICTS)["id"]
                tblk = random.choice(BLOCK_IDS)
                neutral_lots = [l for l in self.district_blocks[td][tblk] if l["owner"] == "neutral"]
                if neutral_lots:
                    random.choice(neutral_lots)["owner"] = riv["id"]
                else:
                    ext_lots = [l for l in self.district_blocks[td][tblk] if l["owner"] == "player_extort"]
                    if ext_lots and random.random() < 0.40:
                        random.choice(ext_lots)["owner"] = riv["id"]
                        events.append(("ai_attack", {"rival": riv["name"], "dist": td, "loss": 2}))

        events.append((
            "week_summary",
            {"w": self.week, "dirty": dirty_in, "laun": laundered, "clean": clean_gain + clean_lot_in, "cost": total_cost},
        ))
        self.week += 1
        if self.evidence >= 100.0:
            self.busted = True
            events.append(("busted", {"w": self.week}))
        return events

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    def from_dict(self, data: dict) -> None:
        self.new_game(data.get("diff_key", "normal"))
        self.__dict__.update(data)
        if "block_core_racket" not in data and "block_core_active" in data:
            for d in DISTRICTS:
                did = d["id"]
                for blk in BLOCK_IDS:
                    if data["block_core_active"].get(did, {}).get(blk):
                        self.block_core_racket[did][blk] = d["core_racket"]
        for (did, blk, idx), lm in LANDMARK_BY_POS.items():
            lot = self.district_blocks[did][blk][idx]
            lot["landmark"] = lm["id"]
            if lm["public"]:
                lot["owner"] = "public"


class SaksSyndicateApp:
    """Interfejs graficzny gry SAKS Syndykat (+18): Metropolia (81 kwartałów) -> Sektor (36) -> Dzielnica (9) -> Kwartał 3x3."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.engine = SyndicateEngine("normal")
        self.map_zoom = "metro"  # "metro" (81) -> "sector" (36) -> "district" (9) -> "block" (3x3)
        self.selected_dist = "redlight"
        self.selected_block = "B1"
        self.selected_lot_idx: int | str | None = 0
        self.selected_racket = "extortion"
        self.selected_landmark: str | None = None
        self.logs: list[str] = []
        self._hitboxes: list[tuple[int, int, int, int, str, str | int]] = []

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#111318")
        self.root.minsize(1024, 640)
        _fit_and_center(self.root, 1210, 705)

        self._build_ui()
        self._refresh_all()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _lot_display_name(self, lot: dict, short: bool = False) -> str:
        lm_id = lot.get("landmark")
        if lm_id:
            return self._t("lm_" + lm_id) if short else self._t("lm_full_" + lm_id)
        return self._t("lot_" + lot["type"])

    def _add_log(self, msg: str) -> None:
        self.logs.insert(0, f"[T{self.engine.week}] {msg}")
        self.logs = self.logs[:100]
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert("1.0", "\n".join(self.logs))
        self.log_box.configure(state="disabled")

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#090b0f", height=36, padx=12)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text=self._t("banner_title"), bg="#090b0f", fg="#ef4444", font=("TkDefaultFont", 11, "bold")).pack(side="left", pady=5)
        tk.Label(banner, text="  —  " + self._t("banner_sub"), bg="#090b0f", fg="#94a3b8", font=("TkDefaultFont", 8)).pack(side="left", pady=7)

        hud = tk.Frame(self.root, bg="#1b1f2a", padx=12, pady=4)
        hud.pack(side="top", fill="x")
        tk.Frame(self.root, bg="#b91c1c", height=2).pack(side="top", fill="x")
        self.hud_var = tk.StringVar(value="")
        tk.Label(hud, textvariable=self.hud_var, bg="#1b1f2a", fg="#f8fafc", font=("Consolas", 9, "bold"), anchor="w").pack(fill="x")

        bottom = tk.Frame(self.root, bg="#1b1f2a", padx=10, pady=5)
        bottom.pack(side="bottom", fill="x")
        tk.Button(bottom, text=self._t("close"), bg="#334155", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=9, command=self.root.destroy).pack(side="right")
        tk.Button(bottom, text="EN" if self.lang == "pl" else "PL", bg="#0f172a", fg="#38bdf8", font=("Consolas", 8, "bold"), padx=7, command=self._toggle_lang).pack(side="right", padx=5)

        tk.Button(bottom, text=self._t("exec_week"), bg="#b91c1c", fg="#ffffff", font=("TkDefaultFont", 9, "bold"), padx=12, command=self._exec_week).pack(side="left")
        tk.Button(bottom, text=self._t("save"), bg="#272d3d", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._save_game).pack(side="left", padx=(8, 4))
        tk.Button(bottom, text=self._t("load"), bg="#272d3d", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._load_game).pack(side="left", padx=4)

        tk.Label(bottom, text=self._t("diff") + ":", bg="#1b1f2a", fg="#cbd5e1", font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(8, 4))
        self.diff_var = tk.StringVar(value=self._t("diff_" + self.engine.diff_key))
        ttk.Combobox(bottom, textvariable=self.diff_var, values=[self._t("diff_normal"), self._t("diff_hard"), self._t("diff_hardcore")], state="readonly", width=11).pack(side="left", padx=2)
        tk.Button(bottom, text=self._t("new_game"), bg="#272d3d", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._new_game).pack(side="left", padx=4)

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=8, pady=5)

        self.tab_city = tk.Frame(self.nb, bg="#161922", padx=6, pady=6)
        self.tab_crew = tk.Frame(self.nb, bg="#161922", padx=6, pady=6)
        self.tab_launder = tk.Frame(self.nb, bg="#161922", padx=6, pady=6)
        self.tab_rivals = tk.Frame(self.nb, bg="#161922", padx=6, pady=6)

        self.nb.add(self.tab_city, text=self._t("tab_city"))
        self.nb.add(self.tab_crew, text=self._t("tab_crew"))
        self.nb.add(self.tab_launder, text=self._t("tab_launder"))
        self.nb.add(self.tab_rivals, text=self._t("tab_rivals"))

        self._build_city_tab()
        self._build_crew_tab()
        self._build_launder_tab()
        self._build_rivals_tab()

    def _build_city_tab(self) -> None:
        left = tk.Frame(self.tab_city, bg="#0f1218", highlightbackground="#334155", highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, 6))

        nav = tk.Frame(left, bg="#181c26", padx=6, pady=4)
        nav.pack(fill="x")
        self.btn_zoom_out = tk.Button(nav, text=self._t("zoom_out_btn"), bg="#2563eb", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._zoom_step_out)
        self.btn_zoom_out.pack(side="left")
        self.zoom_hint_lbl = tk.Label(nav, text="", bg="#181c26", fg="#94a3b8", font=("TkDefaultFont", 8), anchor="w")
        self.zoom_hint_lbl.pack(side="left", padx=(6, 0))

        self.map_canvas = tk.Canvas(left, width=580, height=440, bg="#141820", highlightthickness=0)
        self.map_canvas.pack(padx=4, pady=4)
        self.map_canvas.bind("<Button-1>", self._on_map_click)
        self.map_canvas.bind("<Button-3>", lambda _e: self._zoom_step_out())

        right = tk.Frame(self.tab_city, bg="#1b1f2a", highlightbackground="#334155", highlightthickness=1, padx=8, pady=5)
        right.pack(side="right", fill="both", expand=True)

        self.dist_top_lbl = tk.Label(right, text="", bg="#1b1f2a", fg="#fbbf24", font=("Consolas", 9, "bold"), anchor="w")
        self.dist_top_lbl.pack(fill="x")
        self.dist_sub_lbl = tk.Label(right, text="", bg="#1b1f2a", fg="#cbd5e1", font=("Consolas", 8), anchor="w")
        self.dist_sub_lbl.pack(fill="x")
        self.dist_riv_lbl = tk.Label(right, text="", bg="#1b1f2a", fg="#94a3b8", font=("Consolas", 8), anchor="w")
        self.dist_riv_lbl.pack(fill="x", pady=(0, 3))

        # Pomost mapa <-> ekipa: podgląd ludzi w dzielnicy + szybkie wysłanie na miejsce
        crew_bar = tk.Frame(right, bg="#111622", highlightbackground="#3b82f6", highlightthickness=1, padx=6, pady=3)
        crew_bar.pack(fill="x", pady=(0, 4))
        tk.Button(crew_bar, text=self._t("send_here_btn"), bg="#2563eb", fg="#ffffff", font=("TkDefaultFont", 7, "bold"), padx=6, command=self._send_selected_crew_here).pack(side="right", padx=(4, 0))
        self.map_crew_var = tk.StringVar(value="")
        self.map_crew_combo = ttk.Combobox(crew_bar, textvariable=self.map_crew_var, state="readonly", width=22)
        self.map_crew_combo.pack(side="right", padx=(4, 0))
        self.crew_here_lbl = tk.Label(crew_bar, text="", bg="#111622", fg="#93c5fd", font=("Consolas", 8), anchor="w")
        self.crew_here_lbl.pack(side="left", fill="x", expand=True)

        lot_panel = tk.Frame(right, bg="#0f131a", highlightbackground="#475569", highlightthickness=1, padx=7, pady=4)
        lot_panel.pack(fill="x", pady=(0, 4))
        self.lot_title_lbl = tk.Label(lot_panel, text="", bg="#0f131a", fg="#38bdf8", font=("Consolas", 8, "bold"), anchor="w")
        self.lot_title_lbl.pack(fill="x")
        self.lot_state_lbl = tk.Label(lot_panel, text="", bg="#0f131a", fg="#e2e8f0", font=("TkDefaultFont", 8), anchor="w")
        self.lot_state_lbl.pack(fill="x", pady=(1, 2))

        lot_btns = tk.Frame(lot_panel, bg="#0f131a")
        lot_btns.pack(fill="x")
        self.btn_extort = tk.Button(lot_btns, text="", bg="#15803d", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._extort_selected_lot)
        self.btn_extort.pack(side="left", padx=(0, 6))
        self.btn_buy = tk.Button(lot_btns, text="", bg="#2563eb", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._buy_selected_lot)
        self.btn_buy.pack(side="left")

        self.rackets_hdr_lbl = tk.Label(right, text="", bg="#1b1f2a", fg="#fbbf24", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.rackets_hdr_lbl.pack(fill="x", pady=(1, 2))
        self.rackets_box = tk.Frame(right, bg="#1b1f2a")
        self.rackets_box.pack(fill="x")

        self.racket_desc_lbl = tk.Label(right, text="", bg="#0f1218", fg="#cbd5e1", font=("TkDefaultFont", 8), anchor="w", padx=6, pady=3)
        self.racket_desc_lbl.pack(fill="x", pady=(3, 3))

        tk.Label(right, text=self._t("log_hdr"), bg="#1b1f2a", fg="#94a3b8", font=("TkDefaultFont", 8, "bold"), anchor="w").pack(fill="x")
        self.log_box = tk.Text(right, bg="#0f1218", fg="#e2e8f0", font=("Consolas", 8), state="disabled", wrap="word", height=4)
        self.log_box.pack(fill="both", expand=True, pady=(2, 0))

    def _build_crew_tab(self) -> None:
        tk.Label(self.tab_crew, text=self._t("crew_hdr"), bg="#161922", fg="#f8fafc", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        cols = ("name", "role", "dist", "stats", "loy", "wage", "order")
        self.crew_tree = ttk.Treeview(self.tab_crew, columns=cols, show="headings", height=8)
        for cid, key, w, st in [
            ("name", "col_name", 140, False),
            ("role", "col_role", 80, False),
            ("dist", "col_dist", 130, False),
            ("stats", "col_stats", 80, False),
            ("loy", "col_loy", 65, False),
            ("wage", "col_wage", 60, False),
            ("order", "col_order", 385, True),
        ]:
            self.crew_tree.heading(cid, text=self._t(key))
            self.crew_tree.column(cid, width=w, minwidth=w, stretch=st)
        self.crew_tree.pack(fill="x", pady=(0, 5))
        self.crew_tree.bind("<<TreeviewSelect>>", self._on_crew_select)

        ctrl = tk.Frame(self.tab_crew, bg="#1b1f2a", padx=8, pady=6)
        ctrl.pack(fill="x", pady=(0, 4))
        self.ord_var = tk.StringVar(value=self._t("ord_extortion"))
        self.ord_combo = ttk.Combobox(ctrl, textvariable=self.ord_var, values=[self._t("ord_" + o) for o in ORDERS], state="readonly", width=44)
        self.ord_combo.pack(side="left", padx=(0, 6))
        self.ord_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_order_hint())
        tk.Button(ctrl, text=self._t("assign_order"), bg="#b91c1c", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._set_order).pack(side="left", padx=(0, 8))

        self.cdist_var = tk.StringVar(value=self._t("d_financial"))
        cdist_cb = ttk.Combobox(ctrl, textvariable=self.cdist_var, values=[self._t("d_" + d["id"]) for d in DISTRICTS], state="readonly", width=18)
        cdist_cb.pack(side="left", padx=(0, 6))
        cdist_cb.bind("<<ComboboxSelected>>", lambda _e: self._update_dist_intel())
        tk.Button(ctrl, text=self._t("assign_dist"), bg="#2563eb", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._set_crew_dist).pack(side="left", padx=(0, 6))
        tk.Button(ctrl, text=self._t("view_on_map_btn"), bg="#0f766e", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._jump_crew_dist_to_map).pack(side="left", padx=(0, 6))
        tk.Button(ctrl, text=self._t("pay_bonus"), bg="#15803d", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._pay_bonus).pack(side="right")

        self.dist_intel_lbl = tk.Label(self.tab_crew, text="", bg="#111622", fg="#93c5fd", font=("Consolas", 8, "bold"), anchor="w", padx=8, pady=4)
        self.dist_intel_lbl.pack(fill="x", pady=(0, 3))

        self.order_hint_lbl = tk.Label(self.tab_crew, text="", bg="#0f1218", fg="#fde68a", font=("Consolas", 8), anchor="w", padx=8, pady=4)
        self.order_hint_lbl.pack(fill="x", pady=(0, 6))
        self._update_order_hint()
        self._update_dist_intel()

        hire_box = tk.Frame(self.tab_crew, bg="#1b1f2a", padx=8, pady=6)
        hire_box.pack(fill="x", pady=(0, 6))
        tk.Label(hire_box, text=self._t("hire_hdr"), bg="#1b1f2a", fg="#cbd5e1", font=("TkDefaultFont", 8, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        hrow = tk.Frame(hire_box, bg="#1b1f2a")
        hrow.pack(fill="x")
        for rk, rdef in ROLES.items():
            tk.Button(hrow, text=self._t("hire_btn").format(role=self._t("role_" + rk), cost=int(rdef["hire"])), bg="#334155", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=lambda k=rk: self._hire(k)).pack(side="left", padx=4)

        self.bail_box = tk.Frame(self.tab_crew, bg="#1b1f2a", padx=8, pady=5)
        self.bail_box.pack(fill="x")

    def _on_crew_select(self, _ev=None) -> None:
        sel = self.crew_tree.selection()
        if not sel:
            return
        m = next((x for x in self.engine.crew if x["id"] == sel[0]), None)
        if m:
            self.ord_var.set(self._t("ord_" + m["order"]))
            self.cdist_var.set(self._t("d_" + m["district"]))
            self._update_order_hint()
            self._update_dist_intel()

    def _update_order_hint(self) -> None:
        self.order_hint_lbl.configure(text=self._t("order_hint_prefix") + self.ord_var.get())

    def _update_dist_intel(self) -> None:
        lbl = self.cdist_var.get()
        did = next((d["id"] for d in DISTRICTS if self._t("d_" + d["id"]) == lbl), "redlight")
        d = next(x for x in DISTRICTS if x["id"] == did)
        ctrl = self.engine.district_player_pct(did)
        ring = self.engine.district_ring_count(did)
        cores = self.engine.district_active_cores(did)
        al = self.engine.district_alert[did]
        al_str = self._t("dist_alarm").format(t=al) if al > 0 else ""
        self.dist_intel_lbl.configure(
            text=self._t("dist_intel_lbl").format(
                dist=self._t("d_" + did), ctrl=ctrl, ring=ring, cores=cores, w=d["wealth"], p=d["police"], alarm=al_str
            )
        )

    def _jump_crew_dist_to_map(self) -> None:
        lbl = self.cdist_var.get()
        did = next((d["id"] for d in DISTRICTS if self._t("d_" + d["id"]) == lbl), self.selected_dist)
        self.selected_dist = did
        self.map_zoom = "district"
        self.nb.select(self.tab_city)
        self._refresh_all()

    def _build_launder_tab(self) -> None:
        summary_box = tk.Frame(self.tab_launder, bg="#0f131a", highlightbackground="#38bdf8", highlightthickness=1, padx=10, pady=6)
        summary_box.pack(fill="x", pady=(0, 6))
        tk.Label(summary_box, text=self._t("launder_summary_hdr"), bg="#0f131a", fg="#38bdf8", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        self.launder_line1_lbl = tk.Label(summary_box, text="", bg="#0f131a", fg="#f8fafc", font=("Consolas", 9, "bold"), anchor="w")
        self.launder_line1_lbl.pack(fill="x", pady=(2, 0))
        self.launder_line2_lbl = tk.Label(summary_box, text="", bg="#0f131a", fg="#4ade80", font=("Consolas", 8, "bold"), anchor="w")
        self.launder_line2_lbl.pack(fill="x", pady=(2, 0))

        props_hdr_row = tk.Frame(self.tab_launder, bg="#161922")
        props_hdr_row.pack(fill="x", pady=(2, 2))
        self.launder_props_lbl = tk.Label(props_hdr_row, text="", bg="#161922", fg="#fbbf24", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.launder_props_lbl.pack(side="left")
        tk.Button(props_hdr_row, text=self._t("locate_prop_btn"), bg="#0f766e", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._locate_owned_prop_on_map).pack(side="right")

        pcols = ("dist", "blk", "lot", "inc", "bonus")
        self.props_tree = ttk.Treeview(self.tab_launder, columns=pcols, show="headings", height=4)
        for cid, key, w, st in [
            ("dist", "col_p_dist", 170, False),
            ("blk", "col_p_blk", 80, False),
            ("lot", "col_p_lot", 260, True),
            ("inc", "col_p_inc", 130, False),
            ("bonus", "col_p_bonus", 150, False),
        ]:
            self.props_tree.heading(cid, text=self._t(key))
            self.props_tree.column(cid, width=w, minwidth=w, stretch=st)
        self.props_tree.pack(fill="x", pady=(0, 6))
        self.props_tree.bind("<Double-1>", lambda _e: self._locate_owned_prop_on_map())

        tk.Label(self.tab_launder, text=self._t("fronts_hdr"), bg="#161922", fg="#f8fafc", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(2, 4))
        self.fronts_frame = tk.Frame(self.tab_launder, bg="#161922")
        self.fronts_frame.pack(fill="both", expand=True)

    def _build_rivals_tab(self) -> None:
        self.ev_lbl = tk.Label(self.tab_rivals, text="", bg="#1b1f2a", fg="#f87171", font=("Consolas", 10, "bold"), padx=12, pady=10, anchor="w")
        self.ev_lbl.pack(fill="x", pady=(0, 8))
        tk.Label(self.tab_rivals, text=self._t("rivals_hdr"), bg="#161922", fg="#f8fafc", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 6))
        self.rivals_frame = tk.Frame(self.tab_rivals, bg="#1b1f2a", padx=12, pady=10)
        self.rivals_frame.pack(fill="both", expand=True)

    def _zoom_step_out(self) -> None:
        self.selected_landmark = None
        if self.map_zoom == "block":
            self.map_zoom = "district"
        elif self.map_zoom == "district":
            self.map_zoom = "sector"
        elif self.map_zoom == "sector":
            self.map_zoom = "metro"
        self._refresh_all()

    def _refresh_all(self) -> None:
        e = self.engine
        self.hud_var.set(
            f"{self._t('week')}: {e.week}   |   "
            f"{self._t('clean')}: {e.clean_cash:,.0f}$   |   "
            f"{self._t('dirty')}: {e.dirty_cash:,.0f}$   |   "
            f"{self._t('evidence')}: {e.evidence:.1f}%   |   "
            f"{self._t('respect')}: {e.respect}   |   "
            f"{self._t('crew_cnt')}: {len(e.crew)}"
        )
        if self.map_zoom == "metro":
            self.btn_zoom_out.configure(state="disabled")
            self.zoom_hint_lbl.configure(text=self._t("zoom_metro_hint"))
            self._draw_metro_overview()
        elif self.map_zoom == "sector":
            self.btn_zoom_out.configure(state="normal")
            self.zoom_hint_lbl.configure(text=self._t("zoom_sector_hint"))
            self._draw_sector_overview()
        elif self.map_zoom == "district":
            self.btn_zoom_out.configure(state="normal")
            self.zoom_hint_lbl.configure(text=self._t("zoom_dist_hint").format(dist=self._t("d_" + self.selected_dist)))
            self._draw_district_blocks()
        else:
            self.btn_zoom_out.configure(state="normal")
            self.zoom_hint_lbl.configure(text=self._t("zoom_block_hint").format(dist=self._t("d_" + self.selected_dist), blk=self.selected_block))
            self._draw_block_zoom()

        self._refresh_map_crew_bar()
        self._refresh_lot_panel()
        self._refresh_rackets()
        self._refresh_crew()
        self._refresh_fronts()
        self._refresh_rivals()

    def _refresh_map_crew_bar(self) -> None:
        did = self.selected_dist
        here = self.engine.crew_in_district(did)
        if here:
            names = ", ".join(f"{m['name']} ({self._t('role_' + m['role'])})" for m in here)
            self.crew_here_lbl.configure(text=self._t("crew_here_lbl").format(crew=names), fg="#93c5fd")
        else:
            self.crew_here_lbl.configure(text=self._t("crew_here_none"), fg="#94a3b8")

        options = [f"{m['name']} [{self._t('role_' + m['role'])}]" for m in self.engine.crew]
        self.map_crew_combo.configure(values=options)
        if options and self.map_crew_var.get() not in options:
            self.map_crew_var.set(options[0])
        elif not options:
            self.map_crew_var.set("")

    def _send_selected_crew_here(self) -> None:
        chosen = self.map_crew_var.get()
        if not chosen:
            return
        member = next((m for m in self.engine.crew if f"{m['name']} [{self._t('role_' + m['role'])}]" == chosen), None)
        if not member:
            return
        member["district"] = self.selected_dist
        self._add_log(self._t("crew_sent_ok").format(name=member["name"], dist=self._t("d_" + self.selected_dist)))
        self._refresh_all()

    def _draw_metro_overview(self) -> None:
        """Poziom 1 (Cała metropolia z lotu ptaka): 9 dzielnic × 9 kwartałów = 81 kwartałów miejskich."""
        c = self.map_canvas
        c.delete("all")
        self._hitboxes.clear()

        c.create_rectangle(0, 0, 580, 440, fill="#13171f", outline="")

        c.create_polygon(0, 0, 34, 0, 28, 220, 22, 440, 0, 440, fill="#0a2239", outline="#1d4ed8", width=1.5)
        for py in (36, 76, 116):
            c.create_rectangle(18, py - 3, 42, py + 3, fill="#475569", outline="#94a3b8")
        for by_br in (78, 212, 346):
            c.create_rectangle(0, by_br - 5, 44, by_br + 5, fill="#334155", outline="#64748b")

        for vx in (40, 218, 396, 574):
            c.create_rectangle(vx - 4, 6, vx + 4, 415, fill="#242a38", outline="")
            c.create_line(vx, 8, vx, 413, fill="#475569", dash=(4, 4))
        for hy in (10, 144, 278, 412):
            c.create_rectangle(36, hy - 4, 578, hy + 4, fill="#242a38", outline="")
            c.create_line(38, hy, 576, hy, fill="#475569", dash=(4, 4))

        c.create_line(40, 394, 218, 394, fill="#78350f", width=3)
        for rx in range(46, 214, 9):
            c.create_line(rx, 392, rx, 396, fill="#d97706", width=1)

        riv_colors = {"moretti": "#dc2626", "volkov": "#2563eb", "vega": "#d97706"}
        col_x = [46, 224, 402]
        row_y = [15, 149, 283]

        for d in DISTRICTS:
            did = d["id"]
            rx0 = col_x[d["gx"]]
            ry0 = row_y[d["gy"]]
            sel = (did == self.selected_dist)

            c.create_rectangle(
                rx0 - 2, ry0 - 2, rx0 + 168, ry0 + 125,
                fill="",
                outline="#fbbf24" if sel else d["tint"],
                width=2.0 if sel else 1.1,
                dash=() if sel else (3, 2),
            )

            for blk in BLOCK_IDS:
                bc, br = BLOCK_GRID_POS[blk]
                bx = rx0 + bc * 56
                by = ry0 + br * 41
                bw, bh = 53, 38
                has_lm = (did, blk) in LANDMARK_BY_BLOCK

                c.create_rectangle(
                    bx, by, bx + bw, by + bh,
                    fill="#1b212e",
                    outline="#fbbf24" if has_lm else "#2e3748",
                    width=1.3 if has_lm else 1.0,
                )
                c.create_text(bx + 3, by + 8, text=blk, fill="#fbbf24" if has_lm else "#94a3b8", font=("Consolas", 6, "bold"), anchor="w")

                mx0, my0 = bx + 20, by + 4
                mc, mg = 8, 1
                for idx, (ox, oy) in enumerate(RING_OFFSETS):
                    lot = self.engine.district_blocks[did][blk][idx]
                    owner = lot["owner"]
                    if owner == "player_extort":
                        col = "#166534"
                    elif owner == "player_owned":
                        col = "#1d4ed8"
                    elif owner == "public":
                        col = "#38bdf8"
                    elif owner in riv_colors:
                        col = riv_colors[owner]
                    elif lot.get("landmark"):
                        col = "#b45309"
                    else:
                        col = "#2b3344"
                    c.create_rectangle(
                        mx0 + ox * (mc + mg), my0 + oy * (mc + mg),
                        mx0 + ox * (mc + mg) + mc, my0 + oy * (mc + mg) + mc,
                        fill=col, outline="#fbbf24" if lot.get("landmark") else "",
                    )

                unlocked = self.engine.is_block_core_unlocked(did, blk)
                core_on = (self.engine.block_core_racket[did][blk] is not None)
                ccol = "#dc2626" if core_on else ("#f59e0b" if unlocked else "#0f172a")
                c.create_rectangle(
                    mx0 + (mc + mg), my0 + (mc + mg),
                    mx0 + (mc + mg) + mc, my0 + (mc + mg) + mc,
                    fill=ccol, outline="",
                )

            cx_lbl = rx0 + 83
            cy_lbl = ry0 + 61
            ring_total = self.engine.district_ring_count(did)
            crew_cnt = len(self.engine.crew_in_district(did))
            crew_tag = f" [E:{crew_cnt}]" if crew_cnt > 0 else ""
            alarm_txt = " !" if self.engine.district_alert[did] > 0 else ""
            c.create_rectangle(
                cx_lbl - 78, cy_lbl - 10, cx_lbl + 78, cy_lbl + 10,
                fill="#090d14",
                outline="#fbbf24" if sel else d["tint"],
                width=1.5 if sel else 1.0,
            )
            c.create_text(
                cx_lbl, cy_lbl,
                text=f"{self._t('d_' + did).upper()} ({ring_total}/72){crew_tag}{alarm_txt}",
                fill="#fbbf24" if sel else "#f8fafc",
                font=("TkDefaultFont", 6, "bold"),
            )

            self._hitboxes.append((rx0, ry0, rx0 + 166, ry0 + 123, did, "zoom_sector"))

        # Wyraźne, kontrastowe etykiety budynków specjalnych z odnośnikiem do konkretnego bloku [B1..B3]
        for lm in LANDMARKS:
            lx, ly = lm["x"], lm["y"]
            is_sel = (self.selected_landmark == lm["id"])
            badge_w = 45
            c.create_rectangle(
                lx - badge_w, ly - 10, lx + badge_w, ly + 10,
                fill="#090d14",
                outline="#ffffff" if is_sel else lm["color"],
                width=2.0 if is_sel else 1.4,
            )
            c.create_text(
                lx, ly,
                text=f"★ {self._t('lm_' + lm['id'])} [{lm['blk']}]",
                fill="#ffffff" if is_sel else lm["color"],
                font=("Consolas", 7, "bold"),
            )
            self._hitboxes.append((lx - badge_w, ly - 10, lx + badge_w, ly + 10, lm["dist"], f"lm:{lm['id']}"))

        leg_items = [
            ("#166534", self._t("leg_you_ext")),
            ("#1d4ed8", self._t("leg_you_own")),
            ("#991b1b", self._t("leg_core_on")),
            ("#dc2626", self._t("leg_rival")),
            ("#b45309", self._t("leg_special")),
        ]
        lx = 46
        for col, lbl in leg_items:
            c.create_rectangle(lx, 422, lx + 11, 433, fill=col, outline="#fbbf24" if col == "#b45309" else "#cbd5e1")
            c.create_text(lx + 15, 428, text=lbl, fill="#cbd5e1", font=("TkDefaultFont", 8), anchor="w")
            lx += 106

    def _draw_sector_overview(self) -> None:
        """Poziom 2 (Sektor metropolii — 4 sąsiednie dzielnice = 36 kwartałów w dużej skali)."""
        c = self.map_canvas
        c.delete("all")
        self._hitboxes.clear()

        cur_d = next(x for x in DISTRICTS if x["id"] == self.selected_dist)
        sx = min(cur_d["gx"], 1)
        sy = min(cur_d["gy"], 1)
        riv_colors = {"moretti": "#dc2626", "volkov": "#2563eb", "vega": "#d97706"}

        c.create_rectangle(0, 0, 580, 440, fill="#161b24", outline="")
        for vx in (12, 290, 568):
            c.create_rectangle(vx - 5, 10, vx + 5, 430, fill="#262d3d", outline="")
            c.create_line(vx, 12, vx, 428, fill="#475569", dash=(4, 4))
        for hy in (12, 220, 428):
            c.create_rectangle(10, hy - 5, 570, hy + 5, fill="#262d3d", outline="")
            c.create_line(12, hy, 568, hy, fill="#475569", dash=(4, 4))

        col_x = [18, 296]
        row_y = [18, 226]
        dw, dh = 266, 196

        for d in DISTRICTS:
            if not (sx <= d["gx"] <= sx + 1 and sy <= d["gy"] <= sy + 1):
                continue
            did = d["id"]
            dx = col_x[d["gx"] - sx]
            dy = row_y[d["gy"] - sy]
            sel = (did == self.selected_dist)

            c.create_rectangle(
                dx, dy, dx + dw, dy + dh,
                fill="#1d2432",
                outline="#fbbf24" if sel else d["tint"],
                width=2.2 if sel else 1.3,
            )
            ring_total = self.engine.district_ring_count(did)
            crew_here = self.engine.crew_in_district(did)
            crew_str = f" | Ekipa:{len(crew_here)}" if crew_here else ""
            c.create_text(dx + 7, dy + 13, text=f"{self._t('d_' + did).upper()} ({ring_total}/72){crew_str}", fill="#fbbf24" if sel else "#f8fafc", font=("TkDefaultFont", 8, "bold"), anchor="w")

            for blk in BLOCK_IDS:
                bc, br = BLOCK_GRID_POS[blk]
                bx = dx + 6 + bc * 86
                by = dy + 25 + br * 55
                bw, bh = 81, 50
                lm = LANDMARK_BY_BLOCK.get((did, blk))

                c.create_rectangle(
                    bx, by, bx + bw, by + bh,
                    fill="#131822",
                    outline="#fbbf24" if lm else "#334155",
                    width=1.4 if lm else 1.0,
                )
                c.create_text(bx + 4, by + 9, text=blk, fill="#fbbf24" if lm else "#94a3b8", font=("Consolas", 7, "bold"), anchor="w")

                active_rk = self.engine.block_core_racket[did][blk]
                if lm:
                    c.create_rectangle(bx + 2, by + 33, bx + bw - 2, by + bh - 2, fill="#090d14", outline=lm["color"], width=1.0)
                    c.create_text(bx + 4, by + 41, text=f"★ {self._t('lm_' + lm['id'])}", fill=lm["color"], font=("Consolas", 6, "bold"), anchor="w")
                elif active_rk:
                    tag_txt = self._t("r_" + active_rk)[:5].upper()
                    c.create_text(bx + 4, by + 23, text=tag_txt, fill="#fbbf24", font=("Consolas", 6, "bold"), anchor="w")
                else:
                    lead_type = self.engine.district_blocks[did][blk][0]["type"]
                    tag_txt = self._t("lot_" + lead_type)[:5].upper()
                    c.create_text(bx + 4, by + 23, text=tag_txt, fill="#cbd5e1", font=("Consolas", 6), anchor="w")

                mx0, my0 = bx + 38, by + 4
                mc, mg = 11, 2
                for idx, (ox, oy) in enumerate(RING_OFFSETS):
                    lot = self.engine.district_blocks[did][blk][idx]
                    owner = lot["owner"]
                    if owner == "player_extort":
                        col = "#166534"
                    elif owner == "player_owned":
                        col = "#1d4ed8"
                    elif owner == "public":
                        col = "#38bdf8"
                    elif owner in riv_colors:
                        col = riv_colors[owner]
                    elif lot.get("landmark"):
                        col = "#b45309"
                    else:
                        col = "#2b3446"
                    c.create_rectangle(
                        mx0 + ox * (mc + mg), my0 + oy * (mc + mg),
                        mx0 + ox * (mc + mg) + mc, my0 + oy * (mc + mg) + mc,
                        fill=col,
                        outline="#fbbf24" if lot.get("landmark") else "",
                    )

                unlocked = self.engine.is_block_core_unlocked(did, blk)
                core_on = (active_rk is not None)
                ccol = "#dc2626" if core_on else ("#f59e0b" if unlocked else "#0f172a")
                c.create_rectangle(mx0 + (mc + mg), my0 + (mc + mg), mx0 + (mc + mg) + mc, my0 + (mc + mg) + mc, fill=ccol, outline="")

            self._hitboxes.append((dx, dy, dx + dw, dy + dh, did, "zoom_district"))

    def _draw_district_blocks(self) -> None:
        """Poziom 3 (Widok dzielnicy): 9 niezależnych kwartałów (B1–B9) w wybranej dzielnicy."""
        c = self.map_canvas
        c.delete("all")
        self._hitboxes.clear()

        did = self.selected_dist
        riv_colors = {"moretti": "#dc2626", "volkov": "#2563eb", "vega": "#d97706"}

        c.create_rectangle(0, 0, 580, 440, fill="#191e28", outline="")
        for vx in (12, 198, 384, 570):
            c.create_rectangle(vx - 4, 12, vx + 4, 428, fill="#28303e", outline="")
            c.create_line(vx, 14, vx, 426, fill="#475569", dash=(4, 4))
        for hy in (14, 150, 286, 422):
            c.create_rectangle(10, hy - 4, 572, hy + 4, fill="#28303e", outline="")
            c.create_line(12, hy, 570, hy, fill="#475569", dash=(4, 4))

        col_x = [18, 204, 390]
        row_y = [20, 156, 292]
        bw, bh = 174, 122

        for blk in BLOCK_IDS:
            bx_i, by_i = BLOCK_GRID_POS[blk]
            bx = col_x[bx_i]
            by = row_y[by_i]
            sel_blk = (blk == self.selected_block)
            lm_blk = LANDMARK_BY_BLOCK.get((did, blk))

            c.create_rectangle(
                bx, by, bx + bw, by + bh,
                fill="#202633",
                outline="#fbbf24" if (sel_blk or lm_blk) else "#475569",
                width=2.2 if sel_blk else (1.7 if lm_blk else 1.2),
            )
            rcnt = self.engine.block_ring_count(did, blk)
            avail = self.engine.block_available_lots(did, blk)
            hdr_txt = f"{self._t('block_label').format(blk=blk)} [{rcnt}/{avail}]"
            if lm_blk:
                hdr_txt += f" ★ {self._t('lm_' + lm_blk['id'])}"
            c.create_text(bx + 7, by + 11, text=hdr_txt, fill="#fbbf24" if (sel_blk or lm_blk) else "#f8fafc", font=("TkDefaultFont", 7, "bold"), anchor="w")

            gx0, gy0 = bx + 7, by + 22
            cw, ch, gap = 51, 29, 3
            for idx, (ox, oy) in enumerate(RING_OFFSETS):
                lot = self.engine.district_blocks[did][blk][idx]
                x0 = gx0 + ox * (cw + gap)
                y0 = gy0 + oy * (ch + gap)
                owner = lot["owner"]
                lm_id = lot.get("landmark")
                if owner == "player_extort":
                    col, tag = "#166534", "HAR" if self.lang == "pl" else "EXT"
                elif owner == "player_owned":
                    col, tag = "#1d4ed8", "WŁA" if self.lang == "pl" else "OWN"
                elif owner == "public":
                    col, tag = "#0c4a6e", "PUB"
                elif owner in riv_colors:
                    col, tag = riv_colors[owner], owner[:3].upper()
                elif lm_id:
                    col, tag = "#78350f", "★"
                else:
                    col, tag = "#2e3748", "---"
                c.create_rectangle(
                    x0, y0, x0 + cw, y0 + ch,
                    fill=col,
                    outline="#fbbf24" if lm_id else "#0f172a",
                    width=1.6 if lm_id else 1.0,
                )
                c.create_text(x0 + 3, y0 + 9, text=f"#{idx + 1} {tag}", fill="#fde047" if lm_id else "#f8fafc", font=("Consolas", 6, "bold"), anchor="w")
                short_lbl = self._lot_display_name(lot, short=True)[:9]
                c.create_text(x0 + 3, y0 + 20, text=short_lbl, fill="#ffffff" if lm_id else "#cbd5e1", font=("TkDefaultFont", 6, "bold" if lm_id else "normal"), anchor="w")

            cx0 = gx0 + (cw + gap)
            cy0 = gy0 + (ch + gap)
            unlocked = self.engine.is_block_core_unlocked(did, blk)
            active_rk = self.engine.block_core_racket[did][blk]
            core_on = (active_rk is not None)
            c_fill = "#991b1b" if core_on else ("#7c2d12" if unlocked else "#11161f")
            c_txt = self._t("r_" + active_rk)[:6].upper() if core_on else ("ODBL" if unlocked else f"{rcnt}/{avail}")
            c.create_rectangle(cx0, cy0, cx0 + cw, cy0 + ch, fill=c_fill, outline="#fbbf24" if unlocked else "#475569", width=1.5)
            c.create_text(cx0 + cw // 2, cy0 + 9, text="★", fill="#fbbf24" if unlocked else "#64748b", font=("TkDefaultFont", 8, "bold"))
            c.create_text(cx0 + cw // 2, cy0 + 21, text=c_txt, fill="#ffffff" if unlocked else "#64748b", font=("Consolas", 6, "bold"))

            self._hitboxes.append((bx, by, bx + bw, by + bh, did, f"zoom_block:{blk}"))

    def _draw_block_zoom(self) -> None:
        """Poziom 4 (Zbliżenie na pojedynczy kwartał B1-B9): duża siatka 3x3 parceli."""
        c = self.map_canvas
        c.delete("all")
        self._hitboxes.clear()

        did = self.selected_dist
        blk = self.selected_block
        d = next(x for x in DISTRICTS if x["id"] == did)
        riv_colors = {"moretti": "#dc2626", "volkov": "#2563eb", "vega": "#d97706"}

        c.create_rectangle(0, 0, 580, 440, fill="#1e2430", outline="")
        c.create_rectangle(14, 12, 566, 26, fill="#2b3342", outline="")
        c.create_rectangle(14, 414, 566, 428, fill="#2b3342", outline="")
        c.create_rectangle(14, 12, 28, 428, fill="#2b3342", outline="")
        c.create_rectangle(552, 12, 566, 428, fill="#2b3342", outline="")

        c.create_rectangle(30, 28, 550, 412, fill="#161b24", outline="#fbbf24", width=2)
        ring_cnt = self.engine.block_ring_count(did, blk)
        avail_cnt = self.engine.block_available_lots(did, blk)
        c.create_text(
            42, 42,
            text=f"{self._t('d_' + did).upper()} — {self._t('block_label').format(blk=blk).upper()}  ({ring_cnt}/{avail_cnt} PARCELI)",
            fill="#fbbf24", font=("Consolas", 9, "bold"), anchor="w",
        )

        gx0, gy0 = 42, 58
        cw, ch, gap = 160, 108, 8

        for idx, (ox, oy) in enumerate(RING_OFFSETS):
            lot = self.engine.district_blocks[did][blk][idx]
            x0 = gx0 + ox * (cw + gap)
            y0 = gy0 + oy * (ch + gap)
            x1, y1 = x0 + cw, y0 + ch

            owner = lot["owner"]
            lm_id = lot.get("landmark")
            if owner == "player_extort":
                fill_c, badge_c, status_t = "#14532d", "#22c55e", self._t("leg_you_ext").upper()
            elif owner == "player_owned":
                fill_c, badge_c, status_t = "#1e3a8a", "#3b82f6", self._t("leg_you_own").upper()
            elif owner == "public":
                fill_c, badge_c, status_t = "#0c4a6e", "#0284c7", "INSTYTUCJA" if self.lang == "pl" else "PUBLIC"
            elif owner in riv_colors:
                fill_c, badge_c = "#3f1d24", riv_colors[owner]
                status_t = next((r["name"] for r in self.engine.rivals if r["id"] == owner), owner).upper()
            elif lm_id:
                fill_c, badge_c, status_t = "#451a03", "#d97706", "★ SPECJALNY" if self.lang == "pl" else "★ LANDMARK"
            else:
                fill_c, badge_c, status_t = "#262e3d", "#64748b", "WOLNY LOKAL" if self.lang == "pl" else "UNCLAIMED"

            is_sel = (self.selected_lot_idx == idx)
            c.create_rectangle(
                x0, y0, x1, y1,
                fill=fill_c,
                outline="#ffffff" if is_sel else ("#fbbf24" if lm_id else badge_c),
                width=2.8 if is_sel else (2.2 if lm_id else 1.4),
            )
            c.create_rectangle(x0, y0, x1, y0 + 21, fill=badge_c, outline="")
            c.create_text(x0 + 5, y0 + 10, text=f"#{idx + 1}  {status_t}", fill="#ffffff", font=("Consolas", 7, "bold"), anchor="w")
            lot_title = f"★ {self._lot_display_name(lot, short=True)}" if lm_id else self._t("lot_" + lot["type"])
            c.create_text(x0 + 6, y0 + 38, text=lot_title, fill="#fde047" if lm_id else "#f8fafc", font=("TkDefaultFont", 8, "bold"), width=cw - 12, anchor="w")

            if owner == "public":
                c.create_text(x0 + 6, y0 + 62, text="Obiekt miejski" if self.lang == "pl" else "Municipal site", fill="#7dd3fc", font=("Consolas", 8), anchor="w")
                c.create_text(x0 + 6, y0 + 80, text="Nie podlega wykupowi" if self.lang == "pl" else "Cannot be purchased", fill="#94a3b8", font=("Consolas", 7), anchor="w")
            else:
                c.create_text(x0 + 6, y0 + 62, text=f"Dochód: +{lot['income']:,}$/t", fill="#cbd5e1", font=("Consolas", 8), anchor="w")
                c.create_text(x0 + 6, y0 + 80, text=f"Har:{lot['extort_cost']:,}$ | Kup:{lot['buy_cost']:,}$", fill="#94a3b8", font=("Consolas", 7), anchor="w")

            self._hitboxes.append((x0, y0, x1, y1, did, idx))

        cx0 = gx0 + (cw + gap)
        cy0 = gy0 + (ch + gap)
        cx1, cy1 = cx0 + cw, cy0 + ch
        unlocked = self.engine.is_block_core_unlocked(did, blk)
        active_rk = self.engine.block_core_racket[did][blk]

        if active_rk:
            spec_mult = 1.25 if active_rk == d["core_racket"] else 1.0
            est_dirty = RACKETS[active_rk]["dirty"] * d["wealth"] * spec_mult
            c_fill, c_hdr, c_st = "#7f1d1d", "#ef4444", "INTERES AKTYWNY" if self.lang == "pl" else "RACKET ACTIVE"
            c_name = self._t("r_" + active_rk)
            c_sub = f"~+{est_dirty:,.0f}$/tyg."
        elif unlocked:
            c_fill, c_hdr, c_st = "#78350f", "#f59e0b", f"ODBLOKOWANY ({ring_cnt}/{avail_cnt})" if self.lang == "pl" else f"UNLOCKED ({ring_cnt}/{avail_cnt})"
            c_name = "Wybierz z 7 opcji →" if self.lang == "pl" else "Pick from 7 options →"
            c_sub = f"Kwartał {blk}"
        else:
            c_fill, c_hdr, c_st = "#0f131a", "#334155", f"ZABLOKOWANY ({ring_cnt}/{avail_cnt})" if self.lang == "pl" else f"LOCKED ({ring_cnt}/{avail_cnt})"
            c_name = f"Opanuj {avail_cnt}/{avail_cnt} lokali" if self.lang == "pl" else f"Control {avail_cnt}/{avail_cnt} lots"
            c_sub = f"Kwartał {blk}"

        is_sel_core = (self.selected_lot_idx == "core")
        c.create_rectangle(cx0, cy0, cx1, cy1, fill=c_fill, outline="#ffffff" if is_sel_core else c_hdr, width=3.0 if is_sel_core else 1.8)
        c.create_rectangle(cx0, cy0, cx1, cy0 + 21, fill=c_hdr, outline="")
        c.create_text(cx0 + 5, cy0 + 10, text=f"★ {c_st}", fill="#ffffff", font=("Consolas", 7, "bold"), anchor="w")
        c.create_text((cx0 + cx1) // 2, cy0 + 48, text=c_name, fill="#fbbf24" if (unlocked or active_rk) else "#94a3b8", font=("TkDefaultFont", 8, "bold"), width=cw - 12, justify="center")
        c.create_text((cx0 + cx1) // 2, cy0 + 78, text=c_sub, fill="#e2e8f0" if (unlocked or active_rk) else "#64748b", font=("Consolas", 8))

        self._hitboxes.append((cx0, cy0, cx1, cy1, did, "core"))

    def _on_map_click(self, ev) -> None:
        for x0, y0, x1, y1, did, target in self._hitboxes:
            if x0 <= ev.x <= x1 and y0 <= ev.y <= y1:
                self.selected_dist = did
                if target == "zoom_sector":
                    self.selected_landmark = None
                    self.map_zoom = "sector"
                elif target == "zoom_district":
                    self.selected_landmark = None
                    self.map_zoom = "district"
                elif isinstance(target, str) and target.startswith("zoom_block:"):
                    self.selected_landmark = None
                    self.selected_block = target.split(":", 1)[1]
                    self.map_zoom = "block"
                    self.selected_lot_idx = 0
                elif isinstance(target, str) and target.startswith("lm:"):
                    lm_id = target.split(":", 1)[1]
                    lm = LANDMARK_BY_ID[lm_id]
                    self.selected_landmark = lm_id
                    self.selected_block = lm["blk"]
                    self.selected_lot_idx = lm["idx"]
                else:
                    self.selected_landmark = None
                    self.selected_lot_idx = target
                self._refresh_all()
                return

    def _refresh_lot_panel(self) -> None:
        d = next(x for x in DISTRICTS if x["id"] == self.selected_dist)
        did = self.selected_dist
        blk = self.selected_block
        ring_cnt = self.engine.block_ring_count(did, blk)
        avail_cnt = self.engine.block_available_lots(did, blk)
        active_rk = self.engine.block_core_racket[did][blk]

        if self.selected_landmark and self.map_zoom != "block":
            lm_id = self.selected_landmark
            lm = LANDMARK_BY_ID[lm_id]
            self.lot_title_lbl.configure(text=f"{self._t('d_' + did)} [{lm['blk']}] #{lm['idx'] + 1} — ★ {self._t('lm_full_' + lm_id)}")
            self.lot_state_lbl.configure(text=self._t("lm_info_" + lm_id), fg="#fde68a")
            self.btn_extort.configure(text=self._t("btn_extort_lot").format(cost="---"), state="disabled")
            self.btn_buy.configure(text=self._t("btn_buy_lot").format(cost="---"), state="disabled")
            return

        if self.selected_lot_idx == "core" or self.selected_lot_idx is None or self.map_zoom != "block":
            self.lot_title_lbl.configure(text=f"{self._t('d_' + did)} [{blk}] — ★ {self._t('block_label').format(blk=blk)}")
            if active_rk:
                spec_mult = 1.25 if active_rk == d["core_racket"] else 1.0
                est_dirty = RACKETS[active_rk]["dirty"] * d["wealth"] * spec_mult
                self.lot_state_lbl.configure(text=self._t("core_active").format(blk=blk, racket=self._t("r_" + active_rk), dirty=est_dirty), fg="#4ade80")
            elif ring_cnt >= avail_cnt:
                self.lot_state_lbl.configure(text=self._t("core_unlocked").format(blk=blk, cnt=ring_cnt, req=avail_cnt), fg="#fbbf24")
            else:
                self.lot_state_lbl.configure(text=self._t("core_locked").format(blk=blk, cnt=ring_cnt, req=avail_cnt), fg="#f87171")
            self.btn_extort.configure(text=self._t("btn_extort_lot").format(cost="---"), state="disabled")
            self.btn_buy.configure(text=self._t("btn_buy_lot").format(cost="---"), state="disabled")
        else:
            lot = self.engine.district_blocks[did][blk][self.selected_lot_idx]
            lm_id = lot.get("landmark")
            lot_name = self._lot_display_name(lot, short=False)
            l_bonus = LANDMARK_LAUNDER_BONUS.get(lm_id, 0.0) if lm_id else LOT_LAUNDER_BONUS.get(lot["type"], 0.0)
            bonus_str = f" | Pranie:+{l_bonus:.0f}$/t" if l_bonus > 0 else ""
            inc_str = "" if lot["owner"] == "public" else f" (+{lot['income']:,}$/t{bonus_str})"
            self.lot_title_lbl.configure(text=f"{self._t('d_' + did)} [{blk}] — #{lot['idx'] + 1}: {lot_name}{inc_str}")
            owner = lot["owner"]
            if lm_id:
                st_txt = self._t("lm_info_" + lm_id)
                st_col = "#fde68a"
            elif owner == "neutral":
                st_txt = self._t("lot_state_neutral")
                st_col = "#e2e8f0"
            elif owner == "player_extort":
                st_txt = self._t("lot_state_extort")
                st_col = "#86efac"
            elif owner == "player_owned":
                st_txt = self._t("lot_state_owned")
                st_col = "#93c5fd"
            elif owner == "public":
                st_txt = self._t("lot_state_public")
                st_col = "#7dd3fc"
            else:
                r_name = next((r["name"] for r in self.engine.rivals if r["id"] == owner), owner)
                st_txt = self._t("lot_state_rival").format(rival=r_name)
                st_col = "#fca5a5"
            self.lot_state_lbl.configure(text=st_txt, fg=st_col)

            if owner == "public":
                self.btn_extort.configure(text=self._t("btn_extort_lot").format(cost="---"), state="disabled")
                self.btn_buy.configure(text=self._t("btn_buy_lot").format(cost="---"), state="disabled")
            else:
                can_ext = owner not in ("player_extort", "player_owned")
                can_buy = owner != "player_owned"
                self.btn_extort.configure(text=self._t("btn_extort_lot").format(cost=f"{lot['extort_cost']:,}"), state="normal" if can_ext else "disabled")
                self.btn_buy.configure(text=self._t("btn_buy_lot").format(cost=f"{lot['buy_cost']:,}"), state="normal" if can_buy else "disabled")

    def _extort_selected_lot(self) -> None:
        if self.map_zoom != "block" or not isinstance(self.selected_lot_idx, int):
            messagebox.showwarning("SAKS Syndicate", self._t("err_lot"), parent=self.root)
            return
        did, blk = self.selected_dist, self.selected_block
        lot = self.engine.district_blocks[did][blk][self.selected_lot_idx]
        if lot["owner"] == "public":
            messagebox.showwarning("SAKS Syndicate", self._t("err_public_lot"), parent=self.root)
            return
        cost = float(lot["extort_cost"])
        if self.engine.dirty_cash < cost:
            messagebox.showwarning("SAKS Syndicate", self._t("err_dirty"), parent=self.root)
            return
        self.engine.dirty_cash = round(self.engine.dirty_cash - cost, 2)
        lot["owner"] = "player_extort"
        self._add_log(self._t("lot_extorted_ok").format(idx=lot["idx"] + 1, lot=self._lot_display_name(lot, short=True), dist=self._t("d_" + did), blk=blk))
        self._check_ring_unlock(did, blk)
        self._refresh_all()

    def _buy_selected_lot(self) -> None:
        if self.map_zoom != "block" or not isinstance(self.selected_lot_idx, int):
            messagebox.showwarning("SAKS Syndicate", self._t("err_lot"), parent=self.root)
            return
        did, blk = self.selected_dist, self.selected_block
        lot = self.engine.district_blocks[did][blk][self.selected_lot_idx]
        if lot["owner"] == "public":
            messagebox.showwarning("SAKS Syndicate", self._t("err_public_lot"), parent=self.root)
            return
        cost = float(lot["buy_cost"])
        if self.engine.clean_cash < cost:
            messagebox.showwarning("SAKS Syndicate", self._t("err_clean"), parent=self.root)
            return
        self.engine.clean_cash = round(self.engine.clean_cash - cost, 2)
        lot["owner"] = "player_owned"
        self._add_log(self._t("lot_bought_ok").format(idx=lot["idx"] + 1, lot=self._lot_display_name(lot, short=True), dist=self._t("d_" + did), blk=blk))
        self._check_ring_unlock(did, blk)
        self._refresh_all()

    def _check_ring_unlock(self, did: str, blk: str) -> None:
        if self.engine.is_block_core_unlocked(did, blk) and self.engine.block_core_racket[did][blk] is None:
            avail = self.engine.block_available_lots(did, blk)
            self._add_log(self._t("core_unlocked_msg").format(blk=blk, req=avail, avail=avail, dist=self._t("d_" + did)))

    def _refresh_rackets(self) -> None:
        d = next(x for x in DISTRICTS if x["id"] == self.selected_dist)
        did, blk = self.selected_dist, self.selected_block
        ctrl = self.engine.district_player_pct(did)
        ring = self.engine.district_ring_count(did)
        ring_blk = self.engine.block_ring_count(did, blk)
        req_blk = self.engine.block_available_lots(did, blk)
        al = self.engine.district_alert[did]
        al_str = self._t("dist_alarm").format(t=al) if al > 0 else ""

        self.dist_top_lbl.configure(text=self._t("dist_hdr_top").format(name=self._t("d_" + did), blk=blk, ring_blk=ring_blk, req_blk=req_blk))
        self.dist_sub_lbl.configure(text=self._t("dist_hdr_sub").format(ctrl=ctrl, ring=ring, w=d["wealth"], p=d["police"], alarm=al_str))

        r_parts = [f"{r['name'].split()[-1]} {self.engine.rival_pct(did, r['id'])}%" for r in self.engine.rivals]
        self.dist_riv_lbl.configure(text=self._t("dist_rivals").format(rivals=", ".join(r_parts)))
        self.rackets_hdr_lbl.configure(text=self._t("rackets_hdr").format(blk=blk))

        active_blk_rk = self.engine.block_core_racket[did][blk]

        for w in self.rackets_box.winfo_children():
            w.destroy()
        for rk, rdef in RACKETS.items():
            is_active = (active_blk_rk == rk)
            is_spec = (rk == d["core_racket"])
            bg = "#1e293b" if rk == self.selected_racket else "#0f1218"
            row = tk.Frame(self.rackets_box, bg=bg, padx=5, pady=2)
            row.pack(fill="x", pady=1)

            if is_active:
                btn_txt, btn_bg = self._t("on"), "#15803d"
            elif active_blk_rk is not None:
                btn_txt, btn_bg = self._t("switch_btn"), "#2563eb"
            else:
                btn_txt, btn_bg = self._t("off"), "#334155"

            tk.Button(row, text=btn_txt, bg=btn_bg, fg="#ffffff", font=("TkDefaultFont", 7, "bold"), width=8, command=lambda k=rk: self._toggle_block_racket(k)).pack(side="right", padx=(4, 0))

            prefix = "★ " if is_spec else ""
            txt = prefix + self._t("r_row").format(name=self._t("r_" + rk), dirty=rdef["dirty"], setup=rdef["setup"], up=rdef["upkeep"], raid=rdef["raid"] * 100)
            lbl = tk.Label(row, text=txt, bg=bg, fg="#4ade80" if is_active else ("#fbbf24" if is_spec else "#e2e8f0"), font=("Consolas", 8), anchor="w")
            lbl.pack(side="left", fill="x", expand=True)
            lbl.bind("<Button-1>", lambda _e, k=rk: self._select_racket(k))

        self.racket_desc_lbl.configure(text=f"{self._t('r_' + self.selected_racket)}: {self._t('r_info_' + self.selected_racket)}")

    def _select_racket(self, rk: str) -> None:
        self.selected_racket = rk
        self._refresh_rackets()

    def _toggle_block_racket(self, rk: str) -> None:
        """Uruchamia, zmienia lub zamyka interes WYŁĄCZNIE w wybranym kwartale (did, blk)."""
        did, blk = self.selected_dist, self.selected_block
        current_rk = self.engine.block_core_racket[did][blk]
        self.selected_racket = rk

        if current_rk == rk:
            self.engine.block_core_racket[did][blk] = None
            self._add_log(self._t("core_stopped_msg").format(blk=blk, dist=self._t("d_" + did)))
        else:
            avail = self.engine.block_available_lots(did, blk)
            req_ring = min(avail, RACKETS[rk]["min_ring"])
            if not self.engine.can_run_racket_in_block(did, blk, rk):
                messagebox.showwarning("SAKS Syndicate", self._t("err_block_lock").format(blk=blk, req=req_ring, avail=avail), parent=self.root)
                return
            setup = RACKETS[rk]["setup"]
            if self.engine.dirty_cash >= setup:
                self.engine.dirty_cash = round(self.engine.dirty_cash - setup, 2)
            elif self.engine.clean_cash >= setup:
                self.engine.clean_cash = round(self.engine.clean_cash - setup, 2)
            else:
                messagebox.showwarning("SAKS Syndicate", self._t("err_dirty"), parent=self.root)
                return
            self.engine.block_core_racket[did][blk] = rk
            self._add_log(self._t("core_started_msg").format(racket=self._t("r_" + rk), blk=blk, dist=self._t("d_" + did)))

        self._refresh_all()

    def _refresh_crew(self) -> None:
        for iid in self.crew_tree.get_children():
            self.crew_tree.delete(iid)
        for m in self.engine.crew:
            self.crew_tree.insert("", "end", iid=m["id"], values=(
                m["name"],
                self._t("role_" + m["role"]),
                self._t("d_" + m["district"]),
                f"{m['combat']} / {m['cunning']}",
                f"{m['loyalty']}%",
                f"{m['wage']}$",
                self._t("ord_" + m["order"]),
            ))
        self._update_dist_intel()
        for w in self.bail_box.winfo_children():
            w.destroy()
        if self.engine.arrested:
            tk.Label(self.bail_box, text=self._t("bail_hdr"), bg="#1b1f2a", fg="#f87171", font=("TkDefaultFont", 8, "bold"), anchor="w").pack(fill="x")
            for m in self.engine.arrested:
                cost = ROLES[m["role"]]["hire"] * 2
                tk.Button(self.bail_box, text=self._t("bail_btn").format(name=m["name"], cost=int(cost)), bg="#b91c1c", fg="#ffffff", font=("TkDefaultFont", 8), command=lambda mid=m["id"], c=cost: self._pay_bail(mid, c)).pack(side="left", padx=4, pady=3)

    def _refresh_fronts(self) -> None:
        bd = self.engine.launder_breakdown()
        self.launder_line1_lbl.configure(
            text=self._t("launder_line1").format(
                cap=bd["total_cap"],
                f_cap=bd["fronts_cap"],
                l_cap=bd["lots_cap"],
                mult=bd["mult"],
            )
        )
        self.launder_line2_lbl.configure(
            text=self._t("launder_line2").format(
                fee=bd["eff_fee"] * 100.0,
                proj_l=bd["proj_launder"],
                proj_c=bd["proj_clean"],
            )
        )

        props = bd["owned_props"]
        self.launder_props_lbl.configure(text=self._t("launder_props_hdr").format(cnt=len(props)))
        for iid in self.props_tree.get_children():
            self.props_tree.delete(iid)
        if not props:
            self.props_tree.insert("", "end", iid="none", values=("---", "---", self._t("no_owned_props"), "---", "---"))
        else:
            for p in props:
                pid = f"{p['did']}:{p['blk']}:{p['idx']}"
                lot_lbl = self._t("lm_full_" + p["landmark"]) if p.get("landmark") else self._t("lot_" + p["type"])
                self.props_tree.insert("", "end", iid=pid, values=(
                    self._t("d_" + p["did"]),
                    f"{p['blk']} (#{p['idx'] + 1})",
                    lot_lbl,
                    f"+{p['income']:,}$/t",
                    f"+{p['bonus']:,.0f}$/t",
                ))

        for w in self.fronts_frame.winfo_children():
            w.destroy()
        for fk, fdef in FRONTS.items():
            cnt = self.engine.fronts[fk]
            card = tk.Frame(self.fronts_frame, bg="#1b1f2a", highlightbackground="#334155", highlightthickness=1, padx=10, pady=6)
            card.pack(fill="x", pady=3)
            tk.Button(card, text=self._t("buy_front").format(cost=f"{int(fdef['cost']):,}"), bg="#2563eb", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=lambda k=fk: self._buy_front(k)).pack(side="right")
            txt = self._t("f_desc").format(name=self._t("f_" + fk), cnt=cnt, cap=fdef["launder"], tot=cnt * fdef["launder"], fee=fdef["fee"] * 100, up=fdef["upkeep"])
            tk.Label(card, text=txt, bg="#1b1f2a", fg="#f8fafc", font=("Consolas", 8), anchor="w").pack(side="left", fill="x", expand=True)

    def _locate_owned_prop_on_map(self) -> None:
        sel = self.props_tree.selection()
        if not sel or sel[0] == "none":
            messagebox.showwarning("SAKS Syndicate", self._t("err_prop_sel"), parent=self.root)
            return
        did, blk, idx_s = sel[0].split(":")
        self.selected_dist = did
        self.selected_block = blk
        self.selected_lot_idx = int(idx_s)
        self.selected_landmark = None
        self.map_zoom = "block"
        self.nb.select(self.tab_city)
        self._refresh_all()

    def _refresh_rivals(self) -> None:
        self.ev_lbl.configure(text=self._t("ev_box").format(ev=self.engine.evidence))
        for w in self.rivals_frame.winfo_children():
            w.destroy()
        for r in self.engine.rivals:
            avg_ctrl = sum(self.engine.rival_pct(d["id"], r["id"]) for d in DISTRICTS) / len(DISTRICTS)
            tk.Label(self.rivals_frame, text=f"● {r['name']:<20}  |  Cash: {r['cash']:>10,.0f}$  |  Avg turf: {avg_ctrl:.1f}%", bg="#1b1f2a", fg="#e2e8f0", font=("Consolas", 9, "bold"), anchor="w").pack(fill="x", pady=3)

    def _set_order(self) -> None:
        sel = self.crew_tree.selection()
        if not sel:
            messagebox.showwarning("SAKS Syndicate", self._t("err_sel"), parent=self.root)
            return
        mid = sel[0]
        lbl = self.ord_var.get()
        ord_k = next((o for o in ORDERS if self._t("ord_" + o) == lbl), "idle")
        for m in self.engine.crew:
            if m["id"] == mid:
                m["order"] = ord_k
        self._refresh_crew()

    def _set_crew_dist(self) -> None:
        sel = self.crew_tree.selection()
        if not sel:
            messagebox.showwarning("SAKS Syndicate", self._t("err_sel"), parent=self.root)
            return
        mid = sel[0]
        lbl = self.cdist_var.get()
        did = next((d["id"] for d in DISTRICTS if self._t("d_" + d["id"]) == lbl), "downtown")
        for m in self.engine.crew:
            if m["id"] == mid:
                m["district"] = did
        self._refresh_all()

    def _pay_bonus(self) -> None:
        sel = self.crew_tree.selection()
        if not sel:
            messagebox.showwarning("SAKS Syndicate", self._t("err_sel"), parent=self.root)
            return
        if self.engine.dirty_cash < 500.0:
            messagebox.showwarning("SAKS Syndicate", self._t("err_dirty"), parent=self.root)
            return
        mid = sel[0]
        self.engine.dirty_cash = round(self.engine.dirty_cash - 500.0, 2)
        for m in self.engine.crew:
            if m["id"] == mid:
                m["loyalty"] = min(100, m["loyalty"] + 15)
        self._refresh_all()

    def _pay_bail(self, mid: str, cost: float) -> None:
        if self.engine.clean_cash < cost:
            messagebox.showwarning("SAKS Syndicate", self._t("err_clean"), parent=self.root)
            return
        for m in list(self.engine.arrested):
            if m["id"] == mid:
                self.engine.clean_cash = round(self.engine.clean_cash - cost, 2)
                self.engine.arrested.remove(m)
                self.engine.crew.append(m)
                break
        self._refresh_all()

    def _hire(self, rk: str) -> None:
        cost = ROLES[rk]["hire"]
        if self.engine.clean_cash >= cost:
            self.engine.clean_cash = round(self.engine.clean_cash - cost, 2)
        elif self.engine.dirty_cash >= cost:
            self.engine.dirty_cash = round(self.engine.dirty_cash - cost, 2)
        else:
            messagebox.showwarning("SAKS Syndicate", self._t("err_dirty"), parent=self.root)
            return
        self.engine._add_member(rk, self.selected_dist, "idle")
        self._refresh_all()

    def _buy_front(self, fk: str) -> None:
        cost = FRONTS[fk]["cost"]
        if self.engine.clean_cash < cost:
            messagebox.showwarning("SAKS Syndicate", self._t("err_clean"), parent=self.root)
            return
        self.engine.clean_cash = round(self.engine.clean_cash - cost, 2)
        self.engine.fronts[fk] += 1
        self._refresh_all()

    def _exec_week(self) -> None:
        events = self.engine.execute_week()
        for ev, data in events:
            if ev == "busted":
                msg = self._t("busted").format(w=data["w"])
                self._add_log(msg)
                messagebox.showerror("SAKS Syndicate", msg, parent=self.root)
            elif ev == "police_raid":
                self._add_log(self._t(ev).format(dist=self._t("d_" + data["dist"]), blk=data.get("blk", "B1"), racket=self._t("r_" + data["racket"]), lost=data["lost"], heat=data["heat"]))
            elif ev in ("raid_win", "raid_fail", "heist_ok", "bank_heist_ok", "heist_fail", "hit_ok", "hit_fail", "bomb_ok", "ai_attack"):
                fmt_d = dict(data)
                if "dist" in fmt_d:
                    fmt_d["dist"] = self._t("d_" + fmt_d["dist"])
                self._add_log(self._t(ev).format(**fmt_d))
            elif ev in ("hit_witness", "mole"):
                self._add_log(self._t(ev).format(**data))
            elif ev == "week_summary":
                self._add_log(self._t("week_summary").format(**data))
        self._refresh_all()

    def _save_game(self) -> None:
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps(self.engine.to_dict(), indent=2), encoding="utf-8")
            messagebox.showinfo("SAKS Syndicate", self._t("saved_ok"), parent=self.root)
        except OSError as err:
            messagebox.showerror("SAKS Syndicate", str(err), parent=self.root)

    def _load_game(self) -> None:
        if not SAVE_FILE.is_file():
            messagebox.showwarning("SAKS Syndicate", self._t("no_save"), parent=self.root)
            return
        try:
            self.engine.from_dict(json.loads(SAVE_FILE.read_text(encoding="utf-8")))
            self._add_log(self._t("loaded_ok"))
            self._refresh_all()
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as err:
            messagebox.showerror("SAKS Syndicate", str(err), parent=self.root)

    def _new_game(self) -> None:
        lbl = self.diff_var.get()
        key = next((k for k in ("normal", "hard", "hardcore") if self._t("diff_" + k) == lbl), "normal")
        self.engine.new_game(key)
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
    _lang = _detect_initial_lang()
    _app_root = tk.Tk()
    _app_root.withdraw()
    if not messagebox.askyesno(TEXTS[_lang]["age_title"], TEXTS[_lang]["age_msg"]):
        _app_root.destroy()
        sys.exit(0)
    _app_root.deiconify()
    SaksSyndicateApp(_app_root, lang=_lang)
    _app_root.mainloop()