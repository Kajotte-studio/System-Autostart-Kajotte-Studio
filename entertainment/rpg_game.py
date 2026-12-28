#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki: Szlak Popiołów i Gwiazd — RPG fabularne
Entertainment Module: Trail of Ash and Stars — Story-Driven RPG (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
SAVE_DIR = BASE_DIR / "data" / "entertainment"

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = SCRIPT_DIR / "login.py"
        if not _login.exists():
            _login = SCRIPT_DIR.parent / "login.py"

        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()


ARCHETYPES: dict[str, dict] = {
    "architect": {
        "name_pl": "Architekt Sygnałów",
        "name_en": "Signal Architect",
        "desc_pl": "Specjalista od dawnych przekaźników, kryptografii i starożytnej aparatury.",
        "desc_en": "Specialist in ancient relays, cryptography, and forgotten instrumentation.",
        "stats": {"analysis": 6, "intuition": 4, "endurance": 3},
        "hp": 90,
        "energy": 100,
        "focus": 60,
        "supplies": 4,
        "credits": 35,
    },
    "ranger": {
        "name_pl": "Wędrowiec Pustkowi",
        "name_en": "Wasteland Ranger",
        "desc_pl": "Zahartowany zwiadowca znający szlaki przez szklane wydmy i ruiny.",
        "desc_en": "Hardened scout versed in traversing glass dunes and collapsed ruins.",
        "stats": {"analysis": 3, "intuition": 4, "endurance": 6},
        "hp": 115,
        "energy": 95,
        "focus": 40,
        "supplies": 6,
        "credits": 25,
    },
    "observer": {
        "name_pl": "Obserwator Ciszy",
        "name_en": "Silence Observer",
        "desc_pl": "Filozof i badacz harmonii, dostrzegający ukryte wzorce tam, gdzie inni błądzą.",
        "desc_en": "Philosopher and seeker of harmony, perceiving hidden patterns in stillness.",
        "stats": {"analysis": 4, "intuition": 6, "endurance": 3},
        "hp": 95,
        "energy": 105,
        "focus": 70,
        "supplies": 4,
        "credits": 30,
    },
}

ARTIFACTS_INFO: dict[str, dict[str, str]] = {
    "astrolabe": {
        "pl": "Mosiężne Astrolabium — wskazuje dryf dawnych satelitów.",
        "en": "Brass Astrolabe — tracks the orbital drift of ancient satellites.",
    },
    "prism": {
        "pl": "Pryzmat Kwarcowy — rozszczepia światło na zakodowane impulsy.",
        "en": "Quartz Prism — refracts starlight into encoded telemetry pulses.",
    },
    "chronicle": {
        "pl": "Zapis z Zatopionej Kopuły — dziennik ostatnich astronomów.",
        "en": "Sunken Dome Log — journal of the last observatory astronomers.",
    },
    "bell": {
        "pl": "Kamerton Ciszy — tłumi zakłócenia elektromagnetyczne.",
        "en": "Tuning Fork of Stillness — dampens electromagnetic interference.",
    },
    "core": {
        "pl": "Rdzeń Horyzontu — klucz synchronizacji z Iglicą.",
        "en": "Horizon Core — synchronization key for the Spire array.",
    },
}

REGIONS: list[dict] = [
    {
        "id": "relay",
        "name_pl": "I. Zardzewiały Przekaźnik",
        "name_en": "I. The Rusted Relay",
        "weather": "dust",
        "accent": "#e09f3e",
        "desc_pl": "Wietrzna grań z wieżą nasłuchową z minionej epoki. W kablu nośnym wciąż tli się słaby puls.",
        "desc_en": "A windswept ridge crowned by an old listening tower. A faint carrier pulse still flickers inside.",
        "encounters": [
            {
                "id": "r1_e1",
                "title_pl": "Zablokowana śluza sterowni",
                "title_en": "Jammed Control Room Airlock",
                "text_pl": "Ciężkie stalowe wrota sterowni są zacięte. Na panelu obok miga bursztynowa dioda serwisowa, a obok leży ciężki łom.",
                "text_en": "Heavy steel airlock doors are jammed shut. An amber service LED blinks beside a rusted crowbar.",
                "choices": [
                    {
                        "label_pl": "Obejdź blokadę poprzez złącze diagnostyczne",
                        "label_en": "Bypass the lock via the diagnostic port",
                        "stat": "analysis",
                        "dc": 4,
                        "cost": {"energy": 10},
                        "ok_pl": "Złącze odpowiada czystym sygnałem. Wrota rozsuwają się bez hałasu, a w środku znajdujesz zapasowe ogniwo i notatki.",
                        "ok_en": "The port responds cleanly. The doors slide open silently, revealing a spare power cell and field notes.",
                        "reward": {"xp": 35, "credits": 20, "energy": 20, "artifact": "astrolabe"},
                        "fail_pl": "Zwarcie na stykach parzy dłoń i resetuje bezpieczniki. Tracisz trochę sił, zanim otwierasz właz ręcznie.",
                        "fail_en": "A short circuit scorches your hand and trips the breakers. You lose stamina forcing the hatch manually.",
                        "penalty": {"hp": 10, "energy": 10},
                    },
                    {
                        "label_pl": "Wyważ zapadkę siłowo przy pomocy łomu",
                        "label_en": "Force the latch open with the crowbar",
                        "stat": "endurance",
                        "dc": 4,
                        "cost": {"energy": 12},
                        "ok_pl": "Zardzewiały rygiel ustępuje z głośnym trzaskiem. Wewnątrz znajdujesz skrzynię z racjami podróżnymi.",
                        "ok_en": "The rusted bolt gives way with a loud snap. Inside you find a crate of preserved travel rations.",
                        "reward": {"xp": 30, "supplies": 2, "credits": 15},
                        "fail_pl": "Łom ześlizguje się z metalu. Nadwyrężasz bark, choć udaje się w końcu uchylić przejście.",
                        "fail_en": "The crowbar slips off the metal. You strain your shoulder before finally prying the door ajar.",
                        "penalty": {"hp": 12, "focus": 5},
                    },
                    {
                        "label_pl": "Nasłuchuj rytmu przekaźnika i wyczuj moment luzu",
                        "label_en": "Listen to the relay rhythm and time the mechanical slack",
                        "stat": "intuition",
                        "dc": 4,
                        "cost": {"energy": 8},
                        "ok_pl": "Wychwytujesz moment spadku ciśnienia w siłowniku. Zamek puszcza jednym lekkim pchnięciem.",
                        "ok_en": "You catch the exact pressure drop in the actuator. The lock releases with a single light push.",
                        "reward": {"xp": 35, "focus": 15, "credits": 18},
                        "fail_pl": "Wiatr zagłusza pracę mechanizmu. Tracisz cenny czas i cierpliwość.",
                        "fail_en": "The howling wind masks the mechanism. You waste precious time and patience.",
                        "penalty": {"focus": 10, "energy": 8},
                    },
                ],
            },
            {
                "id": "r1_e2",
                "title_pl": "Wędrowny zbieracz złomu",
                "title_en": "Wandering Scrap Collector",
                "text_pl": "Przy wygasłym ognisku siedzi okutany w płaszcz zbieracz. Na kocu rozłożył soczewki, mapy i filtry wody.",
                "text_en": "A cloaked scavenger sits beside a dying campfire, laying out lenses, maps, and water filters on a cloth.",
                "choices": [
                    {
                        "label_pl": "Wymień 15 kredytów na zapasy i informacje o szlaku",
                        "label_en": "Trade 15 credits for supplies and trail intelligence",
                        "stat": None,
                        "dc": 0,
                        "cost": {"credits": 15},
                        "ok_pl": "Zbieracz wręcza Ci paczkę suszonych racji i zaznacza bezpieczne przejście w stronę Obserwatorium.",
                        "ok_en": "The collector hands over dried rations and marks a safe passage toward the Observatory.",
                        "reward": {"xp": 25, "supplies": 2, "focus": 10},
                        "fail_pl": "Nie masz wystarczającej liczby kredytów, by sfinalizować wymianę.",
                        "fail_en": "You do not have enough credits to complete the trade.",
                        "penalty": {},
                    },
                    {
                        "label_pl": "Napraw jego uszkodzony odbiornik radiowy",
                        "label_en": "Repair his damaged shortwave receiver",
                        "stat": "analysis",
                        "dc": 5,
                        "cost": {"energy": 10},
                        "ok_pl": "Lutujesz oderwany przewód cewki. Odbiornik ożywa, a wdzięczny wędrowiec oddaje Ci garść kredytów.",
                        "ok_en": "You re-solder a loose coil lead. The radio comes alive, and the grateful traveler rewards you with credits.",
                        "reward": {"xp": 40, "credits": 25, "focus": 10},
                        "fail_pl": "Delikatny kondensator pęka podczas próby kalibracji. Zbieracz kręci głową, ale częstuje Cię herbatą.",
                        "fail_en": "A fragile capacitor cracks during calibration. He shakes his head, though shares warm tea.",
                        "penalty": {"focus": 8},
                    },
                    {
                        "label_pl": "Zaproponuj wspólną wartę i wymianę opowieści",
                        "label_en": "Offer to share watch duty and exchange stories",
                        "stat": "intuition",
                        "dc": 4,
                        "cost": {},
                        "ok_pl": "Spokojna rozmowa przy ogniu przywraca równowagę ducha i regeneruje siły przed dalszą drogą.",
                        "ok_en": "A calm conversation by the fire restores your inner balance and vigor for the road ahead.",
                        "reward": {"xp": 30, "hp": 15, "energy": 20, "focus": 15},
                        "fail_pl": "Wędrowiec jest nieufny i szybko zwija obóz, zostawiając Cię samego na chłodzie.",
                        "fail_en": "The traveler grows wary and packs up quickly, leaving you alone in the cold.",
                        "penalty": {"energy": 8},
                    },
                ],
            },
            {
                "id": "r1_e3",
                "title_pl": "Antena kierunkowa na szczycie",
                "title_en": "Directional Dish on the Summit",
                "text_pl": "Czasza głównej anteny jest przekrzywiona przez burze. Ustawienie jej na azymut północny otworzy drogę dalej.",
                "text_en": "The main dish is tilted by storms. Aligning it to the northern azimuth will unlock the next route.",
                "choices": [
                    {
                        "label_pl": "Oblicz kąt elewacji i skoryguj nastawy przekładni",
                        "label_en": "Calculate elevation angle and adjust gear settings",
                        "stat": "analysis",
                        "dc": 5,
                        "cost": {"energy": 12},
                        "ok_pl": "Wiązka trafia dokładnie w przekaźnik satelitarny. Odbierasz współrzędne Zatopionego Obserwatorium!",
                        "ok_en": "The beam locks onto the orbital relay. You receive coordinates for the Sunken Observatory!",
                        "reward": {"xp": 50, "credits": 20, "focus": 15},
                        "fail_pl": "Błąd paralaksy wymusza ponowną korektę, ale ostatecznie udaje się złapać sygnał nośny.",
                        "fail_en": "Parallax error forces a second adjustment, though you eventually catch the carrier wave.",
                        "penalty": {"energy": 12, "focus": 5},
                    },
                    {
                        "label_pl": "Obróć maszt ręcznie mimo porywistego wiatru",
                        "label_en": "Turn the mast manually against the gusting wind",
                        "stat": "endurance",
                        "dc": 5,
                        "cost": {"energy": 15},
                        "ok_pl": "Zapierasz się mocno o kratownicę i blokujesz koło zębate we właściwej pozycji.",
                        "ok_en": "You brace against the lattice frame and lock the gearwheel into position.",
                        "reward": {"xp": 50, "hp": 5, "credits": 15},
                        "fail_pl": "Podmuch wiatru szarpie korbą. Osiągasz cel, lecz okupujesz to stłuczeniami.",
                        "fail_en": "A sudden gust jerks the crank. You succeed, but suffer bruises in the process.",
                        "penalty": {"hp": 14},
                    },
                    {
                        "label_pl": "Zsynchronizuj obrót z naturalnymi przerwami między podmuchami",
                        "label_en": "Synchronize rotation with natural lulls between gusts",
                        "stat": "intuition",
                        "dc": 5,
                        "cost": {"energy": 10},
                        "ok_pl": "Bez pośpiechu wykorzystujesz ciszę między szkwałami. Antena płynnie osiąga właściwy azymut.",
                        "ok_en": "Without haste, you use the stillness between squalls. The dish glides onto the true azimuth.",
                        "reward": {"xp": 50, "focus": 20, "energy": 10},
                        "fail_pl": "Niespodziewany szkwał cofa przekładnię o kilka stopni, zmuszając do dodatkowego wysiłku.",
                        "fail_en": "An unexpected squall pushes the gear back several degrees, costing extra effort.",
                        "penalty": {"energy": 10, "focus": 8},
                    },
                ],
            },
        ],
    },
    {
        "id": "observatory",
        "name_pl": "II. Zatopione Obserwatorium",
        "name_en": "II. The Sunken Observatory",
        "weather": "rain",
        "accent": "#38bdf8",
        "desc_pl": "Pęknięta kopuła wznosi się ponad lustrem płytkiego jeziora. Wewnątrz odbijają się echa dawnych pomiarów nieba.",
        "desc_en": "A fractured dome rises above a shallow mirror lake, echoing with ancient celestial measurements.",
        "encounters": [
            {
                "id": "r2_e1",
                "title_pl": "Zalana galeria refraktora",
                "title_en": "Flooded Refractor Gallery",
                "text_pl": "Woda sięga do kolan, a pod powierzchnią połyskują mosiężne prowadnice i zamknięta kaseta archiwalna.",
                "text_en": "Water reaches your knees; beneath the surface gleam brass guide rails and a sealed archive cassette.",
                "choices": [
                    {
                        "label_pl": "Zbadaj schemat odwodnienia i otwórz zawór grawitacyjny",
                        "label_en": "Inspect the drainage schematic and open the gravity valve",
                        "stat": "analysis",
                        "dc": 6,
                        "cost": {"energy": 12},
                        "ok_pl": "Poziom wody opada z bulgotem. Wydobywasz suchą kasetę z Pryzmatem Kwarcowym!",
                        "ok_en": "The water level drops with a gurgle. You recover a dry cassette containing the Quartz Prism!",
                        "reward": {"xp": 55, "credits": 25, "artifact": "prism"},
                        "fail_pl": "Zawór jest zakamieniony. Musisz brodzić w lodowatej wodzie, by wydobyć kasetę.",
                        "fail_en": "The valve is calcified. You have to wade through icy water to retrieve the cassette.",
                        "penalty": {"hp": 12, "energy": 10},
                    },
                    {
                        "label_pl": "Przejdź przez lodowatą wodę i unieś kasetę siłą",
                        "label_en": "Wade through the freezing water and lift the cassette",
                        "stat": "endurance",
                        "dc": 6,
                        "cost": {"energy": 15},
                        "ok_pl": "Chłód nie robi na Tobie wrażenia. Wyciągasz kasetę i znajdujesz w niej Pryzmat Kwarcowy.",
                        "ok_en": "The chill fails to slow you down. You haul out the cassette and recover the Quartz Prism.",
                        "reward": {"xp": 55, "supplies": 1, "artifact": "prism"},
                        "fail_pl": "Przemoczone ubranie odbiera ciepło i energię, nim wracasz na suchy podest.",
                        "fail_en": "Soaked clothes sap your warmth and stamina before you regain dry footing.",
                        "penalty": {"hp": 15, "energy": 12},
                    },
                    {
                        "label_pl": "Obserwuj załamanie światła w wodzie, by ominąć zapadnie",
                        "label_en": "Read light refraction in the water to avoid sunken grates",
                        "stat": "intuition",
                        "dc": 5,
                        "cost": {"energy": 10},
                        "ok_pl": "Bez trudu omijasz ukryte studzienki i sięgasz po Pryzmat Kwarcowy ukryty przy cokole.",
                        "ok_en": "You effortlessly bypass hidden floor grates and claim the Quartz Prism resting by the plinth.",
                        "reward": {"xp": 55, "focus": 18, "artifact": "prism"},
                        "fail_pl": "Potykasz się o zatopiony stopień i tracisz równowagę w chłodnej wodzie.",
                        "fail_en": "You stumble over a submerged step and lose balance in the cold water.",
                        "penalty": {"hp": 10, "focus": 10},
                    },
                ],
            },
            {
                "id": "r2_e2",
                "title_pl": "Terminale katalogu gwiazd",
                "title_en": "Star Catalog Terminals",
                "text_pl": "Jeden z monochromatycznych monitorów wciąż wyświetla tablicę przesunięć widmowych i nieznane hasło dostępu.",
                "text_en": "One monochrome monitor still displays a spectral shift table alongside an encrypted access prompt.",
                "choices": [
                    {
                        "label_pl": "Odszyfruj klucz na podstawie stałych astronomicznych",
                        "label_en": "Decrypt the key using astronomical constants",
                        "stat": "analysis",
                        "dc": 6,
                        "cost": {"energy": 10},
                        "ok_pl": "System odblokowuje archiwum. Pobierasz Zapis z Zatopionej Kopuły i cenne dane nawigacyjne.",
                        "ok_en": "The system unlocks the archive. You download the Sunken Dome Log and valuable navigation data.",
                        "reward": {"xp": 60, "credits": 30, "artifact": "chronicle"},
                        "fail_pl": "Terminal odrzuca ciąg znaków i przechodzi w tryb uśpienia na kilka godzin.",
                        "fail_en": "The terminal rejects the sequence and enters standby mode.",
                        "penalty": {"focus": 12},
                    },
                    {
                        "label_pl": "Zastosuj intuicyjną sekwencję harmonii interwałów",
                        "label_en": "Enter an intuitive sequence of harmonic intervals",
                        "stat": "intuition",
                        "dc": 6,
                        "cost": {"energy": 10},
                        "ok_pl": "Wzorzec rezonuje z pamięcią maszyny. Otwiera się skrytka z Zapisem z Zatopionej Kopuły.",
                        "ok_en": "The pattern resonates with the machine's memory, opening a compartment with the Sunken Dome Log.",
                        "reward": {"xp": 60, "focus": 20, "artifact": "chronicle"},
                        "fail_pl": "Wprowadzony rytm nie pasuje do rejestru. Ekran gaśnie z cichym piskiem.",
                        "fail_en": "The entered rhythm fails to match the register. The screen fades with a soft chirp.",
                        "penalty": {"focus": 10, "energy": 8},
                    },
                    {
                        "label_pl": "Wymontuj sprawne podzespoły zasilania z sąsiednich szaf",
                        "label_en": "Salvage intact power components from adjacent racks",
                        "stat": "endurance",
                        "dc": 5,
                        "cost": {"energy": 12},
                        "ok_pl": "Odzyskujesz zestaw sprawnych kondensatorów i ogniw wartych sporą sumę na szlaku.",
                        "ok_en": "You recover intact capacitors and cells worth a solid sum along the trail.",
                        "reward": {"xp": 45, "credits": 35, "energy": 15},
                        "fail_pl": "Ciężka obudowa przytrzaskuje Ci palce podczas demontażu.",
                        "fail_en": "A heavy chassis pinches your fingers during dismantling.",
                        "penalty": {"hp": 12},
                    },
                ],
            },
        ],
    },
    {
        "id": "canyon",
        "name_pl": "III. Kanion Szklanych Wydm",
        "name_en": "III. Glass Dune Canyon",
        "weather": "sun",
        "accent": "#f59e0b",
        "desc_pl": "Zeszklony piasek odbija ostre słońce niczym tysiące luster. W cieniu skał kryją się dawne stacje przekaźnikowe.",
        "desc_en": "Vitrified sand reflects harsh sunlight like a thousand mirrors. Old relay stations hide in cliff shadows.",
        "encounters": [
            {
                "id": "r3_e1",
                "title_pl": "Burza statyczna na przełęczy",
                "title_en": "Static Storm on the Pass",
                "text_pl": "Powietrze gęstnieje od ładunków elektrycznych, a między szklanymi iglicami przeskakują błękitne wyładowania.",
                "text_en": "The air thickens with static charge as blue arcs leap between vitrified spires.",
                "choices": [
                    {
                        "label_pl": "Wyznacz bezpieczny korytarz w oparciu o przewodność skał",
                        "label_en": "Plot a safe corridor based on rock conductivity",
                        "stat": "analysis",
                        "dc": 7,
                        "cost": {"energy": 14},
                        "ok_pl": "Omijasz strefy najwyższego potencjału i znajdujesz nienaruszony zasobnik z zapasami.",
                        "ok_en": "You bypass peak potential zones and uncover an intact supply cache.",
                        "reward": {"xp": 65, "supplies": 2, "credits": 25},
                        "fail_pl": "Wyładowanie wtórne uderza w skałę obok, ogłuszając Cię na dłuższą chwilę.",
                        "fail_en": "A secondary discharge strikes nearby rock, stunning you for several moments.",
                        "penalty": {"hp": 16, "energy": 10},
                    },
                    {
                        "label_pl": "Przebiegnij przez wąwóz w narzuconym tempie",
                        "label_en": "Sprint through the gorge at a disciplined pace",
                        "stat": "endurance",
                        "dc": 7,
                        "cost": {"energy": 18},
                        "ok_pl": "Twoja kondycja pozwala pokonać przełęcz, nim burza osiąga pełną moc.",
                        "ok_en": "Your stamina carries you across the pass before the storm peaks.",
                        "reward": {"xp": 65, "credits": 20, "focus": 10},
                        "fail_pl": "Gorący pył i wyładowania wyczerpują Twoje siły na ostatnim podejściu.",
                        "fail_en": "Scorching dust and static discharges drain your strength on the final ascent.",
                        "penalty": {"hp": 18, "energy": 14},
                    },
                    {
                        "label_pl": "Zatrzymaj się i poczekaj w niszy skalnej na wyciszenie pola",
                        "label_en": "Pause in a rock alcove until the field subsides",
                        "stat": "intuition",
                        "dc": 6,
                        "cost": {"supplies": 1},
                        "ok_pl": "Cierpliwość przynosi owoc: po burzy na piasku lśni odsłonięty Kamerton Ciszy.",
                        "ok_en": "Patience bears fruit: after the storm, the Tuning Fork of Stillness gleams on the sand.",
                        "reward": {"xp": 70, "focus": 20, "artifact": "bell"},
                        "fail_pl": "Schronienie okazuje się płytkie — pył zmusza Cię do zużycia dodatkowych zapasów.",
                        "fail_en": "The alcove proves shallow — blowing dust forces you to expend extra supplies.",
                        "penalty": {"hp": 10, "focus": 10},
                    },
                ],
            },
            {
                "id": "r3_e2",
                "title_pl": "Karawana badaczy z południa",
                "title_en": "Southern Scholars' Caravan",
                "text_pl": "Trzej kartografowie naprawiają oś wozu pomiarowego. Oferują wymianę zaopatrzenia lub wspólną analizę map.",
                "text_en": "Three cartographers are repairing a survey cart axle, offering supplies or collaborative map analysis.",
                "choices": [
                    {
                        "label_pl": "Porównaj swoje pomiary z ich mapami topograficznymi",
                        "label_en": "Cross-reference your measurements with their topographic maps",
                        "stat": "analysis",
                        "dc": 6,
                        "cost": {"energy": 10},
                        "ok_pl": "Wspólna korekta eliminuje błędy dryfu. Kartografowie płacą hojnie za Twoje dane.",
                        "ok_en": "Joint calibration removes drift errors. The cartographers pay generously for your data.",
                        "reward": {"xp": 60, "credits": 40, "focus": 15},
                        "fail_pl": "Różnice w układach odniesienia utrudniają porozumienie, lecz zyskujesz trochę wiedzy.",
                        "fail_en": "Differing reference frames complicate alignment, though you still gain some insight.",
                        "penalty": {"energy": 8},
                    },
                    {
                        "label_pl": "Pomóż unieść i osadzić stalową oś wozu",
                        "label_en": "Help lift and seat the steel cart axle",
                        "stat": "endurance",
                        "dc": 6,
                        "cost": {"energy": 12},
                        "ok_pl": "Wóz znów stoi stabilnie. W podziękowaniu otrzymujesz zapasy wody i racji.",
                        "ok_en": "The cart stands steady once more. In gratitude, you receive water and rations.",
                        "reward": {"xp": 55, "supplies": 2, "hp": 10},
                        "fail_pl": "Wysiłek w pełnym słońcu daje się we znaki, choć oś ostatecznie trafia na miejsce.",
                        "fail_en": "Exertion under the blazing sun takes its toll, though the axle finally seats.",
                        "penalty": {"hp": 12},
                    },
                    {
                        "label_pl": "Kup pakiet regeneracyjny i zapasy (25 kredytów)",
                        "label_en": "Purchase a recovery kit and supplies (25 credits)",
                        "stat": None,
                        "dc": 0,
                        "cost": {"credits": 25},
                        "ok_pl": "Opatrujesz drobne rany i uzupełniasz plecak świeżymi racjami.",
                        "ok_en": "You tend minor wounds and restock your pack with fresh rations.",
                        "reward": {"xp": 30, "hp": 25, "energy": 25, "supplies": 2},
                        "fail_pl": "Brakuje Ci kredytów na zakup pakietu.",
                        "fail_en": "You lack the credits needed for the package.",
                        "penalty": {},
                    },
                ],
            },
        ],
    },
    {
        "id": "monastery",
        "name_pl": "IV. Klasztor Ciszy",
        "name_en": "IV. The Monastery of Stillness",
        "weather": "mist",
        "accent": "#34d399",
        "desc_pl": "Kamienne tarasy zawieszone nad morzem mgieł. Mieszkańcy pielęgnują sztukę równowagi i prostoty.",
        "desc_en": "Stone terraces suspended above a sea of mist. Its keepers cultivate the art of balance and simplicity.",
        "encounters": [
            {
                "id": "r4_e1",
                "title_pl": "Ogród Zgrzytających Kamieni",
                "title_en": "Garden of Resonant Stones",
                "text_pl": "Pośrodku dziedzińca stoi siedem bazaltowych kolumn. Mistrz Ciszy pyta, co pozwala usłyszeć prawdziwy sygnał.",
                "text_en": "Seven basalt pillars stand in the courtyard. The Master of Stillness asks what lets one hear a true signal.",
                "choices": [
                    {
                        "label_pl": "Odpowiedz: „Odjęcie zbędnego szumu, nie dodawanie mocy”",
                        "label_en": "Answer: 'Subtracting needless noise, not adding power'",
                        "stat": "intuition",
                        "dc": 7,
                        "cost": {},
                        "ok_pl": "Mistrz kiwa głową z uznaniem. Otrzymujesz błogosławieństwo spokoju i Rdzeń Horyzontu!",
                        "ok_en": "The Master nods in quiet approval. You receive clarity of mind and the Horizon Core!",
                        "reward": {"xp": 80, "focus": 30, "hp": 20, "artifact": "core"},
                        "fail_pl": "Słowa brzmią właściwie, lecz Twój umysł wciąż jest niespokojny. Mistrz zaleca medytację.",
                        "fail_en": "The words ring true, yet your mind remains restless. The Master advises quiet reflection.",
                        "penalty": {"focus": 10},
                    },
                    {
                        "label_pl": "Wyznacz częstotliwość rezonansu własnego kolumn",
                        "label_en": "Determine the natural resonant frequency of the pillars",
                        "stat": "analysis",
                        "dc": 7,
                        "cost": {"energy": 12},
                        "ok_pl": "Delikatne uderzenie wzbudza czystą harmoniczną. Z niszy wysuwa się Rdzeń Horyzontu!",
                        "ok_en": "A gentle tap excites a pure harmonic. A hidden niche reveals the Horizon Core!",
                        "reward": {"xp": 80, "credits": 30, "artifact": "core"},
                        "fail_pl": "Dysonans rozprasza skupienie, lecz po chwili wracasz do równowagi.",
                        "fail_en": "Dissonance scatters your focus, though you regain composure moments later.",
                        "penalty": {"focus": 12, "energy": 8},
                    },
                    {
                        "label_pl": "Trwaj w bezruchu przez pełny cykl mgły",
                        "label_en": "Stand in unbroken stillness through a full mist cycle",
                        "stat": "endurance",
                        "dc": 7,
                        "cost": {"energy": 14},
                        "ok_pl": "Twoja wytrwałość budzi szacunek strażników. Otrzymujesz Rdzeń Horyzontu oraz zapasy.",
                        "ok_en": "Your endurance earns the keepers' respect. You receive the Horizon Core and provisions.",
                        "reward": {"xp": 80, "supplies": 2, "artifact": "core"},
                        "fail_pl": "Chłód mgły przenika mięśnie, wystawiając organizm na ciężką próbę.",
                        "fail_en": "The damp mist chills your muscles, testing your physical limits.",
                        "penalty": {"hp": 14, "energy": 12},
                    },
                ],
            },
            {
                "id": "r4_e2",
                "title_pl": "Skryptorium czystego kodu",
                "title_en": "Scriptorium of Clean Code",
                "text_pl": "W chłodnej sali skrybowie przepisują minimalne algorytmy przetrwania na trwałe płyty ceramiczne.",
                "text_en": "In a cool hall, scribes inscribe minimal survival algorithms onto durable ceramic plates.",
                "choices": [
                    {
                        "label_pl": "Pomóż zoptymalizować procedurę korekcji błędów",
                        "label_en": "Help optimize their error-correction routine",
                        "stat": "analysis",
                        "dc": 7,
                        "cost": {"energy": 10},
                        "ok_pl": "Skracasz zapis o połowę bez utraty nadmiarowości. Skrybowie dzielą się zapasami i wiedzą.",
                        "ok_en": "You halve the routine length without losing redundancy. The scribes share supplies and wisdom.",
                        "reward": {"xp": 75, "focus": 25, "supplies": 2, "credits": 25},
                        "fail_pl": "Subtelny błąd indeksowania wymaga poprawki, ale współpraca przebiega w zgodzie.",
                        "fail_en": "A subtle indexing slip requires revision, though the collaboration remains harmonious.",
                        "penalty": {"energy": 10},
                    },
                    {
                        "label_pl": "Odpocznij w cichej celi z widokiem na chmury",
                        "label_en": "Rest inside a quiet cell overlooking the cloud sea",
                        "stat": None,
                        "dc": 0,
                        "cost": {},
                        "ok_pl": "Głęboki odpoczynek w ciszy w pełni odnawia Twoje siły przed wejściem na Iglicę.",
                        "ok_en": "Deep rest in stillness restores your strength before ascending the Spire.",
                        "reward": {"xp": 40, "hp": 30, "energy": 35, "focus": 25},
                        "fail_pl": "",
                        "fail_en": "",
                        "penalty": {},
                    },
                ],
            },
        ],
    },
    {
        "id": "spire",
        "name_pl": "V. Iglica Horyzontu",
        "name_en": "V. The Horizon Spire",
        "weather": "stars",
        "accent": "#a78bfa",
        "desc_pl": "Najwyższy punkt znanego świata, sięgający ponad warstwę chmur ku czystym gwiazdom. Tutaj zapadnie decyzja o losie sygnału.",
        "desc_en": "The highest peak of the known world, rising above the clouds toward clear stars. Here the signal's fate is decided.",
        "encounters": [
            {
                "id": "r5_e1",
                "title_pl": "Komora Główna Matrycy Orbitalnej",
                "title_en": "Main Chamber of the Orbital Array",
                "text_pl": "Przed Tobą pulsuje rdzeń wielkiej matrycy nadawczej. Możesz otworzyć otwarty kanał edukacyjny dla wszystkich ocalałych, zarchiwizować wiedzę w ciszy lub wykorzystać moc do odbudowy infrastruktury.",
                "text_en": "The core of the great transmitter array pulses before you. You can broadcast an open educational channel to all survivors, preserve knowledge in stillness, or channel power into rebuilding infrastructure.",
                "is_finale": True,
                "choices": [
                    {
                        "label_pl": "[FINAŁ: ANALIZA] Otwórz darmowy, otwarty kanał wiedzy dla całego świata",
                        "label_en": "[FINALE: ANALYSIS] Broadcast a free, open knowledge channel to the world",
                        "stat": "analysis",
                        "dc": 8,
                        "cost": {"energy": 15},
                        "ok_pl": "Czysty, pozbawiony zakłóceń sygnał rozchodzi się na wszystkie kontynenty. Każda osada odbiera pełną dokumentację odbudowy!",
                        "ok_en": "A pure, noise-free signal radiates across every continent. Every settlement receives complete rebuilding documentation!",
                        "reward": {"xp": 150, "ending": "open_signal"},
                        "fail_pl": "Mimo przeciążenia wzmacniaczy udaje Ci się wysłać podstawowy pakiet ratunkowy, zanim matryca przechodzi w stan spoczynku.",
                        "fail_en": "Despite amplifier overload, you manage to transmit the core survival package before the array enters dormancy.",
                        "penalty": {"hp": 10, "ending": "open_signal"},
                    },
                    {
                        "label_pl": "[FINAŁ: INTUICJA] Ustanów cichą latarnię równowagi i obserwacji",
                        "label_en": "[FINALE: INTUITION] Establish a quiet beacon of balance and observation",
                        "stat": "intuition",
                        "dc": 8,
                        "cost": {"energy": 15},
                        "ok_pl": "Iglica staje się ponadczasowym punktem odniesienia — wolnym od pośpiechu i zgiełku, prowadzącym wędrowców przez dekady.",
                        "ok_en": "The Spire becomes a timeless reference point — free from haste and clamor, guiding travelers for decades.",
                        "reward": {"xp": 150, "ending": "silent_beacon"},
                        "fail_pl": "Sygnał jest subtelny niczym szept wśród gwiazd, lecz ci, którzy potrafią słuchać, zawsze odnajdą drogę.",
                        "fail_en": "The signal is subtle as a whisper among stars, yet those who know how to listen will always find the way.",
                        "penalty": {"focus": 10, "ending": "silent_beacon"},
                    },
                    {
                        "label_pl": "[FINAŁ: WYTRZYMAŁOŚĆ] Przekieruj energię do sieci szlaków i schronień",
                        "label_en": "[FINALE: ENDURANCE] Redirect energy into the network of trails and shelters",
                        "stat": "endurance",
                        "dc": 8,
                        "cost": {"energy": 15},
                        "ok_pl": "Wzdłuż dawnych szlaków rozbłyskują światła bezpiecznych przystani. Podróżnicy zyskują wodę, ciepło i łączność.",
                        "ok_en": "Along ancient trails, the lights of safe sanctuaries ignite. Travelers gain water, warmth, and connection.",
                        "reward": {"xp": 150, "ending": "living_network"},
                        "fail_pl": "Z trudem domykasz główne styczniki mocy — połowa szlaków odzyskuje zasilanie, dając ludziom nową nadzieję.",
                        "fail_en": "With great effort you close the main power contactors — half the trails regain power, giving people new hope.",
                        "penalty": {"hp": 15, "ending": "living_network"},
                    },
                ],
            }
        ],
    },
]

RANDOM_TRAVEL_EVENTS: list[dict] = [
    {
        "title_pl": "Opuszczony zasobnik meteorologiczny",
        "title_en": "Abandoned Meteorological Pod",
        "text_pl": "Przy drodze leży częściowo zasypana sonda pogodowa z nienaruszoną baterią słoneczną.",
        "text_en": "Beside the trail lies a half-buried weather probe with an intact solar battery.",
        "choices": [
            {
                "label_pl": "Odczytaj zapisy ciśnienia i odzyskaj ogniwo",
                "label_en": "Read barometric logs and salvage the power cell",
                "stat": "analysis",
                "dc": 5,
                "cost": {},
                "ok_pl": "Odzyskujesz czystą energię oraz cenne dane o nadchodzącej pogodzie.",
                "ok_en": "You recover clean energy along with accurate weather telemetry.",
                "reward": {"xp": 30, "energy": 20, "credits": 12},
                "fail_pl": "Obudowa jest zapieczona — udaje się odzyskać tylko niewielką część ładunku.",
                "fail_en": "The casing is fused shut — you recover only a fraction of the charge.",
                "penalty": {"energy": 5},
            },
            {
                "label_pl": "Ruszaj dalej bez zatrzymywania się",
                "label_en": "Keep moving without stopping",
                "stat": None,
                "dc": 0,
                "cost": {},
                "ok_pl": "Oszczędzasz czas i utrzymujesz równy rytm marszu.",
                "ok_en": "You save time and maintain a steady marching rhythm.",
                "reward": {"xp": 15, "focus": 8},
                "fail_pl": "",
                "fail_en": "",
                "penalty": {},
            },
        ],
    },
    {
        "title_pl": "Źródło czystej wody wśród skał",
        "title_en": "Clear Rock Spring",
        "text_pl": "Spod omszałego głazu sączy się krystalicznie zimna woda. Idealne miejsce na krótki postój.",
        "text_en": "Crystal-cold water trickles from beneath a mossy boulder. An ideal spot for a brief halt.",
        "choices": [
            {
                "label_pl": "Uzupełnij bukłaki i odpocznij chwilę",
                "label_en": "Refill canteens and rest briefly",
                "stat": None,
                "dc": 0,
                "cost": {},
                "ok_pl": "Chłodna woda orzeźwia ciało i rozjaśnia myśli.",
                "ok_en": "Cool water refreshes your body and clears your mind.",
                "reward": {"xp": 20, "hp": 15, "energy": 15, "focus": 10},
                "fail_pl": "",
                "fail_en": "",
                "penalty": {},
            },
            {
                "label_pl": "Przeszukaj okoliczne rumowisko",
                "label_en": "Search the surrounding scree",
                "stat": "intuition",
                "dc": 5,
                "cost": {"energy": 8},
                "ok_pl": "Pod płaskim kamieniem znajdujesz zapomnianą sakiewkę z kredytami i racją.",
                "ok_en": "Beneath a flat stone you find a forgotten pouch with credits and a ration.",
                "reward": {"xp": 35, "credits": 20, "supplies": 1},
                "fail_pl": "Znajdujesz jedynie puste łuski po dawnych flarach sygnalizacyjnych.",
                "fail_en": "You find nothing but spent signal flare casings.",
                "penalty": {"energy": 5},
            },
        ],
    },
]


def _detect_initial_lang() -> str:
    """Wykrywa język uruchomienia z argumentów wiersza poleceń lub zmiennych środowiska."""
    args = [arg.strip().lower() for arg in sys.argv[1:]]
    for idx, arg in enumerate(args):
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            val = arg.split("=", 1)[1]
            return "en" if val == "en" else "pl"
        if arg in ("--lang", "-l") and idx + 1 < len(args):
            return "en" if args[idx + 1] == "en" else "pl"

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang == "en":
        return "en"
    return "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    """Centruje okno na aktywnym ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


class SaksNarrativeRPG:
    """Silnik i interfejs graficzny gry RPG fabularnej dla SAKS Beta (katalog entertainment)."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 880
        self.height = 640
        _fit_and_center(self.win, self.width, self.height)

        self.anim_state = {"phase": 0.0, "running": True}
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.state: dict = self._create_default_state(
            "Kajotte" if self.lang == "pl" else "Traveler",
            "architect",
        )
        self.in_character_creation = True
        self.current_encounter: dict | None = None
        self.use_focus_boost = tk.BooleanVar(value=False)

        self.particles = [
            (random.uniform(10, 235), random.uniform(10, 125), random.uniform(0.6, 1.8))
            for _ in range(18)
        ]

        self._build_ui()
        self._show_start_screen()
        self._animate()

    @property
    def save_path(self) -> Path:
        return SAVE_DIR / f"rpg_save_{self.lang}.json"

    def t(self, pl_text: str, en_text: str) -> str:
        """Zwraca tekst w aktywnym języku."""
        return pl_text if self.lang == "pl" else en_text

    def _create_default_state(self, hero_name: str, arch_key: str) -> dict:
        """Tworzy początkowy stan nowej gry."""
        arch = ARCHETYPES.get(arch_key, ARCHETYPES["architect"])
        return {
            "hero_name": hero_name.strip() or self.t("Wędrowiec", "Wanderer"),
            "archetype": arch_key,
            "level": 1,
            "xp": 0,
            "xp_next": 100,
            "hp": arch["hp"],
            "max_hp": arch["hp"],
            "energy": arch["energy"],
            "max_energy": arch["energy"],
            "focus": arch["focus"],
            "max_focus": 100,
            "supplies": arch["supplies"],
            "credits": arch["credits"],
            "stats": dict(arch["stats"]),
            "region_idx": 0,
            "completed_encounters": [],
            "artifacts": [],
            "turns": 0,
            "game_over": False,
            "ending": None,
        }

    def toggle_language(self) -> None:
        """Przełącza język interfejsu gry (PL <-> EN) z zachowaniem bieżącego postępu."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self._apply_static_translations()

        if self.in_character_creation:
            self._show_start_screen()
            return

        reg = REGIONS[min(self.state["region_idx"], len(REGIONS) - 1)]
        self._append_log(
            f"\n=== {reg['name_pl'] if self.lang == 'pl' else reg['name_en']} ===",
            "region",
            clear=True,
        )
        self._append_log(reg["desc_pl"] if self.lang == "pl" else reg["desc_en"], "story")

        if self.current_encounter is not None:
            self._start_encounter(self.current_encounter)
        else:
            self._render_region_hub()

    def _apply_static_translations(self) -> None:
        """Aktualizuje stałe napisy interfejsu po zmianie języka."""
        self.win.title(
            self.t(
                "SAKS Beta — Szlak Popiołów i Gwiazd (RPG)",
                "SAKS Beta — Trail of Ashes & Stars (RPG)",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "SZLAK POPIOŁÓW I GWIAZD — RPG FABULARNE",
                "TRAIL OF ASHES & STARS — NARRATIVE RPG",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Ekspedycja przez zapomniane obserwatoria, pustkowia i przekaźniki",
                "An expedition across forgotten observatories, wastelands, and relays",
            ),
        )
        self.lbl_map_title.configure(
            text=self.t("MAPA SZLAKU EKSPEDYCJI", "EXPEDITION TRAIL MAP")
        )
        self.btn_save.configure(text=self.t("Zapisz grę", "Save Game"))
        self.btn_load.configure(text=self.t("Wczytaj zapis", "Load Save"))
        self.btn_new.configure(text=self.t("Nowa gra", "New Game"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.focus_check.configure(
            text=self.t(
                "Użyj Skupienia do następnego testu (+20% szansy powodzenia, koszt: 15 Skupienia)",
                "Channel Focus into next check (+20% success chance, cost: 15 Focus)",
            )
        )

    def close_window(self) -> None:
        """Bezpiecznie zatrzymuje pętlę animacji i zamyka okno."""
        self.anim_state["running"] = False
        self.win.destroy()

    def _build_ui(self) -> None:
        """Buduje kompletny układ interfejsu RPG."""
        self.win.title(
            self.t(
                "SAKS Beta — Szlak Popiołów i Gwiazd (RPG)",
                "SAKS Beta — Trail of Ashes & Stars (RPG)",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=84,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 82, self.width, 82, fill="#e09f3e", width=2)

        self.banner_stars = []
        for _ in range(28):
            sx = random.uniform(520, self.width - 16)
            sy = random.uniform(10, 72)
            sr = random.uniform(1.0, 2.2)
            star_id = self.hero_canvas.create_oval(
                sx - sr, sy - sr, sx + sr, sy + sr, fill="#cbd5e1", outline=""
            )
            self.banner_stars.append((star_id, sx, sy, sr, random.uniform(0, 6.28)))

        cx, cy = 48, 42
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 28, cy - 28, cx + 28, cy + 28, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 20, cy - 20, cx + 20, cy + 20, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_polygon(
            cx, cy - 12, cx + 8, cy, cx, cy + 12, cx - 8, cy,
            fill="#f4a261", outline="#f8fafc", width=1,
        )

        self.banner_title_id = self.hero_canvas.create_text(
            92,
            24,
            text=self.t(
                "SZLAK POPIOŁÓW I GWIAZD — RPG FABULARNE",
                "TRAIL OF ASHES & STARS — NARRATIVE RPG",
            ),
            anchor="w",
            fill="#f8fafc",
            font=("TkDefaultFont", 13, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            92,
            48,
            text=self.t(
                "Ekspedycja przez zapomniane obserwatoria, pustkowia i przekaźniki",
                "An expedition across forgotten observatories, wastelands, and relays",
            ),
            anchor="w",
            fill="#cbd5e1",
            font=("TkDefaultFont", 9),
        )
        self.banner_status_id = self.hero_canvas.create_text(
            92,
            68,
            text="",
            anchor="w",
            fill="#86efac",
            font=("Consolas", 8, "bold"),
        )

        # --- Główny obszar roboczy ---
        main_frame = tk.Frame(self.win, bg="#f5f1e8", padx=12, pady=10)
        main_frame.pack(fill="both", expand=True)

        # Lewa kolumna: mapa + karta postaci + przyciski systemowe
        left_col = tk.Frame(main_frame, bg="#f5f1e8", width=265)
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        map_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=6,
        )
        map_card.pack(fill="x", pady=(0, 8))

        self.lbl_map_title = tk.Label(
            map_card,
            text=self.t("MAPA SZLAKU EKSPEDYCJI", "EXPEDITION TRAIL MAP"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_map_title.pack(fill="x", pady=(0, 4))

        self.map_canvas = tk.Canvas(
            map_card,
            width=245,
            height=124,
            bg="#141e30",
            highlightthickness=1,
            highlightbackground="#2b4c7e",
        )
        self.map_canvas.pack()

        # Karta postaci
        char_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        char_card.pack(fill="both", expand=True, pady=(0, 8))

        self.lbl_hero_header = tk.Label(
            char_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 10, "bold"),
            anchor="w",
        )
        self.lbl_hero_header.pack(fill="x")

        self.lbl_hero_sub = tk.Label(
            char_card,
            text="",
            bg="#fffdf9",
            fg="#475569",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_hero_sub.pack(fill="x", pady=(0, 6))

        self.lbl_resources = tk.Label(
            char_card,
            text="",
            bg="#f8f5ee",
            fg="#1e293b",
            font=("Consolas", 8),
            justify="left",
            anchor="w",
            padx=6,
            pady=5,
        )
        self.lbl_resources.pack(fill="x", pady=(0, 6))

        self.lbl_attributes = tk.Label(
            char_card,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            justify="left",
            anchor="w",
            padx=6,
            pady=5,
        )
        self.lbl_attributes.pack(fill="x", pady=(0, 6))

        self.btn_artifacts = tk.Button(
            char_card,
            text="",
            bg="#fef3c7",
            fg="#92400e",
            activebackground="#fde68a",
            font=("Consolas", 8, "bold"),
            relief="flat",
            cursor="hand2",
            command=self._show_artifacts_dialog,
        )
        self.btn_artifacts.pack(fill="x")

        # Sterowanie systemowe (zapis / odczyt / nowa gra / język / zamknij)
        ctrl_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=6,
        )
        ctrl_card.pack(fill="x")

        row_save = tk.Frame(ctrl_card, bg="#fffdf9")
        row_save.pack(fill="x", pady=(0, 4))

        self.btn_save = tk.Button(
            row_save,
            text=self.t("Zapisz grę", "Save Game"),
            width=13,
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self.save_game,
        )
        self.btn_save.pack(side="left", expand=True, fill="x", padx=(0, 3))

        self.btn_load = tk.Button(
            row_save,
            text=self.t("Wczytaj zapis", "Load Save"),
            width=13,
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self.load_game,
        )
        self.btn_load.pack(side="left", expand=True, fill="x", padx=(3, 0))

        row_sys = tk.Frame(ctrl_card, bg="#fffdf9")
        row_sys.pack(fill="x")

        self.btn_new = tk.Button(
            row_sys,
            text=self.t("Nowa gra", "New Game"),
            width=10,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._show_start_screen,
        )
        self.btn_new.pack(side="left", expand=True, fill="x", padx=(0, 3))

        self.btn_lang = tk.Button(
            row_sys,
            text="EN" if self.lang == "pl" else "PL",
            width=4,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="left", padx=2)

        self.btn_close = tk.Button(
            row_sys,
            text=self.t("Zamknij", "Close"),
            width=9,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="left", expand=True, fill="x", padx=(3, 0))

        # Prawa kolumna: dziennik fabularny + wybory akcji
        right_col = tk.Frame(main_frame, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        log_frame = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        log_frame.pack(fill="both", expand=True, pady=(0, 8))

        scroll = tk.Scrollbar(log_frame)
        scroll.pack(side="right", fill="y")

        self.story_text = tk.Text(
            log_frame,
            wrap="word",
            bg="#fffdf9",
            fg="#1e293b",
            font=("TkDefaultFont", 10),
            relief="flat",
            padx=6,
            pady=4,
            yscrollcommand=scroll.set,
            state="disabled",
        )
        self.story_text.pack(side="left", fill="both", expand=True)
        scroll.configure(command=self.story_text.yview)

        self.story_text.tag_configure("title", font=("TkDefaultFont", 11, "bold"), foreground="#141e30")
        self.story_text.tag_configure("region", font=("Consolas", 9, "bold"), foreground="#1a4b8c")
        self.story_text.tag_configure("story", font=("TkDefaultFont", 10), foreground="#1e293b")
        self.story_text.tag_configure("success", font=("TkDefaultFont", 9, "bold"), foreground="#166534")
        self.story_text.tag_configure("fail", font=("TkDefaultFont", 9, "bold"), foreground="#991b1b")
        self.story_text.tag_configure("artifact", font=("Consolas", 9, "bold"), foreground="#92400e")
        self.story_text.tag_configure("muted", font=("Consolas", 8), foreground="#64748b")

        # Panel decyzji gracza
        self.action_frame = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        self.action_frame.pack(fill="x")

        self.focus_check = tk.Checkbutton(
            self.action_frame,
            text=self.t(
                "Użyj Skupienia do następnego testu (+20% szansy powodzenia, koszt: 15 Skupienia)",
                "Channel Focus into next check (+20% success chance, cost: 15 Focus)",
            ),
            variable=self.use_focus_boost,
            bg="#fffdf9",
            fg="#1a4b8c",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.focus_check.pack(fill="x", pady=(0, 6))

        self.choices_container = tk.Frame(self.action_frame, bg="#fffdf9")
        self.choices_container.pack(fill="x")

    def _clear_choices(self) -> None:
        for widget in self.choices_container.winfo_children():
            widget.destroy()

    def _append_log(self, text: str, tag: str = "story", clear: bool = False) -> None:
        self.story_text.configure(state="normal")
        if clear:
            self.story_text.delete("1.0", tk.END)
        self.story_text.insert(tk.END, text + "\n", tag)
        self.story_text.see(tk.END)
        self.story_text.configure(state="disabled")

    def _refresh_sidebar(self) -> None:
        """Aktualizuje panel statystyk postaci i status banera."""
        s = self.state
        arch = ARCHETYPES.get(s["archetype"], ARCHETYPES["architect"])
        arch_name = arch["name_pl"] if self.lang == "pl" else arch["name_en"]
        reg = REGIONS[min(s["region_idx"], len(REGIONS) - 1)]
        reg_name = reg["name_pl"] if self.lang == "pl" else reg["name_en"]

        self.hero_canvas.itemconfigure(
            self.banner_status_id,
            text=f"{s['hero_name']} • {arch_name} • {reg_name}",
        )

        self.lbl_hero_header.configure(
            text=f"{s['hero_name']}  (Poz. {s['level']})"
            if self.lang == "pl"
            else f"{s['hero_name']}  (Lvl {s['level']})"
        )
        self.lbl_hero_sub.configure(text=f"{arch_name} | PD/XP: {s['xp']}/{s['xp_next']}")

        if self.lang == "pl":
            res_txt = (
                f"Zdrowie:   {s['hp']}/{s['max_hp']}\n"
                f"Energia:   {s['energy']}/{s['max_energy']}\n"
                f"Skupienie: {s['focus']}/{s['max_focus']}\n"
                f"Zapasy:    {s['supplies']}   |   Kredyty: {s['credits']}"
            )
            attr_txt = (
                f"Analiza: {s['stats']['analysis']}  |  "
                f"Intuicja: {s['stats']['intuition']}  |  "
                f"Wytrzymałość: {s['stats']['endurance']}"
            )
            art_txt = f"Odkryte artefakty: {len(s['artifacts'])}/5  (Kliknij)"
        else:
            res_txt = (
                f"Health:    {s['hp']}/{s['max_hp']}\n"
                f"Energy:    {s['energy']}/{s['max_energy']}\n"
                f"Focus:     {s['focus']}/{s['max_focus']}\n"
                f"Supplies:  {s['supplies']}   |   Credits: {s['credits']}"
            )
            attr_txt = (
                f"Analysis: {s['stats']['analysis']}  |  "
                f"Intuition: {s['stats']['intuition']}  |  "
                f"Endurance: {s['stats']['endurance']}"
            )
            art_txt = f"Artifacts Found: {len(s['artifacts'])}/5  (Click)"

        self.lbl_resources.configure(text=res_txt)
        self.lbl_attributes.configure(text=attr_txt)
        self.btn_artifacts.configure(text=art_txt)

        can_focus = s["focus"] >= 15 and not s["game_over"] and not self.in_character_creation
        self.focus_check.configure(state="normal" if can_focus else "disabled")
        if not can_focus:
            self.use_focus_boost.set(False)

    def _draw_map(self, phase: float = 0.0) -> None:
        """Rysuje mapę 5 regionów i animowane cząsteczki pogodowe."""
        c = self.map_canvas
        if not c.winfo_exists():
            return
        c.delete("all")

        reg_idx = min(self.state["region_idx"], len(REGIONS) - 1)
        reg = REGIONS[reg_idx]
        weather = reg["weather"]
        accent = reg["accent"]

        for idx, (px, py, spd) in enumerate(self.particles):
            if weather == "rain":
                nx = (px + phase * 6) % 245
                ny = (py + phase * 22 * spd) % 124
                c.create_line(nx, ny, nx - 2, ny + 6, fill="#38bdf8", width=1)
            elif weather == "dust":
                nx = (px + phase * 18 * spd) % 245
                ny = (py + math.sin(phase + idx) * 4) % 124
                c.create_oval(nx, ny, nx + 2, ny + 2, fill="#d97706", outline="")
            else:
                twinkle = "#f8fafc" if math.sin(phase * 2 + idx) > 0 else "#64748b"
                c.create_oval(px, py, px + 2, py + 2, fill=twinkle, outline="")

        coords = [
            (28, 92),
            (78, 46),
            (126, 86),
            (176, 42),
            (220, 26),
        ]
        for i in range(len(coords) - 1):
            x0, y0 = coords[i]
            x1, y1 = coords[i + 1]
            line_col = accent if i < reg_idx else "#334155"
            c.create_line(x0, y0, x1, y1, fill=line_col, width=2, dash=() if i < reg_idx else (3, 3))

        for i, (nx, ny) in enumerate(coords):
            if i < reg_idx:
                c.create_oval(nx - 5, ny - 5, nx + 5, ny + 5, fill="#22c55e", outline="#f8fafc", width=1)
            elif i == reg_idx:
                pulse = 8 + 2.5 * math.sin(phase * 2.5)
                c.create_oval(nx - pulse, ny - pulse, nx + pulse, ny + pulse, outline=accent, width=1.5)
                c.create_oval(nx - 6, ny - 6, nx + 6, ny + 6, fill=accent, outline="#ffffff", width=1.5)
            else:
                c.create_oval(nx - 4, ny - 4, nx + 4, ny + 4, fill="#1e293b", outline="#64748b", width=1)

        short_label = reg["name_pl"] if self.lang == "pl" else reg["name_en"]
        c.create_text(122, 113, text=short_label, fill="#e2e8f0", font=("Consolas", 8, "bold"))

    def _animate(self) -> None:
        if not self.anim_state["running"]:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_state["phase"] += 0.08
            phase = self.anim_state["phase"]

            r = 27 + 2 * math.sin(phase)
            self.hero_canvas.coords(self.banner_ring, 48 - r, 42 - r, 48 + r, 42 + r)

            for star_id, _sx, _sy, _sr, shift in self.banner_stars:
                col = "#f8fafc" if math.sin(phase * 1.7 + shift) > -0.2 else "#475569"
                self.hero_canvas.itemconfigure(star_id, fill=col)

            self._draw_map(phase)
            self.win.after(45, self._animate)
        except tk.TclError:
            self.anim_state["running"] = False

    def _show_start_screen(self) -> None:
        """Wyświetla ekran tworzenia postaci / wyboru nowej wyprawy."""
        self.in_character_creation = True
        self.current_encounter = None
        self._refresh_sidebar()
        self._clear_choices()

        self._append_log(
            self.t(
                "=== NOWA EKSPEDYCJA: SZLAK POPIOŁÓW I GWIAZD ===",
                "=== NEW EXPEDITION: TRAIL OF ASHES & STARS ===",
            ),
            "title",
            clear=True,
        )
        self._append_log(
            self.t(
                "\nŚwiat po Wielkiej Ciszy odzyskuje głos. Jako wysłannik archiwów wyruszasz od Zardzewiałego Przekaźnika aż po Iglicę Horyzontu, by połączyć rozproszoną wiedzę.\n\nWybierz imię oraz specjalizację swojej postaci:",
                "\nAfter the Great Silence, the world is finding its voice again. As an archive envoy, you journey from the Rusted Relay to the Horizon Spire to reconnect scattered knowledge.\n\nChoose your character name and specialization:",
            ),
            "story",
        )

        setup_row = tk.Frame(self.choices_container, bg="#fffdf9")
        setup_row.pack(fill="x", pady=(0, 6))

        tk.Label(
            setup_row,
            text=self.t("Imię postaci:", "Character name:"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left", padx=(0, 6))

        name_var = tk.StringVar(value="Kajotte" if self.lang == "pl" else "Traveler")
        name_entry = tk.Entry(setup_row, textvariable=name_var, width=22, font=("TkDefaultFont", 9))
        name_entry.pack(side="left", padx=(0, 10))
        name_entry.focus_set()

        if self.save_path.exists():
            tk.Button(
                setup_row,
                text=self.t("Wczytaj ostatni zapis", "Load last save"),
                bg="#1a4b8c",
                fg="#ffffff",
                font=("TkDefaultFont", 8, "bold"),
                cursor="hand2",
                command=self.load_game,
            ).pack(side="right")

        for key, arch in ARCHETYPES.items():
            title = arch["name_pl"] if self.lang == "pl" else arch["name_en"]
            desc = arch["desc_pl"] if self.lang == "pl" else arch["desc_en"]
            st = arch["stats"]
            stat_summary = (
                f"Analiza: {st['analysis']}, Intuicja: {st['intuition']}, Wytrzymałość: {st['endurance']}"
                if self.lang == "pl"
                else f"Analysis: {st['analysis']}, Intuition: {st['intuition']}, Endurance: {st['endurance']}"
            )
            btn_text = f"▶ {title} ({stat_summary})\n    {desc}"
            tk.Button(
                self.choices_container,
                text=btn_text,
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 8),
                justify="left",
                anchor="w",
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda k=key: self._start_new_game(name_var.get(), k),
            ).pack(fill="x", pady=2)

    def _start_new_game(self, hero_name: str, arch_key: str) -> None:
        self.in_character_creation = False
        self.state = self._create_default_state(hero_name, arch_key)
        self.use_focus_boost.set(False)
        self._refresh_sidebar()

        reg = REGIONS[0]
        self._append_log(
            f"=== {reg['name_pl'] if self.lang == 'pl' else reg['name_en']} ===",
            "region",
            clear=True,
        )
        self._append_log(reg["desc_pl"] if self.lang == "pl" else reg["desc_en"], "story")
        self._render_region_hub()

    def _render_region_hub(self) -> None:
        """Wyświetla dostępne akcje w bieżącym regionie."""
        self.in_character_creation = False
        self.current_encounter = None
        self._refresh_sidebar()
        self._clear_choices()

        s = self.state
        if s["hp"] <= 0:
            s["game_over"] = True
            self._render_defeat_screen()
            return

        if s["ending"]:
            self._render_ending_screen(s["ending"])
            return

        reg_idx = min(s["region_idx"], len(REGIONS) - 1)
        reg = REGIONS[reg_idx]
        completed = set(s["completed_encounters"])
        available = [e for e in reg["encounters"] if e["id"] not in completed]

        for enc in available:
            etitle = enc["title_pl"] if self.lang == "pl" else enc["title_en"]
            prefix = "★ " if enc.get("is_finale") else "◆ "
            tk.Button(
                self.choices_container,
                text=f"{prefix}{self.t('Zbadaj', 'Explore')}: {etitle}",
                bg="#1a4b8c" if not enc.get("is_finale") else "#6b21a8",
                fg="#ffffff",
                activebackground="#235ea8",
                activeforeground="#ffffff",
                font=("TkDefaultFont", 9, "bold"),
                anchor="w",
                padx=10,
                pady=4,
                cursor="hand2",
                command=lambda e=enc: self._start_encounter(e),
            ).pack(fill="x", pady=2)

        if not reg["encounters"][0].get("is_finale"):
            tk.Button(
                self.choices_container,
                text=self.t(
                    "• Patroluj okoliczny szlak (losowe zdarzenie, koszt: 8 Energii)",
                    "• Patrol surrounding trail (random event, cost: 8 Energy)",
                ),
                bg="#f8f5ee",
                fg="#1e293b",
                font=("TkDefaultFont", 8),
                anchor="w",
                padx=10,
                pady=3,
                cursor="hand2",
                command=self._trigger_random_event,
            ).pack(fill="x", pady=2)

        if self.lang == "pl":
            rest_label = (
                "• Rozbij obóz i odpocznij (zużywa 1 Zapas -> +25 Zdrowia, +30 Energii, +15 Skupienia)"
                if s["supplies"] > 0
                else "• Krótki postój bez zapasów (+10 Energii, +8 Skupienia)"
            )
        else:
            rest_label = (
                "• Set camp and rest (uses 1 Supply -> +25 Health, +30 Energy, +15 Focus)"
                if s["supplies"] > 0
                else "• Brief halt without supplies (+10 Energy, +8 Focus)"
            )

        tk.Button(
            self.choices_container,
            text=rest_label,
            bg="#e6f4ea",
            fg="#166534",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            padx=10,
            pady=3,
            cursor="hand2",
            command=self._rest_at_camp,
        ).pack(fill="x", pady=2)

        if not available and reg_idx < len(REGIONS) - 1:
            next_reg = REGIONS[reg_idx + 1]
            next_name = next_reg["name_pl"] if self.lang == "pl" else next_reg["name_en"]
            tk.Button(
                self.choices_container,
                text=f"➜ {self.t('Wyrusz dalej', 'Advance to')}: {next_name}",
                bg="#b45309",
                fg="#ffffff",
                activebackground="#d97706",
                activeforeground="#ffffff",
                font=("TkDefaultFont", 9, "bold"),
                anchor="w",
                padx=10,
                pady=5,
                cursor="hand2",
                command=self._advance_region,
            ).pack(fill="x", pady=(4, 0))

    def _start_encounter(self, enc: dict) -> None:
        self.current_encounter = enc
        self._clear_choices()

        etitle = enc["title_pl"] if self.lang == "pl" else enc["title_en"]
        etext = enc["text_pl"] if self.lang == "pl" else enc["text_en"]

        self._append_log(f"\n--- {etitle} ---", "title")
        self._append_log(etext, "story")

        stat_labels = {
            "analysis": self.t("Analiza", "Analysis"),
            "intuition": self.t("Intuicja", "Intuition"),
            "endurance": self.t("Wytrzymałość", "Endurance"),
        }

        for choice in enc["choices"]:
            clabel = choice["label_pl"] if self.lang == "pl" else choice["label_en"]
            stat_key = choice.get("stat")
            dc = int(choice.get("dc", 0))
            cost = choice.get("cost", {})

            meta_parts = []
            if stat_key:
                p_stat = self.state["stats"].get(stat_key, 1)
                chance = max(20, min(95, 55 + (p_stat - dc) * 10))
                meta_parts.append(f"{stat_labels[stat_key]} {p_stat} • {self.t('szansa', 'chance')} {chance}%")
            if cost.get("energy"):
                meta_parts.append(f"-{cost['energy']} {self.t('Energii', 'Energy')}")
            if cost.get("supplies"):
                meta_parts.append(f"-{cost['supplies']} {self.t('Zapasów', 'Supplies')}")
            if cost.get("credits"):
                meta_parts.append(f"-{cost['credits']} {self.t('Kredytów', 'Credits')}")

            suffix = f"  [{' | '.join(meta_parts)}]" if meta_parts else ""
            tk.Button(
                self.choices_container,
                text=f"▸ {clabel}{suffix}",
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
                justify="left",
                wraplength=540,
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda c=choice, e=enc: self._resolve_choice(e, c),
            ).pack(fill="x", pady=2)

    def _resolve_choice(self, enc: dict, choice: dict) -> None:
        s = self.state
        cost = choice.get("cost", {})

        if cost.get("credits", 0) > s["credits"]:
            self._append_log(
                self.t("[BRAK ŚRODKÓW] Nie masz wystarczającej liczby kredytów.", "[INSUFFICIENT FUNDS] Not enough credits."),
                "fail",
            )
            return
        if cost.get("supplies", 0) > s["supplies"]:
            self._append_log(
                self.t("[BRAK ZAPASÓW] Nie masz wystarczającej liczby zapasów.", "[NO SUPPLIES] Not enough supplies."),
                "fail",
            )
            return

        s["credits"] = max(0, s["credits"] - cost.get("credits", 0))
        s["supplies"] = max(0, s["supplies"] - cost.get("supplies", 0))
        s["energy"] = max(0, s["energy"] - cost.get("energy", 0))
        s["turns"] += 1

        stat_key = choice.get("stat")
        dc = int(choice.get("dc", 0))
        success = True

        if stat_key:
            p_stat = s["stats"].get(stat_key, 1)
            chance = max(20, min(95, 55 + (p_stat - dc) * 10))
            if self.use_focus_boost.get() and s["focus"] >= 15:
                s["focus"] -= 15
                chance = min(98, chance + 20)
                self.use_focus_boost.set(False)
                self._append_log(
                    self.t("  [SKUPIENIE] Wyciszasz umysł (+20% do testu).", "  [FOCUS] You steady your mind (+20% to check)."),
                    "muted",
                )

            roll = random.randint(1, 100)
            success = roll <= chance
            self._append_log(
                self.t(
                    f"  [TEST] Wynik rzutu: {roll} / próg: {chance}% -> {'SUKCES' if success else 'PORAŻKA'}",
                    f"  [CHECK] Roll: {roll} / target: {chance}% -> {'SUCCESS' if success else 'FAILURE'}",
                ),
                "success" if success else "fail",
            )

        if success:
            outcome = choice["ok_pl"] if self.lang == "pl" else choice["ok_en"]
            self._append_log(outcome, "story")
            self._apply_delta(choice.get("reward", {}), positive=True)
        else:
            outcome = choice["fail_pl"] if self.lang == "pl" else choice["fail_en"]
            self._append_log(outcome, "story")
            self._apply_delta(choice.get("penalty", {}), positive=False)

        if enc["id"] not in s["completed_encounters"] and not enc["id"].startswith("rnd_"):
            s["completed_encounters"].append(enc["id"])

        self._check_level_up()
        self._render_region_hub()

    def _apply_delta(self, delta: dict, positive: bool) -> None:
        s = self.state
        sign = 1 if positive else -1

        if "hp" in delta:
            s["hp"] = max(0, min(s["max_hp"], s["hp"] + sign * delta["hp"]))
        if "energy" in delta:
            s["energy"] = max(0, min(s["max_energy"], s["energy"] + sign * delta["energy"]))
        if "focus" in delta:
            s["focus"] = max(0, min(s["max_focus"], s["focus"] + sign * delta["focus"]))
        if "supplies" in delta:
            s["supplies"] = max(0, s["supplies"] + sign * delta["supplies"])
        if "credits" in delta:
            s["credits"] = max(0, s["credits"] + sign * delta["credits"])
        if positive and "xp" in delta:
            s["xp"] += delta["xp"]

        art_id = delta.get("artifact")
        if positive and art_id and art_id not in s["artifacts"]:
            s["artifacts"].append(art_id)
            art_desc = ARTIFACTS_INFO.get(art_id, {}).get(self.lang, art_id)
            self._append_log(
                self.t(f"  ★ ODKRYTO ARTEFAKT: {art_desc}", f"  ★ ARTIFACT DISCOVERED: {art_desc}"),
                "artifact",
            )

        if "ending" in delta:
            s["ending"] = delta["ending"]

    def _check_level_up(self) -> None:
        s = self.state
        while s["xp"] >= s["xp_next"]:
            s["xp"] -= s["xp_next"]
            s["level"] += 1
            s["xp_next"] = int(s["xp_next"] * 1.35)
            s["max_hp"] += 10
            s["hp"] = s["max_hp"]
            s["max_energy"] += 5
            s["energy"] = s["max_energy"]
            s["stats"]["analysis"] += 1
            s["stats"]["intuition"] += 1
            s["stats"]["endurance"] += 1
            self._append_log(
                self.t(
                    f"\n  ▲ AWANS NA POZIOM {s['level']}! Wszystkie atrybuty (+1) i zdrowie zostały odnowione.",
                    f"\n  ▲ LEVEL UP TO {s['level']}! All attributes (+1) and health restored.",
                ),
                "success",
            )

    def _trigger_random_event(self) -> None:
        if self.state["energy"] < 8:
            self._append_log(
                self.t(
                    "[ZMĘCZENIE] Zbyt niska energia na patrol. Rozbij obóz, aby odpocząć.",
                    "[FATIGUE] Energy too low to patrol. Set camp to rest first.",
                ),
                "fail",
            )
            return
        self.state["energy"] -= 8
        template = random.choice(RANDOM_TRAVEL_EVENTS)
        enc = dict(template)
        enc["id"] = f"rnd_{self.state['turns']}"
        self._start_encounter(enc)

    def _rest_at_camp(self) -> None:
        s = self.state
        if s["supplies"] > 0:
            s["supplies"] -= 1
            s["hp"] = min(s["max_hp"], s["hp"] + 25)
            s["energy"] = min(s["max_energy"], s["energy"] + 30)
            s["focus"] = min(s["max_focus"], s["focus"] + 15)
            self._append_log(
                self.t(
                    "\n[OBÓZ] Ciepły posiłek i spokojny sen przywracają siły (+25 Zdrowia, +30 Energii, +15 Skupienia).",
                    "\n[CAMP] A warm meal and calm sleep restore your strength (+25 Health, +30 Energy, +15 Focus).",
                ),
                "success",
            )
        else:
            s["energy"] = min(s["max_energy"], s["energy"] + 10)
            s["focus"] = min(s["max_focus"], s["focus"] + 8)
            self._append_log(
                self.t(
                    "\n[POSTÓJ] Odpoczywasz bez racji żywnościowych (+10 Energii, +8 Skupienia).",
                    "\n[HALT] You rest without rations (+10 Energy, +8 Focus).",
                ),
                "muted",
            )
        self._render_region_hub()

    def _advance_region(self) -> None:
        if self.state["region_idx"] < len(REGIONS) - 1:
            self.state["region_idx"] += 1
            reg = REGIONS[self.state["region_idx"]]
            self._append_log(
                f"\n=== {reg['name_pl'] if self.lang == 'pl' else reg['name_en']} ===",
                "region",
            )
            self._append_log(reg["desc_pl"] if self.lang == "pl" else reg["desc_en"], "story")
        self._render_region_hub()

    def _render_defeat_screen(self) -> None:
        self._clear_choices()
        self._append_log(
            self.t(
                "\n=== WYPRAWA PRZERWANA ===\nTwoje siły wyczerpały się na szlaku. Możesz wczytać ostatni zapis lub rozpocząć nową ekspedycję.",
                "\n=== EXPEDITION HALTED ===\nYour strength gave out on the trail. You may load your last save or begin a new expedition.",
            ),
            "fail",
        )
        tk.Button(
            self.choices_container,
            text=self.t("Rozpocznij nową ekspedycję", "Start a new expedition"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._show_start_screen,
        ).pack(fill="x", pady=3)

    def _render_ending_screen(self, ending_key: str) -> None:
        self._clear_choices()
        s = self.state
        endings = {
            "open_signal": (
                "EPILOG I: OTWARTA SIEĆ WIEDZY",
                "EPILOGUE I: THE OPEN KNOWLEDGE NETWORK",
                "Dzięki Twojej determinacji z Iglicy Horyzontu płynie czysty, darmowy sygnał edukacyjny. Nowe pokolenie konstruktorów i badaczy odbudowuje świat w oparciu o otwartą wiedzę.",
                "Thanks to your resolve, a clean, free educational signal radiates from the Horizon Spire. A new generation of builders and scholars rebuilds the world on open knowledge.",
            ),
            "silent_beacon": (
                "EPILOG II: LATARNIA RÓWNOWAGI",
                "EPILOGUE II: THE BEACON OF BALANCE",
                "Iglica pozostaje cichym punktem orientacyjnym ponad chmurami. Bez zbędnego zgiełku wskazuje kierunek tym, którzy szukają prawdy i harmonii.",
                "The Spire remains a quiet landmark above the clouds. Free of needless noise, it points the way for all who seek truth and harmony.",
            ),
            "living_network": (
                "EPILOG III: ŻYWA SIEĆ PRZYSTANI",
                "EPILOGUE III: THE LIVING NETWORK OF HAVENS",
                "Każda stacja przekaźnikowa wzdłuż szlaku znów tętni życiem. Podróżnicy przemierzają pustkowia bezpiecznie, dzieląc się zasobami i doświadczeniem.",
                "Every relay station along the trail pulses with life once again. Travelers cross the wastelands safely, sharing resources and experience.",
            ),
        }
        t_pl, t_en, d_pl, d_en = endings.get(ending_key, endings["open_signal"])
        self._append_log(f"\n=== {self.t(t_pl, t_en)} ===", "title")
        self._append_log(self.t(d_pl, d_en), "story")
        self._append_log(
            self.t(
                f"\nPodsumowanie: Poziom {s['level']} | Tury: {s['turns']} | Artefakty: {len(s['artifacts'])}/5",
                f"\nSummary: Level {s['level']} | Turns: {s['turns']} | Artifacts: {len(s['artifacts'])}/5",
            ),
            "artifact",
        )

        tk.Button(
            self.choices_container,
            text=self.t("Zagraj ponownie (Nowa wyprawa)", "Play again (New expedition)"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._show_start_screen,
        ).pack(fill="x", pady=3)

    def _show_artifacts_dialog(self) -> None:
        owned = self.state.get("artifacts", [])
        if not owned:
            msg = self.t(
                "Nie odkryto jeszcze żadnego artefaktu. Badaj lokacje na szlaku!",
                "No artifacts discovered yet. Explore locations along the trail!",
            )
        else:
            lines = [
                f"• {ARTIFACTS_INFO[a][self.lang]}"
                for a in owned
                if a in ARTIFACTS_INFO
            ]
            msg = "\n\n".join(lines)
        messagebox.showinfo(
            self.t("Kolekcja artefaktów (SAKS RPG)", "Artifact Collection (SAKS RPG)"),
            msg,
            parent=self.win,
        )

    def save_game(self) -> None:
        """Zapisuje stan rozgrywki do pliku JSON."""
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            payload = {
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "state": self.state,
            }
            self.save_path.write_text(
                json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
            )
            self._append_log(
                self.t(
                    f"[ZAPIS] Stan gry zapisano pomyślnie ({payload['saved_at']}).",
                    f"[SAVE] Game state saved successfully ({payload['saved_at']}).",
                ),
                "success",
            )
        except OSError as err:
            self._append_log(
                self.t(f"[BŁĄD ZAPISU] {err}", f"[SAVE ERROR] {err}"),
                "fail",
            )

    def load_game(self) -> None:
        """Wczytuje zapisany stan gry z pliku JSON."""
        if not self.save_path.exists():
            self._append_log(
                self.t("[BRAK ZAPISU] Nie znaleziono pliku zapisu gry.", "[NO SAVE] No save file found."),
                "fail",
            )
            return
        try:
            raw = json.loads(self.save_path.read_text(encoding="utf-8"))
            loaded_state = raw.get("state")
            if not isinstance(loaded_state, dict) or "hero_name" not in loaded_state:
                raise ValueError("Invalid save structure")
            self.in_character_creation = False
            self.state = loaded_state
            self.use_focus_boost.set(False)
            reg = REGIONS[min(self.state["region_idx"], len(REGIONS) - 1)]
            self._append_log(
                self.t(
                    f"=== WCZYTANO ZAPIS ({raw.get('saved_at', '')}) ===",
                    f"=== SAVE LOADED ({raw.get('saved_at', '')}) ===",
                ),
                "title",
                clear=True,
            )
            self._append_log(reg["desc_pl"] if self.lang == "pl" else reg["desc_en"], "story")
            self._render_region_hub()
        except (OSError, ValueError, json.JSONDecodeError) as err:
            self._append_log(
                self.t(f"[BŁĄD ODCZYTU] {err}", f"[LOAD ERROR] {err}"),
                "fail",
            )


def open_rpg_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera grę RPG fabularną w wersji polskiej."""
    game = SaksNarrativeRPG(parent, lang="pl")
    if parent is None:
        game.win.mainloop()


def open_rpg_en(parent: tk.Misc | None = None) -> None:
    """Opens the narrative RPG game in English."""
    game = SaksNarrativeRPG(parent, lang="en")
    if parent is None:
        game.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    game = SaksNarrativeRPG(parent=None, lang=lang)
    game.win.mainloop()


if __name__ == "__main__":
    main()