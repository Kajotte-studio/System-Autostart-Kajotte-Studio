#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Module: Interactive Photo & Astro Mentor / Planner
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Interaktywny poradnik i symulator sesji foto / astrofoto (100% offline,
     biblioteka standardowa Pythona 3.10+): zalecane ustawienia ekspozycji dla
     każdej sceny, sterowanie krokowe ISO / czasu / przysłony / ogniskowej,
     żywe wskazówki kontekstowe (kąt widzenia, ruch gwiazd, SNR, DoF), podgląd
     ekspozycji i szumu na Canvas (z mini-histogramem), ocena jakości /100,
     kalkulator NPF/DoF/FOV/EV/ND, baza wiedzy oraz przeglądarka modułów.
[EN] Interactive Photo & Astrophotography Mentor / Simulator (100% offline,
     Python 3.10+ standard library only): recommended starting exposure presets
     per scene, step controls for ISO / shutter / aperture / focal length, live
     contextual readouts (FOV, star speed, SNR, DoF), live exposure & noise
     Canvas preview (with mini-histogram), /100 photo quality scoring,
     NPF/DoF/FOV/EV/ND math, checklist, offline field guide, and module launcher.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
from datetime import datetime
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import ttk


_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

# Katalog z modułami do wyświetlenia: katalog_główny/katalog_modułu/katalog_modułów_do_wyświetlenia
MODULES_SUBDIR = "photo"
MODULES_DIR = _SCRIPT_DIR / MODULES_SUBDIR

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
BG_INPUT = "#141b26"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BTN_NEUTRAL_HOVER = "#3b475c"
BORDER_COLOR = "#334155"
STATUS_OK = "#4ade80"
STATUS_ERR = "#f87171"
STATUS_WARN = "#fbbf24"
STATUS_INFO = "#93c5fd"
ROW_ALT = "#141a24"
ROW_SEL = "#1e3a5f"

# Stałe fizyczne / Physical constants
SIDEREAL_ARCSEC_PER_SEC = 15.04107
RAD_TO_ARCSEC = 206264.806247
AIRY_CONST_UM = 2.44 * 0.55  # lambda = 550 nm

# Presety matryc:
# (id, pl, en, w_mm, h_mm, crop, mp, clean_iso)
SENSOR_PRESETS = (
    ("ff_24", "Full Frame 35 mm (24 MP)", "Full Frame 35mm (24 MP)", 36.0, 24.0, 1.0, 24.0, 1600),
    ("ff_45", "Full Frame Hi-Res (45 MP)", "Full Frame Hi-Res (45 MP)", 36.0, 24.0, 1.0, 45.0, 1200),
    ("apsc_12", "APS-C 1.5× starsza (12.4 MP)", "APS-C 1.5× classic (12.4 MP)", 23.6, 15.7, 1.5, 12.4, 800),
    ("apsc_24", "APS-C 1.5× (24 MP)", "APS-C 1.5× (24 MP)", 23.5, 15.6, 1.5, 24.0, 1000),
    ("apsc_canon", "APS-C 1.6× Canon (24 MP)", "APS-C 1.6× Canon (24 MP)", 22.3, 14.9, 1.6, 24.0, 900),
    ("mft_20", "Micro 4/3 (20 MP)", "Micro 4/3 (20 MP)", 17.3, 13.0, 2.0, 20.0, 640),
    ("one_inch", "Matryca 1\" (20 MP)", "1-inch Sensor (20 MP)", 13.2, 8.8, 2.7, 20.0, 400),
    ("phone_13", "Smartfon 1/1.3\" (12 MP bin)", "Smartphone 1/1.3\" (12 MP bin)", 9.8, 7.3, 3.6, 12.0, 250),
)

# Drabinki wartości aparatowych / Standard camera ladders
ISO_STEPS = (50, 100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600)
APERTURE_STEPS = (1.4, 1.8, 2.0, 2.8, 3.5, 4.0, 4.5, 5.6, 6.3, 7.1, 8.0, 9.5, 11.0, 13.0, 16.0, 22.0)
SHUTTER_STEPS = (
    1 / 8000, 1 / 4000, 1 / 2000, 1 / 1000, 1 / 500, 1 / 400, 1 / 250, 1 / 200,
    1 / 125, 1 / 100, 1 / 60, 1 / 50, 1 / 30, 1 / 15, 1 / 8, 1 / 4, 0.5,
    1.0, 2.0, 4.0, 6.0, 8.0, 10.0, 13.0, 15.0, 20.0, 25.0, 30.0,
    45.0, 60.0, 90.0, 120.0, 180.0, 240.0, 300.0, 480.0, 600.0, 900.0, 1200.0,
)
FOCAL_STEPS = (10, 12, 14, 16, 20, 24, 28, 35, 50, 70, 85, 105, 135, 200, 300, 400)
DIST_STEPS = (0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 30.0, 50.0, 100.0, 250.0)
DECL_STEPS = (0, 10, 20, 30, 45, 60, 75, 85)
FRAME_STEPS = (1, 3, 5, 10, 15, 20, 25, 30, 40, 60, 100)

# Filtry ND: (klucz, stopnie EV, etykieta PL, etykieta EN)
ND_PRESETS = (
    ("nd0", 0.0, "Brak (0 EV)", "None (0 EV)"),
    ("nd2", 1.0, "ND2 (1 EV)", "ND2 (1 EV)"),
    ("nd4", 2.0, "ND4 (2 EV)", "ND4 (2 EV)"),
    ("nd8", 3.0, "ND8 (3 EV)", "ND8 (3 EV)"),
    ("nd16", 4.0, "ND16 (4 EV)", "ND16 (4 EV)"),
    ("nd64", 6.0, "ND64 (6 EV)", "ND64 (6 EV)"),
    ("nd1000", 10.0, "ND1000 (10 EV)", "ND1000 (10 EV)"),
    ("nd32000", 15.0, "ND32000 (15 EV)", "ND32000 (15 EV)"),
)

