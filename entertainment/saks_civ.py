#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki: SAKS Civilization — rozbudowana gra 4X
Entertainment Module: SAKS Civilization — Expanded 4X Game (PL / EN)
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
SAVE_FILE = SAVE_DIR / "saks_civ_save.json"

TILE_SIZE = 40

MAP_PRESETS = {
    "small": {"cols": 16, "rows": 12, "ai": 1, "barbs": 3, "ruins": 4},
    "medium": {"cols": 24, "rows": 18, "ai": 2, "barbs": 6, "ruins": 8},
    "large": {"cols": 36, "rows": 26, "ai": 3, "barbs": 10, "ruins": 14},
    "huge": {"cols": 54, "rows": 38, "ai": 4, "barbs": 18, "ruins": 24},
}

TECH_TREE = {
    "agriculture": {"cost": 20, "req": []},
    "hunting": {"cost": 24, "req": []},
    "bronze": {"cost": 35, "req": ["hunting"]},
    "writing": {"cost": 45, "req": ["agriculture"]},
    "archery": {"cost": 55, "req": ["hunting"]},
    "horseback": {"cost": 70, "req": ["agriculture", "hunting"]},
    "masonry": {"cost": 65, "req": ["bronze"]},
    "mathematics": {"cost": 85, "req": ["writing", "masonry"]},
    "iron": {"cost": 105, "req": ["bronze"]},
    "engineering": {"cost": 125, "req": ["mathematics", "iron"]},
    "feudalism": {"cost": 140, "req": ["horseback", "iron"]},
    "navigation": {"cost": 150, "req": ["mathematics"]},
    "gunpowder": {"cost": 190, "req": ["engineering", "feudalism"]},
    "printing": {"cost": 210, "req": ["writing", "engineering"]},
    "banking": {"cost": 230, "req": ["feudalism", "printing"]},
    "industry": {"cost": 280, "req": ["gunpowder", "banking"]},
}
TECH_ORDER = list(TECH_TREE.keys())

UNIT_DEFS = {
    "settler": {"move": 2, "str": 0, "hp": 12, "cost": 35, "gold": 95, "req": None, "icon": "S"},
    "worker": {"move": 2, "str": 0, "hp": 10, "cost": 22, "gold": 60, "req": None, "icon": "R"},
    "scout": {"move": 3, "str": 2, "hp": 14, "cost": 18, "gold": 45, "req": None, "icon": "Z"},
    "warrior": {"move": 2, "str": 4, "hp": 20, "cost": 25, "gold": 65, "req": None, "icon": "W"},
    "archer": {"move": 2, "str": 5, "hp": 16, "cost": 32, "gold": 80, "req": "archery", "icon": "A"},
    "horseman": {"move": 4, "str": 6, "hp": 22, "cost": 42, "gold": 105, "req": "horseback", "icon": "H"},
    "swordsman": {"move": 2, "str": 8, "hp": 26, "cost": 48, "gold": 120, "req": "iron", "icon": "M"},
    "catapult": {"move": 1, "str": 10, "hp": 20, "cost": 62, "gold": 155, "req": "engineering", "icon": "C"},
    "knight": {"move": 3, "str": 11, "hp": 30, "cost": 75, "gold": 185, "req": "feudalism", "icon": "K"},
    "musketeer": {"move": 2, "str": 14, "hp": 32, "cost": 90, "gold": 220, "req": "gunpowder", "icon": "G"},
}

BUILDING_DEFS = {
    "granary": {"cost": 26, "gold": 65, "req": None},
    "market": {"cost": 32, "gold": 85, "req": "agriculture"},
    "barracks": {"cost": 34, "gold": 90, "req": "bronze"},
    "library": {"cost": 40, "gold": 100, "req": "writing"},
    "walls": {"cost": 45, "gold": 110, "req": "masonry"},
    "forge": {"cost": 55, "gold": 135, "req": "iron"},
    "university": {"cost": 80, "gold": 195, "req": "printing"},
    "bank": {"cost": 95, "gold": 230, "req": "banking"},
}

TERRAIN_COLORS = {
    "water": "#1e4e8c",
    "plains": "#84cc16",
    "forest": "#2f855a",
    "hills": "#a8a29e",
    "mountain": "#57534e",
    "desert": "#eab308",
    "gold": "#facc15",
    "iron": "#94a3b8",
}

FACTION_COLORS = {
    "player": "#2563eb",
    "ai1": "#dc2626",
    "ai2": "#9333ea",
    "ai3": "#ea580c",
    "ai4": "#0d9488",
    "barb": "#7c2d12",
}

TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — SAKS Civilization (Strategia 4X)",
        "banner_title": "SAKS CIVILIZATION",
        "banner_sub": "Epicka strategia turowa 4X — eksploracja, rozbudowa, dyplomacja i podbój",
        "turn": "Tura",
        "gold": "Złoto",
        "sci": "Nauka",
        "tech": "Badania",
        "cities_lbl": "Miasta",
        "all_techs": "Wszystkie technologie!",
        "next_turn": "Następna tura",
        "choose_tech": "Technologia",
        "diplomacy": "Dyplomacja",
        "save": "Zapisz",
        "load": "Wczytaj",
        "new_game": "Nowa gra",
        "map_size": "Mapa",
        "size_small": "Mała (16×12)",
        "size_medium": "Średnia (24×18)",
        "size_large": "Duża (36×26)",
        "size_huge": "Ogromna (54×38)",
        "close": "Zamknij",
        "selected": "Wybrany obiekt",
        "nothing": "Kliknij jednostkę lub miasto. Przeciągaj mapę PPM.",
        "minimap": "Minimapa (kliknij, aby przejść)",
        "terrain_lbl": "Teren",
        "water": "Woda (nieprzekraczalna)",
        "plains": "Równiny (+2 Żyw, +1 Prod, +1 Zł)",
        "forest": "Las (+1 Żyw, +2 Prod, +1 Obr)",
        "hills": "Wzgórza (+2 Prod, +2 Obr)",
        "mountain": "Góry (nieprzekraczalne)",
        "desert": "Pustynia (+1 Zł)",
        "gold_t": "Złoże złota (+1 Prod, +4 Zł)",
        "iron_t": "Złoże żelaza (+3 Prod, +1 Zł)",
        "ruins_here": "Starożytne ruiny! Wejdź jednostką.",
        "imp_farm": "Farma (+2 Żyw)",
        "imp_mine": "Kopalnia (+2 Prod)",
        "imp_lumber": "Tartak (+2 Prod, +1 Zł)",
        "unit_settler": "Osadnik",
        "unit_worker": "Robotnik",
        "unit_scout": "Zwiadowca",
        "unit_warrior": "Wojownik",
        "unit_archer": "Łucznik",
        "unit_horseman": "Jeździec",
        "unit_swordsman": "Miecznik",
        "unit_catapult": "Katapulta",
        "unit_knight": "Rycerz",
        "unit_musketeer": "Muszkieter",
        "bld_granary": "Spichlerz (+2 Żyw/t)",
        "bld_market": "Targowisko (+3 Zł/t)",
        "bld_barracks": "Koszary (+15 XP start)",
        "bld_library": "Biblioteka (+3 Nauki/t)",
        "bld_walls": "Mury (+5 Obrony)",
        "bld_forge": "Kuźnia (+3 Prod/t)",
        "bld_university": "Uniwersytet (+6 Nauki/t)",
        "bld_bank": "Bank (+6 Zł/t)",
        "tech_agriculture": "Rolnictwo",
        "tech_hunting": "Myślistwo",
        "tech_bronze": "Obróbka brązu",
        "tech_writing": "Pismo",
        "tech_archery": "Łucznictwo",
        "tech_horseback": "Jazda konna",
        "tech_masonry": "Budownictwo",
        "tech_mathematics": "Matematyka",
        "tech_iron": "Żelazo",
        "tech_engineering": "Inżynieria",
        "tech_feudalism": "Feudalizm",
        "tech_navigation": "Nawigacja",
        "tech_gunpowder": "Proch strzelniczy",
        "tech_printing": "Druk",
        "tech_banking": "Bankowość",
        "tech_industry": "Przemysł",
        "btn_found": "Załóż miasto",
        "btn_improve": "Ulepsz pole (Farma/Kopalnia)",
        "btn_heal": "Odpoczynek (+HP)",
        "btn_skip": "Pomiń ruch",
        "city_title": "Miasto",
        "pop": "Pop",
        "hp": "HP",
        "prod": "Produkcja",
        "buy_gold": "Kup za złoto",
        "set_prod": "Ustaw produkcję",
        "log_title": "Dziennik wydarzeń",
        "owner_player": "Gracz",
        "owner_ai1": "Czerwone Imperium",
        "owner_ai2": "Fioletowe Księstwo",
        "owner_ai3": "Pomarańczowa Horda",
        "owner_ai4": "Morski Związek",
        "owner_barb": "Barbarzyńcy",
        "war": "WOJNA",
        "peace": "POKÓJ",
        "toggle_war": "Wypowiedz wojnę / Zawrzyj pokój",
        "trade_gift": "Wyślij dar (30 Zł -> Pokój)",
        "saved_ok": "Zapisano stan gry.",
        "loaded_ok": "Wczytano zapis gry.",
        "no_save": "Brak zapisanego stanu gry.",
        "err_found": "Nie można założyć miasta tutaj (zbyt blisko innego miasta lub woda/góry).",
        "err_improve": "Nie można ulepszyć tego pola.",
        "err_gold": "Za mało złota!",
        "victory_dom": "ZWYCIĘSTWO MILITARNE! Pokonałeś wszystkich rywali w turze {t}.",
        "victory_sci": "ZWYCIĘSTWO NAUKOWE! Opracowałeś wszystkie 16 technologii w turze {t}.",
        "defeat": "PORAŻKA! Twoje ostatnie miasto upadło w turze {t}.",
        "log_welcome": "Nowa gra ({cols}×{rows})! Załóż miasto Osadnikiem i zbadaj ruiny.",
        "log_founded": "Założono miasto: {name}.",
        "log_improved": "Ulepszono pole: {imp}.",
        "log_tech": "Opracowano technologię: {name}!",
        "log_ruins_gold": "Ruiny: znaleziono skarb (+{val} Złota)!",
        "log_ruins_sci": "Ruiny: starożytne zwoje (+{val} Nauki)!",
        "log_ruins_unit": "Ruiny: dołączył Zwiadowca!",
        "log_ruins_map": "Ruiny: odkryto okoliczne tereny!",
        "log_combat": "{att} ({d1}) vs {dfn} ({d2}) -> {res}.",
        "log_win": "wróg pokonany",
        "log_lose": "jednostka utracona",
        "log_draw": "starcie trwa",
        "log_lvl": "Awans! {unit} osiąga poziom {lvl}!",
        "log_city_hit": "{att} atakuje {city} (HP: {hp}).",
        "log_city_cap": "Zdobyto miasto {city}!",
        "log_event_harvest": "Wydarzenie: Złote żniwa! (+25 Złota)",
        "log_event_barbs": "Wydarzenie: Barbarzyńcy gromadzą się na pograniczu!",
        "log_event_eureka": "Wydarzenie: Eureka naukowa! (+20 Nauki)",
        "city_names": ["Kraków", "Gniezno", "Poznań", "Gdańsk", "Wrocław", "Toruń", "Lublin", "Sandomierz", "Płock", "Szczecin"],
        "ai_names": ["Żelazna Twierdza", "Szczyt Północy", "Kamienna Brama", "Czarny Gród", "Złota Cytadela", "Mroźny Bastion", "Czerwony Port", "Srebrny Szczyt"],
    },
    "en": {
        "win_title": "SAKS Beta — SAKS Civilization (4X Strategy)",
        "banner_title": "SAKS CIVILIZATION",
        "banner_sub": "Epic 4X turn-based strategy — explore, expand, diplomacy & conquest",
        "turn": "Turn",
        "gold": "Gold",
        "sci": "Science",
        "tech": "Research",
        "cities_lbl": "Cities",
        "all_techs": "All technologies!",
        "next_turn": "Next Turn",
        "choose_tech": "Tech Tree",
        "diplomacy": "Diplomacy",
        "save": "Save",
        "load": "Load",
        "new_game": "New Game",
        "map_size": "Map",
        "size_small": "Small (16×12)",
        "size_medium": "Medium (24×18)",
        "size_large": "Large (36×26)",
        "size_huge": "Huge (54×38)",
        "close": "Close",
        "selected": "Selected Object",
        "nothing": "Click a unit or city. Drag map with Right Mouse.",
        "minimap": "Minimap (click to jump)",
        "terrain_lbl": "Terrain",
        "water": "Water (impassable)",
        "plains": "Plains (+2 Food, +1 Prod, +1 Gold)",
        "forest": "Forest (+1 Food, +2 Prod, +1 Def)",
        "hills": "Hills (+2 Prod, +2 Def)",
        "mountain": "Mountains (impassable)",
        "desert": "Desert (+1 Gold)",
        "gold_t": "Gold Vein (+1 Prod, +4 Gold)",
        "iron_t": "Iron Ore (+3 Prod, +1 Gold)",
        "ruins_here": "Ancient Ruins! Move a unit here.",
        "imp_farm": "Farm (+2 Food)",
        "imp_mine": "Mine (+2 Prod)",
        "imp_lumber": "Lumber Mill (+2 Prod, +1 Gold)",
        "unit_settler": "Settler",
        "unit_worker": "Worker",
        "unit_scout": "Scout",
        "unit_warrior": "Warrior",
        "unit_archer": "Archer",
        "unit_horseman": "Horseman",
        "unit_swordsman": "Swordsman",
        "unit_catapult": "Catapult",
        "unit_knight": "Knight",
        "unit_musketeer": "Musketeer",
        "bld_granary": "Granary (+2 Food/t)",
        "bld_market": "Market (+3 Gold/t)",
        "bld_barracks": "Barracks (+15 start XP)",
        "bld_library": "Library (+3 Sci/t)",
        "bld_walls": "Walls (+5 City Def)",
        "bld_forge": "Forge (+3 Prod/t)",
        "bld_university": "University (+6 Sci/t)",
        "bld_bank": "Bank (+6 Gold/t)",
        "tech_agriculture": "Agriculture",
        "tech_hunting": "Hunting",
        "tech_bronze": "Bronze Working",
        "tech_writing": "Writing",
        "tech_archery": "Archery",
        "tech_horseback": "Horseback Riding",
        "tech_masonry": "Masonry",
        "tech_mathematics": "Mathematics",
        "tech_iron": "Iron Working",
        "tech_engineering": "Engineering",
        "tech_feudalism": "Feudalism",
        "tech_navigation": "Navigation",
        "tech_gunpowder": "Gunpowder",
        "tech_printing": "Printing Press",
        "tech_banking": "Banking",
        "tech_industry": "Industrialization",
        "btn_found": "Found City",
        "btn_improve": "Improve Tile (Farm/Mine)",
        "btn_heal": "Rest (+HP)",
        "btn_skip": "Skip Turn",
        "city_title": "City",
        "pop": "Pop",
        "hp": "HP",
        "prod": "Production",
        "buy_gold": "Buy with Gold",
        "set_prod": "Set Production",
        "log_title": "Event Log",
        "owner_player": "Player",
        "owner_ai1": "Crimson Empire",
        "owner_ai2": "Violet Duchy",
        "owner_ai3": "Amber Horde",
        "owner_ai4": "Teal League",
        "owner_barb": "Barbarians",
        "war": "WAR",
        "peace": "PEACE",
        "toggle_war": "Declare War / Make Peace",
        "trade_gift": "Send Gift (30 Gold -> Peace)",
        "saved_ok": "Game saved.",
        "loaded_ok": "Game loaded.",
        "no_save": "No saved game found.",
        "err_found": "Cannot found city here (too close to another city or water/mountain).",
        "err_improve": "Cannot improve this tile.",
        "err_gold": "Not enough gold!",
        "victory_dom": "DOMINATION VICTORY! All rivals defeated on turn {t}.",
        "victory_sci": "SCIENCE VICTORY! All 16 technologies researched on turn {t}.",
        "defeat": "DEFEAT! Your last city fell on turn {t}.",
        "log_welcome": "New game ({cols}×{rows})! Found a city and explore ruins.",
        "log_founded": "Founded city: {name}.",
        "log_improved": "Built improvement: {imp}.",
        "log_tech": "Researched: {name}!",
        "log_ruins_gold": "Ruins: treasure found (+{val} Gold)!",
        "log_ruins_sci": "Ruins: ancient scrolls (+{val} Science)!",
        "log_ruins_unit": "Ruins: a Scout joined you!",
        "log_ruins_map": "Ruins: surrounding map revealed!",
        "log_combat": "{att} ({d1}) vs {dfn} ({d2}) -> {res}.",
        "log_win": "enemy defeated",
        "log_lose": "unit lost",
        "log_draw": "skirmish continues",
        "log_lvl": "Promotion! {unit} reached level {lvl}!",
        "log_city_hit": "{att} attacks {city} (HP: {hp}).",
        "log_city_cap": "Captured {city}!",
        "log_event_harvest": "Event: Golden Harvest! (+25 Gold)",
        "log_event_barbs": "Event: Barbarians spotted in the wilds!",
        "log_event_eureka": "Event: Scientific Eureka! (+20 Science)",
        "city_names": ["New Haven", "Oakridge", "Riverwatch", "Sunhold", "Highpeak", "Silverport", "Ironbay", "Westguard", "Eastvale", "Starfall"],
        "ai_names": ["Ironhold", "Northspire", "Stonegate", "Darkfort", "Goldkeep", "Frosthold", "Redport", "Silverpeak"],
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
    w = min(width, max(820, sw - 60))
    h = min(height, max(600, sh - 80))
    px = max(0, (sw // 2) - (w // 2))
    py = max(0, (sh // 2) - (h // 2))
    win.geometry(f"{w}x{h}+{px}+{py}")


class CivEngine:
    """Rozbudowany silnik gry turowej 4X SAKS Civilization."""

    def __init__(self, size_key: str = "large") -> None:
        self.size_key = size_key if size_key in MAP_PRESETS else "large"
        self.cols = MAP_PRESETS[self.size_key]["cols"]
        self.rows = MAP_PRESETS[self.size_key]["rows"]
        self.turn = 1
        self.game_over: str | None = None
        self.grid: list[list[str]] = []
        self.improvements: dict[str, str] = {}
        self.ruins: set[tuple[int, int]] = set()
        self.revealed: set[tuple[int, int]] = set()
        self.units: list[dict] = []
        self.cities: list[dict] = []
        self.next_id = 1
        self.players: dict[str, dict] = {}
        self.wars: set[tuple[str, str]] = set()
        self.new_game(self.size_key)

    def _uid(self) -> int:
        val = self.next_id
        self.next_id += 1
        return val

    def _war_pair(self, a: str, b: str) -> tuple[str, str]:
        return (a, b) if a < b else (b, a)

    def is_at_war(self, a: str, b: str) -> bool:
        if a == b:
            return False
        if a == "barb" or b == "barb":
            return True
        return self._war_pair(a, b) in self.wars

    def set_war(self, a: str, b: str, state: bool) -> None:
        if a == b or "barb" in (a, b):
            return
        pair = self._war_pair(a, b)
        if state:
            self.wars.add(pair)
        else:
            self.wars.discard(pair)

    def available_techs(self, owner: str) -> list[str]:
        done = set(self.players[owner]["techs"])
        return [t for t in TECH_ORDER if t not in done and all(r in done for r in TECH_TREE[t]["req"])]

    def new_game(self, size_key: str | None = None) -> None:
        if size_key and size_key in MAP_PRESETS:
            self.size_key = size_key
        preset = MAP_PRESETS[self.size_key]
        self.cols = preset["cols"]
        self.rows = preset["rows"]
        self.turn = 1
        self.game_over = None
        self.units.clear()
        self.cities.clear()
        self.revealed.clear()
        self.improvements.clear()
        self.ruins.clear()
        self.wars.clear()
        self.next_id = 1

        self.grid = []
        for y in range(self.rows):
            row: list[str] = []
            for x in range(self.cols):
                r = random.random()
                if r < 0.14:
                    row.append("water")
                elif r < 0.50:
                    row.append("plains")
                elif r < 0.72:
                    row.append("forest")
                elif r < 0.84:
                    row.append("hills")
                elif r < 0.90:
                    row.append("desert")
                elif r < 0.94:
                    row.append("mountain")
                elif r < 0.97:
                    row.append("iron")
                else:
                    row.append("gold")
            self.grid.append(row)

        for x in range(self.cols):
            if self.grid[self.rows // 2][x] in ("water", "mountain"):
                self.grid[self.rows // 2][x] = "plains"
        for y in range(self.rows):
            if self.grid[y][self.cols // 2] in ("water", "mountain"):
                self.grid[y][self.cols // 2] = "plains"

        px, py = 2, self.rows - 3
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if 0 <= px + dx < self.cols and 0 <= py + dy < self.rows:
                    if self.grid[py + dy][px + dx] in ("water", "mountain"):
                        self.grid[py + dy][px + dx] = "plains"

        self.players = {
            "player": {"gold": 80, "sci_prog": 0, "techs": [], "current_tech": "agriculture"}
        }
        self.spawn_unit("player", "settler", px, py)
        self.spawn_unit("player", "warrior", px + 1, py)
        self.spawn_unit("player", "scout", px, py - 1)

        ai_spawns = [
            (self.cols - 3, 2),
            (self.cols - 3, self.rows - 3),
            (2, 2),
            (self.cols // 2, 2),
        ]
        for idx in range(preset["ai"]):
            ai_id = f"ai{idx + 1}"
            self.players[ai_id] = {"gold": 70, "sci_prog": 0, "techs": [], "current_tech": "agriculture"}
            ax, ay = ai_spawns[idx]
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    if 0 <= ax + dx < self.cols and 0 <= ay + dy < self.rows:
                        if self.grid[ay + dy][ax + dx] in ("water", "mountain"):
                            self.grid[ay + dy][ax + dx] = "plains"
            self.cities.append({
                "id": self._uid(),
                "owner": ai_id,
                "name_idx": idx * 2,
                "x": ax,
                "y": ay,
                "pop": 2,
                "food": 0,
                "hp": 26,
                "max_hp": 26,
                "buildings": [],
                "producing": "warrior",
                "prod_prog": 0,
            })
            self.spawn_unit(ai_id, "warrior", max(0, ax - 1), ay)
            self.spawn_unit(ai_id, "scout", ax, min(self.rows - 1, ay + 1))

        for _ in range(preset["ruins"]):
            rx, ry = random.randint(0, self.cols - 1), random.randint(0, self.rows - 1)
            if self.grid[ry][rx] not in ("water", "mountain") and not self.city_at(rx, ry) and not self.unit_at(rx, ry):
                self.ruins.add((rx, ry))

        for _ in range(preset["barbs"]):
            bx, by = random.randint(2, self.cols - 3), random.randint(2, self.rows - 3)
            if self.grid[by][bx] not in ("water", "mountain") and not self.city_at(bx, by) and not self.unit_at(bx, by):
                if abs(bx - px) + abs(by - py) > 4:
                    self.spawn_unit("barb", "warrior", bx, by)

        self.update_vision()

    def spawn_unit(self, owner: str, kind: str, x: int, y: int, xp: int = 0) -> dict:
        udef = UNIT_DEFS[kind]
        unit = {
            "id": self._uid(),
            "owner": owner,
            "kind": kind,
            "x": x,
            "y": y,
            "hp": udef["hp"],
            "max_hp": udef["hp"],
            "moves": udef["move"],
            "xp": xp,
            "lvl": 1 + xp // 15,
        }
        self.units.append(unit)
        return unit

    def update_vision(self) -> None:
        for c in self.cities:
            if c["owner"] == "player":
                self._reveal_around(c["x"], c["y"], 3)
        for u in self.units:
            if u["owner"] == "player":
                rad = 4 if u["kind"] == "scout" else 2
                self._reveal_around(u["x"], u["y"], rad)

    def _reveal_around(self, cx: int, cy: int, rad: int) -> None:
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.cols and 0 <= ny < self.rows:
                    self.revealed.add((nx, ny))

    def unit_at(self, x: int, y: int, owner: str | None = None) -> dict | None:
        for u in self.units:
            if u["x"] == x and u["y"] == y and (owner is None or u["owner"] == owner):
                return u
        return None

    def city_at(self, x: int, y: int) -> dict | None:
        for c in self.cities:
            if c["x"] == x and c["y"] == y:
                return c
        return None

    def tile_yields(self, x: int, y: int) -> tuple[int, int, int]:
        t = self.grid[y][x]
        f, p, g = 0, 0, 0
        if t == "plains":
            f, p, g = 2, 1, 1
        elif t == "forest":
            f, p, g = 1, 2, 0
        elif t == "hills":
            f, p, g = 0, 2, 0
        elif t == "desert":
            f, p, g = 0, 0, 1
        elif t == "gold":
            f, p, g = 0, 1, 4
        elif t == "iron":
            f, p, g = 0, 3, 1
        imp = self.improvements.get(f"{x},{y}")
        if imp == "farm":
            f += 2
        elif imp == "mine":
            p += 2
        elif imp == "lumber":
            p += 2
            g += 1
        return f, p, g

    def city_yields(self, city: dict) -> tuple[int, int, int, int]:
        owner = city["owner"]
        techs = self.players[owner]["techs"] if owner in self.players else []
        food, prod, gold = self.tile_yields(city["x"], city["y"])
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = city["x"] + dx, city["y"] + dy
            if f"{nx},{ny}" in self.improvements:
                if_, ip, ig = self.tile_yields(nx, ny)
                food += if_ // 2
                prod += ip // 2
                gold += ig // 2

        food += 1 + (1 if "agriculture" in techs else 0) + (2 if "granary" in city["buildings"] else 0)
        prod += 1 + city["pop"] + (3 if "forge" in city["buildings"] else 0) + (2 if "industry" in techs else 0)
        gold += 1 + city["pop"] + (3 if "market" in city["buildings"] else 0) + (6 if "bank" in city["buildings"] else 0)
        sci = 2 + city["pop"] + (3 if "library" in city["buildings"] else 0) + (6 if "university" in city["buildings"] else 0)
        return food, prod, gold, sci

    def can_found_city(self, x: int, y: int) -> bool:
        if self.grid[y][x] in ("water", "mountain"):
            return False
        for c in self.cities:
            if abs(c["x"] - x) <= 2 and abs(c["y"] - y) <= 2:
                return False
        return True

    def found_city(self, unit: dict, lang_names: list[str]) -> str | None:
        if unit["kind"] != "settler" or not self.can_found_city(unit["x"], unit["y"]):
            return None
        used = {c["name_idx"] for c in self.cities if c["owner"] == unit["owner"]}
        name_idx = next((i for i in range(len(lang_names)) if i not in used), len(self.cities) % len(lang_names))
        self.cities.append({
            "id": self._uid(),
            "owner": unit["owner"],
            "name_idx": name_idx,
            "x": unit["x"],
            "y": unit["y"],
            "pop": 1,
            "food": 0,
            "hp": 22,
            "max_hp": 22,
            "buildings": [],
            "producing": "warrior",
            "prod_prog": 0,
        })
        self.units = [u for u in self.units if u["id"] != unit["id"]]
        self.update_vision()
        return lang_names[name_idx]

    def improve_tile(self, unit: dict) -> str | None:
        if unit["kind"] != "worker" or unit["moves"] <= 0:
            return None
        key = f"{unit['x']},{unit['y']}"
        if key in self.improvements:
            return None
        t = self.grid[unit["y"]][unit["x"]]
        if t == "plains":
            imp = "farm"
        elif t in ("hills", "gold", "iron"):
            imp = "mine"
        elif t == "forest":
            imp = "lumber"
        else:
            return None
        self.improvements[key] = imp
        unit["moves"] = 0
        return imp

    def unit_strength(self, unit: dict, defend_tile: str | None = None) -> int:
        base = UNIT_DEFS[unit["kind"]]["str"] + (unit["lvl"] - 1)
        if unit["owner"] in self.players and "bronze" in self.players[unit["owner"]]["techs"]:
            base += 1
        if defend_tile == "forest":
            base += 1
        elif defend_tile == "hills":
            base += 2
        return base

    def _grant_xp(self, unit: dict, amount: int) -> int | None:
        unit["xp"] += amount
        new_lvl = 1 + unit["xp"] // 15
        if new_lvl > unit["lvl"]:
            unit["lvl"] = new_lvl
            unit["max_hp"] += 3
            unit["hp"] = min(unit["max_hp"], unit["hp"] + 5)
            return new_lvl
        return None

    def move_or_attack(self, unit: dict, tx: int, ty: int) -> tuple[str, dict]:
        if unit["moves"] <= 0 or not (0 <= tx < self.cols and 0 <= ty < self.rows):
            return "none", {}
        if abs(tx - unit["x"]) + abs(ty - unit["y"]) != 1:
            return "none", {}
        tile = self.grid[ty][tx]
        can_sail = unit["owner"] in self.players and "navigation" in self.players[unit["owner"]]["techs"]
        if tile == "mountain" or (tile == "water" and not can_sail):
            return "none", {}

        enemy_unit = self.unit_at(tx, ty)
        if enemy_unit:
            if enemy_unit["owner"] == unit["owner"] or UNIT_DEFS[unit["kind"]]["str"] <= 0:
                return "none", {}
            if not self.is_at_war(unit["owner"], enemy_unit["owner"]):
                self.set_war(unit["owner"], enemy_unit["owner"], True)

            att_str = self.unit_strength(unit) + random.randint(0, 2)
            def_str = self.unit_strength(enemy_unit, tile) + random.randint(0, 2)
            dmg_to_def = max(3, att_str * 2 - def_str // 2)
            dmg_to_att = max(1, def_str * 2 - att_str // 2) if UNIT_DEFS[enemy_unit["kind"]]["str"] > 0 else 0

            enemy_unit["hp"] -= dmg_to_def
            unit["moves"] = 0

            if enemy_unit["hp"] <= 0:
                self.units = [u for u in self.units if u["id"] != enemy_unit["id"]]
                unit["hp"] = max(1, unit["hp"] - dmg_to_att // 2)
                lvl_up = self._grant_xp(unit, 8)
                if not self.city_at(tx, ty):
                    unit["x"], unit["y"] = tx, ty
                self.update_vision()
                return "combat_win", {"att": unit["kind"], "dfn": enemy_unit["kind"], "d1": dmg_to_def, "d2": dmg_to_att // 2, "lvl": lvl_up}

            unit["hp"] -= dmg_to_att
            if unit["hp"] <= 0:
                self.units = [u for u in self.units if u["id"] != unit["id"]]
                self._grant_xp(enemy_unit, 6)
                return "combat_lose", {"att": unit["kind"], "dfn": enemy_unit["kind"], "d1": dmg_to_def, "d2": dmg_to_att}
            self._grant_xp(unit, 3)
            return "combat_draw", {"att": unit["kind"], "dfn": enemy_unit["kind"], "d1": dmg_to_def, "d2": dmg_to_att}

        enemy_city = self.city_at(tx, ty)
        if enemy_city and enemy_city["owner"] != unit["owner"]:
            if UNIT_DEFS[unit["kind"]]["str"] <= 0:
                return "none", {}
            if not self.is_at_war(unit["owner"], enemy_city["owner"]):
                self.set_war(unit["owner"], enemy_city["owner"], True)
            att_str = self.unit_strength(unit) + (4 if unit["kind"] == "catapult" else 0) + random.randint(1, 3)
            city_def = 4 + enemy_city["pop"] + (5 if "walls" in enemy_city["buildings"] else 0)
            dmg_city = max(4, att_str * 2 - city_def // 2)
            enemy_city["hp"] -= dmg_city
            unit["moves"] = 0
            if enemy_city["hp"] <= 0:
                enemy_city["owner"] = unit["owner"]
                enemy_city["hp"] = 14
                unit["x"], unit["y"] = tx, ty
                self._grant_xp(unit, 10)
                self.update_vision()
                self._check_victory()
                return "city_cap", {"city": enemy_city["name_idx"]}
            unit["hp"] -= max(2, city_def // 2)
            if unit["hp"] <= 0:
                self.units = [u for u in self.units if u["id"] != unit["id"]]
            return "city_hit", {"att": unit["kind"], "city": enemy_city["name_idx"], "hp": max(0, enemy_city["hp"])}

        unit["x"], unit["y"] = tx, ty
        unit["moves"] -= 1
        self.update_vision()

        if unit["owner"] == "player" and (tx, ty) in self.ruins:
            self.ruins.remove((tx, ty))
            roll = random.choice(["gold", "sci", "unit", "map"])
            if roll == "gold":
                val = random.randint(25, 45)
                self.players["player"]["gold"] += val
                return "ruins_gold", {"val": val}
            if roll == "sci":
                val = random.randint(15, 25)
                self.players["player"]["sci_prog"] += val
                return "ruins_sci", {"val": val}
            if roll == "unit":
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx, ny = tx + dx, ty + dy
                    if 0 <= nx < self.cols and 0 <= ny < self.rows and self.grid[ny][nx] not in ("water", "mountain") and not self.unit_at(nx, ny):
                        self.spawn_unit("player", "scout", nx, ny)
                        break
                self.update_vision()
                return "ruins_unit", {}
            self._reveal_around(tx, ty, 5)
            return "ruins_map", {}

        return "moved", {}

    def _check_victory(self) -> None:
        if self.game_over:
            return
        p_cities = [c for c in self.cities if c["owner"] == "player"]
        ai_cities = [c for c in self.cities if c["owner"].startswith("ai")]
        if len(ai_cities) == 0:
            self.game_over = "victory_dom"
        elif len(p_cities) == 0 and not any(u["owner"] == "player" and u["kind"] == "settler" for u in self.units):
            self.game_over = "defeat"
        elif len(self.players["player"]["techs"]) == len(TECH_ORDER):
            self.game_over = "victory_sci"

    def end_turn(self) -> list[tuple[str, dict]]:
        events: list[tuple[str, dict]] = []
        if self.game_over:
            return events

        for c in list(self.cities):
            owner = c["owner"]
            if owner not in self.players:
                continue
            food, prod, gold, sci = self.city_yields(c)
            self.players[owner]["gold"] += gold
            self.players[owner]["sci_prog"] += sci

            c["food"] += food
            need_food = 12 + c["pop"] * 6
            if c["food"] >= need_food:
                c["food"] -= need_food
                c["pop"] += 1
                c["max_hp"] = 20 + c["pop"] * 2
                c["hp"] = min(c["max_hp"], c["hp"] + 4)

            c["hp"] = min(c["max_hp"], c["hp"] + 2)
            c["prod_prog"] += prod
            item = c["producing"]
            cost = UNIT_DEFS[item]["cost"] if item in UNIT_DEFS else BUILDING_DEFS[item]["cost"]
            if c["prod_prog"] >= cost:
                c["prod_prog"] -= cost
                if item in UNIT_DEFS:
                    xp = 15 if "barracks" in c["buildings"] else 0
                    if not self.unit_at(c["x"], c["y"], owner):
                        self.spawn_unit(owner, item, c["x"], c["y"], xp=xp)
                    else:
                        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                            nx, ny = c["x"] + dx, c["y"] + dy
                            if 0 <= nx < self.cols and 0 <= ny < self.rows and self.grid[ny][nx] not in ("water", "mountain") and not self.unit_at(nx, ny):
                                self.spawn_unit(owner, item, nx, ny, xp=xp)
                                break
                elif item in BUILDING_DEFS and item not in c["buildings"]:
                    c["buildings"].append(item)
                    c["producing"] = "warrior"

        for owner, pdata in self.players.items():
            cur = pdata["current_tech"]
            if cur and cur not in pdata["techs"]:
                if pdata["sci_prog"] >= TECH_TREE[cur]["cost"]:
                    pdata["sci_prog"] -= TECH_TREE[cur]["cost"]
                    pdata["techs"].append(cur)
                    if owner == "player":
                        events.append(("tech", {"name": cur}))
                    avail = self.available_techs(owner)
                    pdata["current_tech"] = avail[0] if avail else None

        if self.turn % 7 == 0:
            ev = random.choice(["harvest", "eureka", "barbs"])
            if ev == "harvest":
                self.players["player"]["gold"] += 25
                events.append(("event_harvest", {}))
            elif ev == "eureka":
                self.players["player"]["sci_prog"] += 20
                events.append(("event_eureka", {}))
            else:
                for _ in range(2):
                    bx, by = random.randint(0, self.cols - 1), random.randint(0, self.rows - 1)
                    if (bx, by) not in self.revealed and self.grid[by][bx] not in ("water", "mountain") and not self.unit_at(bx, by):
                        self.spawn_unit("barb", "warrior", bx, by)
                        break
                events.append(("event_barbs", {}))

        self._run_ai_turn()

        for u in self.units:
            u["moves"] = UNIT_DEFS[u["kind"]]["move"]

        self.turn += 1
        self.update_vision()
        self._check_victory()
        return events

    def _run_ai_turn(self) -> None:
        p_cities = [c for c in self.cities if c["owner"] == "player"]
        for u in list(self.units):
            if u["owner"] == "player" or u["hp"] <= 0:
                continue
            target = None
            if u["owner"].startswith("ai"):
                if self.is_at_war(u["owner"], "player") and p_cities:
                    near_c = min(p_cities, key=lambda c: abs(c["x"] - u["x"]) + abs(c["y"] - u["y"]))
                    target = (near_c["x"], near_c["y"])
            elif u["owner"] == "barb":
                p_units = [x for x in self.units if x["owner"] == "player"]
                if p_units:
                    near = min(p_units, key=lambda pu: abs(pu["x"] - u["x"]) + abs(pu["y"] - u["y"]))
                    if abs(near["x"] - u["x"]) + abs(near["y"] - u["y"]) <= 5:
                        target = (near["x"], near["y"])

            if target:
                dx = 1 if target[0] > u["x"] else (-1 if target[0] < u["x"] else 0)
                dy = 1 if target[1] > u["y"] else (-1 if target[1] < u["y"] else 0)
                candidates = [(u["x"] + dx, u["y"]), (u["x"], u["y"] + dy)] if abs(target[0] - u["x"]) >= abs(target[1] - u["y"]) else [(u["x"], u["y"] + dy), (u["x"] + dx, u["y"])]
                for nx, ny in candidates:
                    if (nx, ny) != (u["x"], u["y"]) and 0 <= nx < self.cols and 0 <= ny < self.rows:
                        res, _ = self.move_or_attack(u, nx, ny)
                        if res != "none":
                            break
            else:
                dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
                random.shuffle(dirs)
                for dx, dy in dirs:
                    nx, ny = u["x"] + dx, u["y"] + dy
                    if 0 <= nx < self.cols and 0 <= ny < self.rows and not self.unit_at(nx, ny) and not self.city_at(nx, ny):
                        res, _ = self.move_or_attack(u, nx, ny)
                        if res != "none":
                            break

    def to_dict(self) -> dict:
        return {
            "size_key": self.size_key,
            "turn": self.turn,
            "game_over": self.game_over,
            "grid": self.grid,
            "improvements": self.improvements,
            "ruins": [list(r) for r in self.ruins],
            "revealed": [list(p) for p in self.revealed],
            "units": self.units,
            "cities": self.cities,
            "next_id": self.next_id,
            "players": self.players,
            "wars": [list(w) for w in self.wars],
        }

    def from_dict(self, data: dict) -> None:
        self.size_key = data.get("size_key", "large")
        self.cols = MAP_PRESETS[self.size_key]["cols"]
        self.rows = MAP_PRESETS[self.size_key]["rows"]
        self.turn = int(data["turn"])
        self.game_over = data.get("game_over")
        self.grid = data["grid"]
        self.improvements = data.get("improvements", {})
        self.ruins = {(int(r[0]), int(r[1])) for r in data.get("ruins", [])}
        self.revealed = {(int(p[0]), int(p[1])) for p in data["revealed"]}
        self.units = data["units"]
        self.cities = data["cities"]
        self.next_id = int(data["next_id"])
        self.players = data["players"]
        self.wars = {self._war_pair(w[0], w[1]) for w in data.get("wars", [])}


class SaksCivApp:
    """Interfejs graficzny Tkinter dla SAKS Civilization z przewijaną mapą i minimapą."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.engine = CivEngine("large")
        self.selected_unit_id: int | None = None
        self.selected_city_id: int | None = None
        self.logs: list[str] = []

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(920, 620)
        _fit_and_center(self.root, 1140, 720)

        self._build_ui()
        self._add_log(self._t("log_welcome").format(cols=self.engine.cols, rows=self.engine.rows))
        self._refresh_all()
        self._center_on_player()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=48, padx=14)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)

        tk.Label(banner, text=self._t("banner_title"), bg="#141e30", fg="#f8fafc", font=("TkDefaultFont", 12, "bold")).pack(side="left", pady=8)
        tk.Label(banner, text="  —  " + self._t("banner_sub"), bg="#141e30", fg="#cbd5e1", font=("TkDefaultFont", 8)).pack(side="left", pady=10)

        hud_bar = tk.Frame(self.root, bg="#1e2f4d", padx=14, pady=5)
        hud_bar.pack(side="top", fill="x")
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        self.hud_var = tk.StringVar(value="")
        tk.Label(
            hud_bar,
            textvariable=self.hud_var,
            bg="#1e2f4d",
            fg="#fde68a",
            font=("Consolas", 9, "bold"),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        bottom = tk.Frame(self.root, bg="#ebe5d8", padx=12, pady=6)
        bottom.pack(side="bottom", fill="x")

        tk.Button(bottom, text=self._t("next_turn"), bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 9, "bold"), padx=14, command=self._next_turn).pack(side="left")
        tk.Button(bottom, text=self._t("choose_tech"), bg="#4338ca", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=10, command=self._open_tech_dialog).pack(side="left", padx=(8, 4))
        tk.Button(bottom, text=self._t("diplomacy"), bg="#7c2d12", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=10, command=self._open_diplomacy_dialog).pack(side="left", padx=4)

        tk.Button(bottom, text=self._t("save"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._save_game).pack(side="left", padx=(10, 4))
        tk.Button(bottom, text=self._t("load"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._load_game).pack(side="left", padx=4)

        tk.Label(bottom, text=self._t("map_size") + ":", bg="#ebe5d8", fg="#141e30", font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(12, 4))
        self.size_var = tk.StringVar(value=self._t("size_" + self.engine.size_key))
        size_labels = [self._t("size_small"), self._t("size_medium"), self._t("size_large"), self._t("size_huge")]
        self.size_cb = ttk.Combobox(bottom, textvariable=self.size_var, values=size_labels, state="readonly", width=16)
        self.size_cb.pack(side="left", padx=2)
        tk.Button(bottom, text=self._t("new_game"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=8, command=self._new_game).pack(side="left", padx=4)

        tk.Button(bottom, text=self._t("close"), bg="#e7e0d2", fg="#141e30", font=("TkDefaultFont", 8, "bold"), padx=10, command=self.root.destroy).pack(side="right")
        tk.Button(bottom, text="EN" if self.lang == "pl" else "PL", bg="#e8eef7", fg="#1a4b8c", font=("Consolas", 8, "bold"), padx=8, command=self._toggle_lang).pack(side="right", padx=6)

        main = tk.Frame(self.root, bg="#f5f1e8", padx=10, pady=8)
        main.pack(fill="both", expand=True)

        map_wrap = tk.Frame(main, bg="#141e30", highlightbackground="#d6cfc2", highlightthickness=1)
        map_wrap.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(
            map_wrap,
            bg="#0f172a",
            highlightthickness=0,
            scrollregion=(0, 0, self.engine.cols * TILE_SIZE, self.engine.rows * TILE_SIZE),
        )
        hbar = tk.Scrollbar(map_wrap, orient="horizontal", command=self.canvas.xview)
        vbar = tk.Scrollbar(map_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)

        hbar.pack(side="bottom", fill="x")
        vbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.canvas.bind("<Button-1>", self._on_map_click)
        self.canvas.bind("<ButtonPress-3>", lambda e: self.canvas.scan_mark(e.x, e.y))
        self.canvas.bind("<B3-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))

        side = tk.Frame(main, bg="#f5f1e8", width=310, padx=10)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)

        mini_card = tk.Frame(side, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=8, pady=6)
        mini_card.pack(fill="x", pady=(0, 8))
        tk.Label(mini_card, text=self._t("minimap"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        self.minimap = tk.Canvas(mini_card, width=270, height=130, bg="#0f172a", highlightthickness=0)
        self.minimap.pack()
        self.minimap.bind("<Button-1>", self._on_minimap_click)

        sel_card = tk.Frame(side, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        sel_card.pack(fill="x", pady=(0, 8))
        tk.Label(sel_card, text=self._t("selected"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x")
        self.sel_info_var = tk.StringVar(value=self._t("nothing"))
        tk.Label(sel_card, textvariable=self.sel_info_var, bg="#fffdf9", fg="#334155", font=("Consolas", 8), justify="left", anchor="w", wraplength=270).pack(fill="x", pady=(4, 6))
        self.action_frame = tk.Frame(sel_card, bg="#fffdf9")
        self.action_frame.pack(fill="x")

        log_card = tk.Frame(side, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=10, pady=8)
        log_card.pack(fill="both", expand=True)
        tk.Label(log_card, text=self._t("log_title"), bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        self.log_box = tk.Text(log_card, height=8, bg="#f8fafc", fg="#1e293b", font=("Consolas", 8), wrap="word", state="disabled", highlightthickness=0)
        self.log_box.pack(fill="both", expand=True)

    def _center_on_player(self) -> None:
        target = next((c for c in self.engine.cities if c["owner"] == "player"), None)
        if not target:
            target = next((u for u in self.engine.units if u["owner"] == "player"), None)
        if not target:
            return
        fx = max(0.0, min(1.0, (target["x"] - 4) / max(1, self.engine.cols)))
        fy = max(0.0, min(1.0, (target["y"] - 4) / max(1, self.engine.rows)))
        self.canvas.xview_moveto(fx)
        self.canvas.yview_moveto(fy)

    def _add_log(self, msg: str) -> None:
        self.logs.insert(0, f"[{self.engine.turn}] {msg}")
        self.logs = self.logs[:40]
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert("1.0", "\n".join(self.logs))
        self.log_box.configure(state="disabled")

    def _refresh_all(self) -> None:
        self.canvas.configure(scrollregion=(0, 0, self.engine.cols * TILE_SIZE, self.engine.rows * TILE_SIZE))
        pdata = self.engine.players["player"]
        sci_rate = sum(self.engine.city_yields(c)[3] for c in self.engine.cities if c["owner"] == "player")
        p_cities = sum(1 for c in self.engine.cities if c["owner"] == "player")
        cur_t = pdata["current_tech"]
        if cur_t:
            t_txt = f"{self._t('tech_' + cur_t)} ({pdata['sci_prog']}/{TECH_TREE[cur_t]['cost']})"
        else:
            t_txt = self._t("all_techs")

        self.hud_var.set(
            f"{self._t('turn')}: {self.engine.turn}   |   "
            f"{self._t('cities_lbl')}: {p_cities}   |   "
            f"{self._t('gold')}: {pdata['gold']}   |   "
            f"{self._t('sci')}: +{sci_rate}   |   "
            f"{self._t('tech')}: {t_txt}"
        )
        self._draw_map()
        self._draw_minimap()
        self._render_selection_panel()

    def _draw_map(self) -> None:
        c = self.canvas
        c.delete("all")
        sel_u = next((u for u in self.engine.units if u["id"] == self.selected_unit_id), None)
        can_sail = "navigation" in self.engine.players["player"]["techs"]

        for y in range(self.engine.rows):
            for x in range(self.engine.cols):
                x0, y0 = x * TILE_SIZE, y * TILE_SIZE
                x1, y1 = x0 + TILE_SIZE, y0 + TILE_SIZE
                if (x, y) not in self.engine.revealed:
                    c.create_rectangle(x0, y0, x1, y1, fill="#1e293b", outline="#334155")
                    continue

                t = self.engine.grid[y][x]
                c.create_rectangle(x0, y0, x1, y1, fill=TERRAIN_COLORS[t], outline="#475569")
                if t == "forest":
                    c.create_text(x0 + 8, y0 + 8, text="♣", fill="#064e3b", font=("Consolas", 8, "bold"))
                elif t == "hills":
                    c.create_text(x0 + 9, y0 + 8, text="▲", fill="#44403c", font=("Consolas", 8, "bold"))
                elif t == "mountain":
                    c.create_text(x0 + TILE_SIZE // 2, y0 + TILE_SIZE // 2, text="▲▲", fill="#e7e5e4", font=("Consolas", 9, "bold"))
                elif t == "gold":
                    c.create_text(x0 + 9, y0 + 8, text="$", fill="#713f12", font=("Consolas", 8, "bold"))
                elif t == "iron":
                    c.create_text(x0 + 9, y0 + 8, text="⚒", fill="#1e293b", font=("Consolas", 8, "bold"))

                imp = self.engine.improvements.get(f"{x},{y}")
                if imp:
                    sym = "F" if imp == "farm" else ("M" if imp == "mine" else "L")
                    c.create_text(x1 - 8, y0 + 8, text=sym, fill="#14532d", font=("Consolas", 7, "bold"))

                if (x, y) in self.engine.ruins:
                    c.create_text(x0 + TILE_SIZE // 2, y0 + TILE_SIZE // 2, text="?", fill="#fef08a", font=("Consolas", 13, "bold"))

                if sel_u and sel_u["moves"] > 0 and abs(x - sel_u["x"]) + abs(y - sel_u["y"]) == 1:
                    if t != "mountain" and (t != "water" or can_sail):
                        c.create_rectangle(x0 + 2, y0 + 2, x1 - 2, y1 - 2, outline="#fde047", width=2)

        for city in self.engine.cities:
            if (city["x"], city["y"]) not in self.engine.revealed:
                continue
            x0, y0 = city["x"] * TILE_SIZE, city["y"] * TILE_SIZE
            col = FACTION_COLORS.get(city["owner"], "#b91c1c")
            c.create_rectangle(x0 + 4, y0 + 4, x0 + TILE_SIZE - 4, y0 + TILE_SIZE - 4, fill=col, outline="#ffffff", width=2)
            names = TEXTS[self.lang]["city_names"] if city["owner"] == "player" else TEXTS[self.lang]["ai_names"]
            cname = names[city["name_idx"] % len(names)]
            c.create_text(x0 + TILE_SIZE // 2, y0 + TILE_SIZE // 2 - 5, text=cname[:6], fill="#ffffff", font=("Consolas", 7, "bold"))
            c.create_text(x0 + TILE_SIZE // 2, y0 + TILE_SIZE // 2 + 7, text=f"P{city['pop']} ♥{city['hp']}", fill="#fde68a", font=("Consolas", 7))

        for u in self.engine.units:
            if (u["x"], u["y"]) not in self.engine.revealed:
                continue
            cx = u["x"] * TILE_SIZE + TILE_SIZE // 2
            cy = u["y"] * TILE_SIZE + TILE_SIZE // 2
            col = FACTION_COLORS.get(u["owner"], "#7c2d12")
            outline = "#fde047" if u["id"] == self.selected_unit_id else "#ffffff"
            c.create_oval(cx - 11, cy - 11, cx + 11, cy + 11, fill=col, outline=outline, width=2)
            c.create_text(cx, cy - 1, text=UNIT_DEFS[u["kind"]]["icon"], fill="#ffffff", font=("Consolas", 9, "bold"))
            c.create_text(cx, cy + 14, text=f"{u['hp']}", fill="#0f172a", font=("Consolas", 7, "bold"))

    def _draw_minimap(self) -> None:
        m = self.minimap
        m.delete("all")
        mw, mh = 270, 130
        cw = mw / self.engine.cols
        ch = mh / self.engine.rows
        for y in range(self.engine.rows):
            for x in range(self.engine.cols):
                if (x, y) not in self.engine.revealed:
                    continue
                col = TERRAIN_COLORS[self.engine.grid[y][x]]
                m.create_rectangle(x * cw, y * ch, (x + 1) * cw + 1, (y + 1) * ch + 1, fill=col, outline="")
        for city in self.engine.cities:
            if (city["x"], city["y"]) in self.engine.revealed:
                col = FACTION_COLORS.get(city["owner"], "#ffffff")
                m.create_rectangle(city["x"] * cw - 1, city["y"] * ch - 1, (city["x"] + 1) * cw + 2, (city["y"] + 1) * ch + 2, fill=col, outline="#ffffff")

    def _on_minimap_click(self, event: tk.Event) -> None:
        fx = max(0.0, min(1.0, (event.x / 270.0) - 0.15))
        fy = max(0.0, min(1.0, (event.y / 130.0) - 0.15))
        self.canvas.xview_moveto(fx)
        self.canvas.yview_moveto(fy)

    def _render_selection_panel(self) -> None:
        for w in self.action_frame.winfo_children():
            w.destroy()

        u = next((x for x in self.engine.units if x["id"] == self.selected_unit_id), None)
        city = next((x for x in self.engine.cities if x["id"] == self.selected_city_id), None)

        if u and u["owner"] == "player":
            u_name = self._t("unit_" + u["kind"])
            self.sel_info_var.set(f"{u_name} (Lv.{u['lvl']})\n{self._t('hp')}: {u['hp']}/{u['max_hp']}  |  MP: {u['moves']}  |  XP: {u['xp']}")
            if u["kind"] == "settler":
                tk.Button(self.action_frame, text=self._t("btn_found"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._action_found).pack(fill="x", pady=2)
            if u["kind"] == "worker":
                tk.Button(self.action_frame, text=self._t("btn_improve"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=self._action_improve).pack(fill="x", pady=2)
            tk.Button(self.action_frame, text=self._t("btn_heal"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=self._action_heal).pack(fill="x", pady=2)
            tk.Button(self.action_frame, text=self._t("btn_skip"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=self._action_skip).pack(fill="x", pady=2)
            return

        if city and city["owner"] == "player":
            names = TEXTS[self.lang]["city_names"]
            cname = names[city["name_idx"] % len(names)]
            food, prod, gold, sci = self.engine.city_yields(city)
            cur = city["producing"]
            cur_cost = UNIT_DEFS[cur]["cost"] if cur in UNIT_DEFS else BUILDING_DEFS[cur]["cost"]
            cur_lbl = self._t("unit_" + cur) if cur in UNIT_DEFS else self._t("bld_" + cur)
            self.sel_info_var.set(
                f"{self._t('city_title')}: {cname}  ({self._t('pop')}: {city['pop']})\n"
                f"{self._t('hp')}: {city['hp']}/{city['max_hp']}  |  +{food}F +{prod}P +{gold}G +{sci}S\n"
                f"{self._t('prod')}: {cur_lbl} ({city['prod_prog']}/{cur_cost})"
            )

            techs = self.engine.players["player"]["techs"]
            opts: list[str] = []
            for uk, udef in UNIT_DEFS.items():
                if udef["req"] is None or udef["req"] in techs:
                    opts.append(uk)
            for bk, bdef in BUILDING_DEFS.items():
                if bk not in city["buildings"] and (bdef["req"] is None or bdef["req"] in techs):
                    opts.append(bk)

            prod_var = tk.StringVar(value=cur)
            ttk.Combobox(self.action_frame, textvariable=prod_var, values=opts, state="readonly", width=22).pack(fill="x", pady=2)

            def apply_prod() -> None:
                city["producing"] = prod_var.get()
                city["prod_prog"] = 0
                self._refresh_all()

            def buy_now() -> None:
                item = prod_var.get()
                g_cost = UNIT_DEFS[item]["gold"] if item in UNIT_DEFS else BUILDING_DEFS[item]["gold"]
                if self.engine.players["player"]["gold"] < g_cost:
                    messagebox.showwarning("SAKS Civilization", f"{self._t('err_gold')} ({g_cost})", parent=self.root)
                    return
                self.engine.players["player"]["gold"] -= g_cost
                if item in UNIT_DEFS:
                    self.engine.spawn_unit("player", item, city["x"], city["y"])
                elif item not in city["buildings"]:
                    city["buildings"].append(item)
                self._refresh_all()

            tk.Button(self.action_frame, text=self._t("set_prod"), bg="#1a4b8c", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=apply_prod).pack(fill="x", pady=2)
            tk.Button(self.action_frame, text=self._t("buy_gold"), bg="#b45309", fg="#ffffff", font=("TkDefaultFont", 8, "bold"), command=buy_now).pack(fill="x", pady=2)
            return

        self.sel_info_var.set(self._t("nothing"))

    def _on_map_click(self, event: tk.Event) -> None:
        if self.engine.game_over:
            return
        cx = int(self.canvas.canvasx(event.x))
        cy = int(self.canvas.canvasy(event.y))
        tx, ty = cx // TILE_SIZE, cy // TILE_SIZE
        if not (0 <= tx < self.engine.cols and 0 <= ty < self.engine.rows):
            return

        sel_u = next((u for u in self.engine.units if u["id"] == self.selected_unit_id), None)
        if sel_u and sel_u["owner"] == "player" and sel_u["moves"] > 0 and abs(tx - sel_u["x"]) + abs(ty - sel_u["y"]) == 1:
            res, info = self.engine.move_or_attack(sel_u, tx, ty)
            if res != "none":
                self._handle_action_event(res, info)
                self._refresh_all()
                return

        u_here = self.engine.unit_at(tx, ty, "player")
        c_here = self.engine.city_at(tx, ty)
        if u_here:
            self.selected_unit_id = u_here["id"]
            self.selected_city_id = None
        elif c_here and c_here["owner"] == "player":
            self.selected_city_id = c_here["id"]
            self.selected_unit_id = None
        else:
            self.selected_unit_id = None
            self.selected_city_id = None
            if (tx, ty) in self.engine.revealed:
                t = self.engine.grid[ty][tx]
                t_key = "gold_t" if t == "gold" else ("iron_t" if t == "iron" else t)
                extra = ""
                if (tx, ty) in self.engine.ruins:
                    extra = "\n" + self._t("ruins_here")
                self.sel_info_var.set(f"{self._t('terrain_lbl')} ({tx},{ty}):\n{self._t(t_key)}{extra}")
                self._draw_map()
                return
        self._refresh_all()

    def _handle_action_event(self, res: str, info: dict) -> None:
        if res == "combat_win":
            self._add_log(self._t("log_combat").format(att=self._t("unit_" + info["att"]), dfn=self._t("unit_" + info["dfn"]), d1=info["d1"], d2=info["d2"], res=self._t("log_win")))
            if info.get("lvl"):
                self._add_log(self._t("log_lvl").format(unit=self._t("unit_" + info["att"]), lvl=info["lvl"]))
        elif res == "combat_lose":
            self._add_log(self._t("log_combat").format(att=self._t("unit_" + info["att"]), dfn=self._t("unit_" + info["dfn"]), d1=info["d1"], d2=info["d2"], res=self._t("log_lose")))
            self.selected_unit_id = None
        elif res == "combat_draw":
            self._add_log(self._t("log_combat").format(att=self._t("unit_" + info["att"]), dfn=self._t("unit_" + info["dfn"]), d1=info["d1"], d2=info["d2"], res=self._t("log_draw")))
        elif res == "city_hit":
            names = TEXTS[self.lang]["ai_names"]
            self._add_log(self._t("log_city_hit").format(att=self._t("unit_" + info["att"]), city=names[info["city"] % len(names)], hp=info["hp"]))
        elif res == "city_cap":
            names = TEXTS[self.lang]["ai_names"]
            self._add_log(self._t("log_city_cap").format(city=names[info["city"] % len(names)]))
        elif res.startswith("ruins_"):
            self._add_log(self._t("log_" + res).format(**info))
        self._check_game_over_popup()

    def _action_found(self) -> None:
        u = next((x for x in self.engine.units if x["id"] == self.selected_unit_id), None)
        if not u:
            return
        name = self.engine.found_city(u, TEXTS[self.lang]["city_names"])
        if not name:
            messagebox.showwarning("SAKS Civilization", self._t("err_found"), parent=self.root)
            return
        self.selected_unit_id = None
        self._add_log(self._t("log_founded").format(name=name))
        self._refresh_all()

    def _action_improve(self) -> None:
        u = next((x for x in self.engine.units if x["id"] == self.selected_unit_id), None)
        if not u:
            return
        imp = self.engine.improve_tile(u)
        if not imp:
            messagebox.showwarning("SAKS Civilization", self._t("err_improve"), parent=self.root)
            return
        self._add_log(self._t("log_improved").format(imp=self._t("imp_" + imp)))
        self._refresh_all()

    def _action_heal(self) -> None:
        u = next((x for x in self.engine.units if x["id"] == self.selected_unit_id), None)
        if u and u["moves"] > 0:
            u["hp"] = min(u["max_hp"], u["hp"] + 5)
            u["moves"] = 0
            self._refresh_all()

    def _action_skip(self) -> None:
        u = next((x for x in self.engine.units if x["id"] == self.selected_unit_id), None)
        if u:
            u["moves"] = 0
            self._refresh_all()

    def _next_turn(self) -> None:
        events = self.engine.end_turn()
        for kind, info in events:
            if kind == "tech":
                self._add_log(self._t("log_tech").format(name=self._t("tech_" + info["name"])))
            elif kind.startswith("event_"):
                self._add_log(self._t("log_" + kind))
        self._refresh_all()
        self._check_game_over_popup()

    def _open_tech_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("choose_tech"))
        win.configure(bg="#f5f1e8")
        _fit_and_center(win, 440, 420)
        avail = self.engine.available_techs("player")
        cur = self.engine.players["player"]["current_tech"]
        tk.Label(win, text=self._t("choose_tech"), bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 10, "bold"), pady=8).pack(fill="x")
        box = tk.Frame(win, bg="#f5f1e8", padx=12, pady=10)
        box.pack(fill="both", expand=True)

        if not avail:
            tk.Label(box, text=self._t("all_techs"), bg="#f5f1e8", font=("TkDefaultFont", 10, "bold")).pack(pady=20)
            return

        for t in avail:
            mark = "★ " if t == cur else ""
            txt = f"{mark}{self._t('tech_' + t)}  ({TECH_TREE[t]['cost']} Sci)"
            def pick(tech_id: str = t) -> None:
                self.engine.players["player"]["current_tech"] = tech_id
                self._refresh_all()
                win.destroy()
            tk.Button(box, text=txt, bg="#1a4b8c" if t == cur else "#fffdf9", fg="#ffffff" if t == cur else "#141e30", font=("TkDefaultFont", 9, "bold"), pady=6, command=pick).pack(fill="x", pady=3)

    def _open_diplomacy_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("diplomacy"))
        win.configure(bg="#f5f1e8")
        _fit_and_center(win, 480, 340)
        tk.Label(win, text=self._t("diplomacy"), bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 10, "bold"), pady=8).pack(fill="x")
        box = tk.Frame(win, bg="#f5f1e8", padx=12, pady=10)
        box.pack(fill="both", expand=True)

        for owner in sorted(k for k in self.engine.players if k.startswith("ai")):
            if not any(c["owner"] == owner for c in self.engine.cities):
                continue
            row = tk.Frame(box, bg="#fffdf9", highlightbackground="#d6cfc2", highlightthickness=1, padx=8, pady=6)
            row.pack(fill="x", pady=4)
            at_war = self.engine.is_at_war("player", owner)
            st_txt = self._t("war") if at_war else self._t("peace")
            tk.Label(row, text=f"{self._t('owner_' + owner)} — [{st_txt}]", bg="#fffdf9", fg="#b91c1c" if at_war else "#15803d", font=("TkDefaultFont", 9, "bold")).pack(side="left")

            def toggle(ai_id: str = owner) -> None:
                self.engine.set_war("player", ai_id, not self.engine.is_at_war("player", ai_id))
                win.destroy()
                self._open_diplomacy_dialog()

            def gift(ai_id: str = owner) -> None:
                if self.engine.players["player"]["gold"] < 30:
                    messagebox.showwarning("SAKS Civilization", self._t("err_gold"), parent=win)
                    return
                self.engine.players["player"]["gold"] -= 30
                self.engine.set_war("player", ai_id, False)
                self._refresh_all()
                win.destroy()

            tk.Button(row, text=self._t("toggle_war"), bg="#e7e0d2", font=("TkDefaultFont", 8), command=toggle).pack(side="right", padx=2)
            if at_war:
                tk.Button(row, text="30G -> " + self._t("peace"), bg="#2b5b44", fg="#ffffff", font=("TkDefaultFont", 8), command=gift).pack(side="right", padx=2)

    def _check_game_over_popup(self) -> None:
        if self.engine.game_over:
            msg = self._t(self.engine.game_over).format(t=self.engine.turn)
            self._add_log(msg)
            messagebox.showinfo("SAKS Civilization", msg, parent=self.root)

    def _save_game(self) -> None:
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps(self.engine.to_dict(), indent=2), encoding="utf-8")
            messagebox.showinfo("SAKS Civilization", self._t("saved_ok"), parent=self.root)
        except OSError as err:
            messagebox.showerror("SAKS Civilization", str(err), parent=self.root)

    def _load_game(self) -> None:
        if not SAVE_FILE.is_file():
            messagebox.showwarning("SAKS Civilization", self._t("no_save"), parent=self.root)
            return
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            self.engine.from_dict(data)
            self.selected_unit_id = None
            self.selected_city_id = None
            self.size_var.set(self._t("size_" + self.engine.size_key))
            self._add_log(self._t("loaded_ok"))
            self._refresh_all()
            self._center_on_player()
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as err:
            messagebox.showerror("SAKS Civilization", str(err), parent=self.root)

    def _new_game(self) -> None:
        lbl = self.size_var.get()
        key = "large"
        for k in ("small", "medium", "large", "huge"):
            if self._t("size_" + k) == lbl:
                key = k
                break
        self.engine.new_game(key)
        self.selected_unit_id = None
        self.selected_city_id = None
        self.logs.clear()
        self._add_log(self._t("log_welcome").format(cols=self.engine.cols, rows=self.engine.rows))
        self._refresh_all()
        self._center_on_player()

    def _toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self._refresh_all()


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
    SaksCivApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()