# Sceny z ustawieniami startowymi
SCENE_PRESETS = {
    "astro": (
        {
            "id": "mw", "ev": -5.8,
            "pl": "Droga Mleczna (ciemne niebo, Bortle 2–3)",
            "en": "Milky Way (dark sky, Bortle 2–3)",
            "rec": {"focal": 14, "aperture": 2.8, "iso": 3200, "shutter": 15.0, "decl": 0, "dist": 100.0, "nd_idx": 0, "frames": 25},
            "tip_pl": "Szeroki kąt + otwarta przysłona + ok. 15 s (NPF) zbierają maksimum światła gwiazd. 25 klatek w stacku radykalnie czyści szum.",
            "tip_en": "Wide lens + fast aperture + ~15 s (NPF) gathers maximum starlight. Stacking 25 frames slashes high-ISO noise.",
        },
        {
            "id": "suburb", "ev": -3.7,
            "pl": "Niebo podmiejskie (Bortle 5–6)",
            "en": "Suburban night sky (Bortle 5–6)",
            "rec": {"focal": 14, "aperture": 3.5, "iso": 1600, "shutter": 10.0, "decl": 0, "dist": 100.0, "nd_idx": 0, "frames": 20},
            "tip_pl": "Przy łunie miasta niższe ISO 1600 i krótszy czas 10 s chronią niebo przed wypaleniem pomarańczową poświatą.",
            "tip_en": "Under light pollution, ISO 1600 and 10 s prevent bright skyglow from washing out dimmer stars.",
        },
        {
            "id": "moonland", "ev": -2.3,
            "pl": "Krajobraz w świetle pełni Księżyca",
            "en": "Moonlit landscape (Full Moon)",
            "rec": {"focal": 16, "aperture": 4.0, "iso": 800, "shutter": 10.0, "decl": 0, "dist": 20.0, "nd_idx": 0, "frames": 6},
            "tip_pl": "Pełnia działa jak miękka lampa nad ziemią — wystarczy ISO 800, a cienie drzew i budynków pozostają naturalne.",
            "tip_en": "Full Moon lights the foreground softly — ISO 800 keeps shadows clean and textures crisp.",
        },
        {
            "id": "constel", "ev": -4.0,
            "pl": "Gwiazdozbiory (szerszy plan)",
            "en": "Constellations (classic framing)",
            "rec": {"focal": 24, "aperture": 2.8, "iso": 1600, "shutter": 8.0, "decl": 0, "dist": 100.0, "nd_idx": 0, "frames": 15},
            "tip_pl": "Dłuższa ogniskowa 24 mm szybciej ujawnia ruch Ziemi — skrócenie czasu do ok. 8 s trzyma gwiazdy w ryzach.",
            "tip_en": "At 24 mm Earth's rotation trails stars faster — keeping shutters near 8 s preserves pinpoint stars.",
        },
        {
            "id": "moon_disk", "ev": 13.5,
            "pl": "Pełnia Księżyca (reguła Looney f/11)",
            "en": "Full Moon disk (Looney f/11)",
            "rec": {"focal": 200, "aperture": 11.0, "iso": 100, "shutter": 1 / 100, "decl": 0, "dist": 250.0, "nd_idx": 0, "frames": 10},
            "tip_pl": "Tarcza Księżyca jest oświetlona pełnym Słońcem! Długi czas astro da białą plamę — zaczynaj od ISO 100, f/11, 1/100 s.",
            "tip_en": "The Moon is lit by direct sunlight! Long astro times blow it completely white — start at ISO 100, f/11, 1/100 s.",
        },
    ),
    "city_night": (
        {
            "id": "blue_hour", "ev": 3.0,
            "pl": "Niebieska godzina (architektura)",
            "en": "Blue hour (architecture)",
            "rec": {"focal": 20, "aperture": 8.0, "iso": 100, "shutter": 8.0, "decl": 0, "dist": 20.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "15–30 min po zachodzie kobaltowe niebo kontrastuje z ciepłymi latarniami. ISO 100 i f/8 dają maksimum detalu bez dyfrakcji.",
            "tip_en": "15–30 min after sunset cobalt sky balances warm lamps. ISO 100 and f/8 maximize sharpness before diffraction kicks in.",
        },
        {
            "id": "monuments", "ev": 4.9,
            "pl": "Oświetlone zabytki i mosty",
            "en": "Floodlit monuments & bridges",
            "rec": {"focal": 24, "aperture": 11.0, "iso": 100, "shutter": 4.0, "decl": 0, "dist": 30.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "f/11 daje wyraźne gwiazdki na latarniach i ogromną głębię ostrości od pierwszego planu aż po horyzont.",
            "tip_en": "f/11 creates crisp starbursts on streetlamps with deep focus across the entire cityscape.",
        },
        {
            "id": "trails", "ev": 5.0,
            "pl": "Smugi świateł (ruch uliczny)",
            "en": "Light trails (city traffic)",
            "rec": {"focal": 24, "aperture": 16.0, "iso": 100, "shutter": 8.0, "decl": 0, "dist": 20.0, "nd_idx": 0, "frames": 3},
            "tip_pl": "Mocno przymknięta przysłona f/16 pozwala wydłużyć czas do 8 s nawet przy jasnych ulicach, rysując ciągłe wstęgi świateł.",
            "tip_en": "Stopping down to f/16 allows 8 s exposures on bright avenues for smooth, continuous headlight ribbons.",
        },
        {
            "id": "neon", "ev": 7.9,
            "pl": "Neony, witryny i centrum (z ręki)",
            "en": "Neon signs & busy plaza (handheld)",
            "rec": {"focal": 35, "aperture": 4.0, "iso": 400, "shutter": 1 / 60, "decl": 0, "dist": 8.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "W jasnym centrum da się fotografować z ręki: 1/60 s zamraża spacerowiczów, a lekkie podbicie ISO 400 ratuje jasne witryny.",
            "tip_en": "Bright neon squares work handheld: 1/60 s holds steady while ISO 400 keeps highlights from clipping.",
        },
        {
            "id": "alley", "ev": 1.0,
            "pl": "Ciemna alejka / park nocą",
            "en": "Dim alley / city park at night",
            "rec": {"focal": 24, "aperture": 5.6, "iso": 200, "shutter": 8.0, "decl": 0, "dist": 12.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "W ciemnym parku postaw aparat na statywie — niskie ISO 200 i 8 s zachowają szczegóły w cieniach bez agresywnego ziarna.",
            "tip_en": "Use a tripod in dim parks — ISO 200 for 8 s keeps deep shadow textures clean and noise-free.",
        },
    ),
    "city_day": (
        {
            "id": "sunny16", "ev": 14.6,
            "pl": "Ostre słońce (dzień bezchmurny)",
            "en": "Direct sunlight (clear day)",
            "rec": {"focal": 24, "aperture": 8.0, "iso": 100, "shutter": 1 / 400, "decl": 0, "dist": 12.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "Zamiast f/16 (ryzyko dyfrakcji) równoważna kombinacja f/8 + 1/400 s przy ISO 100 daje najwyższą ostrość szkła.",
            "tip_en": "Equivalent to Sunny 16: f/8 at 1/400 s (ISO 100) avoids diffraction and hits the lens sweet spot.",
        },
        {
            "id": "hazy", "ev": 13.0,
            "pl": "Lekkie zachmurzenie (architektura)",
            "en": "Light clouds (architecture)",
            "rec": {"focal": 24, "aperture": 8.0, "iso": 100, "shutter": 1 / 125, "decl": 0, "dist": 12.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "Idealne miękkie światło na fasady: ISO 100, f/8 i 1/125 s dają szeroką głębię oraz brak poruszenia z ręki.",
            "tip_en": "Soft diffused daylight for buildings: ISO 100, f/8, and 1/125 s deliver sharp corners and easy handheld use.",
        },
        {
            "id": "overcast", "ev": 12.0,
            "pl": "Pochmurny dzień (street z ręki)",
            "en": "Overcast daylight (street handheld)",
            "rec": {"focal": 35, "aperture": 5.6, "iso": 200, "shutter": 1 / 250, "decl": 0, "dist": 5.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "Czas 1/250 s zamraża krok przechodniów. Lekkie ISO 200 nie pogarsza jakości obrazu na współczesnych matrycach.",
            "tip_en": "1/250 s freezes walking pedestrians cleanly, while ISO 200 stays virtually noiseless.",
        },
        {
            "id": "golden", "ev": 10.9,
            "pl": "Złota godzina (Golden Hour)",
            "en": "Golden hour sunlight",
            "rec": {"focal": 35, "aperture": 5.6, "iso": 100, "shutter": 1 / 60, "decl": 0, "dist": 12.0, "nd_idx": 0, "frames": 1},
            "tip_pl": "Niskie słońce szybko słabnie: pilnuj limitu z ręki (1/60 s na 35 mm) i nie przepalaj złotego nieba.",
            "tip_en": "Warm low sun fades fast: watch the handheld threshold (1/60 s on 35 mm) and protect bright sky tones.",
        },
        {
            "id": "nd_day", "ev": 13.0,
            "pl": "Fontanna / pusty plac (ND1000 w dzień)",
            "en": "Fountain / empty plaza (ND1000 day)",
            "rec": {"focal": 24, "aperture": 8.0, "iso": 100, "shutter": 8.0, "decl": 0, "dist": 12.0, "nd_idx": 6, "frames": 1},
            "tip_pl": "Filtr ND1000 zabiera aż 10 EV światła, dzięki czemu w środku dnia naświetlasz 8 s — woda staje się jedwabista, a ludzie znikają.",
            "tip_en": "ND1000 blocks 10 stops of light, letting you shoot 8 s in daylight for silky water and vanishing crowds.",
        },
    ),
}

# Listy kontrolne przed wyjściem: {mode: [(pl, en), ...]}
CHECKLISTS = {
    "astro": (
        ("Naładowany akumulator + zapas w kieszeni (ciepło!)", "Charged battery + spare kept warm in pocket"),
        ("Czysta karta SD (RAW zajmuje sporo miejsca)", "Empty SD card (RAW files take significant space"),
        ("Stabilny statyw + wężyk lub pilot IR", "Sturdy tripod + cable or IR remote shutter"),
        ("Wyłączona stabilizacja matrycy / obiektywu (SR/VR/IBIS)", "Turn OFF stabilization (SR/VR/IBIS) on tripod"),
        ("Ręczny fokus (MF) ustawiony na jasnej gwieździe ×10", "Manual focus (MF) dialed on bright star at 10×"),
        ("Czołówka z czerwonym światłem", "Headlamp with red light mode"),
        ("Ściereczka z mikrofibry (rosa na przedniej soczewce)", "Microfiber cloth (dew on front element)"),
        ("Ciepłe ubranie i sprawdzenie fazy Księżyca / chmur", "Warm layers + checked Moon phase & cloud cover"),
        ("Ustawiony zapis RAW + wyłączone Auto ISO", "RAW capture enabled + Auto ISO disabled"),
        ("Opcjonalnie: klatki dark / flat pod późniejsze stackowanie", "Optional: dark / flat frames for stacking"),
    ),
    "city_night": (
        ("Stabilny statyw + pilot IR / wężyk lub samowyzwalacz 2 s", "Sturdy tripod + remote or 2 s self-timer"),
        ("Wyłączona stabilizacja (IBIS / SR / VR) na statywie", "Turn OFF stabilization (IBIS / SR / VR) on tripod"),
        ("Zdjęcie filtra UV/ochronnego (mniej duszków/blików)", "Remove UV/protection filter (fewer ghost flares)"),
        ("Osłona przeciwsłoneczna nałożona (boczne latarnie)", "Lens hood attached (blocks stray streetlamps)"),
        ("Korekta poziomu kadru (pionowe linie budynków)", "Level camera body (straight architectural verticals)"),
        ("Zapis RAW + sprawdzony histogram (nie wypal świateł)", "RAW capture + check histogram (protect highlights)"),
        ("Rozważ bracketing ekspozycji (±2 EV) pod neony i cienie", "Consider exposure bracketing (±2 EV) for HDR"),
        ("Przysłona f/8–f/16 jeśli chcesz gwiazdki na latarniach", "Use f/8–f/16 for streetlamp starbursts"),
        ("Zapasowy akumulator i karta pamięci", "Spare battery and memory card"),
        ("Upewnij się, że nie blokujesz przejścia / drogi rowerowej", "Keep walkways and bike lanes clear"),
    ),
    "city_day": (
        ("Filtr CPL (redukcja odbić w szybach i mocniejsze niebo)", "CPL filter (cut glass glare & deepen skies)"),
        ("Filtr ND8/ND64/ND1000 jeśli planujesz długie czasy", "ND8/ND64/ND1000 filter if planning long exposures"),
        ("Osłona przeciwsłoneczna na obiektywie", "Lens hood attached against flare"),
        ("Zapis RAW + najniższe natywne ISO (100 / 200)", "RAW capture + base native ISO (100 / 200)"),
        ("Wyłączona stabilizacja przy długich czasach ze statywu", "Disable stabilization when shooting on a tripod"),
        ("Kontrola ostrości na 1/3–hiperfokalną dla architektury", "Focus near hyperfocal / 1/3 into scene"),
        ("Ściereczka z mikrofibry i gruszka do kurzu", "Microfiber cloth and air blower"),
        ("Sprawdzenie kąta słońca (złota godzina / cienie)", "Checked sun angle (golden hour / shadow side)"),
        ("Wygodne buty + woda i zabezpieczenie sprzętu w tłumie", "Comfortable shoes, water & strap security in crowds"),
    ),
}

# Słownik tłumaczeń UI / UI Translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Interaktywny poradnik foto i astrofoto",
        "subtitle": "Zalecane ustawienia ekspozycji na start, żywa ocena jakości zdjęcia przy każdej zmianie i baza wiedzy (100% offline)",
        "btn_close": "Zamknij",
        "mode_astro": "Astrofoto",
        "mode_city_night": "Miasto: Noc",
        "mode_city_day": "Miasto: Dzień",
        "mode_guide": "Baza wiedzy",
        "mode_modules": "Moduły",
        "btn_restore_rec": "Przywróć zalecane",
        "lbl_sensor": "Matryca:",
        "lbl_scene": "Scena:",
        "lbl_iso": "ISO",
        "lbl_shutter": "Czas naświetlania",
        "lbl_aperture": "Przysłona",
        "lbl_focal": "Ogniskowa",
        "lbl_decl": "Deklinacja",
        "lbl_frames": "Klatki (stack)",
        "lbl_dist": "Dystans fokusu",
        "lbl_nd": "Filtr ND:",
        "chk_auto_nd": "Kompensuj czas przy ND",
        "rec_match": "✓ Zalecane",
        "hint_ev_diff": "{arrow} {ev:+.1f} EV (zal. {v})",
        "hint_focal": "ek. {feq:.0f} mm • kąt {fov:.0f}°",
        "hint_decl_eq": "Równik • {pct}% (bezp.)",
        "hint_decl_mid": "Ruch gwiazd: {pct}% max",
        "hint_decl_slow": "Wolniej: {pct}% max",
        "hint_decl_pole": "Ok. bieguna ({pct}%)",
        "hint_frames_1": "Pojedyncza • {t}",
        "hint_frames_n": "Σ {t} • SNR ×{snr:.1f}",
        "hint_dist_dof": "Ostre: {near}–{far}",
        "hint_dist_inf": "Ostre: {near} → ∞",
        "viz_preview": "Podgląd kadru",
        "viz_npf": "Ślad NPF",
        "viz_dof": "Głębia / Hiperf.",
        "viz_fov": "Kadr (FOV)",
        "viz_ev": "Światło / EV",
        "score_title": "Przewidywana jakość zdjęcia",
        "q_exp": "Ekspozycja",
        "q_noise": "Szum / ISO",
        "q_motion": "Ruch / Ślad",
        "q_sharp": "Ostrość opt.",
        "tab_coach": "Poradnik (live)",
        "tab_params": "Parametry",
        "tab_check": "Checklista",
        "col_param": "Parametr",
        "col_value": "Wartość",
        "btn_copy_plan": "Kopiuj plan",
        "btn_reset_check": "Reset listy",
        "status_ready": "Gotowy • Klikaj − / +, aby zobaczyć wpływ zmian na kadr i jakość zdjęcia • Esc zamyka okno",
        "status_restored": "Przywrócono ustawienia startowe dla wybranej sceny.",
        "status_copied": "Skopiowano plan sesji, ustawienia i ocenę jakości do schowka (Ctrl+V).",
        "status_reset": "Zresetowano odhaczone pozycje listy dla bieżącego trybu.",
        "verdict_great": "Świetne ustawienia",
        "verdict_good": "Dobre — drobny kompromis",
        "verdict_warn": "Uwaga — widoczna strata jakości",
        "verdict_bad": "Problem — zdjęcie prawdopodobnie nieudane",
        "bulb_tag": "BULB",
        "handheld_ok": "Z ręki: bezpiecznie",
        "handheld_ibis": "Z ręki: potrzebna stabilizacja",
        "handheld_tripod": "Wymagany statyw!",
        "rate_pin": "Punktowe",
        "rate_ok": "Lekko owalne",
        "rate_warn": "Widoczny ślad",
        "rate_bad": "Wyraźne kreski",
        "diff_good": "Optimum ostrości",
        "diff_onset": "Początek dyfrakcji",
        "diff_soft": "Miękki obraz (dyfrakcja)",
        "npf_hdr": "Symulator śladu gwiazdy na siatce pikseli matrycy (skala {scale:.1f}\"/px, δ={decl:.0f}°)",
        "npf_stack_fmt": "Wybrany czas: {sub}  →  ślad {px:.1f} px  •  Stack {n} kl. = {tot}  •  zysk SNR: ×{snr:.2f}",
        "dof_hdr": "Strefa ostrości (oś logarytmiczna 0.1 m → ∞) • Fokus: {d} • Hiperfokalna: {h}",
        "dof_sharp_fmt": "Ostre od {near} do {far}",
        "dof_diff_hdr": "Dyfrakcja (krążek Airy'ego: {airy:.1f} µm przy f/{ap:g} vs piksel {p:.2f} µm, DLA ≈ f/{dla:.1f})",
        "fov_hdr": "Porównanie kątów widzenia (ekwiwalent 35 mm: {feq:.1f} mm • H: {fh:.1f}° × V: {fv:.1f}° × D: {fd:.1f}°)",
        "fov_astro_ref": "Porównanie kątowe:  Księżyc 0.52° ({moons:.0f} szt. w szer.)  •  M31 3.1°  •  Pas Oriona 3°  •  Łuk Drogi Mlecznej ~90°",
        "fov_city_ref": "Pole kadru w odległości {d}:  szerokość {sw} × wysokość {sh}  •  Limit z ręki: {hh}",
        "ev_hdr": "Drabinka światła EV100 • Wybrana scena: EV {ev:+.1f}  •  Twoje ustawienia: {dev:+.1f} EV",
        "ev_no_nd": "Czas sceny (bez ND)",
        "ev_with_nd": "Czas sceny ({nd})",
        "ev_equiv_hdr": "Ekwiwalentne czasy przy ISO {iso} i {nd} (zmiana przysłony f/):",
        "ev_zones": (("Astro", -7, -2), ("Noc miasto", -2, 8), ("Cień", 8, 11), ("Zachmurz.", 11, 14), ("Słońce", 14, 16)),
        "guide_sub": "Wybierz dział po lewej — działa w całości offline jako praktyczna ściągawka przed sesją",
        "mod_hdr": "Moduły z podkatalogu",
        "mod_sub": "Kliknij dwukrotnie lub użyj przycisku Uruchom, aby otworzyć wybrany moduł.",
        "mod_col_name": "Nazwa pliku",
        "mod_col_desc": "Opis / rozmiar",
        "mod_btn_refresh": "Odśwież listę",
        "mod_btn_run": "Uruchom moduł",
        "mod_empty": "Brak plików .py w katalogu:",
        "mod_launched": "Uruchomiono moduł:",
        "mod_err_missing": "Nie wybrano modułu z listy.",
        "mod_err_launch": "Błąd uruchamiania modułu:",
        "p_sensor": "Matryca / crop / MP",
        "p_pitch": "Rozmiar piksela (pitch)",
        "p_clean_iso": "Próg czystego ISO",
        "p_coc": "Krążek rozproszenia (CoC)",
        "p_feq": "Ogniskowa ekw. (35 mm)",
        "p_fov": "Kąt widzenia (H × V × D)",
        "p_scale": "Skala nieba (piksel)",
        "p_npf1": "Czas NPF (k=1 punktowe)",
        "p_npf2": "Czas NPF (k=2 ≈ uproszcz.)",
        "p_r300": "Reguła 300",
        "p_r500": "Reguła 500",
        "p_trail": "Ślad gwiazdy ({t})",
        "p_stack": "Integracja ({n} kl.)",
        "p_hyper": "Odległość hiperfokalna (H)",
        "p_near": "Początek strefy ostrej",
        "p_far": "Koniec strefy ostrej",
        "p_airy": "Krążek Airy'ego (550 nm)",
        "p_dla": "Próg DLA (szczyt ostrości)",
        "p_ev_delta": "Odchyłka ekspozycji (ΔEV)",
        "p_t_scene": "Zalecany czas dla EV sceny",
        "p_handheld": "Bezpieczny czas z ręki",
        "p_scene_dim": "Wymiary kadru @ {d}",
        "rep_title": "SAKS Beta — Plan sesji fotograficznej (Poradnik)",
    },
    "en": {
        "title": "SAKS Beta — Interactive Photo & Astro Mentor",
        "subtitle": "Recommended exposure presets, live photo quality feedback on every tweak & offline field guide",
        "btn_close": "Close",
        "mode_astro": "Astrophoto",
        "mode_city_night": "City: Night",
        "mode_city_day": "City: Day",
        "mode_guide": "Field Guide",
        "mode_modules": "Modules",
        "btn_restore_rec": "Reset Recommended",
        "lbl_sensor": "Sensor:",
        "lbl_scene": "Scene:",
        "lbl_iso": "ISO",
        "lbl_shutter": "Shutter speed",
        "lbl_aperture": "Aperture",
        "lbl_focal": "Focal length",
        "lbl_decl": "Declination",
        "lbl_frames": "Frames (stack)",
        "lbl_dist": "Focus distance",
        "lbl_nd": "ND Filter:",
        "chk_auto_nd": "Auto-shift shutter with ND",
        "rec_match": "✓ Recommended",
        "hint_ev_diff": "{arrow} {ev:+.1f} EV (rec. {v})",
        "hint_focal": "eq {feq:.0f} mm • {fov:.0f}°",
        "hint_decl_eq": "Equator • {pct}% (safe)",
        "hint_decl_mid": "Star speed: {pct}% max",
        "hint_decl_slow": "Slower: {pct}% max",
        "hint_decl_pole": "Near pole ({pct}%)",
        "hint_frames_1": "Single • {t}",
        "hint_frames_n": "Σ {t} • SNR ×{snr:.1f}",
        "hint_dist_dof": "Sharp: {near}–{far}",
        "hint_dist_inf": "Sharp: {near} → ∞",
        "viz_preview": "Frame Preview",
        "viz_npf": "NPF Trail",
        "viz_dof": "DoF / Hyperf.",
        "viz_fov": "Framing (FOV)",
        "viz_ev": "Light / EV",
        "score_title": "Predicted Photo Quality",
        "q_exp": "Exposure",
        "q_noise": "Noise / ISO",
        "q_motion": "Motion / Trail",
        "q_sharp": "Optical Sharp.",
        "tab_coach": "Live Guide",
        "tab_params": "Parameters",
        "tab_check": "Checklist",
        "col_param": "Parameter",
        "col_value": "Value",
        "btn_copy_plan": "Copy Plan",
        "btn_reset_check": "Reset List",
        "status_ready": "Ready • Click − / + to see how each tweak impacts image quality • Press Esc to close",
        "status_restored": "Restored starting settings for the selected scene.",
        "status_copied": "Session plan, settings, and quality verdict copied to clipboard (Ctrl+V).",
        "status_reset": "Checklist items reset for the active mode.",
        "verdict_great": "Great settings",
        "verdict_good": "Good — minor trade-off",
        "verdict_warn": "Caution — visible quality loss",
        "verdict_bad": "Problem — shot likely compromised",
        "bulb_tag": "BULB",
        "handheld_ok": "Handheld: safe",
        "handheld_ibis": "Handheld: stabilization needed",
        "handheld_tripod": "Tripod required!",
        "rate_pin": "Pinpoint",
        "rate_ok": "Slight oval",
        "rate_warn": "Visible trail",
        "rate_bad": "Clear streaks",
        "diff_good": "Sharp sweet spot",
        "diff_onset": "Diffraction onset",
        "diff_soft": "Soft (diffraction)",
        "npf_hdr": "Simulated star trail on sensor pixel grid (scale {scale:.1f}\"/px, δ={decl:.0f}°)",
        "npf_stack_fmt": "Selected sub: {sub}  →  trail {px:.1f} px  •  Stack {n} frames = {tot}  •  SNR gain: ×{snr:.2f}",
        "dof_hdr": "Depth of field (log scale 0.1 m → ∞) • Focus: {d} • Hyperfocal: {h}",
        "dof_sharp_fmt": "Sharp from {near} to {far}",
        "dof_diff_hdr": "Diffraction (Airy disk: {airy:.1f} µm at f/{ap:g} vs pixel {p:.2f} µm, DLA ≈ f/{dla:.1f})",
        "fov_hdr": "Field of view comparison (35mm eq: {feq:.1f} mm • H: {fh:.1f}° × V: {fv:.1f}° × D: {fd:.1f}°)",
        "fov_astro_ref": "Angular scale:  Full Moon 0.52° ({moons:.0f} across frame)  •  M31 3.1°  •  Orion Belt 3°  •  Milky Way arch ~90°",
        "fov_city_ref": "Frame size at {d}:  width {sw} × height {sh}  •  Handheld limit: {hh}",
        "ev_hdr": "EV100 light ladder • Scene: EV {ev:+.1f}  •  Your exposure: {dev:+.1f} EV",
        "ev_no_nd": "Target shutter (no ND)",
        "ev_with_nd": "Target shutter ({nd})",
        "ev_equiv_hdr": "Equivalent shutter times at ISO {iso} and {nd} (varying f/):",
        "ev_zones": (("Astro", -7, -2), ("City night", -2, 8), ("Shade", 8, 11), ("Overcast", 11, 14), ("Sun", 14, 16)),
        "guide_sub": "Select a topic on the left — 100% offline reference before heading out",
        "mod_hdr": "Modules in subfolder",
        "mod_sub": "Double-click or press Run to launch the selected module.",
        "mod_col_name": "File name",
        "mod_col_desc": "Description / size",
        "mod_btn_refresh": "Refresh list",
        "mod_btn_run": "Run module",
        "mod_empty": "No .py files found in:",
        "mod_launched": "Launched module:",
        "mod_err_missing": "No module selected.",
        "mod_err_launch": "Error launching module:",
        "p_sensor": "Sensor / crop / MP",
        "p_pitch": "Pixel pitch",
        "p_clean_iso": "Clean ISO ceiling",
        "p_coc": "Circle of confusion (CoC)",
        "p_feq": "35mm eq. focal length",
        "p_fov": "Field of view (H × V × D)",
        "p_scale": "Pixel scale (sky)",
        "p_npf1": "NPF time (k=1 pinpoint)",
        "p_npf2": "NPF time (k=2 ≈ simple)",
        "p_r300": "Rule of 300",
        "p_r500": "Rule of 500",
        "p_trail": "Star trail ({t})",
        "p_stack": "Integration ({n} frames)",
        "p_hyper": "Hyperfocal distance (H)",
        "p_near": "Near sharp limit",
        "p_far": "Far sharp limit",
        "p_airy": "Airy disk (550 nm)",
        "p_dla": "DLA threshold (peak sharp)",
        "p_ev_delta": "Exposure delta (ΔEV)",
        "p_t_scene": "Target shutter for scene EV",
        "p_handheld": "Safe handheld shutter",
        "p_scene_dim": "Scene frame @ {d}",
        "rep_title": "SAKS Beta — Photography Session Plan (Guide)",
    },
}

# Baza wiedzy (6 działów PL + EN)
# Baza wiedzy (6 działów PL + EN)
GUIDE_TOPICS = {
    "pl": (
        (
            "sensor",
            "1. Lustrzanka, matryca i RAW",
            (
                ("h", "Crop factor, kąt widzenia i mit „przybliżenia”"),
                ("b", "• Ogniskowa obiektywu (np. 10 mm czy 50 mm) jest własnością fizyczną szkła i nie zmienia się po podpięciu do innej matrycy.\n"
                      "• Mniejsza matryca (APS-C 1.5× / 1.6×, Micro 4/3 2×) wycina węższy fragment obrazu — daje to kąt widzenia równoważny dłuższej ogniskowej na pełnej klatce (f_eq = f × crop).\n"
                      "• Jasność powierzchniowa (ekspozycja) dla np. f/2.8 pozostaje taka sama na każdej matrycy, ale głębia ostrości odpowiada przysłonie pomnożonej przez crop (np. f/2.8 na APS-C ≈ f/4.2 na FF pod względem głębi)."),
                ("h", "Rozmiar piksela (pixel pitch), szum i generacja matrycy"),
                ("b", "• Starsze lustrzanki 12 MP na APS-C mają duże piksele (~5.5 µm), które zbierają sporo fotonów na pojedynczą komórkę — dlatego nadal dobrze radzą sobie w astrofoto.\n"
                      "• Gęstsze matryce (24–60 MP) rejestrują wyższy detal, ale wymagają krótszych czasów na gwiazdach (szybsze przejście między pikselami) i wcześniej wchodzą w dyfrakcję.\n"
                      "• Całkowita ilość zebranego światła zależy od powierzchni całej matrycy i szkła, nie samego rozmiaru piksela — nowoczesne sensory BSI i dual-gain często nadrabiają mniejsze piksele niższym szumem odczytu."),
                ("h", "Dlaczego RAW prawie zawsze wygrywa w trudnym świetle"),
                ("b", "• JPEG to 8 bitów na kanał (256 odcieni) z wbudowanym kontrastem, wyostrzaniem i odszumianiem — przepalone latarnie lub białe chmury są nieodwracalne.\n"
                      "• RAW (PEF/DNG/NEF/CR2/ARW/RAF/RW2/ORF) zapisuje 12–14 bitów liniowych danych z matrycy (4096–16384 poziomów). Pozwala bezpiecznie uratować światła, wyciągnąć cienie, swobodnie zmienić balans bieli i złożyć stack astro bez artefaktów kompresji.\n"
                      "• Do zwykłych kadrów w równym świetle JPEG też wystarcza, ale w nocy, w mieście i przy ostrym kontraście zawsze włącz RAW (lub RAW+JPEG)."),
                ("h", "Histogram (luminancja vs RGB) i ETTR"),
                ("b", "• Nie ufaj jasności ekraniku LCD w ciemności — przy nocnej adaptacji oczu zdjęcie wygląda na jaśniejsze, niż jest naprawdę.\n"
                      "• Włącz histogram i ostrzeżenia o przepaleniach („blinkies”). Sam biały histogram jasności potrafi ukryć przepał w jednym kanale RGB (np. czerwone neony, pomarańczowe lampy sodowe lub błękit nieba).\n"
                      "• W jasnych scenach nie „przyklejaj” wykresu do prawej krawędzi. W astrofoto główny pik tła nieba powinien leżeć mniej więcej w 1/4–1/3 szerokości od lewej strony."),
                ("h", "Smartfony vs aparat z wymienną optyką"),
                ("b", "• Smartfon nadrabia maleńką matrycę automatycznym łączeniem wielu krótkich klatek (stacking obliczeniowy HDR / Night). Na szybko daje świetny efekt, ale agresywnie wyostrza, gubi subtelne gradienty nieba i nie ma klasycznej przysłony.\n"
                      "• Aparat z wymienną optyką daje pełną kontrolę nad głębią, gwiazdkami na latarniach, filtrami CPL/ND oraz naturalnym obrazem bez cyfrowych obwódek."),
            ),
        ),
        (
            "astro",
            "2. Astrofoto ze statywu",
            (
                ("h", "Dlaczego reguła 500 zawodzi, a NPF wygrywa"),
                ("b", "• Reguła 500 zakładała stare odbitki z filmu 35 mm i nie zna ani rozdzielczości matrycy, ani jasności obiektywu. Na dzisiejszych ekranach (powiększenie 100%) daje wyraźne kreski zamiast punktów. Reguła 300 lub 200 bywa bezpieczniejsza, ale nadal jest tylko szacunkiem.\n"
                      "• Reguła NPF (Frédéric Michaud) uwzględnia rzeczywistą ogniskową f (w mm, BEZ cropa), przysłonę N (sama liczba, np. 3.5), rozmiar piksela p (w µm: szer_matrycy_mm × 1000 / szer_zdjęcia_px) oraz deklinację celu δ.\n"
                      "• Uwaga na uproszczenie z sieci (35×N + 30×p) / (f × cos(δ)) — daje wynik liberalny, bliższy k = 2 niż ostrym punktom na 100%.\n"
                      "• NPF dla rogu kadru: niniejszy planer liczy czas dla środka kadru. Przy obiektywach ultraszerokokątnych wycelowanych w pobliże bieguna rogi sięgają bliżej równika niebieskiego i rozmywają się znacznie szybciej (sprawdź je osobno w module Startrails)."),
                ("c", "t_NPF = k × (16.856×N + 0.0997×f + 13.713×p) / (f × cos(δ))\n"
                      "k = 1 → punktowe gwiazdy (100%)  |  k = 2 → lekki owal, więcej światła\n"
                      "t_500 = 500 / (f × crop)  |  t_uproszcz. = (35×N + 30×p) / (f × cos(δ))"),
                ("h", "Deklinacja (δ) — gdzie gwiazdy „uciekają” najszybciej (obie półkule)"),
                ("b", "• Liczy się wartość bezwzględna |δ|, identycznie na półkuli północnej i południowej:\n"
                      "• Równik niebieski (δ ≈ 0°): cos(0°) = 1.00 — najszybszy ruch (np. Pas Oriona). Dla ultraszerokiego kąta najbezpieczniej zostawić 0°, jeśli kadr zahacza o okolice równika.\n"
                      "• |δ| = 20–30° (np. centrum Drogi Mlecznej: δ ≈ −25° do −29°): cos(20°) ≈ 0.94 (+6% czasu), cos(30°) ≈ 0.87 (+15% czasu).\n"
                      "• |δ| = 45°: cos(45°) ≈ 0.71 (+41% czasu)  |  |δ| = 60°: cos(60°) = 0.50 (2× dłuższy czas w środku kadru).\n"
                      "• |δ| = 75°: cos(75°) ≈ 0.26 (3.9×)  |  |δ| = 85°: cos(85°) ≈ 0.09 (11.5×).\n"
                      "• Okolice biegunów (Gwiazda Polarna δ ≈ +89.3°; Sigma Octantis δ ≈ −89°): gwiazdy w centrum prawie stoją, ale kalkulator bezpiecznie ogranicza obliczenia do 88° (suwak do 85°), a o ostrości całego zdjęcia i tak decyduje róg kadru."),
                ("h", "Ustawianie ostrości i przygotowanie aparatu"),
                ("b", "• Autofocus na gwiazdach prawie nigdy nie zadziała. Przełącz korpus i obiektyw na tryb MF oraz WYŁĄCZ stabilizację (SR/IBIS/VR/IS/OS) na statywie.\n"
                      "• Nie kręć pierścieniem „na twardo” do oporu na znak ∞ — wiele obiektywów ostrzy poza nieskończoność.\n"
                      "• Włącz Live View, wyceluj w najjaśniejszą gwiazdę, powiększ podgląd ×10 i ustaw ostrość na najmniejszy, najostrzejszy punkt bez kolorowej obwódki.\n"
                      "• Jeśli ostrzysz na odległe światło: dla szerokiego kąta (10–14 mm) zwykle wystarcza 150–200 m, ale dla ogniskowych ≥ 50 mm celuj w min. 0.5–1 km (albo zawsze w samą gwiazdę).\n"
                      "• Zablokuj pierścień ostrości (i zoomu, jeśli lubi „opadać”) taśmą malarską. Przy dużym spadku temperatury skoryguj ostrość w połowie sesji."),
                ("h", "Ekspozycja, ISO i histogram w nocy"),
                ("b", "• Wyższe ISO wzmacnia sygnał przy odczycie, ale nie zwiększa liczby zebranych fotonów. Pod ciemnym niebem najczęściej sprawdza się ISO 800–3200 (zależnie od matrycy); w mieście trzymaj niższe ISO (np. 100–400), żeby łuna nie wypaliła tła.\n"
                      "• Fotografuj wyłącznie w RAW i celuj tak, aby główny pik tła nieba wypadał w ok. 1/4–1/3 szerokości histogramu od lewej strony."),
                ("h", "Stackowanie — dwa zupełnie różne tryby"),
                ("b", "• Stack do redukcji szumu (Droga Mleczna, gwiazdozbiory): np. 20–60 klatek po 10–15 s łączonych w programach Sequator (potrafi zamrozić nieruchomy horyzont), DeepSkyStacker lub Siril. Dla szumu losowego przy identycznych klatkach SNR rośnie jak √N (√16 = ×4, √25 = ×5). Stack nie naprawi jednak przepałów ani nieostrych klatek.\n"
                      "• Stack Startrails (ślady gwiazd): 100–300 krótkich klatek (np. 10–30 s pod ciemnym niebem lub 5–15 s w mieście) łączonych w trybie Lighten / Maximum (np. StarStaX, Sequator). Przerwa między klatkami powinna wynosić 0–1 s, żeby łuki nie rozbiły się na kropki."),
                ("h", "Redukcja szumu długich czasów (LENR) i klatki kalibracyjne"),
                ("b", "• Pojedyncze ujęcie (np. jedna klatka nieba lub nocne miasto): możesz włączyć LENR (ON) — świetnie czyści hot pixele, ale podwaja czas ekspozycji.\n"
                      "• Stackowanie Drogi Mlecznej / Deep-Sky: WYŁĄCZ LENR (OFF)! Po sesji załóż dekielek i zrób osobno 10–20 klatek „dark” (identyczny czas, ISO i zbliżona temperatura) — nie tracisz czasu pod czystym niebem.\n"
                      "• Startrails: bezwzględnie WYŁĄCZ LENR (OFF) — inaczej po każdej klatce powstanie przerwa i zamiast ciągłych łuków wyjdzie linia przerywana."),
                ("h", "Skala Bortle'a, realia miasta, Księżyc i balans bieli"),
                ("b", "• W dużym mieście (Bortle 7–9) Droga Mleczna ginie w łunie — zamiast niej fotografuj Księżyc, koniunkcje, jasne gwiazdozbiory albo Startrails (krótkie klatki 5–15 s, f/4–f/5.6, ISO 100–400, składane w stack). Zobaczysz jednak wyraźnie mniej gwiazd niż w symulatorach, a tło będzie wymagało przyciemnienia w obróbce.\n"
                      "• Pełnia Księżyca oświetlana jest bezpośrednim Słońcem — zacznij od reguły Looney f/11 (ISO 100, f/11, 1/100 s). Przy kwadrach lub wąskim sierpie dodaj odpowiednio ok. +1 do +2 EV światła.\n"
                      "• Na wielogodzinne sesje zabierz zapasowe akumulatory, chroń przednią soczewkę przed rosą/szronem (osłona lub opaska grzewcza), a klatki z samolotami i chmurami odrzuć przed stackowaniem.\n"
                      "• Balans bieli: dobry punkt startowy dla nocnego nieba to 3800–4200 K (w RAW łatwo go później dostroić)."),
            ),
        ),
        (
            "city_night",
            "3. Miasto — Noc",
            (
                ("h", "Niebieska godzina (Blue Hour) zamiast północy"),
                ("b", "• Wyjdź na statyw 15–30 minut po zachodzie słońca (lub przed wschodem). Najlepsze okno trwa krótko — zwykle 15–25 minut — a jasność nieba spada wtedy bardzo szybko, więc regularnie kontroluj czas i histogram.\n"
                      "• Kobaltowe niebo nadal ma detal i świetnie kontrastuje z ciepłym światłem latarni oraz okien zamiast czarnej plamy nad dachami."),
                ("h", "Gwiazdki na latarniach (starbursts) vs dyfrakcja"),
                ("b", "• Przymknięcie przysłony do f/11–f/16 zamienia punktowe źródła światła w ostre promienie.\n"
                      "• Parzysta liczba listków przysłony daje tyle samo promieni; nieparzysta — podwójną liczbę.\n"
                      "• Złoty środek między ostrością detalu a gwiazdkami to często f/8–f/11; po f/16 sięgaj wtedy, gdy ważniejszy od idealnej ostrości na 100% jest długi, wyraźny efekt promieni."),
                ("h", "Smugi świateł (light trails) i mieszanie klatek"),
                ("b", "• Zacznij od ISO 100, f/11–f/16 i czasu 4–15 s. Wyzwól migawkę w momencie, gdy auta ruszają lub wchodzą w zakręt.\n"
                      "• Zamiast jednej bardzo długiej klatki przepalającej elewacje, zrób kilka krótszych i połącz je w trybie Lighten — światła samochodów zbudują ciągłą wstęgę przy zachowaniu czystych budynków."),
                ("h", "Dynamika tonalna, bracketing i balans bieli"),
                ("b", "• Nocne ulice mają ogromną rozpiętość między jasnymi neonami a ciemnymi bramami. Ustaw bracketing ekspozycji (3–5 klatek co ±2 EV), żeby uratować zarówno światła witryn, jak i szczegóły w cieniach.\n"
                      "• Przy mieszanym oświetleniu (pomarańczowe lampy sodowe i chłodne LED-y) fotografuj w RAW — jako punkt startowy sprawdza się 3200–4000 K."),
                ("h", "Pionowe linie i ultraszeroki kąt"),
                ("b", "• Zadarcie obiektywu w górę powoduje „walenie się” budynków do środka. Wypoziomuj aparat dokładnie w osi (poziomica w wizjerze lub na sankach), stań nieco dalej i zostaw więcej dołu — nadmiar wytniesz w domu, zachowując proste wieże i kamienice."),
                ("h", "Tryb BULB, bliki, stabilizacja i LENR"),
                ("b", "• Powyżej 30 s przełącz aparat na BULB z wężykiem lub pilotem IR.\n"
                      "• Na noc zdejmij filtr UV/ochronny (ogranicza odbite duszki od latarni), załóż osłonę przeciwsłoneczną, wyłącz Auto ISO i WYŁĄCZ stabilizację na statywie.\n"
                      "• Przy pojedynczych ujęciach miasta redukcja szumu długich czasów (LENR ON) skutecznie czyści hot pixele — pamiętaj tylko, że podwaja czas oczekiwania po każdym zdjęciu."),
            ),
        ),
        (
            "city_day",
            "4. Miasto — Dzień",
            (
                ("h", "Kiedy wychodzić na miasto za dnia"),
                ("b", "• Do klasycznej architektury unikaj ostrego południowego słońca (głębokie, ciężkie cienie — dobre raczej do minimalistycznej geometrii). Najczystsze światło daje złota godzina, niskie światło boczne oraz lekko pochmurny dzień działający jak wielki dyfuzor."),
                ("h", "Reguła Sunny 16 i równoważność ekspozycji"),
                ("c", "Ostre słońce:  f/16  |  czas ≈ 1 / ISO  (ISO 100 → 1/100 s)\n"
                      "Równoważnik:   f/16, 1/100 s  ≡  f/11, 1/200 s  ≡  f/8, 1/400 s\n"
                      "Lekkie chmury: f/11  |  Pochmurno: f/8  |  Gęste chmury / cień: f/5.6"),
                ("b", "• Zamiast bezkrytycznie zostawiać f/16 (ryzyko utraty detalu przez dyfrakcję), na współczesnej cyfrówce często lepiej przeliczyć ekspozycję na f/8 i krótszy czas — uzyskasz najwyższą ostrość szkła."),
                ("h", "Filtr polaryzacyjny (CPL) i filtry szare (ND)"),
                ("b", "• CPL gasi odblaski w szybach i wodzie oraz pogłębia błękit nieba (najsilniej ok. 90° od słońca). Na ultraszerokim kącie (10–16 mm APS-C / 14–24 mm FF) uważaj na nierówny, ciemniejszy pas na niebie.\n"
                      "• ND8 (+3 EV) = 8× dłuższy czas, ND16 (+4 EV) = 16×, ND64 (+6 EV) = 64×, ND1000 (+10 EV) = 1024× (np. 1/125 s → 8 s, 1/250 s → 4 s).\n"
                      "• Przy mocnym ND1000 zawsze najpierw wykadruj i ustaw ostrość w MF, a dopiero potem wkręć filtr. W lustrzance zasłoń muszlę wizjera optycznego — w pełnym słońcu przez wizjer potrafi wpadać boczne światło i psuć ekspozycję."),
                ("h", "Zdjęcia z ręki, ruch i ochrona świateł"),
                ("b", "• Przybliżony bezpieczny czas bez stabilizacji: ok. 1 / (f × crop) s; na gęstych matrycach (24–45 MP) lub bez stabilizacji warto skrócić go do 1 / (1.5–2 × f × crop).\n"
                      "• Orientacyjne czasy na ruch: statyczny detal 1/125 s, spacerowicze 1/250 s, rowery i auta 1/500–1/1000 s, celowe panoramowanie 1/30–1/60 s.\n"
                      "• W słonecznym kontraście używaj najniższego natywnego ISO (100 / 200) dla maksymalnej dynamiki i nie bój się korekty −0.3 do −0.7 EV, żeby obronić białe chmury oraz jasne fasady."),
            ),
        ),
        (
            "focus",
            "5. Ostrość, głębia i dyfrakcja",
            (
                ("h", "Odległość hiperfokalna vs zasada „1/3 kadru”"),
                ("b", "• Krążek rozproszenia (CoC, c) opisuje umowną granicę „akceptowalnej” ostrości — w tym module liczony jest klasycznie jako przekątna_matrycy / 1500.\n"
                      "• Porada „wyostrz na 1/3” bywa myląca: rozkład głębi ostrości zbliża się do 50/50 na krótkich dystansach i teleobiektywach, a przy szerokim kącie blisko hiperfokalnej strefa ostra ucieka znacznie dalej w głąb (często 1/4–1/6 dystansu).\n"
                      "• Na monitorach wysokiej rozdzielczości (100%) klasyczna hiperfokalna bywa nieco optymistyczna — przy architekturze i krajobrazie ostrzenie minimalnie dalej niż H (albo przymknięcie o 1 działkę) daje pewniejszy ostry horyzont."),
                ("c", "H = f² / (N × c) + f    |    zakres ostry na H: od H/2 do ∞"),
                ("h", "Pułapka dyfrakcji (krążek Airy'ego i próg DLA)"),
                ("b", "• Światło uginające się na listkach przysłony zamienia idealny punkt w plamkę Airy'ego. Gdy przekracza ona ok. dwukrotność piksela (próg DLA dla zielonego światła λ = 550 nm), mikrokontrast na 100% zaczyna mięknąć.\n"
                      "• Przykładowe progi DLA z presetów tego modułu:\n"
                      "  – APS-C 12.4 MP (p ≈ 5.47 µm): DLA ≈ f/8.2\n"
                      "  – APS-C 24 MP (p ≈ 3.91 µm): DLA ≈ f/5.8\n"
                      "  – Full Frame 24 MP (p ≈ 6.00 µm): DLA ≈ f/8.9\n"
                      "  – Full Frame 45 MP (p ≈ 4.38 µm): DLA ≈ f/6.5\n"
                      "  – Micro 4/3 20 MP (p ≈ 3.35 µm): DLA ≈ f/5.0\n"
                      "• Przekroczenie DLA nie psuje zdjęcia od razu — to dopiero początek łagodnego mięknięcia. Dla architektury i krajobrazu praktycznym kompromisem między głębią a detalem zwykle pozostaje f/8–f/11."),
                ("c", "d_Airy ≈ 2.44 × λ × N = 1.342 × N  [µm]   |   DLA ≈ 2 × p / 1.342"),
                ("h", "Rogi kadru, koma i sweet spot obiektywu"),
                ("b", "• Większość zoomów i jaśniejszych stałek zauważalnie poprawia ostrość narożników, zmniejsza winietowanie oraz aberracje (w astrofoto także komę gwiazd!) po przymknięciu o 1–2 EV względem pełnego otwarcia."),
            ),
        ),
        (
            "gear",
            "6. Statyw, energia i bezpieczeństwo",
            (
                ("h", "Stabilność statywu i wyzwalanie bez drgań"),
                ("b", "• Rozsuwaj najpierw najgrubsze górne sekcje nóg, a cienką kolumnę centralną zostaw opuszczoną. Na wietrze dociążenie haka pomaga tylko wtedy, gdy torba sama nie buja się jak wahadło.\n"
                      "• Wyłącz stabilizację obrazu (IBIS/SR/VR/IS) na statywie — na długich czasach potrafi sama wprowadzić mikroporuszenia.\n"
                      "• Hierarchia wyzwalania: wężyk lub pilot IR → samowyzwalacz 2 s (w strefie 1/15–1 s szczególnie pomaga podniesienie lustra MUP lub elektroniczna pierwsza kurtyna migawki)."),
                ("h", "Baterie, mróz i kondensacja pary"),
                ("b", "• Mróz błyskawicznie obniża wydajność ogniw — zapasowe akumulatory noś w wewnętrznej kieszeni przy ciele.\n"
                      "• Po powrocie z zimna włóż aparat do zamkniętej torby (lub szczelnego worka) jeszcze na zewnątrz i nie otwieraj jej przez 1–2 godziny — wilgoć skropli się na torbie, nie na elektronice ani wewnątrz obiektywu.\n"
                      "• Podczas wilgotnych nocy przydaje się opaska grzewcza na obiektywie albo chociaż głęboka osłona przeciwsłoneczna."),
                ("h", "Ochrona optyki i zmiana obiektywu"),
                ("b", "• Przed przetarciem soczewki mikrofibrą zawsze zdmuchnij piasek i pył gruszką — inaczej łatwo porysujesz powłoki.\n"
                      "• Obiektywy zmieniaj osłonięty od wiatru, z bagnetem korpusu skierowanym lekko w dół."),
                ("h", "Kultura astro i bezpieczeństwo w mieście"),
                ("b", "• Na miejscówkach astro używaj wyłącznie przyciemnionego czerwonego światła — białe psuje adaptację wzroku na 20–30 minut i rujnuje klatki innych fotografów.\n"
                      "• W mieście nie blokuj przejść ani dróg rowerowych, pilnuj paska w tłumie i zawsze zakładaj osłonę przeciwsłoneczną, która chroni też przednią soczewkę przed uderzeniem."),
            ),
        ),
    ),
    "en": (
        (
            "sensor",
            "1. DSLR, Sensor & RAW",
            (
                ("h", "Crop Factor, FOV & the \"Zoom\" Myth"),
                ("b", "• Focal length (e.g., 10 mm or 50 mm) is a physical property of the lens and does not change when mounted on a different sensor.\n"
                      "• Smaller sensors (APS-C 1.5× / 1.6×, Micro 4/3 2×) simply crop the image circle, giving the field of view of a longer lens on full frame (f_eq = f × crop).\n"
                      "• Surface exposure brightness at e.g. f/2.8 stays identical across sensor sizes, while depth of field behaves like f-number multiplied by crop factor (e.g. f/2.8 on APS-C ≈ f/4.2 on FF for DoF)."),
                ("h", "Pixel Pitch, Noise & Sensor Generation"),
                ("b", "• Classic 12 MP APS-C DSLRs have large ~5.5 µm pixels that capture plenty of photons per photosite, keeping them surprisingly capable for night skies.\n"
                      "• Denser 24–60 MP sensors resolve finer detail but show star trailing sooner (stars cross pixels faster) and reach diffraction earlier.\n"
                      "• Total captured light depends on full sensor area and lens entrance pupil rather than pixel size alone — modern BSI and dual-gain sensors often offset smaller pixels with lower read noise."),
                ("h", "Why RAW Beats JPEG in Tough Light"),
                ("b", "• JPEG is 8-bit per channel (256 levels) with baked contrast, sharpening, and noise reduction — blown streetlamps or bright clouds cannot be recovered.\n"
                      "• RAW (PEF/DNG/NEF/CR2/ARW/RAF/RW2/ORF) stores 12–14 bits of linear sensor data (4096–16384 levels) for highlight recovery, clean shadow lifting, flexible white balance, and compression-free astro stacking.\n"
                      "• JPEG is fine in even daylight, but for night, city contrast, and astro always shoot RAW (or RAW+JPEG)."),
                ("h", "Histogram (Luminance vs RGB) & ETTR"),
                ("b", "• Never trust LCD brightness in the dark — dark-adapted eyes make shots look brighter than they really are.\n"
                      "• Enable the histogram and highlight warnings (blinkies). A combined luminance graph can hide clipping inside a single RGB channel (red neon signs, orange sodium lamps, or bright blue sky).\n"
                      "• Keep daylight highlights off the right wall; for Milky Way shots aim for the sky peak roughly 1/4–1/3 from the left edge."),
                ("h", "Smartphones vs Interchangeable-Lens Cameras"),
                ("b", "• Phones compensate for tiny sensors by auto-stacking short exposures (computational HDR / Night mode). Great for quick snapshots, though aggressive sharpening can smear subtle sky gradients and there is no true variable iris.\n"
                      "• Dedicated cameras give full control over depth of field, lamp starbursts, CPL/ND filters, and clean optical rendering without digital halos."),
            ),
        ),
        (
            "astro",
            "2. Tripod Astrophotography",
            (
                ("h", "Why Rule of 500 Fails & NPF Wins"),
                ("b", "• Rule of 500 was designed for small 35 mm film prints and ignores both sensor resolution and aperture. On modern screens at 100% zoom it produces visible streaks. Rules of 300 or 200 are safer, yet still rough guesses.\n"
                      "• The NPF rule (Frédéric Michaud) uses real focal length f (mm, NO crop multiplier), aperture N (number only, e.g. 3.5), pixel pitch p (µm: sensor_w_mm × 1000 / image_w_px), and target declination δ.\n"
                      "• Watch out for the simplified web formula (35×N + 30×p) / (f × cos(δ)) — it is significantly looser, closer to k = 2 than strict 100% pinpoints.\n"
                      "• Frame-corner NPF: this planner calculates exposure for the frame center. With ultra-wide lenses aimed near a celestial pole, frame corners sit closer to the equator and trail much faster (check them separately in the Startrails planner)."),
                ("c", "t_NPF = k × (16.856×N + 0.0997×f + 13.713×p) / (f × cos(δ))\n"
                      "k = 1 → pinpoint stars (100%)  |  k = 2 → slight oval, brighter subs\n"
                      "t_500 = 500 / (f × crop)  |  t_simple = (35×N + 30×p) / (f × cos(δ))"),
                ("h", "Declination (δ) — Where Stars Trail Fastest (Both Hemispheres)"),
                ("b", "• Only the absolute value |δ| matters, symmetrically for northern and southern skies:\n"
                      "• Celestial equator (δ ≈ 0°): cos(0°) = 1.00 — fastest drift (e.g. Orion's Belt). Default to 0° for ultra-wide shots reaching close to the equator.\n"
                      "• |δ| = 20–30° (e.g. Milky Way core δ ≈ −25° to −29°): cos(20°) ≈ 0.94 (+6% time), cos(30°) ≈ 0.87 (+15% time).\n"
                      "• |δ| = 45°: cos(45°) ≈ 0.71 (+41% time)  |  |δ| = 60°: cos(60°) = 0.50 (2× longer at center).\n"
                      "• |δ| = 75°: cos(75°) ≈ 0.26 (3.9×)  |  |δ| = 85°: cos(85°) ≈ 0.09 (11.5×).\n"
                      "• Near poles (Polaris δ ≈ +89.3°; Sigma Octantis δ ≈ −89°): center stars barely move, yet the calculator safely clamps math at 88° (stepper to 85°), and corner sharpness still governs the whole frame."),
                ("h", "Manual Focus & Camera Prep"),
                ("b", "• Autofocus almost always fails on stars. Switch both lens and body to MF and turn OFF stabilization (SR/IBIS/VR/IS/OS) on a tripod.\n"
                      "• Do not slam the focus ring hard against the ∞ stop — most modern lenses focus past infinity.\n"
                      "• Enable Live View, point at a bright star, zoom 10×, and dial until the star shrinks to the smallest, crispest point without color fringing.\n"
                      "• If focusing on a distant light: 150–200 m may work for 10–14 mm, whereas lenses ≥ 50 mm need at least 0.5–1 km (or always a real star).\n"
                      "• Tape the focus ring (and zoom ring if it creeps) with painter's tape. Re-check focus midway through if temperatures drop sharply."),
                ("h", "Exposure, ISO & Night Histogram"),
                ("b", "• Higher ISO amplifies readout signal without gathering more photons. Under dark skies ISO 800–3200 usually works well; under light pollution drop to ISO 100–400 so skyglow doesn't clip the background.\n"
                      "• Shoot RAW only and place the sky background peak roughly 1/4–1/3 across the histogram from the left."),
                ("h", "Stacking — Two Very Different Modes"),
                ("b", "• Noise-reduction stack (Milky Way, constellations): e.g. 20–60 subs at 10–15 s blended in Sequator (can freeze the horizon), DeepSkyStacker, or Siril. For random noise at matched exposures, SNR grows as √N (√16 = ×4, √25 = ×5). Stacking cannot fix clipped backgrounds or soft focus.\n"
                      "• Startrails stack: 100–300 short frames (10–30 s under dark skies or 5–15 s in the city) blended with Lighten / Maximum mode (StarStaX, Sequator). Keep gaps at 0–1 s so star arcs stay continuous."),
                ("h", "Long-Exposure Noise Reduction (LENR) & Calibration"),
                ("b", "• Single shot (one sky frame or night cityscape): LENR ON cleanly removes hot pixels, though it doubles total exposure time.\n"
                      "• Milky Way / deep-sky stacking: turn LENR OFF! Capture 10–20 dark frames afterward with the lens cap on (same shutter, ISO, and approximate temperature) so you don't waste clear-sky time.\n"
                      "• Startrails: strictly turn LENR OFF — otherwise every blank dark interval breaks your arcs into dashed lines."),
                ("h", "Bortle Scale, City Reality, Moon & White Balance"),
                ("b", "• Under bright city skies (Bortle 7–9) the Milky Way disappears in glow — shoot the Moon, conjunctions, bright constellations, or Startrails (5–15 s subs, f/4–f/5.6, ISO 100–400 stacked). Real city images capture far fewer stars than simulators draw and need darker black-point tuning in post.\n"
                      "• The Full Moon is lit by direct sunlight — start with the Looney f/11 rule (ISO 100, f/11, 1/100 s). Add roughly +1 to +2 EV for quarter or thin crescent phases.\n"
                      "• Bring spare batteries for long cold runs, protect the front element from dew/frost (lens hood or dew heater), and drop frames with planes or clouds before stacking.\n"
                      "• White balance: 3800–4200 K is a clean night-sky starting point (easy to refine in RAW)."),
            ),
        ),
        (
            "city_night",
            "3. City — Night",
            (
                ("h", "Blue Hour Over Midnight"),
                ("b", "• Set up 15–30 min after sunset (or before sunrise). The sweet spot lasts only 15–25 minutes and sky brightness drops rapidly, so keep an eye on your shutter speed and histogram.\n"
                      "• Deep cobalt skies retain texture and balance warm streetlamps and windows far better than flat black midnight skies."),
                ("h", "Streetlamp Starbursts vs Diffraction"),
                ("b", "• Stopping down to f/11–f/16 turns point lights into sharp spikes.\n"
                      "• Even blade counts produce the same number of rays; odd blade counts produce double.\n"
                      "• f/8–f/11 often hits the sharpest balance, while f/16 favors dramatic longer spikes over peak 100% micro-detail."),
                ("h", "Light Trails & Frame Blending"),
                ("b", "• Start at ISO 100, f/11–f/16, and 4–15 s shutter speeds, triggering as cars pull away or round a curve.\n"
                      "• Blending several shorter exposures in Lighten mode builds dense, unbroken light ribbons without blowing out bright building facades."),
                ("h", "Dynamic Range, Bracketing & White Balance"),
                ("b", "• Night streets combine bright neon with deep shadows. Shoot exposure brackets (3–5 frames at ±2 EV) to keep both glowing signs and shadow detail.\n"
                      "• Mixed orange sodium and cool LED lamps make RAW essential; 3200–4000 K is a solid starting point."),
                ("h", "Vertical Lines & Ultra-Wide Framing"),
                ("b", "• Tilting up makes skyscrapers lean inward. Level the camera precisely, step back slightly, and crop excess foreground afterward so architectural verticals stay straight."),
                ("h", "BULB, Flares, Stabilization & LENR"),
                ("b", "• Use BULB + cable or IR remote beyond 30 s.\n"
                      "• Remove UV/protection filters at night to reduce ghost flares, keep a lens hood mounted, disable Auto ISO, and turn OFF stabilization on a tripod.\n"
                      "• For single night city exposures, LENR ON helps erase hot pixels as long as you don't mind waiting twice as long per shot."),
            ),
        ),
        (
            "city_day",
            "4. City — Day",
            (
                ("h", "Timing & Urban Light"),
                ("b", "• Avoid harsh overhead midday sun for classic facades (better suited to stark geometry). Golden hour, low side light, and light overcast clouds (a giant softbox) produce cleaner tonal transitions."),
                ("h", "Sunny 16 & Equivalent Exposures"),
                ("c", "Direct sun:    f/16  |  shutter ≈ 1 / ISO  (ISO 100 → 1/100 s)\n"
                      "Equivalents:   f/16, 1/100 s  ≡  f/11, 1/200 s  ≡  f/8, 1/400 s\n"
                      "Light clouds:  f/11  |  Overcast: f/8  |  Heavy clouds / shade: f/5.6"),
                ("b", "• On digital sensors, swapping f/16 for the equivalent f/8 + faster shutter avoids unnecessary diffraction softening and hits most lenses' sweet spot."),
                ("h", "CPL & Neutral Density (ND) Filters"),
                ("b", "• CPL cuts window and water glare while deepening skies (strongest 90° from the sun). On ultra-wide glass (10–16 mm APS-C / 14–24 mm FF), watch for uneven dark sky banding.\n"
                      "• ND8 (+3 EV) = 8× longer shutter, ND16 (+4 EV) = 16×, ND64 (+6 EV) = 64×, ND1000 (+10 EV) = 1024× (e.g. 1/125 s → 8 s, 1/250 s → 4 s).\n"
                      "• With strong ND1000 glass, compose and lock MF BEFORE threading the filter on. On DSLRs, cover the optical viewfinder eyepiece to block stray sunlight leaking onto the sensor."),
                ("h", "Handheld Limits, Motion & Highlight Safety"),
                ("b", "• Classic unstabilized handheld baseline: ~1 / (f × crop) s; on dense 24–45 MP bodies, favor 1 / (1.5–2 × f × crop) for crisp 100% viewing.\n"
                      "• Motion benchmarks: static street 1/125 s, pedestrians 1/250 s, cyclists/cars 1/500–1/1000 s, intentional panning 1/30–1/60 s.\n"
                      "• Use base native ISO (100 / 200) for maximum dynamic range, and consider −0.3 to −0.7 EV in harsh sunlight to protect white clouds and pale stone."),
            ),
        ),
        (
            "focus",
            "5. Focus, DoF & Diffraction",
            (
                ("h", "Hyperfocal Distance vs the \"1/3 Rule\""),
                ("b", "• Circle of Confusion (CoC, c) defines the threshold of acceptable sharpness — computed in this tool as sensor_diagonal / 1500.\n"
                      "• The \"focus one-third in\" tip often breaks down: DoF shifts toward 50/50 at close or telephoto ranges, while on wide lenses near hyperfocal it extends much further behind (often closer to 1/4–1/6 of the distance).\n"
                      "• For crisp horizons on high-MP monitors at 100%, classic hyperfocal tables can look slightly optimistic — focusing marginally past H (or stopping down 1 stop) gives extra safety."),
                ("c", "H = f² / (N × c) + f    |    sharp zone at H: from H/2 to ∞"),
                ("h", "Diffraction Trap (Airy Disk & DLA)"),
                ("b", "• Light bending past aperture blades turns a point source into an Airy disk. Once it reaches roughly twice the pixel pitch (DLA at λ = 550 nm green light), 100% micro-contrast begins to soften.\n"
                      "• Approximate DLA thresholds for presets in this module:\n"
                      "  – APS-C 12.4 MP (p ≈ 5.47 µm): DLA ≈ f/8.2\n"
                      "  – APS-C 24 MP (p ≈ 3.91 µm): DLA ≈ f/5.8\n"
                      "  – Full Frame 24 MP (p ≈ 6.00 µm): DLA ≈ f/8.9\n"
                      "  – Full Frame 45 MP (p ≈ 4.38 µm): DLA ≈ f/6.5\n"
                      "  – Micro 4/3 20 MP (p ≈ 3.35 µm): DLA ≈ f/5.0\n"
                      "• Crossing DLA does not ruin images immediately — it marks the onset of gradual softening. For city architecture and landscapes, f/8–f/11 remains a solid real-world compromise."),
                ("c", "d_Airy ≈ 2.44 × λ × N = 1.342 × N  [µm]   |   DLA ≈ 2 × p / 1.342"),
                ("h", "Frame Corners, Coma & Lens Sweet Spot"),
                ("b", "• Stopping down 1–2 EV from wide open noticeably improves edge sharpness, vignetting, chromatic aberration — and star coma in astro corners — on most zooms and fast primes."),
            ),
        ),
        (
            "gear",
            "6. Tripod, Power & Safety",
            (
                ("h", "Tripod Stability & Vibration-Free Release"),
                ("b", "• Extend the thickest upper leg sections first and keep the slim center column lowered. Hanging weight beneath helps in wind only if the bag itself isn't swinging like a pendulum.\n"
                      "• Disable stabilization (IBIS/SR/VR/IS) on a tripod — on long exposures it can introduce micro-blur.\n"
                      "• Release hierarchy: cable or IR remote → 2 s self-timer (mirror lock-up / MUP or electronic front-curtain shutter helps most in the 1/15–1 s vibration zone)."),
                ("h", "Cold Batteries & Condensation"),
                ("b", "• Freezing air saps battery capacity quickly — keep spares inside a warm inner pocket.\n"
                      "• Before bringing cold gear indoors, seal it inside a closed bag or zip pouch and wait 1–2 hours without opening it — moisture condenses on the bag instead of inside the body or lens.\n"
                      "• On damp nights, a dew heater strip (or at least a deep lens hood) helps keep the front glass clear."),
                ("h", "Optics Care & Lens Changes"),
                ("b", "• Always use an air blower to clear grit before touching glass with a microfiber cloth to avoid scratching coatings.\n"
                      "• Shield the camera from wind and angle the lens mount slightly downward when swapping lenses outdoors."),
                ("h", "Dark-Site Etiquette & City Safety"),
                ("b", "• At astro spots use dimmed red light only — white beams ruin night vision for 20–30 minutes and spoil nearby photographers' frames.\n"
                      "• Keep city walkways and bike lanes clear, mind your camera strap in crowds, and leave the lens hood on as impact protection."),
            ),
        ),
    ),
}


def _resolve_lang(explicit_lang=None) -> str:
    """[PL] Ustala język UI z argumentu, CLI (--lang) lub SAKS_LANG. / [EN] Resolves UI language."""
    if explicit_lang in ("pl", "en"):
        return explicit_lang
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", default=None)
    args, _ = parser.parse_known_args()
    candidate = (args.lang or os.environ.get("SAKS_LANG") or "pl").strip().lower()
    return "en" if candidate.startswith("en") else "pl"


def _verify_session(parent=None) -> bool:
    """[PL] Strażnik SAKS_SESSION_KEY. / [EN] SAKS_SESSION_KEY session guard."""
    if os.environ.get("SAKS_SESSION_KEY", "").strip():
        return True
    from tkinter import messagebox

    temp_root = None
    if parent is None:
        temp_root = tk.Tk()
        temp_root.withdraw()
    try:
        launch_login = messagebox.askyesno(
            "SAKS Beta — Login",
            "Wymagany jest login (login.py). Czy uruchomić teraz?\n\n"
            "Login (login.py) is required. Launch now?",
            parent=parent or temp_root,
        )
        if launch_login:
            login_candidates = [BASE_DIR / "login.py", _SCRIPT_DIR / "login.py"]
            login_script = next((p for p in login_candidates if p.is_file()), None)
            if login_script is not None:
                subprocess.Popen(
                    [sys.executable, str(login_script)],
                    cwd=str(login_script.parent),
                ) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta — Login",
                    "Nie znaleziono pliku login.py.\nlogin.py file not found.",
                    parent=parent or temp_root,
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()
    return False


# --- Funkcje pomocnicze: kolory, formatowanie i fizyka optyki ---


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    s = hx.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, int(round(r))))
    gi = max(0, min(255, int(round(g))))
    bi = max(0, min(255, int(round(b))))
    return f"#{ri:02x}{gi:02x}{bi:02x}"


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _expose_color(base_hex: str, ev_delta: float) -> str:
    """
    [PL] Symuluje wpływ odchyłki ekspozycji ΔEV na jasność koloru RGB (krzywa gamma).
    [EN] Simulates exposure shift ΔEV on an RGB hex color using a gentle tone curve.
    """
    clamped = max(-4.5, min(4.0, ev_delta))
    if clamped < 0.0:
        factor = 2.0 ** (clamped * 0.72)
        return _lerp_hex("#030508", base_hex, factor)
    if clamped > 0.0:
        blend = 1.0 - (2.0 ** (-clamped * 0.65))
        return _lerp_hex(base_hex, "#f8fafc", blend)
    return base_hex


def _nearest_index(seq: tuple, value: float) -> int:
    if all(x > 0 for x in seq):
        return min(
            range(len(seq)),
            key=lambda i: abs(math.log(max(1e-6, seq[i])) - math.log(max(1e-6, value))),
        )
    return min(range(len(seq)), key=lambda i: abs(seq[i] - value))


def _format_shutter(seconds: float) -> str:
    if seconds <= 0.0:
        return "—"
    if seconds < 0.000125:
        return "1/8000 s"
    if seconds < 0.45:
        denom = max(2, int(round(1.0 / seconds)))
        return f"1/{denom} s"
    if seconds < 2.0:
        return f"{seconds:.1f} s" if abs(seconds - round(seconds)) > 0.05 else f"{seconds:.0f} s"
    if seconds < 60.0:
        return f"{seconds:.0f} s" if abs(seconds - round(seconds)) < 0.05 else f"{seconds:.1f} s"
    total_s = int(round(seconds))
    if total_s < 3600:
        mins, rem = divmod(total_s, 60)
        return f"{mins}m {rem:02d}s" if rem else f"{mins} min"
    hrs, rem = divmod(total_s, 3600)
    return f"{hrs}h {rem // 60:02d}m"


def _format_dist(meters: float) -> str:
    if math.isinf(meters):
        return "∞"
    if meters < 1.0:
        return f"{meters * 100.0:.0f} cm"
    if meters < 10.0:
        return f"{meters:.1f} m"
    if meters < 1000.0:
        return f"{meters:.0f} m"
    return f"{meters / 1000.0:.1f} km"


def _compute_all(
    mode: str,
    scene: dict,
    sensor_tuple: tuple,
    focal_mm: float,
    aperture: float,
    decl_deg: float,
    dist_m: float,
    iso: int,
    nd_stops: float,
    shutter_s: float,
    frames: int,
    lang: str,
) -> dict:
    """
    [PL] Wylicza parametry optyczne oraz rzeczywistą ocenę jakości zdjęcia (/100).
    [EN] Computes optics metrics and live photo quality diagnostics (/100).
    """
    _sid, s_pl, s_en, w_mm, h_mm, crop, mp, clean_iso = sensor_tuple
    scene_ev100 = scene["ev"]
    is_moon_disk = scene["id"] == "moon_disk"
    pl = lang == "pl"

    diag_mm = math.hypot(w_mm, h_mm)
    coc_mm = diag_mm / 1500.0
    aspect = w_mm / h_mm
    nx_px = math.sqrt(mp * 1_000_000.0 * aspect)
    pixel_pitch_um = (w_mm * 1000.0) / nx_px

    f_eq = focal_mm * crop
    fov_h = math.degrees(2.0 * math.atan(w_mm / (2.0 * focal_mm)))
    fov_v = math.degrees(2.0 * math.atan(h_mm / (2.0 * focal_mm)))
    fov_d = math.degrees(2.0 * math.atan(diag_mm / (2.0 * focal_mm)))

    pixel_scale = RAD_TO_ARCSEC * (pixel_pitch_um / 1000.0) / focal_mm
    cos_d = math.cos(math.radians(min(88.0, abs(decl_deg))))

    npf_base = (16.856 * aperture + 0.0997 * focal_mm + 13.713 * pixel_pitch_um) / (focal_mm * cos_d)
    npf_k1 = npf_base * 1.0
    npf_k2 = npf_base * 2.0
    rule_300 = 300.0 / f_eq
    rule_500 = 500.0 / f_eq

    def _trail_px(t_sec: float) -> float:
        return (SIDEREAL_ARCSEC_PER_SEC * t_sec * cos_d) / pixel_scale

    trail_user = _trail_px(shutter_s)
    trail_npf1 = _trail_px(npf_k1)
    trail_npf2 = _trail_px(npf_k2)
    trail_300 = _trail_px(rule_300)
    trail_500 = _trail_px(rule_500)

    total_int_s = shutter_s * max(1, frames)
    snr_gain = math.sqrt(max(1, frames))

    # Głębia ostrości (DoF) i hiperfokalna
    h_mm_val = (focal_mm * focal_mm) / (aperture * coc_mm) + focal_mm
    d_mm = max(focal_mm * 1.05, dist_m * 1000.0)
    denom_near = h_mm_val + d_mm - 2.0 * focal_mm
    near_mm = (d_mm * (h_mm_val - focal_mm) / denom_near) if denom_near > 0.0 else focal_mm
    if d_mm >= h_mm_val:
        far_m = math.inf
    else:
        far_m = ((d_mm * (h_mm_val - focal_mm)) / (h_mm_val - d_mm)) / 1000.0
    hyper_m = h_mm_val / 1000.0
    near_m = max(0.0, near_mm / 1000.0)

    # Dyfrakcja (krążek Airy'ego)
    airy_um = AIRY_CONST_UM * aperture
    dla_f = (2.0 * pixel_pitch_um) / AIRY_CONST_UM

    # Ekspozycja rzeczywista vs scena EV100
    t_eff = max(1e-6, shutter_s / (2.0 ** nd_stops))
    cam_ev100 = math.log2((aperture * aperture) / t_eff) - math.log2(iso / 100.0)
    ev_delta = scene_ev100 - cam_ev100

    t_scene_base = (aperture * aperture) / ((2.0 ** scene_ev100) * (iso / 100.0))
    t_scene_nd = t_scene_base * (2.0 ** nd_stops)
    handheld_s = 1.0 / max(1.0, f_eq)

    scene_w_m = 2.0 * dist_m * math.tan(math.radians(fov_h / 2.0))
    scene_h_m = 2.0 * dist_m * math.tan(math.radians(fov_v / 2.0))
    moons_across = fov_h / 0.52

    # --- Ocena jakości zdjęcia (4 osie 0..100) ---

    # 1) Ekspozycja (jasność kadru)
    aev = abs(ev_delta)
    if aev <= 0.45:
        q_exp = 100
        exp_lbl = "Idealnie" if pl else "Spot on"
    elif aev <= 1.0:
        q_exp = int(round(92 - (aev - 0.45) * 32))
        exp_lbl = f"{ev_delta:+.1f} EV (łatwa korekta)" if pl else f"{ev_delta:+.1f} EV (recoverable)"
    elif aev <= 2.2:
        q_exp = int(round(72 - (aev - 1.0) * 30))
        if ev_delta > 0:
            exp_lbl = f"{ev_delta:+.1f} EV (prześwietlone!)" if pl else f"{ev_delta:+.1f} EV (overexposed!)"
        else:
            exp_lbl = f"{ev_delta:+.1f} EV (ciemne cienie)" if pl else f"{ev_delta:+.1f} EV (dark shadows)"
    else:
        q_exp = max(5, int(round(36 - (aev - 2.2) * 14)))
        if ev_delta > 0:
            exp_lbl = f"{ev_delta:+.1f} EV (przepalone!)" if pl else f"{ev_delta:+.1f} EV (blown out!)"
        else:
            exp_lbl = f"{ev_delta:+.1f} EV (bardzo ciemno!)" if pl else f"{ev_delta:+.1f} EV (crushed dark!)"

    # 2) Szum / ISO
    stops_over_clean = math.log2(max(1.0, iso / clean_iso))
    shadow_push = max(0.0, (-ev_delta) - 0.5) * 0.85
    stack_bonus = math.log2(snr_gain) * 0.65 if (mode == "astro" and not is_moon_disk and frames > 1) else 0.0
    eff_noise_stops = stops_over_clean + shadow_push - stack_bonus

    if eff_noise_stops <= 0.0:
        q_noise = 100
        noise_lbl = "Czysto" if pl else "Very clean"
    elif eff_noise_stops <= 1.2:
        q_noise = int(round(94 - eff_noise_stops * 16))
        noise_lbl = "Lekkie ziarno" if pl else "Slight grain"
    elif eff_noise_stops <= 2.4:
        q_noise = int(round(75 - (eff_noise_stops - 1.2) * 24))
        noise_lbl = "Widoczny szum" if pl else "Visible noise"
    elif eff_noise_stops <= 3.6:
        q_noise = int(round(46 - (eff_noise_stops - 2.4) * 20))
        noise_lbl = "Mocny szum!" if pl else "Heavy noise!"
    else:
        q_noise = max(8, int(round(22 - (eff_noise_stops - 3.6) * 8)))
        noise_lbl = "Ziarno / utrata detalu" if pl else "Noisy / mushy"

    # 3) Ruch / Ślad gwiazd / Statyw
    if mode == "astro" and not is_moon_disk:
        if trail_user <= 2.2:
            q_motion = 100
            mot_lbl = "Punktowe" if pl else "Pinpoint"
        elif trail_user <= 3.8:
            q_motion = int(round(92 - (trail_user - 2.2) * 14))
            mot_lbl = "Lekki owal" if pl else "Slight oval"
        elif trail_user <= 6.5:
            q_motion = int(round(69 - (trail_user - 3.8) * 12))
            mot_lbl = f"Ślad {trail_user:.1f} px" if pl else f"Trail {trail_user:.1f} px"
        else:
            q_motion = max(10, int(round(36 - (trail_user - 6.5) * 2.4)))
            mot_lbl = f"Kreski {trail_user:.0f} px!" if pl else f"Streaks {trail_user:.0f} px!"
    elif is_moon_disk:
        if shutter_s <= 1 / 100:
            q_motion = 100
            mot_lbl = "Zamrożony" if pl else "Crisp Moon"
        elif shutter_s <= 1 / 20:
            q_motion = 78
            mot_lbl = "Lekkie ryzyko ruchu" if pl else "Slight shake risk"
        else:
            q_motion = max(18, int(round(55 - shutter_s * 12)))
            mot_lbl = "Poruszenie!" if pl else "Blurred!"
    elif mode == "city_night":
        if scene["id"] == "neon":
            if shutter_s <= handheld_s:
                q_motion = 100
                mot_lbl = "Z ręki pewne" if pl else "Steady handheld"
            elif shutter_s <= handheld_s * 4.0:
                q_motion = 80
                mot_lbl = "Wsparcie stabiliz./IBIS" if pl else "Needs IBIS"
            else:
                q_motion = 52
                mot_lbl = "Ryzyko poruszenia" if pl else "Shake risk"
        else:
            if shutter_s > 30.0:
                q_motion = 88
                mot_lbl = "Statyw + BULB" if pl else "Tripod + BULB"
            elif shutter_s >= 1.0:
                q_motion = 100
                mot_lbl = "Statyw (stabilnie)" if pl else "Tripod (solid)"
            else:
                q_motion = 92
                mot_lbl = "Krótki (mało smug)" if pl else "Short (few trails)"
    else:
        if scene["id"] == "nd_day" or nd_stops >= 6.0:
            if shutter_s >= 1.0:
                q_motion = 100
                mot_lbl = "Jedwabista woda (statyw)" if pl else "Silky motion (tripod)"
            else:
                q_motion = 84
                mot_lbl = "Częściowe rozmycie" if pl else "Partial blur"
        elif shutter_s <= handheld_s:
            q_motion = 100
            mot_lbl = "Z ręki pewne" if pl else "Sharp handheld"
        elif shutter_s <= handheld_s * 4.0:
            q_motion = 78
            mot_lbl = "Włącz IBIS / oprzyj" if pl else "Use IBIS / brace"
        else:
            q_motion = 45
            mot_lbl = "Statyw wymagany!" if pl else "Tripod needed!"

    # 4) Ostrość optyczna (dyfrakcja Airy'ego vs pixel pitch)
    ratio_dla = aperture / max(1.0, dla_f)
    if ratio_dla <= 1.05:
        q_sharp = 96 if (mode != "astro" and aperture <= 2.0) else 100
        sharp_lbl = "Sweet spot" if (aperture > 2.0 or mode == "astro") else ("Cienka głębia" if pl else "Thin DoF")
    elif ratio_dla <= 1.5:
        q_sharp = int(round(92 - (ratio_dla - 1.05) * 32))
        sharp_lbl = "Lekka dyfrakcja" if pl else "Mild diffraction"
    elif ratio_dla <= 2.2:
        q_sharp = int(round(77 - (ratio_dla - 1.5) * 32))
        sharp_lbl = "Miększy detal" if pl else "Softer detail"
    else:
        q_sharp = max(22, int(round(54 - (ratio_dla - 2.2) * 18)))
        sharp_lbl = "Silna dyfrakcja!" if pl else "Strong diffraction!"

    starburst_active = (mode == "city_night" and scene["id"] != "neon" and aperture >= 11.0)
    if starburst_active and q_sharp >= 55:
        sharp_lbl = (
            ("Gwiazdki" + (" (lek. dyfr.)" if ratio_dla > 1.2 else ""))
            if pl
            else ("Starbursts" + (" (mild diff.)" if ratio_dla > 1.2 else ""))
        )

    overall = int(round(q_exp * 0.36 + q_noise * 0.26 + q_motion * 0.24 + q_sharp * 0.14))
    overall = max(0, min(100, overall))

    return {
        "mode": mode,
        "scene": scene,
        "sensor_pl": s_pl,
        "sensor_en": s_en,
        "w_mm": w_mm,
        "h_mm": h_mm,
        "crop": crop,
        "mp": mp,
        "clean_iso": clean_iso,
        "coc_mm": coc_mm,
        "pixel_pitch_um": pixel_pitch_um,
        "focal_mm": focal_mm,
        "f_eq": f_eq,
        "aperture": aperture,
        "decl_deg": decl_deg,
        "dist_m": dist_m,
        "iso": iso,
        "scene_ev100": scene_ev100,
        "cam_ev100": cam_ev100,
        "ev_delta": ev_delta,
        "nd_stops": nd_stops,
        "shutter_s": shutter_s,
        "frames": frames,
        "fov_h": fov_h,
        "fov_v": fov_v,
        "fov_d": fov_d,
        "pixel_scale": pixel_scale,
        "npf_k1": npf_k1,
        "npf_k2": npf_k2,
        "rule_300": rule_300,
        "rule_500": rule_500,
        "trail_user": trail_user,
        "trail_npf1": trail_npf1,
        "trail_npf2": trail_npf2,
        "trail_300": trail_300,
        "trail_500": trail_500,
        "total_int_s": total_int_s,
        "snr_gain": snr_gain,
        "hyper_m": hyper_m,
        "near_m": near_m,
        "far_m": far_m,
        "airy_um": airy_um,
        "dla_f": dla_f,
        "t_scene_base": t_scene_base,
        "t_scene_nd": t_scene_nd,
        "handheld_s": handheld_s,
        "scene_w_m": scene_w_m,
        "scene_h_m": scene_h_m,
        "moons_across": moons_across,
        "q_exp": q_exp,
        "q_noise": q_noise,
        "q_motion": q_motion,
        "q_sharp": q_sharp,
        "exp_lbl": exp_lbl,
        "noise_lbl": noise_lbl,
        "mot_lbl": mot_lbl,
        "sharp_lbl": sharp_lbl,
        "eff_noise_stops": eff_noise_stops,
        "shadow_push": shadow_push,
        "starburst_active": starburst_active,
        "overall": overall,
    }


class PhotoPlannerApp:
    """
    [PL] Główne okno interaktywnego poradnika / symulatora foto i astrofoto w SAKS Beta.
    [EN] Main window class for the interactive Photo & Astro Mentor in SAKS Beta.
    """

    def __init__(self, root: tk.Tk | tk.Toplevel, lang: str = "pl"):
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"

        self._mode = "astro"           # "astro" | "city_night" | "city_day" | "guide" | "modules"
        self._last_plan_mode = "astro"
        self._viz_mode = "preview"     # "preview" | "npf" | "dof" | "fov" | "ev"
        self._active_tab = "coach"     # "coach" | "params" | "check"
        self._guide_idx = 0
        self._last_viz_size: tuple[int, int] = (0, 0)
        self._updating_combos = False
        self._check_states: dict[str, list[bool]] = {
            m: [False] * len(items) for m, items in CHECKLISTS.items()
        }
        self._module_paths: dict[str, Path] = {}

        self._sensor_idx = 2  # APS-C 1.5x classic 12.4 MP
        self._scene_idx = 0
        self._nd_idx = 0

        # Bieżące wartości ustawień (sterowane kliknięciem − / +)
        self._iso_val = 3200
        self._shutter_val = 15.0
        self._ap_val = 2.8
        self._focal_val = 14
        self._decl_val = 0
        self._dist_val = 100.0
        self._frames_val = 25

        self._last_action_pl = "Załadowano ustawienia startowe dla wybranej sceny."
        self._last_action_en = "Loaded starting settings for the selected scene."

        rng_star = random.Random(2026)
        self._stars = [
            (rng_star.random(), rng_star.random() * 0.62, rng_star.choice((1, 1, 1, 2, 2, 3)), rng_star.uniform(0.5, 1.0))
            for _ in range(110)
        ]
        rng_noise = random.Random(77)
        self._noise_dots = [
            (rng_noise.random(), rng_noise.random(), rng_noise.choice((-1, 1)))
            for _ in range(900)
        ]

        self._res: dict = {}

        # Zmienne Tk
        self.var_sensor_lbl = tk.StringVar()
        self.var_scene_lbl = tk.StringVar()
        self.var_nd_lbl = tk.StringVar()
        self.var_auto_nd = tk.BooleanVar(value=True)
        self.var_status = tk.StringVar(value="")

        self.var_val_labels: dict[str, tk.StringVar] = {
            k: tk.StringVar(value="")
            for k in ("iso", "shutter", "aperture", "focal", "decl", "frames", "dist")
        }
        self.var_step_hints: dict[str, tk.StringVar] = {
            k: tk.StringVar(value="")
            for k in ("iso", "shutter", "aperture", "focal", "decl", "frames", "dist")
        }

        self._configure_window()
        self._configure_ttk_styles()
        self._build_ui()
        self._load_scene_recommended(announce=False)
        self._populate_comboboxes()
        self._apply_mode_styles()
        self._apply_viz_styles()
        self._apply_tab_styles()
        self._refresh_all()
        self._set_status(self._t("status_ready"), FG_MUTED)

    def _t(self, key: str) -> str:
        return UI_TEXTS[self.lang][key]

    def _current_scene(self) -> dict:
        scenes = SCENE_PRESETS[self._last_plan_mode]
        self._scene_idx = min(self._scene_idx, len(scenes) - 1)
        return scenes[self._scene_idx]

    def _configure_window(self) -> None:
        self.root.title(self._t("title"))
        self.root.configure(bg=BG_MAIN)
        self.root.geometry("1080x700")
        self.root.minsize(950, 620)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Escape>", lambda _e: self._on_close())

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "SAKS.Treeview",
            background=BG_PANEL, fieldbackground=BG_PANEL, foreground=FG_TEXT,
            rowheight=22, borderwidth=0, font=("Segoe UI", 8),
        )
        style.map(
            "SAKS.Treeview",
            background=[("selected", ROW_SEL)], foreground=[("selected", "#ffffff")],
        )
        style.configure(
            "SAKS.Treeview.Heading",
            background=BTN_NEUTRAL, foreground=FG_TEXT, relief="flat",
            borderwidth=0, font=("Segoe UI", 8, "bold"), padding=(4, 3),
        )
        style.map("SAKS.Treeview.Heading", background=[("active", BTN_NEUTRAL_HOVER)])
        style.configure(
            "SAKS.Vertical.TScrollbar",
            background=BTN_NEUTRAL, troughcolor=BG_PANEL,
            bordercolor=BG_PANEL, arrowcolor=FG_MUTED,
        )
        style.configure(
            "SAKS.TCombobox",
            fieldbackground=BG_INPUT, background=BTN_NEUTRAL, foreground=FG_TEXT,
            arrowcolor=FG_TEXT, bordercolor=BORDER_COLOR,
            selectbackground=ROW_SEL, selectforeground="#ffffff",
        )
        style.map(
            "SAKS.TCombobox",
            fieldbackground=[("readonly", BG_INPUT)], foreground=[("readonly", FG_TEXT)],
        )

    def _on_close(self) -> None:
        self.root.destroy()

    # --- Budowa interfejsu ---

    def _build_ui(self) -> None:
        # 1. Nagłówek
        header = tk.Frame(self.root, bg=BG_MAIN)
        header.pack(side="top", fill="x", padx=18, pady=(8, 4))

        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box, text=self._t("title"), font=("Segoe UI", 13, "bold"),
            fg=ACCENT, bg=BG_MAIN, anchor="w",
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box, text=self._t("subtitle"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_subtitle.pack(fill="x")

        hdr_btns = tk.Frame(header, bg=BG_MAIN)
        hdr_btns.pack(side="right")

        self.btn_lang = tk.Button(
            hdr_btns, text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", padx=10, pady=3, cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close = tk.Button(
            hdr_btns, text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"), fg="#ffffff", bg=BTN_RED,
            activebackground="#b91c1c", activeforeground="#ffffff",
            relief="flat", padx=12, pady=3, cursor="hand2",
            command=self._on_close,
        )
        self.btn_close.pack(side="left")

        # 2. Pasek trybów + Przywróć zalecane
        mode_bar = tk.Frame(
            self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        mode_bar.pack(side="top", fill="x", padx=18, pady=(0, 6))

        inner_mode = tk.Frame(mode_bar, bg=BG_CARD)
        inner_mode.pack(fill="x", padx=10, pady=5)

        self.mode_buttons: dict[str, tk.Button] = {}
        for mid, tkey in (
            ("astro", "mode_astro"),
            ("city_night", "mode_city_night"),
            ("city_day", "mode_city_day"),
            ("guide", "mode_guide"),
            ("modules", "mode_modules"),
        ):
            btn = tk.Button(
                inner_mode, text=self._t(tkey), font=("Segoe UI", 8, "bold"),
                relief="flat", padx=14, pady=3, cursor="hand2",
                command=lambda m=mid: self._switch_mode(m),
            )
            btn.pack(side="left", padx=(0, 5))
            self.mode_buttons[mid] = btn

        self.btn_restore = tk.Button(
            inner_mode, text=self._t("btn_restore_rec"), font=("Segoe UI", 8, "bold"),
            fg="#ffffff", bg=BTN_GREEN, activebackground="#15803d",
            activeforeground="#ffffff", relief="flat", padx=12, pady=3,
            cursor="hand2", command=self._on_restore_recommended,
        )
        self.btn_restore.pack(side="right")

        # 3. Stopka pakowana PRZED obszarem głównym
        footer = tk.Frame(self.root, bg=BG_MAIN)
        footer.pack(side="bottom", fill="x", padx=18, pady=(0, 8))

        self.btn_copy_plan = tk.Button(
            footer, text=self._t("btn_copy_plan"), font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN, bg=ACCENT, activebackground="#7dd3fc",
            activeforeground=BG_MAIN, relief="flat", padx=12, pady=3,
            cursor="hand2", command=self._copy_plan,
        )
        self.btn_copy_plan.pack(side="right", padx=(6, 0))

        self.btn_reset_check = tk.Button(
            footer, text=self._t("btn_reset_check"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=10, pady=3,
            cursor="hand2", command=self._reset_checklist,
        )
        self.btn_reset_check.pack(side="right")

        self.lbl_status = tk.Label(
            footer, textvariable=self.var_status, font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w", width=1,
        )
        self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 4. Kontener główny
        self.main_frame = tk.Frame(self.root, bg=BG_MAIN)
        self.main_frame.pack(fill="both", expand=True, padx=18, pady=(0, 6))

        self._build_planner_view()
        self._build_guide_view()
        self._build_modules_view()
        self.planner_view.pack(fill="both", expand=True)

    def _build_planner_view(self) -> None:
        self.planner_view = tk.Frame(self.main_frame, bg=BG_MAIN)

        right_col = tk.Frame(self.planner_view, bg=BG_MAIN, width=386)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        q_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        q_card.pack(side="top", fill="x", pady=(0, 6))

        q_hdr = tk.Frame(q_card, bg=BG_CARD)
        q_hdr.pack(fill="x", padx=10, pady=(7, 3))

        self.lbl_score_title = tk.Label(
            q_hdr, text=self._t("score_title"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_score_title.pack(side="left")

        self.lbl_score_badge = tk.Label(
            q_hdr, text="— / 100", font=("Consolas", 10, "bold"),
            fg=STATUS_OK, bg=BG_PANEL, padx=8, pady=1,
        )
        self.lbl_score_badge.pack(side="right")

        self.lbl_verdict = tk.Label(
            q_card, text="", font=("Segoe UI", 9, "bold"),
            fg=STATUS_OK, bg=BG_CARD, anchor="w",
        )
        self.lbl_verdict.pack(fill="x", padx=10, pady=(0, 3))

        self.quality_canvas = tk.Canvas(
            q_card, bg=BG_CARD, height=98, highlightthickness=0, bd=0,
        )
        self.quality_canvas.pack(fill="x", padx=10, pady=(0, 6))

        data_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        data_card.pack(side="top", fill="both", expand=True)

        tab_bar = tk.Frame(data_card, bg=BG_CARD)
        tab_bar.pack(side="top", fill="x", padx=8, pady=(7, 5))

        self.tab_buttons: dict[str, tk.Button] = {}
        for tid, tkey in (
            ("coach", "tab_coach"),
            ("params", "tab_params"),
            ("check", "tab_check"),
        ):
            btn = tk.Button(
                tab_bar, text=self._t(tkey), font=("Segoe UI", 8, "bold"),
                relief="flat", padx=8, pady=3, cursor="hand2",
                command=lambda k=tid: self._switch_tab(k),
            )
            btn.pack(side="left", fill="x", expand=True, padx=1)
            self.tab_buttons[tid] = btn

        self.tab_content = tk.Frame(data_card, bg=BG_CARD)
        self.tab_content.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 8))

        self.coach_wrap = tk.Frame(
            self.tab_content, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.txt_coach = tk.Text(
            self.coach_wrap, bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 8),
            wrap="word", relief="flat", bd=0, padx=10, pady=8, state="disabled", cursor="arrow",
        )
        c_scroll = ttk.Scrollbar(
            self.coach_wrap, orient="vertical", command=self.txt_coach.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.txt_coach.configure(yscrollcommand=c_scroll.set)
        self.txt_coach.tag_configure("action", foreground=BG_MAIN, background=ACCENT, font=("Segoe UI", 8, "bold"), spacing3=4)
        self.txt_coach.tag_configure("hdr", foreground=ACCENT, font=("Segoe UI", 8, "bold"), spacing1=6, spacing3=2)
        self.txt_coach.tag_configure("ok", foreground=STATUS_OK, font=("Segoe UI", 8, "bold"), spacing3=2)
        self.txt_coach.tag_configure("warn", foreground=STATUS_WARN, font=("Segoe UI", 8, "bold"), spacing3=2)
        self.txt_coach.tag_configure("err", foreground=STATUS_ERR, font=("Segoe UI", 8, "bold"), spacing3=2)
        self.txt_coach.tag_configure("body", foreground=FG_TEXT, font=("Segoe UI", 8), spacing3=3)
        self.txt_coach.tag_configure("muted", foreground=FG_MUTED, font=("Segoe UI", 8), spacing3=2)
        self.txt_coach.pack(side="left", fill="both", expand=True)
        c_scroll.pack(side="right", fill="y")

        self.params_wrap = tk.Frame(
            self.tab_content, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.tree_res = ttk.Treeview(
            self.params_wrap, style="SAKS.Treeview", show="headings",
            columns=("param", "val"), selectmode="browse",
        )
        res_scroll = ttk.Scrollbar(
            self.params_wrap, orient="vertical", command=self.tree_res.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.tree_res.configure(yscrollcommand=res_scroll.set)
        self.tree_res.heading("param", text=self._t("col_param"), anchor="w")
        self.tree_res.heading("val", text=self._t("col_value"), anchor="e")
        self.tree_res.column("param", width=195, minwidth=120, anchor="w", stretch=True)
        self.tree_res.column("val", width=145, minwidth=95, anchor="e", stretch=False)
        self.tree_res.tag_configure("alt", background=ROW_ALT)
        self.tree_res.tag_configure("accent", foreground=ACCENT)
        self.tree_res.tag_configure("warn", foreground=STATUS_WARN)
        self.tree_res.tag_configure("ok", foreground=STATUS_OK)
        self.tree_res.tag_configure("err", foreground=STATUS_ERR)
        self.tree_res.pack(side="left", fill="both", expand=True)
        res_scroll.pack(side="right", fill="y")

        self.check_wrap = tk.Frame(
            self.tab_content, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.tree_check = ttk.Treeview(
            self.check_wrap, style="SAKS.Treeview", show="tree", selectmode="browse",
        )
        chk_scroll = ttk.Scrollbar(
            self.check_wrap, orient="vertical", command=self.tree_check.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.tree_check.configure(yscrollcommand=chk_scroll.set)
        self.tree_check.tag_configure("done", foreground=STATUS_OK)
        self.tree_check.tag_configure("alt", background=ROW_ALT)
        self.tree_check.bind("<ButtonRelease-1>", self._on_check_click)
        self.tree_check.bind("<space>", self._on_check_space)
        self.tree_check.pack(side="left", fill="both", expand=True)
        chk_scroll.pack(side="right", fill="y")

        self.coach_wrap.pack(fill="both", expand=True)

        left_card = tk.Frame(
            self.planner_view, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        top_sel = tk.Frame(left_card, bg=BG_CARD)
        top_sel.pack(side="top", fill="x", padx=10, pady=(8, 5))

        self.lbl_sensor = tk.Label(top_sel, text=self._t("lbl_sensor"), font=("Segoe UI", 8, "bold"), fg=FG_MUTED, bg=BG_CARD)
        self.lbl_sensor.pack(side="left", padx=(0, 4))
        self.cb_sensor = ttk.Combobox(
            top_sel, textvariable=self.var_sensor_lbl, state="readonly",
            style="SAKS.TCombobox", font=("Segoe UI", 8), width=24,
        )
        self.cb_sensor.pack(side="left", padx=(0, 10))
        self.cb_sensor.bind("<<ComboboxSelected>>", self._on_sensor_selected)

        self.lbl_scene = tk.Label(top_sel, text=self._t("lbl_scene"), font=("Segoe UI", 8, "bold"), fg=FG_MUTED, bg=BG_CARD)
        self.lbl_scene.pack(side="left", padx=(0, 4))
        self.cb_scene = ttk.Combobox(
            top_sel, textvariable=self.var_scene_lbl, state="readonly",
            style="SAKS.TCombobox", font=("Segoe UI", 8),
        )
        self.cb_scene.pack(side="left", fill="x", expand=True)
        self.cb_scene.bind("<<ComboboxSelected>>", self._on_scene_selected)

        ctrl_grid = tk.Frame(left_card, bg=BG_CARD)
        ctrl_grid.pack(side="top", fill="x", padx=10, pady=(0, 4))
        for col in range(3):
            ctrl_grid.columnconfigure(col, weight=1, uniform="ctrl")

        self.stepper_titles: dict[str, tk.Label] = {}
        self.stepper_hints: dict[str, tk.Label] = {}

        self._make_stepper(ctrl_grid, 0, 0, "iso", "lbl_iso", lambda: self._step_iso(-1), lambda: self._step_iso(1))
        self._make_stepper(ctrl_grid, 0, 1, "shutter", "lbl_shutter", lambda: self._step_shutter(-1), lambda: self._step_shutter(1))
        self._make_stepper(ctrl_grid, 0, 2, "aperture", "lbl_aperture", lambda: self._step_aperture(-1), lambda: self._step_aperture(1))

        self.sec_row = tk.Frame(left_card, bg=BG_CARD)
        self.sec_row.pack(side="top", fill="x", padx=10, pady=(0, 4))
        for col in range(3):
            self.sec_row.columnconfigure(col, weight=1, uniform="sec")

        self._make_stepper(self.sec_row, 0, 0, "focal", "lbl_focal", lambda: self._step_focal(-1), lambda: self._step_focal(1))

        self.box_decl = self._make_stepper(self.sec_row, 0, 1, "decl", "lbl_decl", lambda: self._step_decl(-1), lambda: self._step_decl(1), grid_now=False)
        self.box_frames = self._make_stepper(self.sec_row, 0, 2, "frames", "lbl_frames", lambda: self._step_frames(-1), lambda: self._step_frames(1), grid_now=False)
        self.box_dist = self._make_stepper(self.sec_row, 0, 1, "dist", "lbl_dist", lambda: self._step_dist(-1), lambda: self._step_dist(1), grid_now=False)

        self.box_nd = tk.Frame(self.sec_row, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1)
        self.lbl_nd = tk.Label(self.box_nd, text=self._t("lbl_nd"), font=("Segoe UI", 7, "bold"), fg=FG_MUTED, bg=BG_PANEL, anchor="w")
        self.lbl_nd.pack(fill="x", padx=7, pady=(3, 0))
        self.cb_nd = ttk.Combobox(
            self.box_nd, textvariable=self.var_nd_lbl, state="readonly",
            style="SAKS.TCombobox", font=("Segoe UI", 8),
        )
        self.cb_nd.pack(fill="x", padx=7, pady=(1, 1))
        self.cb_nd.bind("<<ComboboxSelected>>", self._on_nd_selected)
        self.chk_auto_nd = tk.Checkbutton(
            self.box_nd, text=self._t("chk_auto_nd"), variable=self.var_auto_nd,
            font=("Segoe UI", 7), fg=FG_MUTED, bg=BG_PANEL, selectcolor=BG_INPUT,
            activebackground=BG_PANEL, activeforeground=FG_TEXT, highlightthickness=0, bd=0,
            anchor="w", cursor="hand2",
        )
        self.chk_auto_nd.pack(fill="x", padx=5, pady=(0, 2))

        self._update_secondary_controls()

        viz_nav = tk.Frame(left_card, bg=BG_CARD, height=26)
        viz_nav.pack(side="top", fill="x", padx=10, pady=(2, 4))
        viz_nav.pack_propagate(False)

        self.viz_buttons: dict[str, tk.Button] = {}
        for vid, tkey in (
            ("preview", "viz_preview"),
            ("npf", "viz_npf"),
            ("dof", "viz_dof"),
            ("fov", "viz_fov"),
            ("ev", "viz_ev"),
        ):
            btn = tk.Button(
                viz_nav, text=self._t(tkey), font=("Segoe UI", 8, "bold"),
                relief="flat", padx=9, pady=2, cursor="hand2",
                command=lambda v=vid: self._switch_viz(v),
            )
            btn.pack(side="left", padx=(0, 4))
            self.viz_buttons[vid] = btn

        self.viz_canvas = tk.Canvas(
            left_card, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.viz_canvas.pack(side="top", fill="both", expand=True, padx=10, pady=(0, 10))
        self.viz_canvas.bind("<Configure>", self._on_viz_configure)

    def _make_stepper(
        self, parent: tk.Frame, row: int, col: int, key: str, tkey: str,
        on_minus, on_plus, grid_now: bool = True,
    ) -> tk.Frame:
        box = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1)
        if grid_now:
            box.grid(row=row, column=col, sticky="ew", padx=2)

        lbl = tk.Label(box, text=self._t(tkey), font=("Segoe UI", 7, "bold"), fg=FG_MUTED, bg=BG_PANEL, anchor="center")
        lbl.pack(fill="x", padx=6, pady=(3, 1))
        self.stepper_titles[key] = lbl

        mid = tk.Frame(box, bg=BG_PANEL)
        mid.pack(fill="x", padx=5, pady=0)

        tk.Button(
            mid, text="−", font=("Consolas", 10, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", width=3, pady=0, cursor="hand2", command=on_minus,
        ).pack(side="left")

        tk.Label(
            mid, textvariable=self.var_val_labels[key], font=("Consolas", 10, "bold"),
            fg=FG_TEXT, bg=BG_PANEL, anchor="center",
        ).pack(side="left", fill="x", expand=True, padx=2)

        tk.Button(
            mid, text="+", font=("Consolas", 10, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", width=3, pady=0, cursor="hand2", command=on_plus,
        ).pack(side="right")

        hint = tk.Label(
            box, textvariable=self.var_step_hints[key], font=("Segoe UI", 7),
            fg=STATUS_INFO, bg=BG_PANEL, anchor="center",
        )
        hint.pack(fill="x", padx=4, pady=(1, 3))
        self.stepper_hints[key] = hint
        return box

    def _update_secondary_controls(self) -> None:
        for w in (self.box_decl, self.box_frames, self.box_dist, self.box_nd):
            w.grid_forget()
        if self._last_plan_mode == "astro":
            self.box_decl.grid(row=0, column=1, sticky="ew", padx=2)
            self.box_frames.grid(row=0, column=2, sticky="ew", padx=2)
        else:
            self.box_dist.grid(row=0, column=1, sticky="ew", padx=2)
            self.box_nd.grid(row=0, column=2, sticky="ew", padx=2)

    def _build_guide_view(self) -> None:
        self.guide_view = tk.Frame(self.main_frame, bg=BG_MAIN)

        side = tk.Frame(
            self.guide_view, bg=BG_CARD, width=250,
            highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        side.pack(side="left", fill="y", padx=(0, 10))
        side.pack_propagate(False)

        self.lbl_guide_hdr = tk.Label(
            side, text=self._t("mode_guide"), font=("Segoe UI", 10, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_guide_hdr.pack(fill="x", padx=12, pady=(10, 6))

        self.guide_topic_btns: list[tk.Button] = []
        for idx in range(6):
            btn = tk.Button(
                side, text="", font=("Segoe UI", 8, "bold"), anchor="w",
                relief="flat", padx=10, pady=7, cursor="hand2",
                command=lambda i=idx: self._select_guide_topic(i),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self.guide_topic_btns.append(btn)

        self.lbl_guide_note = tk.Label(
            side, text=self._t("guide_sub"), font=("Segoe UI", 7),
            fg=FG_MUTED, bg=BG_CARD, wraplength=220, justify="left", anchor="w",
        )
        self.lbl_guide_note.pack(side="bottom", fill="x", padx=12, pady=12)

        doc_card = tk.Frame(
            self.guide_view, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        doc_card.pack(side="left", fill="both", expand=True)

        self.lbl_guide_title = tk.Label(
            doc_card, text="", font=("Segoe UI", 12, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_guide_title.pack(fill="x", padx=14, pady=(10, 4))

        doc_wrap = tk.Frame(
            doc_card, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        doc_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.txt_guide = tk.Text(
            doc_wrap, bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9),
            wrap="word", relief="flat", bd=0, padx=14, pady=12,
            state="disabled", cursor="arrow",
        )
        g_scroll = ttk.Scrollbar(
            doc_wrap, orient="vertical", command=self.txt_guide.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.txt_guide.configure(yscrollcommand=g_scroll.set)
        self.txt_guide.tag_configure("h", foreground=ACCENT, font=("Segoe UI", 10, "bold"), spacing1=10, spacing3=3)
        self.txt_guide.tag_configure("b", foreground=FG_TEXT, font=("Segoe UI", 9), spacing3=5, lmargin1=2, lmargin2=10)
        self.txt_guide.tag_configure("c", foreground=STATUS_OK, background=BG_CARD, font=("Consolas", 9), spacing1=3, spacing3=7, lmargin1=10, lmargin2=10)
        self.txt_guide.pack(side="left", fill="both", expand=True)
        g_scroll.pack(side="right", fill="y")

    def _build_modules_view(self) -> None:
        self.modules_view = tk.Frame(self.main_frame, bg=BG_MAIN)

        card = tk.Frame(
            self.modules_view, bg=BG_CARD,
            highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill="x", padx=14, pady=(10, 4))

        self.lbl_mod_hdr = tk.Label(
            top, text=self._t("mod_hdr"), font=("Segoe UI", 12, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_mod_hdr.pack(side="left")

        self.btn_mod_run = tk.Button(
            top, text=self._t("mod_btn_run"), font=("Segoe UI", 8, "bold"),
            fg="#ffffff", bg=BTN_GREEN, activebackground="#15803d",
            activeforeground="#ffffff", relief="flat", padx=12, pady=3,
            cursor="hand2", command=self._launch_selected_module,
        )
        self.btn_mod_run.pack(side="right", padx=(6, 0))

        self.btn_mod_refresh = tk.Button(
            top, text=self._t("mod_btn_refresh"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=10, pady=3,
            cursor="hand2", command=self._refresh_modules_list,
        )
        self.btn_mod_refresh.pack(side="right")

        self.lbl_mod_sub = tk.Label(
            card, text=self._t("mod_sub"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_mod_sub.pack(fill="x", padx=14, pady=(0, 2))

        self.lbl_mod_path = tk.Label(
            card, text=str(MODULES_DIR), font=("Consolas", 8),
            fg=STATUS_INFO, bg=BG_CARD, anchor="w",
        )
        self.lbl_mod_path.pack(fill="x", padx=14, pady=(0, 6))

        wrap = tk.Frame(
            card, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.tree_modules = ttk.Treeview(
            wrap, style="SAKS.Treeview", show="headings",
            columns=("name", "desc"), selectmode="browse",
        )
        mod_scroll = ttk.Scrollbar(
            wrap, orient="vertical", command=self.tree_modules.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.tree_modules.configure(yscrollcommand=mod_scroll.set)
        self.tree_modules.heading("name", text=self._t("mod_col_name"), anchor="w")
        self.tree_modules.heading("desc", text=self._t("mod_col_desc"), anchor="w")
        self.tree_modules.column("name", width=260, minwidth=160, anchor="w", stretch=False)
        self.tree_modules.column("desc", width=520, minwidth=220, anchor="w", stretch=True)
        self.tree_modules.tag_configure("alt", background=ROW_ALT)
        self.tree_modules.bind("<Double-1>", lambda _e: self._launch_selected_module())
        self.tree_modules.bind("<Return>", lambda _e: self._launch_selected_module())
        self.tree_modules.pack(side="left", fill="both", expand=True)
        mod_scroll.pack(side="right", fill="y")

    def _refresh_modules_list(self) -> None:
        self.tree_modules.delete(*self.tree_modules.get_children())
        self._module_paths.clear()

        MODULES_DIR.mkdir(parents=True, exist_ok=True)
        files = sorted(
            p for p in MODULES_DIR.iterdir()
            if p.is_file() and p.suffix.lower() == ".py" and not p.name.startswith("__")
        )
        if not files:
            self.tree_modules.insert(
                "", "end", values=("—", f"{self._t('mod_empty')} {MODULES_DIR}")
            )
            return

        for idx, path in enumerate(files):
            size_kb = path.stat().st_size / 1024.0
            iid = f"mod_{idx}"
            self._module_paths[iid] = path
            tags = ("alt",) if idx % 2 == 1 else ()
            self.tree_modules.insert(
                "", "end", iid=iid,
                values=(path.name, f"{path.stem}  •  {size_kb:.1f} KB"),
                tags=tags,
            )

    def _launch_selected_module(self) -> None:
        sel = self.tree_modules.selection()
        if not sel or sel[0] not in self._module_paths:
            self._set_status(self._t("mod_err_missing"), STATUS_WARN)
            return
        target = self._module_paths[sel[0]]
        try:
            env = os.environ.copy()
            env["SAKS_LANG"] = self.lang
            subprocess.Popen(
                [sys.executable, str(target), "--lang", self.lang],
                cwd=str(target.parent),
                env=env,
            ) # nosec B603
            self._set_status(f"{self._t('mod_launched')} {target.name}", STATUS_OK)
        except Exception as exc:
            self._set_status(f"{self._t('mod_err_launch')} {exc}", STATUS_ERR)

    # --- Wypełnianie list rozwijanych ---

    def _populate_comboboxes(self) -> None:
        self._updating_combos = True
        try:
            idx_lbl = 1 if self.lang == "pl" else 2
            sensor_vals = [row[idx_lbl] for row in SENSOR_PRESETS]
            self.cb_sensor.config(values=sensor_vals)
            self._sensor_idx = min(self._sensor_idx, len(SENSOR_PRESETS) - 1)
            self.var_sensor_lbl.set(sensor_vals[self._sensor_idx])

            nd_vals = [row[2 if self.lang == "pl" else 3] for row in ND_PRESETS]
            self.cb_nd.config(values=nd_vals)
            self._nd_idx = min(self._nd_idx, len(ND_PRESETS) - 1)
            self.var_nd_lbl.set(nd_vals[self._nd_idx])

            scenes = SCENE_PRESETS[self._last_plan_mode]
            sc_vals = [sc["pl" if self.lang == "pl" else "en"] for sc in scenes]
            self.cb_scene.config(values=sc_vals)
            self._scene_idx = min(self._scene_idx, len(scenes) - 1)
            self.var_scene_lbl.set(sc_vals[self._scene_idx])
        finally:
            self._updating_combos = False

    def _load_scene_recommended(self, announce: bool = True) -> None:
        sc = self._current_scene()
        rec = sc["rec"]
        self._focal_val = rec["focal"]
        self._ap_val = rec["aperture"]
        self._iso_val = rec["iso"]
        self._shutter_val = rec["shutter"]
        self._decl_val = rec["decl"]
        self._dist_val = rec["dist"]
        self._nd_idx = rec["nd_idx"]
        self._frames_val = rec["frames"]
        self._updating_combos = True
        try:
            self.var_nd_lbl.set(ND_PRESETS[self._nd_idx][2 if self.lang == "pl" else 3])
        finally:
            self._updating_combos = False
        if announce:
            self._last_action_pl = f"Załadowano ustawienia startowe dla sceny: {sc['pl']}."
            self._last_action_en = f"Loaded starting settings for: {sc['en']}."

    def _on_restore_recommended(self) -> None:
        if self._mode in ("guide", "modules"):
            return
        self._load_scene_recommended(announce=True)
        self._refresh_all()
        self._set_status(self._t("status_restored"), STATUS_OK)

    def _on_sensor_selected(self, _event) -> None:
        if self._updating_combos:
            return
        idx = self.cb_sensor.current()
        if 0 <= idx < len(SENSOR_PRESETS):
            old = SENSOR_PRESETS[self._sensor_idx]
            new = SENSOR_PRESETS[idx]
            self._sensor_idx = idx
            self._last_action_pl = f"Zmieniono matrycę: {old[1]} → {new[1]} (próg ISO: {new[7]})."
            self._last_action_en = f"Changed sensor: {old[2]} → {new[2]} (clean ISO: {new[7]})."
            self._refresh_all()

    def _on_scene_selected(self, _event) -> None:
        if self._updating_combos:
            return
        idx = self.cb_scene.current()
        if idx >= 0:
            self._scene_idx = idx
            self._load_scene_recommended(announce=True)
            self._refresh_all()

    def _on_nd_selected(self, _event) -> None:
        if self._updating_combos:
            return
        idx = self.cb_nd.current()
        if idx >= 0 and idx != self._nd_idx:
            old_nd = ND_PRESETS[self._nd_idx]
            new_nd = ND_PRESETS[idx]
            diff_ev = new_nd[1] - old_nd[1]
            self._nd_idx = idx
            if self.var_auto_nd.get():
                target_t = self._shutter_val * (2.0 ** diff_ev)
                old_t = self._shutter_val
                self._shutter_val = SHUTTER_STEPS[_nearest_index(SHUTTER_STEPS, target_t)]
                self._last_action_pl = f"Filtr ND: {old_nd[2]} → {new_nd[2]} (czas skorygowany: {_format_shutter(old_t)} → {_format_shutter(self._shutter_val)})."
                self._last_action_en = f"ND filter: {old_nd[3]} → {new_nd[3]} (shutter adjusted: {_format_shutter(old_t)} → {_format_shutter(self._shutter_val)})."
            else:
                self._last_action_pl = f"Filtr ND: {old_nd[2]} → {new_nd[2]} bez zmiany czasu ({-diff_ev:+.0f} EV światła)."
                self._last_action_en = f"ND filter: {old_nd[3]} → {new_nd[3]} without shutter shift ({-diff_ev:+.0f} EV light)."
            self._refresh_all()

    # --- Obsługa kroków (− / +) ---

    def _step_from_tuple(self, seq: tuple, cur: float, delta: int):
        idx = _nearest_index(seq, cur)
        new_idx = max(0, min(len(seq) - 1, idx + delta))
        return seq[new_idx], new_idx != idx

    def _step_iso(self, delta: int) -> None:
        old = self._iso_val
        new, changed = self._step_from_tuple(ISO_STEPS, old, delta)
        if not changed:
            return
        self._iso_val = new
        ev = math.log2(new / old)
        self._last_action_pl = f"ISO: {old} → {new} ({ev:+.0f} EV). {'Więcej światła i wyższy szum.' if ev > 0 else 'Mniej szumu, ale ciemniejszy obraz.'}"
        self._last_action_en = f"ISO: {old} → {new} ({ev:+.0f} EV). {'Brighter exposure, higher noise.' if ev > 0 else 'Cleaner image, darker exposure.'}"
        self._refresh_all()

    def _step_shutter(self, delta: int) -> None:
        old = self._shutter_val
        new, changed = self._step_from_tuple(SHUTTER_STEPS, old, delta)
        if not changed:
            return
        self._shutter_val = new
        ev = math.log2(new / old)
        self._last_action_pl = f"Czas: {_format_shutter(old)} → {_format_shutter(new)} ({ev:+.1f} EV). {'Więcej światła, większe ryzyko ruchu/smug.' if ev > 0 else 'Mniej światła, łatwiej zamrozić ruch.'}"
        self._last_action_en = f"Shutter: {_format_shutter(old)} → {_format_shutter(new)} ({ev:+.1f} EV). {'More light, more motion/trail risk.' if ev > 0 else 'Less light, sharper motion freeze.'}"
        self._refresh_all()

    def _step_aperture(self, delta: int) -> None:
        old = self._ap_val
        new, changed = self._step_from_tuple(APERTURE_STEPS, old, delta)
        if not changed:
            return
        self._ap_val = new
        ev = -2.0 * math.log2(new / old)
        self._last_action_pl = f"Przysłona: f/{old:g} → f/{new:g} ({ev:+.1f} EV światła). {'Większa głębia ostrości i gwiazdki na latarniach.' if new > old else 'Więcej światła i płytsza głębia ostrości.'}"
        self._last_action_en = f"Aperture: f/{old:g} → f/{new:g} ({ev:+.1f} EV light). {'Deeper DoF & lamp starbursts.' if new > old else 'More light & shallower DoF.'}"
        self._refresh_all()

    def _step_focal(self, delta: int) -> None:
        old = self._focal_val
        new, changed = self._step_from_tuple(FOCAL_STEPS, old, delta)
        if not changed:
            return
        self._focal_val = new
        self._last_action_pl = f"Ogniskowa: {old} mm → {new} mm ({'węższy kadr, krótszy bezpieczny czas.' if new > old else 'szerszy kadr, dłuższy bezpieczny czas.'})"
        self._last_action_en = f"Focal length: {old} mm → {new} mm ({'tighter FOV, shorter safe shutter.' if new > old else 'wider FOV, longer safe shutter.'})"
        self._refresh_all()

    def _step_decl(self, delta: int) -> None:
        old = self._decl_val
        new, changed = self._step_from_tuple(DECL_STEPS, old, delta)
        if not changed:
            return
        self._decl_val = new
        self._last_action_pl = f"Kierunek nieba (δ): {old}° → {new}° ({'wolniejszy pozorny ruch gwiazd.' if new > old else 'szybszy ruch gwiazd (bliżej równika).'})"
        self._last_action_en = f"Sky declination (δ): {old}° → {new}° ({'slower apparent star motion.' if new > old else 'faster star motion near equator.'})"
        self._refresh_all()

    def _step_frames(self, delta: int) -> None:
        old = self._frames_val
        new, changed = self._step_from_tuple(FRAME_STEPS, old, delta)
        if not changed:
            return
        self._frames_val = new
        self._last_action_pl = f"Liczba klatek (stack): {old} → {new} (zysk SNR: ×{math.sqrt(new):.2f})."
        self._last_action_en = f"Frame count (stack): {old} → {new} (SNR gain: ×{math.sqrt(new):.2f})."
        self._refresh_all()

    def _step_dist(self, delta: int) -> None:
        old = self._dist_val
        new, changed = self._step_from_tuple(DIST_STEPS, old, delta)
        if not changed:
            return
        self._dist_val = new
        self._last_action_pl = f"Dystans ostrzenia: {_format_dist(old)} → {_format_dist(new)}."
        self._last_action_en = f"Focus distance: {_format_dist(old)} → {_format_dist(new)}."
        self._refresh_all()

    # --- Przełączanie trybów, zakładek i wizualizatorów ---

    def _switch_mode(self, mode: str) -> None:
        if mode == self._mode:
            return
        self._mode = mode
        self._apply_mode_styles()

        self.planner_view.pack_forget()
        self.guide_view.pack_forget()
        self.modules_view.pack_forget()

        if mode == "guide":
            self.guide_view.pack(fill="both", expand=True)
            self.btn_restore.config(state="disabled", bg=BTN_NEUTRAL)
            self._render_guide()
            return

        if mode == "modules":
            self.modules_view.pack(fill="both", expand=True)
            self.btn_restore.config(state="disabled", bg=BTN_NEUTRAL)
            self._refresh_modules_list()
            return

        self.planner_view.pack(fill="both", expand=True)
        self.btn_restore.config(state="normal", bg=BTN_GREEN)

        self._last_plan_mode = mode
        self._scene_idx = 0
        self._update_secondary_controls()
        self._populate_comboboxes()
        self._load_scene_recommended(announce=True)
        self._refresh_all()

    def _apply_mode_styles(self) -> None:
        for mid, btn in self.mode_buttons.items():
            if mid == self._mode:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

    def _switch_viz(self, viz_id: str) -> None:
        if viz_id == self._viz_mode:
            return
        self._viz_mode = viz_id
        self._apply_viz_styles()
        self._draw_viz()

    def _apply_viz_styles(self) -> None:
        for vid, btn in self.viz_buttons.items():
            if vid == self._viz_mode:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

    def _switch_tab(self, tab_id: str) -> None:
        if tab_id == self._active_tab:
            return
        self._active_tab = tab_id
        self._apply_tab_styles()
        self.coach_wrap.pack_forget()
        self.params_wrap.pack_forget()
        self.check_wrap.pack_forget()
        if tab_id == "coach":
            self.coach_wrap.pack(fill="both", expand=True)
        elif tab_id == "params":
            self.params_wrap.pack(fill="both", expand=True)
        else:
            self.check_wrap.pack(fill="both", expand=True)
        self._refresh_right_panel()

    def _apply_tab_styles(self) -> None:
        for tid, btn in self.tab_buttons.items():
            if tid == self._active_tab:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

    def _on_viz_configure(self, event) -> None:
        sz = (event.width, event.height)
        if sz == self._last_viz_size:
            return
        self._last_viz_size = sz
        if self._res:
            self._draw_viz()

    # --- Centralne odświeżanie danych i wizualizacji ---

    def _refresh_all(self) -> None:
        sensor = SENSOR_PRESETS[self._sensor_idx]
        scene = self._current_scene()
        nd_stops = ND_PRESETS[self._nd_idx][1]

        self._res = _compute_all(
            self._last_plan_mode, scene, sensor,
            float(self._focal_val), float(self._ap_val), float(self._decl_val),
            float(self._dist_val), int(self._iso_val), nd_stops,
            float(self._shutter_val), int(self._frames_val), self.lang,
        )
        self._refresh_stepper_labels()
        self._refresh_quality_card()
        self._refresh_right_panel()
        self._draw_viz()

    def _refresh_stepper_labels(self) -> None:
        r = self._res
        rec = self._current_scene()["rec"]

        self.var_val_labels["iso"].set(str(self._iso_val))
        self.var_val_labels["shutter"].set(_format_shutter(self._shutter_val))
        self.var_val_labels["aperture"].set(f"f/{self._ap_val:g}")
        self.var_val_labels["focal"].set(f"{self._focal_val} mm")
        self.var_val_labels["decl"].set(f"{self._decl_val}°")
        self.var_val_labels["frames"].set(str(self._frames_val))
        self.var_val_labels["dist"].set(_format_dist(self._dist_val))

        def _set_exp_hint(key: str, cur: float, ref: float, txt_ref: str) -> None:
            same = (abs(cur - ref) / max(1e-6, ref)) < 0.04 if ref > 0 else (cur == ref)
            if same:
                self.var_step_hints[key].set(self._t("rec_match"))
                self.stepper_hints[key].config(fg=STATUS_OK)
                return
            ev = math.log2(cur / ref)
            if key == "aperture":
                ev = -2.0 * ev
            arrow = "↑" if ev > 0 else "↓"
            self.var_step_hints[key].set(
                self._t("hint_ev_diff").format(arrow=arrow, ev=ev, v=txt_ref)
            )
            self.stepper_hints[key].config(fg=STATUS_WARN)

        _set_exp_hint("iso", self._iso_val, rec["iso"], str(rec["iso"]))
        _set_exp_hint("shutter", self._shutter_val, rec["shutter"], _format_shutter(rec["shutter"]))
        _set_exp_hint("aperture", self._ap_val, rec["aperture"], f"f/{rec['aperture']:g}")

        self.var_step_hints["focal"].set(
            self._t("hint_focal").format(feq=r["f_eq"], fov=r["fov_h"])
        )
        self.stepper_hints["focal"].config(fg=STATUS_INFO)

        cos_pct = int(round(math.cos(math.radians(min(88.0, abs(self._decl_val)))) * 100.0))
        if self._decl_val == 0:
            decl_txt = self._t("hint_decl_eq").format(pct=cos_pct)
        elif abs(self._decl_val) <= 45:
            decl_txt = self._t("hint_decl_mid").format(pct=cos_pct)
        elif abs(self._decl_val) <= 75:
            decl_txt = self._t("hint_decl_slow").format(pct=cos_pct)
        else:
            decl_txt = self._t("hint_decl_pole").format(pct=cos_pct)
        self.var_step_hints["decl"].set(decl_txt)
        self.stepper_hints["decl"].config(fg=STATUS_INFO)

        if self._frames_val == 1:
            frames_txt = self._t("hint_frames_1").format(t=_format_shutter(r["total_int_s"]))
        else:
            frames_txt = self._t("hint_frames_n").format(t=_format_shutter(r["total_int_s"]), snr=r["snr_gain"])
        self.var_step_hints["frames"].set(frames_txt)
        self.stepper_hints["frames"].config(fg=STATUS_INFO)

        if math.isinf(r["far_m"]):
            dist_txt = self._t("hint_dist_inf").format(near=_format_dist(r["near_m"]))
        else:
            dist_txt = self._t("hint_dist_dof").format(
                near=_format_dist(r["near_m"]), far=_format_dist(r["far_m"]),
            )
        self.var_step_hints["dist"].set(dist_txt)
        self.stepper_hints["dist"].config(fg=STATUS_INFO)

    def _score_color(self, val: int) -> str:
        if val >= 85:
            return STATUS_OK
        if val >= 62:
            return STATUS_WARN
        return STATUS_ERR

    def _refresh_quality_card(self) -> None:
        r = self._res
        sc = r["overall"]
        col = self._score_color(sc)
        self.lbl_score_badge.config(text=f"{sc} / 100", fg=col)
        if sc >= 88:
            vtxt = self._t("verdict_great")
        elif sc >= 72:
            vtxt = self._t("verdict_good")
        elif sc >= 50:
            vtxt = self._t("verdict_warn")
        else:
            vtxt = self._t("verdict_bad")
        self.lbl_verdict.config(text=vtxt, fg=col)

        c = self.quality_canvas
        c.delete("all")
        w = max(320, c.winfo_width() if c.winfo_width() > 20 else 364)
        rows = (
            (self._t("q_exp"), r["q_exp"], r["exp_lbl"]),
            (self._t("q_noise"), r["q_noise"], r["noise_lbl"]),
            (self._t("q_motion"), r["q_motion"], r["mot_lbl"]),
            (self._t("q_sharp"), r["q_sharp"], r["sharp_lbl"]),
        )
        bar_x0 = 86
        bar_x1 = w - 134
        bw = max(60, bar_x1 - bar_x0)
        for i, (name, val, lbl) in enumerate(rows):
            y = 12 + i * 24
            mcol = self._score_color(val)
            c.create_text(2, y, anchor="w", text=name, fill=FG_TEXT, font=("Segoe UI", 8, "bold"))
            c.create_rectangle(bar_x0, y - 5, bar_x1, y + 5, fill=BG_PANEL, outline=BORDER_COLOR)
            fill_w = max(3, int(round(bw * (val / 100.0))))
            c.create_rectangle(bar_x0, y - 5, bar_x0 + fill_w, y + 5, fill=mcol, outline="")
            c.create_text(bar_x1 + 7, y, anchor="w", text=lbl, fill=mcol, font=("Segoe UI", 7, "bold"))

    def _refresh_right_panel(self) -> None:
        if self._active_tab == "coach":
            self._populate_coach()
        elif self._active_tab == "params":
            self._populate_params_tree()
        else:
            self._populate_checklist()

    def _populate_coach(self) -> None:
        r = self._res
        sc = r["scene"]
        pl = self.lang == "pl"
        t = self.txt_coach
        t.config(state="normal")
        t.delete("1.0", "end")

        def add(tag: str, txt: str) -> None:
            t.insert("end", txt + "\n", tag)

        add("action", " " + (self._last_action_pl if pl else self._last_action_en) + " ")

        add("hdr", "Ekspozycja (jasność kadru)" if pl else "Exposure (brightness)")
        if abs(r["ev_delta"]) <= 0.45:
            add("ok", "✓ Ekspozycja jest trafiona w punkt (ΔEV ≈ 0)." if pl else "✓ Exposure is spot on (ΔEV ≈ 0).")
        elif r["ev_delta"] > 0.45:
            add("err" if r["ev_delta"] > 1.8 else "warn", (
                f"▲ Kadr o {r['ev_delta']:+.1f} EV za jasny! Najjaśniejsze partie (latarnie, niebo, chmury) "
                f"ulegną przepaleniu. Zmniejsz ISO, skróć czas lub przymknij przysłonę."
            ) if pl else (
                f"▲ Frame is {r['ev_delta']:+.1f} EV too bright! Highlights (lamps, sky, clouds) risk clipping. "
                f"Lower ISO, speed up shutter, or stop down."
            ))
        else:
            add("err" if r["ev_delta"] < -1.8 else "warn", (
                f"▼ Kadr o {r['ev_delta']:+.1f} EV za ciemny! Jeśli rozjaśnisz go w obróbce, z cieni wyjdzie mocny szum "
                f"(ekwiwalent +{r['shadow_push']:.1f} EV wyższego ISO). Wydłuż czas, otwórz przysłonę albo podnieś ISO."
            ) if pl else (
                f"▼ Frame is {r['ev_delta']:+.1f} EV too dark! Lifting shadows in post adds noise "
                f"(~+{r['shadow_push']:.1f} EV equivalent ISO). Slow shutter, open aperture, or raise ISO."
            ))

        add("hdr", "Szum i dynamika tonalna" if pl else "Noise & Dynamic Range")
        s_name = r["sensor_pl"] if pl else r["sensor_en"]
        if r["q_noise"] >= 85:
            add("ok", (
                f"✓ Czysty obraz na {s_name} (ISO {r['iso']}, próg ~{r['clean_iso']})."
            ) if pl else (
                f"✓ Clean output on {s_name} (ISO {r['iso']}, ceiling ~{r['clean_iso']})."
            ))
        else:
            add("warn" if r["q_noise"] >= 55 else "err", (
                f"• ISO {r['iso']} przekracza komfortowy próg tej matrycy (~{r['clean_iso']}). "
                f"Pojawi się {'mocne' if r['q_noise'] < 55 else 'lekko widoczne'} ziarno i spadek zakresu dynamicznego."
            ) if pl else (
                f"• ISO {r['iso']} exceeds this sensor's comfort zone (~{r['clean_iso']}). "
                f"Expect {'heavy' if r['q_noise'] < 55 else 'noticeable'} grain and lower dynamic range."
            ))
            if r["mode"] == "astro" and sc["id"] != "moon_disk":
                add("muted", (
                    f"Wskazówka: przy {r['frames']} klatkach stack daje zysk SNR ×{r['snr_gain']:.2f}. "
                    f"Dołóż klatek zamiast przekraczać ISO."
                ) if pl else (
                    f"Tip: stacking {r['frames']} frames boosts SNR by ×{r['snr_gain']:.2f}. "
                    f"Add frames instead of pushing ISO higher."
                ))
            elif r["sensor_pl"].startswith("Smartfon"):
                add("muted", (
                    "Wskazówka: telefon ratuje się automatycznym łączeniem kilku krótkich ujęć w trybie nocnym."
                ) if pl else (
                    "Tip: phones reduce this by auto-stacking multiple frames in Night mode."
                ))

        add("hdr", "Ostrość ruchu i ślad" if pl else "Motion & Star Trails")
        if r["mode"] == "astro" and sc["id"] != "moon_disk":
            if r["trail_user"] <= 2.2:
                add("ok", f"✓ Gwiazdy punktowe (ślad ≈ {r['trail_user']:.1f} px; NPF k=1: {r['npf_k1']:.1f} s)." if pl else f"✓ Pinpoint stars (trail ≈ {r['trail_user']:.1f} px; NPF k=1: {r['npf_k1']:.1f} s).")
            elif r["trail_user"] <= 3.8:
                add("warn", f"• Gwiazdy będą lekko owalne na 100% ({r['trail_user']:.1f} px), ale w całym kadrze wyglądają dobrze." if pl else f"• Stars look slightly oval at 100% ({r['trail_user']:.1f} px), fine for full-frame viewing.")
            else:
                add("err", f"▲ Za długi czas! Gwiazdy rozciągną się w kreski (~{r['trail_user']:.1f} px). Skróć bliżej {r['npf_k1']:.1f}–{r['npf_k2']:.1f} s." if pl else f"▲ Shutter too long! Stars streak ~{r['trail_user']:.1f} px. Shorten near {r['npf_k1']:.1f}–{r['npf_k2']:.1f} s.")
        elif r["mode"] == "city_night" and sc["id"] != "neon":
            if r["shutter_s"] > 30.0:
                add("warn", "• Czas > 30 s wymaga trybu BULB oraz wężyka lub pilota IR." if pl else "• Shutter > 30 s requires BULB mode and a remote release.")
            else:
                add("ok", f"✓ Na statywie czas {_format_shutter(r['shutter_s'])} jest bezpieczny (wyłącz stabilizację!)." if pl else f"✓ Tripod shot at {_format_shutter(r['shutter_s'])} is solid (turn stabilization OFF!).")
        else:
            if r["shutter_s"] <= r["handheld_s"]:
                add("ok", f"✓ Bezpiecznie z ręki (limit ≈ {_format_shutter(r['handheld_s'])} dla {r['f_eq']:.0f} mm eq)." if pl else f"✓ Safe handheld (limit ≈ {_format_shutter(r['handheld_s'])} at {r['f_eq']:.0f} mm eq).")
            elif r["nd_stops"] >= 6.0:
                add("ok", "✓ Używasz mocnego ND — statyw obowiązkowy, woda/tłum pięknie się rozmyją." if pl else "✓ Strong ND active — tripod required, water/crowds smooth out.")
            else:
                add("warn", f"• Wolniej niż bezpieczny limit z ręki ({_format_shutter(r['handheld_s'])}) — oprzyj aparat lub użyj statywu." if pl else f"• Slower than handheld limit ({_format_shutter(r['handheld_s'])}) — brace camera or use tripod.")

        if r["aperture"] > r["dla_f"] * 1.4:
            add("hdr", "Dyfrakcja i detal optyczny" if pl else "Diffraction & Sharpness")
            add("warn", (
                f"• Przy f/{r['aperture']:g} krążek Airy'ego ({r['airy_um']:.1f} µm) wyraźnie przekracza rozmiar piksela "
                f"({r['pixel_pitch_um']:.2f} µm, DLA ≈ f/{r['dla_f']:.1f}). Obraz na 100% mięknie."
            ) if pl else (
                f"• At f/{r['aperture']:g} the Airy disk ({r['airy_um']:.1f} µm) exceeds pixel pitch "
                f"({r['pixel_pitch_um']:.2f} µm, DLA ≈ f/{r['dla_f']:.1f}), softening 100% detail."
            ))

        add("hdr", "Porada dla wybranej sceny" if pl else "Scene Mentor Tip")
        add("muted", sc["tip_pl" if pl else "tip_en"])

        t.config(state="disabled")

    def _populate_params_tree(self) -> None:
        r = self._res
        self.tree_res.delete(*self.tree_res.get_children())
        rows = [
            ((r["sensor_pl"] if self.lang == "pl" else r["sensor_en"])[:28], f"crop {r['crop']:.1f}×", "accent"),
            (self._t("p_pitch"), f"{r['pixel_pitch_um']:.2f} µm", ""),
            (self._t("p_clean_iso"), f"~ISO {r['clean_iso']}", ""),
            (self._t("p_ev_delta"), f"{r['ev_delta']:+.2f} EV", "ok" if abs(r["ev_delta"]) <= 0.45 else ("warn" if abs(r["ev_delta"]) <= 1.5 else "err")),
            (self._t("p_t_scene"), _format_shutter(r["t_scene_nd"]), "accent"),
            (self._t("p_feq"), f"{r['f_eq']:.1f} mm", ""),
            (self._t("p_fov"), f"{r['fov_h']:.1f}°×{r['fov_v']:.1f}°", ""),
            (self._t("p_scale"), f"{r['pixel_scale']:.1f}\"/px", ""),
            (self._t("p_npf1"), f"{r['npf_k1']:.1f} s", "ok"),
            (self._t("p_npf2"), f"{r['npf_k2']:.1f} s", "ok"),
            (self._t("p_r300"), f"{r['rule_300']:.1f} s", "warn"),
            (self._t("p_r500"), f"{r['rule_500']:.1f} s", "warn"),
            (self._t("p_trail").format(t=_format_shutter(r["shutter_s"])), f"{r['trail_user']:.1f} px", "accent" if r["trail_user"] <= 3.5 else "warn"),
            (self._t("p_stack").format(n=r["frames"]), f"{_format_shutter(r['total_int_s'])} (×{r['snr_gain']:.2f})", ""),
            (self._t("p_hyper"), _format_dist(r["hyper_m"]), "accent"),
            (self._t("p_near"), _format_dist(r["near_m"]), ""),
            (self._t("p_far"), _format_dist(r["far_m"]), ""),
            (self._t("p_coc"), f"{r['coc_mm']:.3f} mm", ""),
            (self._t("p_airy"), f"{r['airy_um']:.2f} µm", ""),
            (self._t("p_dla"), f"f/{r['dla_f']:.1f}", "warn" if r["aperture"] > r["dla_f"] * 1.4 else ""),
            (self._t("p_handheld"), _format_shutter(r["handheld_s"]), ""),
            (self._t("p_scene_dim").format(d=_format_dist(r["dist_m"])), f"{_format_dist(r['scene_w_m'])}×{_format_dist(r['scene_h_m'])}", ""),
        ]
        for idx, (param, val, tag) in enumerate(rows):
            tags = []
            if idx % 2 == 1:
                tags.append("alt")
            if tag:
                tags.append(tag)
            self.tree_res.insert("", "end", values=(param, val), tags=tuple(tags))

    def _populate_checklist(self) -> None:
        self.tree_check.delete(*self.tree_check.get_children())
        items = CHECKLISTS[self._last_plan_mode]
        states = self._check_states[self._last_plan_mode]
        idx_lbl = 0 if self.lang == "pl" else 1
        for i, row in enumerate(items):
            checked = states[i]
            prefix = "☑  " if checked else "☐  "
            tags = []
            if i % 2 == 1:
                tags.append("alt")
            if checked:
                tags.append("done")
            self.tree_check.insert("", "end", iid=f"chk_{i}", text=prefix + row[idx_lbl], tags=tuple(tags))

    def _toggle_check_item(self, row_id: str) -> None:
        if not row_id.startswith("chk_"):
            return
        idx = int(row_id[4:])
        states = self._check_states[self._last_plan_mode]
        if 0 <= idx < len(states):
            states[idx] = not states[idx]
            self._populate_checklist()
            if self.tree_check.exists(row_id):
                self.tree_check.selection_set(row_id)

    def _on_check_click(self, event) -> None:
        row_id = self.tree_check.identify_row(event.y)
        if row_id:
            self._toggle_check_item(row_id)

    def _on_check_space(self, _event) -> None:
        sel = self.tree_check.selection()
        if sel:
            self._toggle_check_item(sel[0])

    def _reset_checklist(self) -> None:
        self._check_states[self._last_plan_mode] = [False] * len(CHECKLISTS[self._last_plan_mode])
        if self._active_tab == "check":
            self._populate_checklist()
        self._set_status(self._t("status_reset"), STATUS_INFO)

    # --- Rysowanie wizualizatorów na Canvas ---

    def _draw_viz(self) -> None:
        c = self.viz_canvas
        c.delete("all")
        if not self._res:
            return
        w = max(280, c.winfo_width())
        h = max(200, c.winfo_height())

        if self._viz_mode == "preview":
            self._draw_viz_preview(c, w, h, self._res)
        elif self._viz_mode == "npf":
            self._draw_viz_npf(c, w, h, self._res)
        elif self._viz_mode == "dof":
            self._draw_viz_dof(c, w, h, self._res)
        elif self._viz_mode == "fov":
            self._draw_viz_fov(c, w, h, self._res)
        else:
            self._draw_viz_ev(c, w, h, self._res)

    def _draw_viz_preview(self, c: tk.Canvas, w: int, h: int, r: dict) -> None:
        ev = r["ev_delta"]
        mode = r["mode"]
        sc_id = r["scene"]["id"]
        pl = self.lang == "pl"

        if mode == "astro":
            top_b = "#091022" if sc_id != "suburb" else "#161d34"
            bot_b = "#172546" if sc_id != "suburb" else "#3a3147"
            if sc_id == "moon_disk":
                top_b, bot_b = "#060911", "#0c1322"
            elif sc_id == "moonland":
                top_b, bot_b = "#10203e", "#2b426b"
        elif mode == "city_night":
            if sc_id == "blue_hour":
                top_b, bot_b = "#102552", "#3b659e"
            elif sc_id == "neon":
                top_b, bot_b = "#14182b", "#3d2959"
            else:
                top_b, bot_b = "#0c1428", "#203052"
        else:
            if sc_id == "golden":
                top_b, bot_b = "#2c4c7e", "#d68d4a"
            elif sc_id in ("overcast", "hazy"):
                top_b, bot_b = "#64748b", "#94a3b8"
            else:
                top_b, bot_b = "#1e5da8", "#6cb4e8"

        bands = 8
        band_h = (h - 28) / bands
        for i in range(bands):
            col = _expose_color(_lerp_hex(top_b, bot_b, i / (bands - 1)), ev)
            c.create_rectangle(0, i * band_h, w, (i + 1) * band_h + 1, fill=col, outline="")

        horizon = h * 0.68

        if mode == "astro" and sc_id == "moon_disk":
            mr = min(w, h) * 0.23
            mx, my = w * 0.48, h * 0.45
            c.create_oval(mx - mr, my - mr, mx + mr, my + mr, fill=_expose_color("#d7dce3", ev), outline=_expose_color("#94a3b8", ev))
            for ox, oy, cr in ((-0.32, -0.22, 0.22), (0.25, -0.1, 0.16), (-0.15, 0.28, 0.18), (0.18, 0.22, 0.12)):
                c.create_oval(
                    mx + mr * (ox - cr), my + mr * (oy - cr),
                    mx + mr * (ox + cr), my + mr * (oy + cr),
                    fill=_expose_color("#9aa4b2", ev), outline="",
                )
        elif mode == "astro":
            if sc_id in ("mw", "constel"):
                mw_col = _expose_color("#3d517a" if sc_id == "mw" else "#243352", ev)
                c.create_oval(w * 0.08, -h * 0.1, w * 0.62, h * 0.72, fill=mw_col, outline="")
                c.create_oval(w * 0.22, -h * 0.05, w * 0.48, h * 0.68, fill=_expose_color("#536c9c", ev), outline="")

            streak_len = 0.0
            if r["trail_user"] > 2.2:
                streak_len = min(44.0, (r["trail_user"] - 1.5) * 1.65)
            star_col = _expose_color("#e8f0fe", ev * 0.8 + 0.5)
            for sx_n, sy_n, s_sz, bright in self._stars:
                sx = sx_n * w
                sy = sy_n * h
                col = _expose_color(_lerp_hex("#7f94b8", "#ffffff", bright), ev)
                if streak_len > 1.2:
                    c.create_line(sx - streak_len / 2, sy, sx + streak_len / 2, sy, fill=col, width=max(1, s_sz - 1), capstyle="round")
                else:
                    c.create_oval(sx - s_sz / 2, sy - s_sz / 2, sx + s_sz / 2, sy + s_sz / 2, fill=star_col if bright > 0.85 else col, outline="")

            m_pts = (0, h - 28, 0, horizon + 12, w * 0.16, horizon - 18, w * 0.34, horizon + 6, w * 0.55, horizon - 28, w * 0.78, horizon + 4, w * 0.92, horizon - 14, w, horizon + 10, w, h - 28)
            c.create_polygon(m_pts, fill=_expose_color("#0c121f" if sc_id != "moonland" else "#1f2e45", ev), outline="")

        elif mode == "city_night":
            bld_col = _expose_color("#0d1526", ev)
            win_col = _expose_color("#fbbf24", ev * 0.7 + 0.4)
            specs = (
                (0.02, 0.11, 0.34), (0.12, 0.21, 0.26), (0.21, 0.30, 0.40),
                (0.31, 0.42, 0.22), (0.43, 0.53, 0.36), (0.54, 0.65, 0.28),
                (0.66, 0.78, 0.38), (0.79, 0.90, 0.25), (0.90, 0.99, 0.42),
            )
            for x0n, x1n, yn in specs:
                bx0, bx1, by0 = x0n * w, x1n * w, yn * h
                c.create_rectangle(bx0, by0, bx1, horizon, fill=bld_col, outline="")
                wy = by0 + 10
                while wy < horizon - 12:
                    wx = bx0 + 6
                    while wx < bx1 - 8:
                        if (int(wx + wy) % 3) != 0:
                            c.create_rectangle(wx, wy, wx + 4, wy + 5, fill=win_col, outline="")
                        wx += 10
                    wy += 12

            if sc_id == "neon":
                c.create_rectangle(w * 0.33, h * 0.38, w * 0.41, h * 0.45, fill=_expose_color("#38bdf8", ev), outline="")
                c.create_rectangle(w * 0.56, h * 0.42, w * 0.63, h * 0.48, fill=_expose_color("#f43f5e", ev), outline="")

            c.create_rectangle(0, horizon, w, h - 28, fill=_expose_color("#141923", ev), outline="")
            trail_px = min(w * 0.38, max(6.0, r["shutter_s"] * 22.0))
            if r["shutter_s"] < 0.25:
                trail_px = 6.0
            ry1 = horizon + (h - 28 - horizon) * 0.38
            ry2 = horizon + (h - 28 - horizon) * 0.68
            for ox in (0.12, 0.48, 0.78):
                tx = ox * w
                c.create_line(tx, ry1, tx + trail_px, ry1, fill=_expose_color("#f87171", ev * 0.5 + 0.6), width=3, capstyle="round")
            for ox in (0.28, 0.64):
                tx = ox * w
                c.create_line(tx - trail_px, ry2, tx, ry2, fill=_expose_color("#fef08a", ev * 0.5 + 0.6), width=3, capstyle="round")

            for lx_n in (0.16, 0.45, 0.74):
                lx, ly = lx_n * w, horizon - 26
                c.create_line(lx, horizon + 2, lx, ly, fill=_expose_color("#334155", ev), width=2)
                lc = _expose_color("#fde68a", ev * 0.5 + 0.6)
                if r["starburst_active"]:
                    sp = 13
                    c.create_line(lx - sp, ly, lx + sp, ly, fill=lc, width=1.5)
                    c.create_line(lx, ly - sp, lx, ly + sp, fill=lc, width=1.5)
                    c.create_line(lx - sp * 0.7, ly - sp * 0.7, lx + sp * 0.7, ly + sp * 0.7, fill=lc, width=1)
                    c.create_line(lx - sp * 0.7, ly + sp * 0.7, lx + sp * 0.7, ly - sp * 0.7, fill=lc, width=1)
                c.create_oval(lx - 4, ly - 4, lx + 4, ly + 4, fill=lc, outline="")
        else:
            if sc_id in ("sunny16", "golden", "nd_day"):
                sx, sy = w * 0.16, h * (0.22 if sc_id != "golden" else 0.52)
                c.create_oval(sx - 18, sy - 18, sx + 18, sy + 18, fill=_expose_color("#fde047", ev * 0.5 + 0.5), outline="")
            for cx_n, cy_n, cw_n in ((0.42, 0.22, 0.18), (0.68, 0.16, 0.22)):
                c.create_oval(
                    (cx_n - cw_n / 2) * w, (cy_n - 0.05) * h,
                    (cx_n + cw_n / 2) * w, (cy_n + 0.05) * h,
                    fill=_expose_color("#e2e8f0", ev), outline="",
                )
            bld_c1 = _expose_color("#334155", ev)
            bld_c2 = _expose_color("#475569", ev)
            for idx, (x0n, x1n, yn) in enumerate(((0.04, 0.18, 0.36), (0.19, 0.31, 0.28), (0.32, 0.44, 0.40), (0.58, 0.72, 0.32), (0.74, 0.89, 0.26), (0.89, 0.98, 0.42))):
                c.create_rectangle(x0n * w, yn * h, x1n * w, horizon, fill=bld_c1 if idx % 2 == 0 else bld_c2, outline="")
            c.create_rectangle(0, horizon, w, h - 28, fill=_expose_color("#64748b", ev), outline="")

            fx = w * 0.51
            c.create_oval(fx - 46, horizon + 12, fx + 46, horizon + 34, fill=_expose_color("#38bdf8", ev), outline=_expose_color("#cbd5e1", ev))
            if r["shutter_s"] >= 0.5:
                c.create_rectangle(fx - 18, horizon - 12, fx + 18, horizon + 20, fill=_expose_color("#e0f2fe", ev), outline="")
            else:
                for ox, oy in ((-14, -6), (-7, -14), (0, -18), (7, -13), (14, -6), (-4, -4), (5, -2)):
                    c.create_oval(fx + ox - 2, horizon + oy - 2, fx + ox + 2, horizon + oy + 2, fill=_expose_color("#e0f2fe", ev), outline="")

            px = w * 0.28
            py = horizon + 16
            sil = _expose_color("#0f172a", ev)
            if r["shutter_s"] > r["handheld_s"] * 1.4 and r["nd_stops"] < 6.0:
                ghost = _expose_color("#334155", ev)
                c.create_oval(px - 10, py - 24, px - 2, py - 16, fill=ghost, outline="")
                c.create_line(px - 6, py - 16, px - 6, py + 8, fill=ghost, width=4)
            c.create_oval(px - 4, py - 24, px + 4, py - 16, fill=sil, outline="")
            c.create_line(px, py - 16, px, py + 8, fill=sil, width=4)

        if r["eff_noise_stops"] > 0.2:
            grain_count = int(min(len(self._noise_dots), r["eff_noise_stops"] * 190))
            for i in range(grain_count):
                nx, ny, pol = self._noise_dots[i]
                gx = nx * w
                gy = ny * (h - 28)
                gcol = "#cbd5e1" if pol > 0 else "#020617"
                c.create_rectangle(gx, gy, gx + 1.5, gy + 1.5, fill=gcol, outline="")

        badges = []
        if ev > 1.8:
            badges.append(("PRZEPALONE" if pl else "CLIPPED", STATUS_ERR))
        elif ev < -1.8:
            badges.append(("ZA CIEMNO" if pl else "TOO DARK", STATUS_WARN))
        if r["aperture"] > r["dla_f"] * 1.5:
            badges.append(("DYFRAKCJA" if pl else "DIFFRACTION", STATUS_WARN))
        if mode == "astro" and sc_id != "moon_disk" and r["trail_user"] > 4.0:
            badges.append(("ŚLAD GWIAZD" if pl else "STAR TRAILS", STATUS_ERR))
        if mode != "astro" and r["shutter_s"] > r["handheld_s"] * 2.0 and r["nd_stops"] < 6.0 and sc_id in ("sunny16", "hazy", "overcast", "golden", "neon"):
            badges.append(("PORUSZENIE" if pl else "SHAKE RISK", STATUS_WARN))

        bx = 10
        for btxt, bcol in badges:
            tw = len(btxt) * 7 + 14
            c.create_rectangle(bx, 10, bx + tw, 28, fill="#0b1019", outline=bcol, width=1)
            c.create_text(bx + tw / 2, 19, text=btxt, fill=bcol, font=("Segoe UI", 7, "bold"))
            bx += tw + 6

        hx0, hy0, hw, hh = w - 126, 10, 114, 46
        c.create_rectangle(hx0, hy0, hx0 + hw, hy0 + hh, fill="#090d14", outline=BORDER_COLOR, width=1)
        bins = 28
        center_bin = max(1.0, min(bins - 2.0, bins * 0.44 + ev * 3.8))
        spread = 3.2 + max(0.0, r["eff_noise_stops"]) * 0.85
        pts = [hx0 + 2, hy0 + hh - 2]
        for b in range(bins):
            dist = (b - center_bin) / spread
            val = math.exp(-0.5 * dist * dist)
            if ev < -2.0 and b == 0:
                val = 1.0
            if ev > 1.8 and b == bins - 1:
                val = 1.0
            px = hx0 + 2 + (b / (bins - 1)) * (hw - 4)
            py = hy0 + hh - 2 - val * (hh - 12)
            pts.extend([px, py])
        pts.extend([hx0 + hw - 2, hy0 + hh - 2])
        hcol = STATUS_ERR if (ev > 1.8 or ev < -2.2) else ACCENT
        c.create_polygon(pts, fill=hcol, outline="#e2e8f0", width=1)
        c.create_text(hx0 + 4, hy0 + 4, anchor="nw", text="HISTOGRAM", fill=FG_MUTED, font=("Consolas", 6))

        c.create_rectangle(0, h - 28, w, h, fill="#090d14", outline="")
        c.create_line(0, h - 28, w, h - 28, fill=BORDER_COLOR, width=1)
        nd_short = "" if r["nd_stops"] == 0 else f"  •  +{r['nd_stops']:g} EV ND"
        hud = f"{r['focal_mm']:g} mm  •  f/{r['aperture']:g}  •  {_format_shutter(r['shutter_s'])}  •  ISO {r['iso']}{nd_short}   |   ΔEV {ev:+.1f}"
        c.create_text(12, h - 14, anchor="w", text=hud, fill=FG_TEXT, font=("Consolas", 8, "bold"))
        c.create_text(w - 12, h - 14, anchor="e", text=f"{r['overall']}/100", fill=self._score_color(r["overall"]), font=("Consolas", 9, "bold"))

    def _trail_rating(self, px: float) -> tuple[str, str]:
        if px <= 2.2:
            return self._t("rate_pin"), ACCENT
        if px <= 3.8:
            return self._t("rate_ok"), STATUS_OK
        if px <= 6.5:
            return self._t("rate_warn"), STATUS_WARN
        return self._t("rate_bad"), STATUS_ERR

    def _draw_viz_npf(self, c: tk.Canvas, w: int, h: int, r: dict) -> None:
        c.create_text(
            14, 14, anchor="nw",
            text=self._t("npf_hdr").format(scale=r["pixel_scale"], decl=r["decl_deg"]),
            fill=FG_TEXT, font=("Segoe UI", 8, "bold"),
        )
        cards = (
            ("NPF (k=1)", r["npf_k1"], r["trail_npf1"], ACCENT),
            ("NPF (k=2)", r["npf_k2"], r["trail_npf2"], STATUS_OK),
            ("Reguła 300" if self.lang == "pl" else "Rule 300", r["rule_300"], r["trail_300"], STATUS_WARN),
            ("Reguła 500" if self.lang == "pl" else "Rule 500", r["rule_500"], r["trail_500"], STATUS_ERR),
        )
        pad_x = 14
        gap = 8
        cw = (w - pad_x * 2 - gap * 3) / 4.0
        top_y = 38
        ch = max(120.0, min(200.0, h - 115.0))
        grid_px_size = max(7, min(11, int(cw / 15)))
        max_draw_len = cw - 24

        for i, (label, t_sec, tr_px, col) in enumerate(cards):
            x0 = pad_x + i * (cw + gap)
            x1 = x0 + cw
            y0, y1 = top_y, top_y + ch
            c.create_rectangle(x0, y0, x1, y1, fill=BG_MAIN, outline=BORDER_COLOR, width=1)
            c.create_text(x0 + cw / 2, y0 + 13, text=label, fill=col, font=("Segoe UI", 8, "bold"))

            gy0, gy1 = y0 + 28, y1 - 50
            gx0, gx1 = x0 + 8, x1 - 8
            c.create_rectangle(gx0, gy0, gx1, gy1, fill="#080c12", outline="#1f2a3d", width=1)
            gx = gx0 + grid_px_size
            while gx < gx1:
                c.create_line(gx, gy0, gx, gy1, fill="#131c2b", width=1)
                gx += grid_px_size
            gy = gy0 + grid_px_size
            while gy < gy1:
                c.create_line(gx0, gy, gx1, gy, fill="#131c2b", width=1)
                gy += grid_px_size

            cy = (gy0 + gy1) / 2.0
            cx = (gx0 + gx1) / 2.0
            draw_len = min(max_draw_len - 8, tr_px * grid_px_size * 0.72)
            c.create_line(cx - draw_len / 2, cy, cx + draw_len / 2, cy, fill="#1e3a8a", width=10, capstyle="round")
            c.create_line(cx - draw_len / 2, cy, cx + draw_len / 2, cy, fill="#93c5fd", width=5, capstyle="round")
            c.create_line(cx - draw_len / 2, cy, cx + draw_len / 2, cy, fill="#ffffff", width=2.5, capstyle="round")

            rate_txt, rate_col = self._trail_rating(tr_px)
            c.create_text(x0 + cw / 2, y1 - 35, text=f"{t_sec:.1f} s ({tr_px:.1f} px)", fill=FG_TEXT, font=("Consolas", 8, "bold"))
            c.create_text(x0 + cw / 2, y1 - 17, text=rate_txt, fill=rate_col, font=("Segoe UI", 7, "bold"))

        by0 = top_y + ch + 16
        c.create_rectangle(pad_x, by0, w - pad_x, by0 + 48, fill=BG_CARD, outline=BORDER_COLOR, width=1)
        c.create_text(
            pad_x + 10, by0 + 13, anchor="w",
            text=self._t("npf_stack_fmt").format(
                sub=_format_shutter(r["shutter_s"]), px=r["trail_user"],
                n=r["frames"], tot=_format_shutter(r["total_int_s"]), snr=r["snr_gain"],
            ),
            fill=FG_TEXT, font=("Consolas", 8),
        )
        bar_x0, bar_x1, bar_y = pad_x + 10, w - pad_x - 10, by0 + 30
        c.create_rectangle(bar_x0, bar_y, bar_x1, bar_y + 10, fill="#0f172a", outline="")
        max_ref = max(r["rule_500"] * 1.15, r["shutter_s"] * 1.05, 1.0)
        bw = bar_x1 - bar_x0

        def _mx(sec: float) -> float:
            return bar_x0 + max(0.0, min(1.0, sec / max_ref)) * bw

        c.create_rectangle(bar_x0, bar_y, _mx(r["npf_k1"]), bar_y + 10, fill=ACCENT, outline="")
        c.create_rectangle(_mx(r["npf_k1"]), bar_y, _mx(r["npf_k2"]), bar_y + 10, fill=STATUS_OK, outline="")
        c.create_rectangle(_mx(r["npf_k2"]), bar_y, _mx(r["rule_500"]), bar_y + 10, fill="#92400e", outline="")
        c.create_rectangle(_mx(r["rule_500"]), bar_y, bar_x1, bar_y + 10, fill="#7f1d1d", outline="")
        ux = _mx(r["shutter_s"])
        c.create_line(ux, bar_y - 3, ux, bar_y + 13, fill="#ffffff", width=2)

    def _draw_viz_dof(self, c: tk.Canvas, w: int, h: int, r: dict) -> None:
        c.create_text(
            14, 14, anchor="nw",
            text=self._t("dof_hdr").format(d=_format_dist(r["dist_m"]), h=_format_dist(r["hyper_m"])),
            fill=FG_TEXT, font=("Segoe UI", 8, "bold"),
        )
        ax_x0, ax_x1 = 40.0, w - 26.0
        ax_w = max(100.0, ax_x1 - ax_x0)
        ay = max(78.0, min(116.0, h * 0.34))

        def _d_to_x(dist_m: float) -> float:
            if math.isinf(dist_m) or dist_m >= 120.0:
                return ax_x1
            norm = (math.log10(max(0.1, dist_m)) + 1.0) / 3.08
            return ax_x0 + max(0.0, min(1.0, norm)) * ax_w

        c.create_rectangle(14, ay - 9, 32, ay + 9, fill=BTN_NEUTRAL, outline=FG_MUTED)
        c.create_oval(19, ay - 4, 27, ay + 4, fill=ACCENT, outline="")
        c.create_rectangle(ax_x0, ay - 12, ax_x1, ay + 12, fill="#111926", outline=BORDER_COLOR)

        nx, fx = _d_to_x(r["near_m"]), _d_to_x(r["far_m"])
        c.create_rectangle(nx, ay - 11, max(nx + 3, fx), ay + 11, fill="#15803d", outline="")

        for tick_m, t_lbl in ((0.2, "0.2m"), (0.5, "0.5m"), (1.0, "1m"), (2.0, "2m"), (5.0, "5m"), (10.0, "10m"), (30.0, "30m"), (100.0, "100m")):
            tx = _d_to_x(tick_m)
            c.create_line(tx, ay - 12, tx, ay + 16, fill="#475569", width=1)
            c.create_text(tx, ay + 25, text=t_lbl, fill=FG_MUTED, font=("Consolas", 7))
        c.create_text(ax_x1, ay + 25, text="∞", fill=FG_MUTED, font=("Segoe UI", 9, "bold"))

        dx, hx = _d_to_x(r["dist_m"]), _d_to_x(r["hyper_m"])
        c.create_line(hx, ay - 24, hx, ay + 18, fill=STATUS_WARN, width=2, dash=(4, 2))
        c.create_text(hx, ay - 31, text=f"H={_format_dist(r['hyper_m'])}", fill=STATUS_WARN, font=("Consolas", 7, "bold"))
        c.create_line(dx, ay - 18, dx, ay + 18, fill=ACCENT, width=2)
        c.create_polygon(dx, ay - 14, dx - 5, ay - 22, dx + 5, ay - 22, fill=ACCENT, outline="")
        c.create_text(w / 2, ay + 45, text=self._t("dof_sharp_fmt").format(near=_format_dist(r["near_m"]), far=_format_dist(r["far_m"])), fill=STATUS_OK, font=("Segoe UI", 9, "bold"))

        dy_hdr = max(168.0, h * 0.60)
        c.create_line(14, dy_hdr - 12, w - 14, dy_hdr - 12, fill=BORDER_COLOR, width=1)
        c.create_text(
            14, dy_hdr, anchor="nw",
            text=self._t("dof_diff_hdr").format(airy=r["airy_um"], ap=r["aperture"], p=r["pixel_pitch_um"], dla=r["dla_f"]),
            fill=FG_TEXT, font=("Segoe UI", 8, "bold"),
        )
        bx0, bx1, by = 24.0, w - 24.0, dy_hdr + 26
        bw = bx1 - bx0

        def _f_to_x(fv: float) -> float:
            norm = (math.log2(max(1.4, min(32.0, fv))) - 0.485) / (5.0 - 0.485)
            return bx0 + max(0.0, min(1.0, norm)) * bw

        dla_x, soft_x = _f_to_x(r["dla_f"]), _f_to_x(r["dla_f"] * 1.45)
        c.create_rectangle(bx0, by, dla_x, by + 16, fill="#166534", outline="")
        c.create_rectangle(dla_x, by, soft_x, by + 16, fill="#92400e", outline="")
        c.create_rectangle(soft_x, by, bx1, by + 16, fill="#7f1d1d", outline="")
        c.create_rectangle(bx0, by, bx1, by + 16, fill="", outline=BORDER_COLOR)

        for st in (1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0, 32.0):
            sx = _f_to_x(st)
            c.create_line(sx, by, sx, by + 20, fill=FG_MUTED, width=1)
            c.create_text(sx, by + 30, text=f"f/{st:g}", fill=FG_MUTED, font=("Consolas", 7))

        cur_x = _f_to_x(r["aperture"])
        c.create_line(cur_x, by - 5, cur_x, by + 21, fill="#ffffff", width=3)
        if r["aperture"] <= r["dla_f"]:
            d_txt, d_col = self._t("diff_good"), STATUS_OK
        elif r["aperture"] <= r["dla_f"] * 1.45:
            d_txt, d_col = self._t("diff_onset"), STATUS_WARN
        else:
            d_txt, d_col = self._t("diff_soft"), STATUS_ERR
        c.create_text(bx0, by + 46, anchor="w", text=f"f/{r['aperture']:g}  →  {d_txt}", fill=d_col, font=("Segoe UI", 8, "bold"))

    def _draw_viz_fov(self, c: tk.Canvas, w: int, h: int, r: dict) -> None:
        c.create_text(
            14, 14, anchor="nw",
            text=self._t("fov_hdr").format(feq=r["f_eq"], fh=r["fov_h"], fv=r["fov_v"], fd=r["fov_d"]),
            fill=FG_TEXT, font=("Segoe UI", 8, "bold"),
        )
        area_y0, area_y1 = 38.0, h - 38.0
        scale = min((w - 36.0) / max(106.0, r["fov_h"] * 1.12), max(80.0, area_y1 - area_y0) / max(82.0, r["fov_v"] * 1.12))
        cx, cy = w / 2.0, (area_y0 + area_y1) / 2.0

        for rf, rlbl in ((14.0, "14mm eq"), (24.0, "24mm eq"), (35.0, "35mm eq"), (50.0, "50mm eq"), (85.0, "85mm eq"), (135.0, "135mm eq"), (200.0, "200mm eq")):
            rf_h = math.degrees(2.0 * math.atan(36.0 / (2.0 * rf)))
            rf_v = math.degrees(2.0 * math.atan(24.0 / (2.0 * rf)))
            if rf_h > max(106.0, r["fov_h"] * 1.12) * 1.02:
                continue
            rw, rh = rf_h * scale, rf_v * scale
            c.create_rectangle(cx - rw / 2, cy - rh / 2, cx + rw / 2, cy + rh / 2, outline="#334155", width=1, dash=(3, 3))
            c.create_text(cx - rw / 2 + 4, cy - rh / 2 + 3, anchor="nw", text=rlbl, fill="#64748b", font=("Consolas", 7))

        cw_f, ch_f = r["fov_h"] * scale, r["fov_v"] * scale
        c.create_rectangle(cx - cw_f / 2, cy - ch_f / 2, cx + cw_f / 2, cy + ch_f / 2, fill="", outline=ACCENT, width=2)
        c.create_text(cx, cy, text=f"{r['focal_mm']:g} mm  (eq {r['f_eq']:.0f} mm)", fill=ACCENT, font=("Consolas", 9, "bold"))

        if r["mode"] == "astro":
            moon_r = max(2.0, (0.52 * scale) / 2.0)
            c.create_oval(cx - moon_r, cy + 16 - moon_r, cx + moon_r, cy + 16 + moon_r, fill="#e2e8f0", outline="")
            foot_txt = self._t("fov_astro_ref").format(moons=r["moons_across"])
        else:
            foot_txt = self._t("fov_city_ref").format(
                d=_format_dist(r["dist_m"]), sw=_format_dist(r["scene_w_m"]),
                sh=_format_dist(r["scene_h_m"]), hh=_format_shutter(r["handheld_s"]),
            )
        c.create_text(w / 2, h - 18, text=foot_txt, fill=FG_MUTED, font=("Segoe UI", 8))

    def _draw_viz_ev(self, c: tk.Canvas, w: int, h: int, r: dict) -> None:
        c.create_text(
            14, 14, anchor="nw",
            text=self._t("ev_hdr").format(ev=r["scene_ev100"], dev=r["ev_delta"]),
            fill=FG_TEXT, font=("Segoe UI", 8, "bold"),
        )
        bx0, bx1, by = 24.0, w - 24.0, 48.0
        bw = bx1 - bx0

        def _ev_x(ev_val: float) -> float:
            return bx0 + max(0.0, min(1.0, (ev_val + 7.0) / 23.0)) * bw

        z_cols = ("#1e3a8a", "#0369a1", "#475569", "#b45309", "#ca8a04")
        for (lbl, e0, e1), col in zip(self._t("ev_zones"), z_cols):
            x0, x1 = _ev_x(e0), _ev_x(e1)
            c.create_rectangle(x0, by, x1, by + 20, fill=col, outline=BG_PANEL, width=1)
            if (x1 - x0) >= 38:
                c.create_text((x0 + x1) / 2, by + 10, text=lbl, fill="#ffffff", font=("Segoe UI", 7, "bold"))
        for ev_tick in range(-6, 17, 2):
            c.create_text(_ev_x(ev_tick), by + 30, text=f"{ev_tick:+d}", fill=FG_MUTED, font=("Consolas", 7))

        c.create_line(_ev_x(r["scene_ev100"]), by - 6, _ev_x(r["scene_ev100"]), by + 24, fill=STATUS_OK, width=3)
        c.create_line(_ev_x(r["cam_ev100"]), by - 3, _ev_x(r["cam_ev100"]), by + 21, fill=ACCENT, width=2, dash=(3, 2))

        nd_lbl = ND_PRESETS[self._nd_idx][2 if self.lang == "pl" else 3]
        card_y, card_h, mid = by + 48, 58.0, w / 2.0

        c.create_rectangle(24, card_y, mid - 6, card_y + card_h, fill=BG_CARD, outline=BORDER_COLOR)
        c.create_text(34, card_y + 11, anchor="nw", text=self._t("ev_no_nd"), fill=FG_MUTED, font=("Segoe UI", 7, "bold"))
        c.create_text(34, card_y + 28, anchor="nw", text=_format_shutter(r["t_scene_base"]), fill=FG_TEXT, font=("Consolas", 13, "bold"))

        c.create_rectangle(mid + 6, card_y, w - 24, card_y + card_h, fill=BG_CARD, outline=ACCENT)
        c.create_text(mid + 16, card_y + 11, anchor="nw", text=self._t("ev_with_nd").format(nd=nd_lbl), fill=ACCENT, font=("Segoe UI", 7, "bold"))
        nd_txt = _format_shutter(r["t_scene_nd"])
        if r["t_scene_nd"] > 30.0:
            nd_txt += f" ({self._t('bulb_tag')})"
        c.create_text(mid + 16, card_y + 28, anchor="nw", text=nd_txt, fill=STATUS_OK if r["t_scene_nd"] <= 30.0 else STATUS_WARN, font=("Consolas", 12, "bold"))

        eq_y = card_y + card_h + 22
        c.create_text(24, eq_y, anchor="nw", text=self._t("ev_equiv_hdr").format(iso=r["iso"], nd=nd_lbl), fill=FG_MUTED, font=("Segoe UI", 8, "bold"))
        grid_y = eq_y + 20
        sample_f = (2.8, 4.0, 5.6, 8.0, 11.0, 16.0)
        gap = 6
        pw = (w - 48 - gap * (len(sample_f) - 1)) / len(sample_f)
        for i, fv in enumerate(sample_f):
            t_eq = (fv * fv) / ((2.0 ** r["scene_ev100"]) * (r["iso"] / 100.0)) * (2.0 ** r["nd_stops"])
            x0 = 24 + i * (pw + gap)
            is_near = abs(fv - r["aperture"]) < 0.6
            c.create_rectangle(x0, grid_y, x0 + pw, grid_y + 44, fill=ROW_SEL if is_near else BG_CARD, outline=ACCENT if is_near else BORDER_COLOR)
            c.create_text(x0 + pw / 2, grid_y + 13, text=f"f/{fv:g}", fill=ACCENT if is_near else FG_MUTED, font=("Segoe UI", 8, "bold"))
            c.create_text(x0 + pw / 2, grid_y + 30, text=_format_shutter(t_eq), fill=FG_TEXT, font=("Consolas", 8, "bold"))

    # --- Render Bazy wiedzy ---

    def _select_guide_topic(self, idx: int) -> None:
        self._guide_idx = idx
        self._render_guide()

    def _render_guide(self) -> None:
        topics = GUIDE_TOPICS[self.lang]
        self._guide_idx = min(self._guide_idx, len(topics) - 1)
        for i, btn in enumerate(self.guide_topic_btns):
            btn.config(text=topics[i][1])
            if i == self._guide_idx:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BG_PANEL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

        _tid, title, blocks = topics[self._guide_idx]
        self.lbl_guide_title.config(text=title)
        t = self.txt_guide
        t.config(state="normal")
        t.delete("1.0", "end")
        for btype, btext in blocks:
            t.insert("end", btext + "\n", btype)
        t.config(state="disabled")
        t.yview_moveto(0.0)

    # --- Schowek ---
    def _copy_plan(self) -> None:
        if not self._res:
            return
        r = self._res
        sc = r["scene"]
        pl = self.lang == "pl"
        nd_lbl = ND_PRESETS[self._nd_idx][2 if pl else 3]
        mode_lbl = self._t("mode_" + self._last_plan_mode)
        scene_lbl = sc["pl" if pl else "en"]
        sensor_lbl = r["sensor_pl"] if pl else r["sensor_en"]
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        if pl:
            lines = [
                self._t("rep_title"),
                f"Data: {date_str}",
                f"Tryb / Scena: {mode_lbl} — {scene_lbl}",
                f"Matryca: {sensor_lbl} ({r['pixel_pitch_um']:.2f} µm)",
                (
                    f"Ustawienia: {r['focal_mm']:g} mm (eq {r['f_eq']:.0f} mm) | "
                    f"f/{r['aperture']:g} | {_format_shutter(r['shutter_s'])} | "
                    f"ISO {r['iso']} | {nd_lbl} | ΔEV {r['ev_delta']:+.1f}"
                ),
                (
                    f"Ocena jakości: {r['overall']}/100  "
                    f"({self._t('q_exp')} {r['q_exp']}, {self._t('q_noise')} {r['q_noise']}, "
                    f"{self._t('q_motion')} {r['q_motion']}, {self._t('q_sharp')} {r['q_sharp']})"
                ),
                (
                    f"NPF k=1: {r['npf_k1']:.1f} s | NPF k=2: {r['npf_k2']:.1f} s | "
                    f"Hiperfokalna: {_format_dist(r['hyper_m'])} | "
                    f"DoF: {_format_dist(r['near_m'])}–{_format_dist(r['far_m'])}"
                ),
            ]
            if self._last_plan_mode == "astro":
                lines.append(
                    f"Astro: δ={r['decl_deg']:.0f}° | Klatki: {r['frames']} | "
                    f"Suma: {_format_shutter(r['total_int_s'])} | SNR ×{r['snr_gain']:.2f}"
                )
            lines.extend(["", f"{self._t('tab_check')}:"])
        else:
            lines = [
                self._t("rep_title"),
                f"Date: {date_str}",
                f"Mode / Scene: {mode_lbl} — {scene_lbl}",
                f"Sensor: {sensor_lbl} ({r['pixel_pitch_um']:.2f} µm)",
                (
                    f"Settings: {r['focal_mm']:g} mm (eq {r['f_eq']:.0f} mm) | "
                    f"f/{r['aperture']:g} | {_format_shutter(r['shutter_s'])} | "
                    f"ISO {r['iso']} | {nd_lbl} | ΔEV {r['ev_delta']:+.1f}"
                ),
                (
                    f"Quality score: {r['overall']}/100  "
                    f"({self._t('q_exp')} {r['q_exp']}, {self._t('q_noise')} {r['q_noise']}, "
                    f"{self._t('q_motion')} {r['q_motion']}, {self._t('q_sharp')} {r['q_sharp']})"
                ),
                (
                    f"NPF k=1: {r['npf_k1']:.1f} s | NPF k=2: {r['npf_k2']:.1f} s | "
                    f"Hyperfocal: {_format_dist(r['hyper_m'])} | "
                    f"DoF: {_format_dist(r['near_m'])}–{_format_dist(r['far_m'])}"
                ),
            ]
            if self._last_plan_mode == "astro":
                lines.append(
                    f"Astro: δ={r['decl_deg']:.0f}° | Frames: {r['frames']} | "
                    f"Total: {_format_shutter(r['total_int_s'])} | SNR ×{r['snr_gain']:.2f}"
                )
            lines.extend(["", f"{self._t('tab_check')}:"])

        idx_lbl = 0 if pl else 1
        for i, row in enumerate(CHECKLISTS[self._last_plan_mode]):
            mark = "[x]" if self._check_states[self._last_plan_mode][i] else "[ ]"
            lines.append(f"  {mark} {row[idx_lbl]}")

        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.root.update()
        self._set_status(self._t("status_copied"), STATUS_OK)

    def _set_status(self, message: str, color: str = FG_MUTED) -> None:
        self.lbl_status.config(fg=color)
        self.var_status.set(message)

    # --- Przełączanie języka PL / EN ---

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_restore.config(text=self._t("btn_restore_rec"))
        self.btn_copy_plan.config(text=self._t("btn_copy_plan"))
        self.btn_reset_check.config(text=self._t("btn_reset_check"))
        self.lbl_sensor.config(text=self._t("lbl_sensor"))
        self.lbl_scene.config(text=self._t("lbl_scene"))
        self.lbl_nd.config(text=self._t("lbl_nd"))
        self.chk_auto_nd.config(text=self._t("chk_auto_nd"))
        self.lbl_score_title.config(text=self._t("score_title"))
        self.lbl_guide_hdr.config(text=self._t("mode_guide"))
        self.lbl_guide_note.config(text=self._t("guide_sub"))
        self.lbl_mod_hdr.config(text=self._t("mod_hdr"))
        self.lbl_mod_sub.config(text=self._t("mod_sub"))
        self.btn_mod_run.config(text=self._t("mod_btn_run"))
        self.btn_mod_refresh.config(text=self._t("mod_btn_refresh"))

        for mid, tkey in (
            ("astro", "mode_astro"),
            ("city_night", "mode_city_night"),
            ("city_day", "mode_city_day"),
            ("guide", "mode_guide"),
            ("modules", "mode_modules"),
        ):
            self.mode_buttons[mid].config(text=self._t(tkey))
        for vid, tkey in (("preview", "viz_preview"), ("npf", "viz_npf"), ("dof", "viz_dof"), ("fov", "viz_fov"), ("ev", "viz_ev")):
            self.viz_buttons[vid].config(text=self._t(tkey))
        for tid, tkey in (("coach", "tab_coach"), ("params", "tab_params"), ("check", "tab_check")):
            self.tab_buttons[tid].config(text=self._t(tkey))
        for skey in ("iso", "shutter", "aperture", "focal", "decl", "frames", "dist"):
            self.stepper_titles[skey].config(text=self._t("lbl_" + skey))

        self.tree_res.heading("param", text=self._t("col_param"))
        self.tree_res.heading("val", text=self._t("col_value"))
        self.tree_modules.heading("name", text=self._t("mod_col_name"))
        self.tree_modules.heading("desc", text=self._t("mod_col_desc"))
        self._populate_comboboxes()
        self._refresh_all()
        if self._mode == "guide":
            self._render_guide()
        elif self._mode == "modules":
            self._refresh_modules_list()
        self._set_status(self._t("status_ready"), FG_MUTED)


def open_tool(parent=None, lang=None):
    """[PL] Punkt wejścia modułu. / [EN] Module entry point."""
    if not _verify_session(parent=parent):
        return None
    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = PhotoPlannerApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


open_photo_planner = open_tool


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)