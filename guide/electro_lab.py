#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta Electro Lab (Electronics Calculators & Arduino/Breadboard Guide)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import html
import json
import math
import os
import re
import subprocess # nosec B404
import sys
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
LAST_ACTIVITY_FILE = DATA_DIR / "electro_lab_last.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION

# Ciemna paleta kolorów spójna z innymi modułami SAKS Beta / Kajotte Studio.
THEME = {
    "bg_main": "#0b1120",
    "bg_panel": "#111827",
    "bg_card": "#172033",
    "bg_row_alt": "#131c2e",
    "bg_select": "#1e3a8a",
    "border": "#243249",
    "accent": "#3b82f6",
    "accent_hover": "#2563eb",
    "accent_soft": "#60a5fa",
    "text_main": "#e5e7eb",
    "text_muted": "#94a3b8",
    "ok": "#34d399",
    "warn": "#fbbf24",
    "err": "#f87171",
}

# Standardowe szeregi rezystorów (dekada bazowa).
E12_BASE = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)
E24_BASE = (
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1,
)
STD_WATTS = (0.125, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0)

# Definicje kolorów pasków rezystora.
DIGIT_BANDS = [
    ("black",  0, "#111827", "Czarny (0)",    "Black (0)"),
    ("brown",  1, "#7c4700", "Brązowy (1)",   "Brown (1)"),
    ("red",    2, "#dc2626", "Czerwony (2)",  "Red (2)"),
    ("orange", 3, "#ea580c", "Pomarańcz. (3)", "Orange (3)"),
    ("yellow", 4, "#eab308", "Żółty (4)",     "Yellow (4)"),
    ("green",  5, "#16a34a", "Zielony (5)",   "Green (5)"),
    ("blue",   6, "#2563eb", "Niebieski (6)", "Blue (6)"),
    ("violet", 7, "#7c3aed", "Fioletowy (7)", "Violet (7)"),
    ("grey",   8, "#64748b", "Szary (8)",     "Grey (8)"),
    ("white",  9, "#f1f5f9", "Biały (9)",     "White (9)"),
]

MULT_BANDS = [
    ("silver", 0.01,     "#cbd5e1", "Srebrny (×0,01)", "Silver (×0.01)"),
    ("gold",   0.1,      "#d4af37", "Złoty (×0,1)",    "Gold (×0.1)"),
    ("black",  1.0,      "#111827", "Czarny (×1)",     "Black (×1)"),
    ("brown",  10.0,     "#7c4700", "Brązowy (×10)",   "Brown (×10)"),
    ("red",    100.0,    "#dc2626", "Czerwony (×100)", "Red (×100)"),
    ("orange", 1e3,      "#ea580c", "Pomarańcz. (×1k)", "Orange (×1k)"),
    ("yellow", 1e4,      "#eab308", "Żółty (×10k)",    "Yellow (×10k)"),
    ("green",  1e5,      "#16a34a", "Zielony (×100k)", "Green (×100k)"),
    ("blue",   1e6,      "#2563eb", "Niebieski (×1M)", "Blue (×1M)"),
    ("violet", 1e7,      "#7c3aed", "Fioletowy (×10M)", "Violet (×10M)"),
]

TOL_BANDS = [
    ("brown",  1.0,  "#7c4700", "Brązowy (±1%)",    "Brown (±1%)"),
    ("red",    2.0,  "#dc2626", "Czerwony (±2%)",   "Red (±2%)"),
    ("green",  0.5,  "#16a34a", "Zielony (±0,5%)",  "Green (±0.5%)"),
    ("blue",   0.25, "#2563eb", "Niebieski (±0,25%)", "Blue (±0.25%)"),
    ("violet", 0.1,  "#7c3aed", "Fioletowy (±0,1%)", "Violet (±0.1%)"),
    ("gold",   5.0,  "#d4af37", "Złoty (±5%)",      "Gold (±5%)"),
    ("silver", 10.0, "#cbd5e1", "Srebrny (±10%)",   "Silver (±10%)"),
]

# Profesjonalny poradnik techniczny (PL / EN).
# Format bloków: (typ, tekst), gdzie typ in {"h1", "h2", "body", "bullet", "code", "warn", "ok"}
GUIDE_SECTIONS = {
    "pl": [
        {
            "id": "breadboard",
            "title": "1. Płytka stykowa — budowa i limity",
            "blocks": [
                ("h1", "Architektura i parametry elektryczne płytki stykowej (breadboard)"),
                ("body", "Płytka stykowa służy do szybkiego, bezlutowego prototypowania obwodów niskiego napięcia i małej mocy. Wewnątrz plastikowego korpusu znajdują się rzędy sprężystych blaszek (najczęściej z brązu fosforowego lub niklowanego mosiądzu), które zaciskają się na wyprowadzeniach elementów."),
                ("h2", "Topologia połączeń wewnętrznych"),
                ("bullet", "Szyny zasilające (+ / −): biegną wzdłuż krawędzi płytki (czerwona = napięcie zasilania, niebieska/czarna = masa GND). Uwaga: na dużych płytkach 830-otworowych szyny bywają przerwane dokładnie w połowie długości — jeżeli brakuje ciągłości nadruku linii, należy je zmostkować krótkimi zworkami."),
                ("bullet", "Pola robocze (kolumny a–e oraz f–j): są łączone w krótkich, 5-otworowych segmentach poprzecznych. Środkowy rowek izolacyjny ma szerokość 7,62 mm (0,3 cala) i służy do osadzania układów scalonych w obudowach DIP tak, aby przeciwległe rzędy nóżek nie były ze sobą zwarte."),
                ("h2", "Ograniczenia prądowe i częstotliwościowe"),
                ("code", "Typowe parametry płytki stykowej (orientacyjne):\n"
                         "  Bezpieczny prąd na pojedynczy styk : 0,5 – 1,0 A (maks. 1,5 A chwilowo)\n"
                         "  Zalecane napięcie pracy            : do 30 V DC (praktycznie 3,3 – 12 V)\n"
                         "  Pojemność pasożytnicza (rząd-rząd) : ok. 2 – 5 pF\n"
                         "  Rezystancja styku (nowa płytka)    : zwykle < 50 mΩ (rośnie przy zużyciu)"),
                ("warn", "Nie wpychaj w otwory zbyt grubych wyprowadzeń (np. diod prostowniczych 1N4007, grubych stabilizatorów TO-220 czy końcówek potencjometrów). Trwałe odkształcenie blaszek powoduje luźny styk i przerywanie obwodu przy późniejszym użyciu cienkich nóżek rezystorów."),
                ("bullet", "Pojemność pasożytnicza i indukcyjność długich zworek ograniczają pracę w wysokich częstotliwościach — powyżej kilku MHz (rezonatory kwarcowe, szybkie magistrale SPI, obwody RF) połączenia na płytce stykowej stają się niestabilne."),
                ("bullet", "Przewody połączeniowe: do płaskich, trwałych połączeń najlepiej stosować sztywny drut miedziany jednodrutowy 22 AWG (≈0,64 mm). Przewody typu Dupont sprawdzają się głównie do łączenia płytki stykowej z listwami goldpin modułów."),
            ],
        },
        {
            "id": "limits",
            "title": "2. Limity elektryczne Arduino i ESP",
            "blocks": [
                ("h1", "Limity prądowe i napięciowe mikrokontrolerów (Arduino Uno R3 vs 3,3 V)"),
                ("body", "Większość usterek przy prototypowaniu wynika z przekroczenia wydajności prądowej pinu I/O lub stabilizatora napięcia na płytce. Mikrokontroler służy do przekazywania sygnałów sterujących, a nie bezpośredniego zasilania silników, przekaźników czy wielu diod."),
                ("code", "Arduino Uno R3 (ATmega328P, logika 5 V):\n"
                         "  Napięcie logiczne pinów I/O          : 5,0 V\n"
                         "  Zalecany prąd ciągły na 1 pin I/O    : maks. 20 mA\n"
                         "  Absolutne maksimum na 1 pin I/O      : 40 mA (ryzyko uszkodzenia pinu)\n"
                         "  Łączny prąd VCC / GND (cały układ)   : maks. 200 mA (sprawdź grupy portów)\n"
                         "  Bezpiecznik portu USB                : polimerowy 500 mA\n"
                         "  Gniazdo DC / pin VIN (stabilizator)  : zalecane 7 – 12 V DC\n"
                         "  Pin 3.3V (osobny stabilizator)       : maks. ok. 50 mA\n"
                         "  Dopuszczalne napięcie na wejściu I/O : od -0,5 V do VCC + 0,5 V"),
                ("h2", "Straty mocy w stabilizatorze liniowym (VIN / DC jack)"),
                ("body", "Arduino Uno R3 używa liniowego stabilizatora 5 V, który zamienia nadwyżkę napięcia w ciepło według wzoru P = (V_in − 5 V) × I. Przy zasilaniu 12 V i obciążeniu 200 mA na stabilizatorze wydziela się (12 − 5) × 0,2 = 1,4 W. Dlatego przy większej liczbie modułów lepiej używać zasilacza 5 V (lub 7–9 V na VIN) zamiast 12 V."),
                ("h2", "Płytki 3,3 V (ESP32, RP2040, Arduino Nano 33)"),
                ("code", "Typowe płytki o logice 3,3 V (orientacyjnie):\n"
                         "  Napięcie logiczne pinów I/O          : 3,3 V (NIE tolerują 5 V!)\n"
                         "  Zalecany prąd ciągły na 1 pin I/O    : 6 – 12 mA (zależnie od modelu)\n"
                         "  Uwaga dla ESP32 / Wi-Fi              : szpilki poboru 250 – 500 mA"),
                ("warn", "Pin 3.3V na Arduino Uno R3 (ok. 50 mA) ma zbyt małą wydajność prądową, aby zasilać moduły Wi-Fi (ESP8266 / ESP32), karty SD w czasie zapisu lub modemy GSM. Zawsze stosuj zewnętrzny stabilizator/przetwornicę 3,3 V o wydajności min. 500 mA–1 A."),
            ],
        },
        {
            "id": "levels",
            "title": "3. Mieszanie logiki 5 V ↔ 3,3 V",
            "blocks": [
                ("h1", "Bezpieczna komunikacja między układami 5 V i 3,3 V"),
                ("body", "Podłączenie wyjścia logicznego 5 V (np. Arduino Uno) bezpośrednio do wejścia układu 3,3 V (czujnik, pamięć Flash, ekran OLED, ESP32) może trwale uszkodzić jego diody zabezpieczające i port I/O."),
                ("h2", "Sygnał jednokierunkowy: 5 V TX → 3,3 V RX"),
                ("bullet", "Dla sygnałów wolniejszych (wejścia cyfrowe, UART do ok. 115 200 bps) wystarczy pasywny dzielnik rezystorowy: R1 = 1 kΩ (między wyjściem 5 V a wejściem 3,3 V) oraz R2 = 2 kΩ (między wejściem 3,3 V a GND), co daje V_out = 5 × 2 / (1 + 2) = 3,33 V (lub zestaw E24: R1 = 1,8 kΩ, R2 = 3,3 kΩ → 3,24 V)."),
                ("bullet", "Dzielnik rezystorowy służy wyłącznie do sygnałów o wysokiej impedancji wejściowej. Nie wolno zasilać nim modułów 3,3 V — napięcie gwałtownie spadnie przy poborze prądu."),
                ("h2", "Sygnał jednokierunkowy: 3,3 V TX → 5 V RX"),
                ("body", "W ATmega328P przy zasilaniu VCC = 5 V próg rozpoznania stanu wysokiego (VIH) wynosi 0,6 × VCC = 3,0 V. Sygnał 3,3 V jest zazwyczaj odczytywany poprawnie jako stan wysoki, ale margines odporności na zakłócenia jest niewielki (ok. 0,3 V)."),
                ("h2", "Magistrale dwukierunkowe (I²C) i szybkie (SPI)"),
                ("bullet", "Dla I²C (SDA/SCL) i szybkiego SPI stosuj aktywny dwukierunkowy konwerter poziomów (np. oparty na tranzystorach MOSFET BSS138 lub dedykowanych układach buforujących)."),
                ("warn", "Uważaj na wbudowane rezystory podciągające (pull-up) w gotowych modułach I²C. Jeżeli moduł 5 V podciąga linie SDA/SCL do 5 V, napięcie to trafi na układ 3,3 V mimo braku zasilania 5 V na linii danych."),
            ],
        },
        {
            "id": "loads",
            "title": "4. LED, tranzystory i cewki",
            "blocks": [
                ("h1", "Sterowanie diodami LED, tranzystorami i obciążeniami indukcyjnymi"),
                ("h2", "Diody LED — polaryzacja i dobór rezystora"),
                ("bullet", "Anoda (+) to dłuższe wyprowadzenie; katoda (−) to krótsze wyprowadzenie oraz spłaszczona krawędź plastikowego kołnierza obudowy (wewnątrz diody większa „flaga” metalowa to katoda)."),
                ("bullet", "Diodę LED steruje się prądowo — zawsze wymaga elementu ograniczającego prąd. Podłączenie bezpośrednio do źródła napięcia lub równoległe łączenie dwóch diod na jednym wspólnym rezystorze to błąd konstrukcyjny (nawet minimalne różnice napięcia przewodzenia Vf powodują nierówny rozpływ prądu i przegrzewanie jednej z diod)."),
                ("h2", "Tranzystory jako klucze prądowe"),
                ("body", "Gdy obciążenie wymaga więcej niż 20 mA (taśmy LED, brzęczyki, przekaźniki, silniki DC), pin mikrokontrolera steruje wyłącznie bramką lub bazą tranzystora."),
                ("bullet", "MOSFET N-kanałowy z poziomem logicznym (logic-level, np. IRLZ44N lub IRLML2502): pełne otwarcie przy V_GS = 3,3–5 V. Zaleca się rezystor szeregowy w bramce 100–220 Ω (tłumi oscylacje i ogranicza prąd ładowania pojemności bramki) oraz rezystor ściągający 10 kΩ między bramką a GND (gwarantuje wyłączenie podczas resetu MCU, gdy pin ma wysoką impedancję)."),
                ("bullet", "Tranzystor bipolarny NPN (np. BC337, 2N2222): zawsze wymaga rezystora bazy. Aby zapewnić pewne nasycenie tranzystora jako klucza, przyjmuje się wymuszone wzmocnienie β_sat ≈ 10 (czyli I_B ≈ I_C / 10)."),
                ("h2", "Dioda zwrotna (flyback) dla cewek i silników"),
                ("ok", "Przy wyłączaniu cewki przekaźnika, elektrozaworu lub silnika DC powstaje silny impuls przepięcia samoindukcji (U = −L × dI/dt), sięgający dziesiątek lub setek woltów. Równolegle do cewki należy włączyć diodę zwrotną (np. 1N4007 lub szybką diodę Schottky'ego) w kierunku zaporowym — pasek katody skierowany w stronę plusa (+) zasilania cewki."),
            ],
        },
        {
            "id": "inputs",
            "title": "5. Wejścia, pull-up i debounce",
            "blocks": [
                ("h1", "Prawidłowa obsługa przycisków i wejść cyfrowych"),
                ("h2", "Problem nieustalonego stanu wejścia (floating pin)"),
                ("body", "Pin skonfigurowany jako INPUT bez zewnętrznego lub wewnętrznego powiązania z VCC albo GND ma bardzo wysoką impedancję wejściową. Działa jak antena zbierająca pole elektryczne 50 Hz i ładunki elektrostatyczne — program odczytuje losowe zmiany 0 i 1."),
                ("bullet", "Najprostsze i najczystsze rozwiązanie na Arduino to wbudowane podciąganie: pinMode(PIN, INPUT_PULLUP). Przycisk zwieramy wtedy bezpośrednio między pinem a GND. Wewnętrzny rezystor pull-up (w ATmega328P ma ok. 20–50 kΩ) utrzymuje stan HIGH, a wciśnięcie wymusza stan LOW (logika aktywna niska)."),
                ("bullet", "W środowisku o silnych zakłóceniach lub przy dłuższych przewodach warto zastosować mocniejsze, zewnętrzne podciąganie 4,7–10 kΩ (lub pull-down 10 kΩ do GND)."),
                ("h2", "Drgania styków (contact bouncing)"),
                ("body", "Blaszki mechanicznego przycisku odbijają się od siebie podczas przełączania, generując serię kilkunastu fałszywych impulsów w czasie ok. 5–20 ms. W programie należy stosować nieblokujące filtrowanie czasowe oparte na millis() (okno stabilizacji 25–50 ms) zamiast funkcji delay()."),
                ("code", "const uint8_t BTN_PIN = 2;\n"
                         "const uint32_t DEBOUNCE_MS = 30;\n"
                         "int lastRaw = HIGH, stableState = HIGH;\n"
                         "uint32_t lastChangeMs = 0;\n\n"
                         "// W loop():\n"
                         "int raw = digitalRead(BTN_PIN);\n"
                         "if (raw != lastRaw) { lastChangeMs = millis(); lastRaw = raw; }\n"
                         "if ((millis() - lastChangeMs) >= DEBOUNCE_MS && raw != stableState) {\n"
                         "    stableState = raw;\n"
                         "    if (stableState == LOW) { /* pewne naciśnięcie przycisku */ }\n"
                         "}"),
            ],
        },
        {
            "id": "power",
            "title": "6. Masa (GND), odsprzęganie i I²C",
            "blocks": [
                ("h1", "Zasilanie, wspólna masa, kondensatory odsprzęgające i I²C"),
                ("h2", "Wspólna masa (common GND)"),
                ("body", "Wszystkie układy wymieniające sygnały elektryczne (np. Arduino zasilane z USB oraz zewnętrzny zasilacz 5 V/12 V napędzający serwomechanizm lub pasek LED) muszą mieć połączone przewody masy GND. Bez wspólnego punktu odniesienia napięcie sygnału logicznego nie ma zdefiniowanej wartości."),
                ("h2", "Kondensatory odsprzęgające (decoupling)"),
                ("bullet", "Ceramiczny 100 nF (oznaczenie 104): umieszczany możliwie najbliżej nóżek zasilających VCC–GND każdego dodatkowego układu scalonego na płytce. Tłumi szybkie impulsy prądowe powstające przy przełączaniu bramek logicznych."),
                ("bullet", "Elektrolityczny 47–470 µF (min. 16 V dla układów 5 V): umieszczany na głównej szynie zasilającej płytki stykowej jako lokalny bufor energii przy krótkich skokach obciążenia."),
                ("warn", "Nie zasilaj serwomechanizmów (SG90, MG996R) ani silników DC z pinu 5V Arduino. Prąd rozruchowy silnika sięga 0,5–2 A, co powoduje chwilowe zapadnięcie napięcia na linii 5 V i natychmiastowy reset mikrokontrolera (brown-out detection)."),
                ("h2", "Magistrala I²C — rezystory podciągające"),
                ("body", "Linie SDA i SCL działają w trybie otwartego drenu (open-drain) i zawsze wymagają rezystorów podciągających do napięcia logiki magistrali: typowo 4,7 kΩ dla 100 kHz (Standard Mode) oraz ok. 2,2 kΩ dla 400 kHz (Fast Mode) przy krótkich połączeniach."),
            ],
        },
        {
            "id": "safety",
            "title": "7. Checklista ESD i pomiary",
            "blocks": [
                ("h1", "Procedura bezpieczeństwa, ESD i poprawne pomiary multimetrem"),
                ("h2", "Checklista przed pierwszym włączeniem zasilania"),
                ("ok", "1. Upewnij się, że kabel USB i zasilacz DC są całkowicie odłączone podczas przekładania elementów."),
                ("ok", "2. Sprawdź multimetrem (test ciągłości / rezystancji), czy nie ma zwarcia między szyną + a − na płytce."),
                ("ok", "3. Zweryfikuj polaryzację diod LED, diod prostowniczych, kondensatorów elektrolitycznych (pasek = minus) i układów scalonych (wycięcie / kropka = pin 1)."),
                ("ok", "4. Zmierz napięcie wyjściowe niepodłączonego zasilacza przed wpięciem go do układu."),
                ("ok", "5. Stosuj konsekwentny kod barwny przewodów: czerwony = +5 V, pomarańczowy/żółty = +3,3 V (lub zasilanie wyższe), czarny/niebieski = GND, pozostałe = sygnały."),
                ("h2", "Trzy żelazne zasady pracy z multimetrem"),
                ("bullet", "Napięcie (V): mierzymy zawsze RÓWNOLEGLE do mierzonego elementu (sonda czarna COM na GND)."),
                ("bullet", "Prąd (mA / A): mierzymy wyłącznie SZEREGOWO (przerywamy obwód i wpinamy miernik w szereg). Przyłożenie amperomierza równolegle do źródła napięcia powoduje natychmiastowe zwarcie i przepalenie bezpiecznika miernika."),
                ("bullet", "Rezystancja (Ω) i ciągłość: mierzymy wyłącznie w całkowicie odłączonym od zasilania układzie. Zmierzenie omomierzem w układzie pod napięciem fałszuje wynik i może uszkodzić miernik."),
                ("h2", "Ochrona przed wyładowaniami elektrostatycznymi (ESD)"),
                ("body", "Wyładowanie ESD z ciała człowieka (niewyczuwalne poniżej ok. 3 kV) potrafi uszkodzić struktury CMOS, tranzystory MOSFET (szczególnie nieosłonięte bramki) oraz układy komunikacyjne. Przed dotknięciem płytki rozładuj się dotykając uziemionego metalowego elementu i unikaj odzieży syntetycznej."),
            ],
        },
        {
            "id": "cheatsheet",
            "title": "8. Wzory i ściąga ATmega328P",
            "blocks": [
                ("h1", "Podręczna ściąga inżynierska — wzory, PWM, ADC i pamięć"),
                ("code", "Podstawowe wzory:\n"
                         "  Prawo Ohma                : U = I × R   |   I = U / R   |   R = U / I\n"
                         "  Moc elektryczna           : P = U × I = I² × R = U² / R\n"
                         "  Rezystor dla diody LED    : R = (Vs − n × Vf) / If\n"
                         "  Dzielnik (nieobciążony)   : Vout = Vin × R2 / (R1 + R2)\n"
                         "  Filtr RC (dolnoprzepust.) : fc = 1 / (2π × R × C)   |   τ = R × C\n"
                         "  Rezystory szeregowo       : Rs = R1 + R2 + ... + Rn\n"
                         "  Rezystory równolegle      : 1/Rp = 1/R1 + 1/R2 + ... + 1/Rn"),
                ("h2", "Przetwornik ADC i PWM w Arduino Uno R3 (16 MHz)"),
                ("code", "ADC (10-bit, domyślnie Vref = 5,0 V):\n"
                         "  Zakres surowy             : 0 – 1023 (1024 stany)\n"
                         "  Rozdzielczość (1 LSB)     : 5,0 V / 1024 ≈ 4,88 mV / krok\n"
                         "  Referencja wewnętrzna     : analogReference(INTERNAL) → ~1,1 V (1,07 mV/LSB)\n\n"
                         "Domyślne częstotliwości analogWrite() (PWM 8-bit, 0–255):\n"
                         "  Piny 5 i 6  (Timer0)      : ~976,6 Hz (Fast PWM; używany przez millis/delay!)\n"
                         "  Piny 9 i 10 (Timer1)      : ~490,2 Hz (Phase-Correct PWM)\n"
                         "  Piny 3 i 11 (Timer2)      : ~490,2 Hz (Phase-Correct PWM)\n\n"
                         "Zasoby pamięci ATmega328P:\n"
                         "  Flash  : 32 kB (~0,5 kB bootloader Optiboot)\n"
                         "  SRAM   : 2 kB  (stos i zmienne — używaj F(\"tekst\") dla stałych napisów!)\n"
                         "  EEPROM : 1 kB  (trwałość ok. 100 000 zapisów — nie zapisuj w pętli loop()!)"),
            ],
        },
    ],
    "en": [
        {
            "id": "breadboard",
            "title": "1. Breadboard — structure & limits",
            "blocks": [
                ("h1", "Breadboard internal architecture and electrical limits"),
                ("body", "A solderless breadboard enables rapid low-voltage, low-power circuit prototyping. Underneath the plastic housing, rows of spring clips (typically phosphor bronze or nickel-plated brass) grip component leads firmly."),
                ("h2", "Internal connection topology"),
                ("bullet", "Power rails (+ / −): run lengthwise along both edges (red = supply rail, blue/black = GND). Note: on full-size 830-point breadboards, power rails are often split right in the middle — if the painted line breaks, bridge the gap with short jumpers."),
                ("bullet", "Terminal strips (columns a–e and f–j): grouped in short 5-hole horizontal rows. The central isolation trough is 7.62 mm (0.3 in) wide to accommodate DIP IC packages without shorting opposite pins."),
                ("h2", "Current and frequency limitations"),
                ("code", "Typical breadboard ratings (guidelines):\n"
                         "  Safe current per contact clip     : 0.5 – 1.0 A (1.5 A brief peak max)\n"
                         "  Recommended voltage range         : up to 30 V DC (typically 3.3 – 12 V)\n"
                         "  Parasitic capacitance (row-to-row): approx. 2 – 5 pF\n"
                         "  Contact resistance (new board)    : usually < 50 mΩ (degrades with wear)"),
                ("warn", "Avoid forcing thick leads (such as 1N4007 diodes, TO-220 voltage regulators, or heavy potentiometer pins) into spring sockets. Permanently bent clips cause intermittent connections later with thinner resistor leads."),
                ("bullet", "Parasitic capacitance and jumper inductance limit high-frequency operation — above a few MHz (crystal oscillators, fast SPI buses, RF circuits), solderless breadboards become unreliable."),
                ("bullet", "Wire selection: use solid-core 22 AWG (≈0.64 mm) wire for flat, durable board jumpers. Flexible Dupont cables are best reserved for connecting breadboards to external pin headers."),
            ],
        },
        {
            "id": "limits",
            "title": "2. Arduino & ESP electrical limits",
            "blocks": [
                ("h1", "Current and voltage limits of microcontrollers (Arduino Uno R3 vs 3.3 V)"),
                ("body", "Most prototyping failures happen when an I/O pin or onboard linear regulator is overloaded. A microcontroller pin is designed for control signals, not for powering motors, relays, or multiple LEDs directly."),
                ("code", "Arduino Uno R3 (ATmega328P, 5 V logic):\n"
                         "  I/O logic voltage                 : 5.0 V\n"
                         "  Recommended continuous I/O current: 20 mA max per pin\n"
                         "  Absolute maximum per I/O pin      : 40 mA (risk of permanent damage)\n"
                         "  Total VCC / GND package current   : 200 mA max (check port group limits)\n"
                         "  USB polyfuse protection           : 500 mA\n"
                         "  DC jack / VIN regulator input     : 7 – 12 V DC recommended\n"
                         "  3.3V pin (dedicated regulator)    : approx. 50 mA max\n"
                         "  Safe voltage range on I/O pins    : -0.5 V to VCC + 0.5 V"),
                ("h2", "Thermal dissipation in the linear regulator (VIN / DC jack)"),
                ("body", "The Uno R3 uses a linear 5 V regulator that burns excess voltage as heat: P = (V_in − 5 V) × I. At 12 V input and 200 mA draw, the regulator dissipates (12 − 5) × 0.2 = 1.4 W. Prefer a regulated 5 V supply (or 7–9 V on VIN) over 12 V when powering multiple peripherals."),
                ("h2", "3.3 V boards (ESP32, RP2040, Arduino Nano 33)"),
                ("code", "Typical 3.3 V logic boards (guidelines):\n"
                         "  I/O logic voltage                 : 3.3 V (NOT 5 V tolerant!)\n"
                         "  Recommended continuous I/O current: 6 – 12 mA (device-dependent)\n"
                         "  ESP32 / Wi-Fi radio note          : current spikes reach 250 – 500 mA"),
                ("warn", "The 3.3V pin on an Arduino Uno R3 (~50 mA max) cannot power Wi-Fi modules (ESP8266/ESP32), SD cards during writes, or cellular modems. Always use a separate 3.3 V regulator rated for at least 500 mA–1 A."),
            ],
        },
        {
            "id": "levels",
            "title": "3. Mixing 5 V ↔ 3.3 V logic",
            "blocks": [
                ("h1", "Safely interfacing 5 V and 3.3 V logic systems"),
                ("body", "Connecting a 5 V logic output (e.g. Arduino Uno) straight into a 3.3 V input pin (sensors, flash chips, OLED modules, ESP32) can destroy internal clamping diodes and permanently damage the input port."),
                ("h2", "Unidirectional: 5 V TX → 3.3 V RX"),
                ("bullet", "For slower signals (digital inputs, UART up to ~115,200 bps), a passive resistive divider works well: R1 = 1 kΩ (5 V output to 3.3 V input) and R2 = 2 kΩ (3.3 V input to GND) yields 3.33 V (or E24 pair: 1.8 kΩ + 3.3 kΩ → 3.24 V)."),
                ("bullet", "Never use a resistive voltage divider to power a 3.3 V module — output voltage collapses immediately under load current."),
                ("h2", "Unidirectional: 3.3 V TX → 5 V RX"),
                ("body", "On the ATmega328P at VCC = 5 V, the minimum high-level input threshold (VIH) is 0.6 × VCC = 3.0 V. A 3.3 V signal usually registers as logic HIGH, though with reduced noise margin (~0.3 V)."),
                ("h2", "Bidirectional (I²C) and high-speed (SPI) buses"),
                ("bullet", "For I²C (SDA/SCL) and fast SPI lines, use an active bidirectional logic-level shifter (such as BSS138 MOSFET modules or dedicated buffer ICs)."),
                ("warn", "Inspect onboard pull-up resistors on breakout boards. If a 5 V I²C module pulls SDA/SCL up to 5 V, that voltage will back-feed directly into any connected 3.3 V device."),
            ],
        },
        {
            "id": "loads",
            "title": "4. LEDs, transistors & coils",
            "blocks": [
                ("h1", "Driving LEDs, transistors, and inductive loads safely"),
                ("h2", "LED polarity and current limiting"),
                ("bullet", "The anode (+) is the longer lead; the cathode (−) is the shorter lead next to the flat edge on the rim (inside the lens, the wider metal anvil is usually the cathode)."),
                ("bullet", "LEDs are current-driven devices and always require current limiting. Connecting two LEDs directly in parallel across a single shared resistor is poor engineering practice — tiny forward-voltage (Vf) mismatches cause unequal current sharing and thermal runaway."),
                ("h2", "Using transistors as electronic switches"),
                ("body", "Whenever a load draws more than 20 mA (LED strips, buzzers, relays, DC motors), the microcontroller pin should drive only a transistor gate or base."),
                ("bullet", "Logic-level N-channel MOSFET (e.g. IRLZ44N, IRLML2502): turns on cleanly at V_GS = 3.3–5 V. Add a 100–220 Ω gate series resistor (damps ringing and peak charging current) plus a 10 kΩ pull-down resistor from gate to GND (prevents floating activation during MCU reset)."),
                ("bullet", "BJT NPN transistor (e.g. BC337, 2N2222): always requires a base resistor. Size it for forced saturation gain β_sat ≈ 10 (I_B ≈ I_C / 10)."),
                ("h2", "Flyback diode protection for inductive loads"),
                ("ok", "Switching off a relay coil, solenoid, or DC motor induces a high-voltage spike (U = −L × dI/dt) reaching tens or hundreds of volts. Always place a flyback diode (e.g. 1N4007 or fast Schottky) in reverse-parallel across the coil — cathode band facing the positive (+) supply rail."),
            ],
        },
        {
            "id": "inputs",
            "title": "5. Inputs, pull-up & debounce",
            "blocks": [
                ("h1", "Handling pushbuttons and digital inputs cleanly"),
                ("h2", "Preventing floating input states"),
                ("body", "A pin configured as INPUT with no pull-up or pull-down resistor has extremely high input impedance. It acts as an antenna picking up 50/60 Hz mains hum and static charge, producing random 0/1 transitions."),
                ("bullet", "The cleanest Arduino solution is internal pull-up: pinMode(PIN, INPUT_PULLUP). Wire the button between the pin and GND. The internal ATmega328P pull-up resistor (~20–50 kΩ) holds HIGH until pressed, pulling LOW (active-low logic)."),
                ("bullet", "In electrically noisy setups or with long wire runs, add a stronger external 4.7–10 kΩ pull-up (or 10 kΩ pull-down to GND)."),
                ("h2", "Contact bouncing (software debounce)"),
                ("body", "Mechanical switch contacts physically bounce open and closed for 5–20 ms on each press. Use non-blocking timestamp filtering via millis() (25–50 ms stability window) instead of blocking delay() calls."),
                ("code", "const uint8_t BTN_PIN = 2;\n"
                         "const uint32_t DEBOUNCE_MS = 30;\n"
                         "int lastRaw = HIGH, stableState = HIGH;\n"
                         "uint32_t lastChangeMs = 0;\n\n"
                         "// Inside loop():\n"
                         "int raw = digitalRead(BTN_PIN);\n"
                         "if (raw != lastRaw) { lastChangeMs = millis(); lastRaw = raw; }\n"
                         "if ((millis() - lastChangeMs) >= DEBOUNCE_MS && raw != stableState) {\n"
                         "    stableState = raw;\n"
                         "    if (stableState == LOW) { /* confirmed press */ }\n"
                         "}"),
            ],
        },
        {
            "id": "power",
            "title": "6. Common GND, decoupling & I²C",
            "blocks": [
                ("h1", "Power integrity, common ground, decoupling, and I²C pull-ups"),
                ("h2", "Common ground reference (GND)"),
                ("body", "All devices exchanging logic signals (e.g. an Arduino powered via USB and an external 5 V/12 V supply powering servos or LED strips) must share a connected GND reference. Without a common ground, signal voltages are undefined."),
                ("h2", "Decoupling capacitors"),
                ("bullet", "100 nF ceramic (marking 104): placed directly across the VCC–GND pins of every additional IC on the breadboard to shunt high-frequency switching transients."),
                ("bullet", "47–470 µF electrolytic (rated ≥16 V for 5 V rails): placed across the breadboard main power rail to absorb brief current surges."),
                ("warn", "Do not power servos (SG90, MG996R) or DC motors from the Arduino 5V pin. Stall/inrush current spikes of 0.5–2 A collapse the rail and trigger an immediate brown-out reset."),
                ("h2", "I²C bus pull-up resistors"),
                ("body", "SDA and SCL are open-drain lines requiring pull-up resistors to the bus logic voltage: typically 4.7 kΩ for 100 kHz Standard Mode and ~2.2 kΩ for 400 kHz Fast Mode over short cables."),
            ],
        },
        {
            "id": "safety",
            "title": "7. ESD checklist & measurements",
            "blocks": [
                ("h1", "Safety checklist, ESD precautions, and multimeter discipline"),
                ("h2", "Pre-power verification checklist"),
                ("ok", "1. Confirm USB and external DC power are fully disconnected before moving wires or parts."),
                ("ok", "2. Check continuity/resistance between + and − rails with a multimeter to rule out dead shorts."),
                ("ok", "3. Verify polarity of LEDs, diodes, electrolytic capacitors (stripe = negative), and IC orientation (notch/dot = pin 1)."),
                ("ok", "4. Measure the output voltage of any external power supply before connecting it to the circuit."),
                ("ok", "5. Keep consistent wire coloring: red = +5 V, orange/yellow = +3.3 V (or higher rail), black/blue = GND, other colors = signals."),
                ("h2", "Three strict multimeter rules"),
                ("bullet", "Voltage (V): always probe in PARALLEL across the component (black COM probe on GND)."),
                ("bullet", "Current (mA / A): always measure in SERIES by opening the circuit path. Placing an ammeter directly across a voltage source creates an instant short circuit and blows the meter fuse."),
                ("bullet", "Resistance (Ω) and continuity: measure strictly with power REMOVED. Probing energized nodes yields bogus readings and can damage the multimeter."),
                ("h2", "Electrostatic discharge (ESD) protection"),
                ("body", "Human ESD discharges below ~3 kV are imperceptible yet can destroy CMOS inputs and exposed MOSFET gates. Discharge yourself by touching a grounded metal surface before handling bare boards or ICs."),
            ],
        },
        {
            "id": "cheatsheet",
            "title": "8. Formulas & ATmega328P sheet",
            "blocks": [
                ("h1", "Quick engineering reference — formulas, PWM, ADC, and memory"),
                ("code", "Core formulas:\n"
                         "  Ohm's law                 : U = I × R   |   I = U / R   |   R = U / I\n"
                         "  Electrical power          : P = U × I = I² × R = U² / R\n"
                         "  LED series resistor       : R = (Vs − n × Vf) / If\n"
                         "  Unloaded voltage divider  : Vout = Vin × R2 / (R1 + R2)\n"
                         "  RC low-pass filter        : fc = 1 / (2π × R × C)   |   τ = R × C\n"
                         "  Series resistors          : Rs = R1 + R2 + ... + Rn\n"
                         "  Parallel resistors        : 1/Rp = 1/R1 + 1/R2 + ... + 1/Rn"),
                ("h2", "ADC & PWM on Arduino Uno R3 (16 MHz)"),
                ("code", "ADC (10-bit, default Vref = 5.0 V):\n"
                         "  Raw range                 : 0 – 1023 (1024 discrete bins)\n"
                         "  Step resolution (1 LSB)   : 5.0 V / 1024 ≈ 4.88 mV per step\n"
                         "  Internal reference        : analogReference(INTERNAL) → ~1.1 V (1.07 mV/LSB)\n\n"
                         "Default analogWrite() frequencies (8-bit PWM, 0–255):\n"
                         "  Pins 5 & 6  (Timer0)      : ~976.6 Hz (Fast PWM; shared with millis/delay!)\n"
                         "  Pins 9 & 10 (Timer1)      : ~490.2 Hz (Phase-Correct PWM)\n"
                         "  Pins 3 & 11 (Timer2)      : ~490.2 Hz (Phase-Correct PWM)\n\n"
                         "ATmega328P memory budget:\n"
                         "  Flash  : 32 kB (~0.5 kB used by Optiboot bootloader)\n"
                         "  SRAM   : 2 kB  (stack & globals — wrap string literals in F(\"text\")!)\n"
                         "  EEPROM : 1 kB  (~100,000 write endurance — never write inside loop()!)"),
            ],
        },
    ],
}

TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta — Electro Lab (Kalkulator elektronika i poradnik Arduino)",
        "header_title": "SAKS BETA — ELECTRO LAB",
        "header_sub": f"Kalkulator elektronika (Ohm, LED, dzielnik, kody paskowe, ADC/PWM) i poradnik Arduino • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "EN",
        "card_last": "Ostatnie obliczenie",
        "card_res": "Rezystor / Wynik",
        "card_pwr": "Moc / Zapas",
        "card_cnt": "Obliczeń w sesji",
        "tab_ohm": "Ohma i moc",
        "tab_led": "Dioda LED",
        "tab_div": "Dzielnik i sieci",
        "tab_bands": "Kody paskowe",
        "tab_mcu": "Arduino ADC/PWM",
        "tab_guide": "Poradnik Arduino",
        "btn_calc": "Oblicz",
        "btn_clear": "Wyczyść pola",
        "btn_copy": "Kopiuj raport",
        "btn_export_txt": "Eksport TXT",
        "btn_export_json": "Eksport JSON",
        "btn_export_html": "Eksport HTML",
        "btn_export_guide": "Eksportuj poradnik HTML",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy. Wybierz zakładkę i wprowadź wartości (obsługuje kropkę, przecinek i sufiksy k, M, m, u, n).",
        "status_calc_ok": "Obliczono: {label}.",
        "status_copied": "Skopiowano raport Electro Lab do schowka.",
        "status_saved": "Zapisano plik: {path}",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_json": "Zapisz raport JSON",
        "dialog_save_html": "Zapisz raport HTML",
        "dialog_save_guide": "Zapisz poradnik Arduino HTML",
        "report_title": "SAKS Beta — Raport Electro Lab",
        "report_guide_title": "SAKS Beta — Profesjonalny poradnik Arduino i płytek prototypowych",
        "report_date": "Data wygenerowania",
        "report_footer": "Wygenerowano modułem SAKS Beta (GPLv3) • Kajotte-studio.com",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
        # Ohm
        "ohm_hint": "Wpisz dokładnie DWIE znane wartości (pozostałe dwa pola zostaw puste). Obsługuje np. 4.7k, 20m, 3,3.",
        "ohm_u": "Napięcie U [V]:",
        "ohm_i": "Prąd I [A]:",
        "ohm_r": "Rezystancja R [Ω]:",
        "ohm_p": "Moc P [W]:",
        "ohm_err_cnt": "Podaj dokładnie dwie dodatnie wartości spośród U, I, R, P.",
        "ohm_err_val": "Wartości muszą być liczbami dodatnimi (> 0).",
        # LED
        "led_hint": "Dobierz bezpieczny rezystor szeregowy (najbliższa wartość E12/E24 ≥ R_obliczone) z 2× zapasem mocy.",
        "led_vs": "Zasilanie Vs [V]:",
        "led_vf": "Napięcie diody Vf [V]:",
        "led_if": "Prąd docelowy If [mA]:",
        "led_n": "Liczba LED szeregowo:",
        "led_preset_v": "Zasilanie:",
        "led_preset_c": "Kolor LED:",
        "led_err_val": "Podaj poprawne liczby dodatnie (liczba LED musi być liczbą całkowitą ≥ 1).",
        "led_err_vs": "Napięcie zasilania Vs musi być wyższe niż suma spadków napięcia (n × Vf).",
        # Divider & networks
        "div_title": "Dzielnik napięcia (z opcjonalnym obciążeniem R_load)",
        "div_vin": "Napięcie wejściowe Vin [V]:",
        "div_r1": "Rezystor górny R1 [Ω]:",
        "div_r2": "Rezystor dolny R2 [Ω]:",
        "div_rload": "Obciążenie R_load [Ω] (opcj.):",
        "div_preset": "Preset 5 V → 3,3 V",
        "div_calc": "Oblicz dzielnik",
        "div_err": "Podaj poprawne dodatnie wartości Vin, R1 i R2 (R_load opcjonalnie > 0).",
        "net_title": "Połączenia szeregowe i równoległe rezystorów",
        "net_list": "Lista rezystorów (po przecinku, np. 220, 330, 1k, 4.7k):",
        "net_calc": "Oblicz zastępcze",
        "net_err": "Podaj co najmniej dwie dodatnie wartości rezystorów rozdzielone przecinkiem.",
        # Bands
        "band_mode": "Liczba pasków:",
        "band_4": "4 paski (E12/E24)",
        "band_5": "5 pasków (1% / E96)",
        "band_b1": "Pasek 1 (cyfra):",
        "band_b2": "Pasek 2 (cyfra):",
        "band_b3": "Pasek 3 (cyfra):",
        "band_mul": "Mnożnik:",
        "band_tol": "Tolerancja:",
        "band_save": "Zapisz wynik do raportu",
        # MCU
        "mcu_adc_title": "Przelicznik ADC (Arduino Uno 10-bit / ESP32 12-bit)",
        "mcu_vref": "Napięcie odniesienia Vref [V]:",
        "mcu_bits": "Rozdzielczość:",
        "mcu_raw": "Wartość surowa ADC:",
        "mcu_volt": "Lub napięcie wejściowe [V]:",
        "mcu_btn_adc": "Przelicz ADC",
        "mcu_pwm_title": "Przelicznik PWM i filtr dolnoprzepustowy RC",
        "mcu_pwm_val": "Wartość analogWrite (0–255):",
        "mcu_rc_r": "Rezystor filtru R [Ω]:",
        "mcu_rc_c": "Kondensator C (np. 10u, 100n) [F]:",
        "mcu_btn_pwm": "Przelicz PWM + RC",
        "mcu_err": "Sprawdź poprawność wpisanych wartości (napięcie 0–Vref, wartość w zakresie rozdzielczości).",
        # Guide
        "guide_sections": "Rozdziały poradnika",
        "guide_hint": "Profesjonalna dokumentacja offline dla Arduino Uno R3 (ATmega328P), płytek 3,3 V i breadboardów.",
        # Common labels
        "lbl_none": "Brak obliczeń do eksportu. Wykonaj najpierw dowolne obliczenie.",
        "lbl_warn_pin": "UWAGA: prąd przekracza zalecane 20 mA na pin Arduino Uno R3!",
        "lbl_warn_led": "UWAGA: prąd przekracza typowe maksimum 30 mA dla standardowej diody LED 3/5 mm!",
        "lbl_ok_margin": "OK — bezpieczny zapas prądu i mocy.",
        "lbl_div_note": "Uwaga: dzielnik rezystorowy nadaje się wyłącznie do linii sygnałowych, nie do zasilania modułów.",
        "lbl_history": "Historia obliczeń",
        "col_time": "Czas",
        "col_mod": "Moduł",
        "col_summary": "Podsumowanie",
    },
    "en": {
        "window_title": "SAKS Beta — Electro Lab (Electronics Calculator & Arduino Guide)",
        "header_title": "SAKS BETA — ELECTRO LAB",
        "header_sub": f"Electronics calculators (Ohm, LED, divider, color codes, ADC/PWM) & Arduino guide • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "PL",
        "card_last": "Last calculation",
        "card_res": "Resistor / Result",
        "card_pwr": "Power / Rating",
        "card_cnt": "Session calcs",
        "tab_ohm": "Ohm & power",
        "tab_led": "LED resistor",
        "tab_div": "Divider & arrays",
        "tab_bands": "Color codes",
        "tab_mcu": "Arduino ADC/PWM",
        "tab_guide": "Arduino guide",
        "btn_calc": "Calculate",
        "btn_clear": "Clear fields",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_export_html": "Export HTML",
        "btn_export_guide": "Export guide HTML",
        "btn_close": "Close",
        "status_ready": "Ready. Select a tab and enter values (supports dot, comma, and suffixes k, M, m, u, n).",
        "status_calc_ok": "Calculated: {label}.",
        "status_copied": "Electro Lab report copied to clipboard.",
        "status_saved": "File saved: {path}",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_json": "Save JSON report",
        "dialog_save_html": "Save HTML report",
        "dialog_save_guide": "Save Arduino guide HTML",
        "report_title": "SAKS Beta — Electro Lab Report",
        "report_guide_title": "SAKS Beta — Professional Arduino & Breadboard Engineering Guide",
        "report_date": "Generated at",
        "report_footer": "Generated by SAKS Beta module (GPLv3) • Kajotte-studio.com",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        # Ohm
        "ohm_hint": "Enter EXACTLY TWO known quantities (leave the other two empty). Supports e.g. 4.7k, 20m, 3.3.",
        "ohm_u": "Voltage U [V]:",
        "ohm_i": "Current I [A]:",
        "ohm_r": "Resistance R [Ω]:",
        "ohm_p": "Power P [W]:",
        "ohm_err_cnt": "Enter exactly two positive values among U, I, R, P.",
        "ohm_err_val": "Values must be positive numbers (> 0).",
        # LED
        "led_hint": "Selects a safe standard resistor (nearest E12/E24 ≥ R_exact) with ≥2× power derating.",
        "led_vs": "Supply Vs [V]:",
        "led_vf": "LED forward Vf [V]:",
        "led_if": "Target current If [mA]:",
        "led_n": "LEDs in series:",
        "led_preset_v": "Supply:",
        "led_preset_c": "LED color:",
        "led_err_val": "Enter valid positive numbers (LED count must be an integer ≥ 1).",
        "led_err_vs": "Supply voltage Vs must exceed total forward drop (n × Vf).",
        # Divider & networks
        "div_title": "Voltage divider (with optional R_load)",
        "div_vin": "Input voltage Vin [V]:",
        "div_r1": "Top resistor R1 [Ω]:",
        "div_r2": "Bottom resistor R2 [Ω]:",
        "div_rload": "Load R_load [Ω] (optional):",
        "div_preset": "Preset 5 V → 3.3 V",
        "div_calc": "Calculate divider",
        "div_err": "Enter valid positive Vin, R1, and R2 (optional R_load > 0).",
        "net_title": "Series & parallel resistor networks",
        "net_list": "Resistor values (comma-separated, e.g. 220, 330, 1k, 4.7k):",
        "net_calc": "Calculate equivalent",
        "net_err": "Enter at least two positive resistor values separated by commas.",
        # Bands
        "band_mode": "Band count:",
        "band_4": "4 bands (E12/E24)",
        "band_5": "5 bands (1% / E96)",
        "band_b1": "Band 1 (digit):",
        "band_b2": "Band 2 (digit):",
        "band_b3": "Band 3 (digit):",
        "band_mul": "Multiplier:",
        "band_tol": "Tolerance:",
        "band_save": "Add result to report",
        # MCU
        "mcu_adc_title": "ADC converter (Arduino Uno 10-bit / ESP32 12-bit)",
        "mcu_vref": "Reference voltage Vref [V]:",
        "mcu_bits": "Resolution:",
        "mcu_raw": "Raw ADC count:",
        "mcu_volt": "Or input voltage [V]:",
        "mcu_btn_adc": "Convert ADC",
        "mcu_pwm_title": "PWM converter & RC low-pass filter",
        "mcu_pwm_val": "analogWrite value (0–255):",
        "mcu_rc_r": "Filter resistor R [Ω]:",
        "mcu_rc_c": "Capacitor C (e.g. 10u, 100n) [F]:",
        "mcu_btn_pwm": "Calculate PWM + RC",
        "mcu_err": "Verify your input values (voltage within 0–Vref, count within resolution).",
        # Guide
        "guide_sections": "Guide chapters",
        "guide_hint": "Professional offline reference for Arduino Uno R3 (ATmega328P), 3.3 V boards, and breadboards.",
        # Common labels
        "lbl_none": "No calculations yet. Run any calculation first.",
        "lbl_warn_pin": "WARNING: current exceeds recommended 20 mA on an Arduino Uno R3 pin!",
        "lbl_warn_led": "WARNING: current exceeds typical 30 mA max for a standard 3/5 mm LED!",
        "lbl_ok_margin": "OK — safe current and power margin.",
        "lbl_div_note": "Note: resistive dividers are for signal lines only — never use them to power modules.",
        "lbl_history": "Calculation history",
        "col_time": "Time",
        "col_mod": "Module",
        "col_summary": "Summary",
    },
}

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    try:
        import tkinter as _tk
        from tkinter import messagebox as _messagebox

        _root = _tk.Tk()
        _root.withdraw()

        if _messagebox.askyesno(
            "SAKS Beta",
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))
            else:
                _messagebox.showerror(
                    "SAKS Beta",
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _root.destroy()
    except ImportError:
        print(
            "SAKS Beta: uruchom moduł przez login.py / launch this module via login.py.",
            file=sys.stderr,
        )
    sys.exit(0)


# -------------------- Funkcje obliczeniowe i formatujące --------------------

SUFFIX_MAP = {
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "µ": 1e-6,
    "μ": 1e-6,
    "m": 1e-3,
    "r": 1.0,
    "k": 1e3,
    "K": 1e3,
    "M": 1e6,
    "G": 1e9,
}

_NUM_RE = re.compile(r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([pnuµμmrkKMG]?)(?:[ΩohmVfAWF]*)?\s*$")


def parse_eng(text: str) -> float | None:
    """Parsuje liczbę z opcjonalnym przecinkiem lub sufiksem SI (np. 4.7k, 100n, 20m)."""
    raw = text.strip().replace(",", ".")
    if not raw:
        return None
    raw = raw.replace("Ω", "").replace("ohm", "").replace("OHM", "")
    # Specjalny przypadek dla notacji rezystorów typu 4k7 -> 4.7k
    m_mid = re.fullmatch(r"(\d+)([rRkKM])(\d+)", raw)
    if m_mid:
        base_str = f"{m_mid.group(1)}.{m_mid.group(3)}"
        return float(base_str) * SUFFIX_MAP[m_mid.group(2)]
    m = _NUM_RE.match(raw)
    if not m:
        return None
    val = float(m.group(1))
    sfx = m.group(2)
    return val * SUFFIX_MAP[sfx] if sfx else val


def fmt_si(value: float, unit: str, decimals: int = 3) -> str:
    """Formatuje wartość z czytelnym przedrostkiem SI."""
    if value == 0:
        return f"0 {unit}"
    abs_v = abs(value)
    if abs_v >= 1e6:
        return f"{value / 1e6:.{decimals}g} M{unit}"
    if abs_v >= 1e3:
        return f"{value / 1e3:.{decimals}g} k{unit}"
    if abs_v >= 1.0:
        return f"{value:.{decimals}g} {unit}"
    if abs_v >= 1e-3:
        return f"{value * 1e3:.{decimals}g} m{unit}"
    if abs_v >= 1e-6:
        return f"{value * 1e6:.{decimals}g} µ{unit}"
    return f"{value * 1e9:.{decimals}g} n{unit}"


def recommend_wattage(dissipated_w: float) -> str:
    """Zaleca standardową moc rezystora z min. 2× zapasem bezpieczeństwa."""
    target = dissipated_w * 2.0
    for w in STD_WATTS:
        if target <= w:
            if w == 0.125:
                return "0.125 W (1/8 W)"
            if w == 0.25:
                return "0.25 W (1/4 W)"
            if w == 0.5:
                return "0.5 W (1/2 W)"
            return f"{w:g} W"
    return f"≥ {target:.1f} W"


def _build_series(base: tuple) -> list:
    vals = []
    for dec in range(0, 8):
        mul = 10.0 ** dec
        for b in base:
            vals.append(round(b * mul, 4))
    return vals


E12_VALUES = _build_series(E12_BASE)
E24_VALUES = _build_series(E24_BASE)


def find_nearest(value: float, series: list, upward_only: bool = False) -> float:
    """Znajduje najbliższą wartość z szeregu (lub najbliższą ≥ value)."""
    if upward_only:
        for v in series:
            if v >= value - 1e-9:
                return v
        return series[-1]
    return min(series, key=lambda v: abs(v - value))


def solve_ohm(u: float | None, i: float | None, r: float | None, p: float | None) -> dict:
    """Rozwiązuje prawo Ohma i wzór na moc dla dokładnie 2 znanych wartości."""
    known = [x is not None for x in (u, i, r, p)]
    if sum(known) != 2:
        raise ValueError("need_two")
    if any(x is not None and x <= 0 for x in (u, i, r, p)):
        raise ValueError("non_positive")

    if u is not None and i is not None:
        r = u / i
        p = u * i
        formula = "R = U / I ; P = U × I"
    elif u is not None and r is not None:
        i = u / r
        p = (u * u) / r
        formula = "I = U / R ; P = U² / R"
    elif u is not None and p is not None:
        i = p / u
        r = (u * u) / p
        formula = "I = P / U ; R = U² / P"
    elif i is not None and r is not None:
        u = i * r
        p = i * i * r
        formula = "U = I × R ; P = I² × R"
    elif i is not None and p is not None:
        u = p / i
        r = p / (i * i)
        formula = "U = P / I ; R = P / I²"
    else:
        u = math.sqrt(p * r)
        i = math.sqrt(p / r)
        formula = "U = √(P × R) ; I = √(P / R)"

    return {
        "module": "ohm",
        "voltage_v": round(u, 6),
        "current_a": round(i, 8),
        "resistance_ohm": round(r, 4),
        "power_w": round(p, 6),
        "formula": formula,
        "recommended_wattage": recommend_wattage(p),
    }


def solve_led(vs: float, vf: float, if_ma: float, count: int = 1) -> dict:
    """Oblicza rezystor ograniczający prąd dla diod LED połączonych szeregowo."""
    if vs <= 0 or vf <= 0 or if_ma <= 0 or count < 1:
        raise ValueError("invalid")
    v_total = vf * count
    if v_total >= vs:
        raise ValueError("vs_too_low")
    i_target = if_ma / 1000.0
    r_exact = (vs - v_total) / i_target
    r_e12 = find_nearest(r_exact, E12_VALUES, upward_only=True)
    r_e24 = find_nearest(r_exact, E24_VALUES, upward_only=True)
    i_real_e24 = (vs - v_total) / r_e24
    p_res = (i_real_e24 ** 2) * r_e24
    p_leds = v_total * i_real_e24

    return {
        "module": "led",
        "vs_v": round(vs, 4),
        "vf_v": round(vf, 4),
        "count": count,
        "target_ma": round(if_ma, 3),
        "r_exact_ohm": round(r_exact, 2),
        "r_e12_ohm": r_e12,
        "r_e24_ohm": r_e24,
        "i_real_ma": round(i_real_e24 * 1000.0, 2),
        "p_res_w": round(p_res, 6),
        "p_leds_w": round(p_leds, 6),
        "recommended_wattage": recommend_wattage(p_res),
        "warn_pin": (i_real_e24 * 1000.0) > 20.0,
        "warn_led": (i_real_e24 * 1000.0) > 30.0,
    }


def solve_divider(vin: float, r1: float, r2: float, rload: float | None = None) -> dict:
    """Oblicza dzielnik napięcia (nieobciążony oraz z opcjonalnym R_load)."""
    if vin <= 0 or r1 <= 0 or r2 <= 0:
        raise ValueError("invalid")
    if rload is not None and rload <= 0:
        raise ValueError("invalid")
    v_unloaded = vin * (r2 / (r1 + r2))
    i_q = vin / (r1 + r2)
    p1 = (i_q ** 2) * r1
    p2 = (i_q ** 2) * r2

    result = {
        "module": "divider",
        "vin_v": round(vin, 4),
        "r1_ohm": round(r1, 3),
        "r2_ohm": round(r2, 3),
        "v_out_unloaded_v": round(v_unloaded, 4),
        "i_quiescent_ma": round(i_q * 1000.0, 4),
        "p_r1_w": round(p1, 6),
        "p_r2_w": round(p2, 6),
        "p_total_w": round(p1 + p2, 6),
        "r_load_ohm": round(rload, 3) if rload is not None else None,
        "v_out_loaded_v": None,
        "sag_pct": None,
    }

    if rload is not None:
        r2_eff = (r2 * rload) / (r2 + rload)
        v_loaded = vin * (r2_eff / (r1 + r2_eff))
        result["v_out_loaded_v"] = round(v_loaded, 4)
        result["sag_pct"] = round((1.0 - (v_loaded / v_unloaded)) * 100.0, 2)

    return result


def solve_network(values: list) -> dict:
    """Oblicza rezystancję zastępczą szeregową i równoległą."""
    if len(values) < 2 or any(v <= 0 for v in values):
        raise ValueError("invalid")
    r_series = sum(values)
    r_parallel = 1.0 / sum(1.0 / v for v in values)
    return {
        "module": "network",
        "values_ohm": [round(v, 3) for v in values],
        "r_series_ohm": round(r_series, 4),
        "r_series_e24": find_nearest(r_series, E24_VALUES),
        "r_parallel_ohm": round(r_parallel, 4),
        "r_parallel_e24": find_nearest(r_parallel, E24_VALUES),
    }


def save_last_activity(history: list) -> None:
    """Zapisuje wyłącznie ostatnie wyniki obliczeń do data/electro_lab_last.json."""
    if not history:
        return
    snap = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "app_version": APP_VERSION,
        "entries_count": len(history),
        "last_entry": history[-1],
        "history": history[-50:],
    }
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LAST_ACTIVITY_FILE.write_text(
            json.dumps(snap, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


def build_txt_report(history: list, lang: str = "pl") -> str:
    t = TRANSLATIONS[lang]
    lines = [
        "=" * 92,
        t["report_title"].upper(),
        "=" * 92,
        f"{t['report_date']}: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"{t['card_cnt']}: {len(history)}",
        "-" * 92,
    ]
    if not history:
        lines.append(t["lbl_none"])
    else:
        for item in history:
            lines.append(f"[{item['timestamp']}] {item['module'].upper()}: {item['summary']}")
            for k, v in item.get("details", {}).items():
                lines.append(f"    {k}: {v}")
            lines.append("")
    lines.append("-" * 92)
    lines.append(t["report_footer"])
    lines.append("=" * 92)
    return "\n".join(lines)


def _render_guide_html_blocks(blocks: list) -> str:
    out = []
    in_ul = False
    for btype, text in blocks:
        esc = html.escape(text)
        if btype == "bullet":
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{esc}</li>")
            continue
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if btype == "h1":
            out.append(f"<h2>{esc}</h2>")
        elif btype == "h2":
            out.append(f"<h3>{esc}</h3>")
        elif btype == "body":
            out.append(f"<p>{esc}</p>")
        elif btype == "code":
            out.append(f"<pre>{esc}</pre>")
        elif btype == "warn":
            out.append(f"<div class='callout warn'>{esc}</div>")
        elif btype == "ok":
            out.append(f"<div class='callout ok'>{esc}</div>")
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def build_guide_html(default_lang: str = "pl") -> str:
    """Generuje samodzielny, dwujęzyczny dokument HTML poradnika (bez JS, ścisły CSP)."""
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""

    pl_body = "\n".join(
        f"<section class='chapter'>{_render_guide_html_blocks(sec['blocks'])}</section>"
        for sec in GUIDE_SECTIONS["pl"]
    )
    en_body = "\n".join(
        f"<section class='chapter'>{_render_guide_html_blocks(sec['blocks'])}</section>"
        for sec in GUIDE_SECTIONS["en"]
    )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — Arduino &amp; Breadboard Guide</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: {THEME["bg_main"]}; color: {THEME["text_main"]}; line-height: 1.6;
  }}
  .lang-input {{ position: absolute; opacity: 0; pointer-events: none; }}
  .t-en {{ display: none; }}
  .lang-input:checked ~ .page .t-pl {{ display: none; }}
  .lang-input:checked ~ .page .t-en {{ display: block; }}
  .page {{ max-width: 960px; margin: 0 auto; padding: 28px 18px 48px; }}
  .header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding: 18px 20px; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px; margin-bottom: 20px;
  }}
  h1 {{ margin: 0; font-size: 20px; color: {THEME["accent_soft"]}; }}
  h2 {{ margin: 0 0 10px; font-size: 18px; color: {THEME["accent_soft"]}; }}
  h3 {{ margin: 16px 0 6px; font-size: 14px; color: {THEME["text_main"]}; text-transform: uppercase; letter-spacing: 0.03em; }}
  p, li {{ font-size: 14px; color: {THEME["text_main"]}; }}
  ul {{ margin: 6px 0 10px 20px; padding: 0; }}
  li {{ margin-bottom: 5px; }}
  pre {{
    background: {THEME["bg_main"]}; border: 1px solid {THEME["border"]};
    border-radius: 6px; padding: 12px 14px; overflow-x: auto;
    font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 13px; color: {THEME["accent_soft"]};
  }}
  .chapter {{
    background: {THEME["bg_panel"]}; border: 1px solid {THEME["border"]};
    border-radius: 10px; padding: 18px 22px; margin-bottom: 16px;
  }}
  .callout {{
    padding: 10px 14px; border-radius: 6px; margin: 10px 0; font-size: 13px; border-left: 4px solid;
  }}
  .callout.warn {{ background: #2d2410; border-color: {THEME["warn"]}; color: #fef3c7; }}
  .callout.ok {{ background: #0f2c27; border-color: {THEME["ok"]}; color: #d1fae5; }}
  .lang-btn {{
    cursor: pointer; user-select: none; padding: 8px 14px; border-radius: 6px;
    background: {THEME["accent"]}; color: #fff; font-weight: 600; font-size: 13px;
  }}
  footer {{ margin-top: 24px; text-align: center; font-size: 12px; color: {THEME["text_muted"]}; }}
</style>
</head>
<body>
<input type="checkbox" id="lang-toggle" class="lang-input"{checked_attr}>
<div class="page">
  <div class="header">
    <div>
      <h1>
        <span class="t-pl">{html.escape(pl_t["report_guide_title"])}</span>
        <span class="t-en">{html.escape(en_t["report_guide_title"])}</span>
      </h1>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">EN</span>
      <span class="t-en">PL</span>
    </label>
  </div>

  <div class="t-pl">{pl_body}</div>
  <div class="t-en">{en_body}</div>

  <footer>
    <span class="t-pl">{html.escape(pl_t["report_footer"])}</span>
    <span class="t-en">{html.escape(en_t["report_footer"])}</span>
  </footer>
</div>
</body>
</html>
"""


def build_html_report(history: list, default_lang: str = "pl") -> str:
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""

    rows = []
    for item in history:
        det_str = "; ".join(f"{k}: {v}" for k, v in item.get("details", {}).items())
        rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(item['timestamp'])}</td>"
            f"<td class='mono'>{html.escape(item['module'].upper())}</td>"
            f"<td>{html.escape(item['summary'])}</td>"
            f"<td class='mono'>{html.escape(det_str)}</td>"
            f"</tr>"
        )

    tbody = "".join(rows) if rows else f"<tr><td colspan='4'>{html.escape(pl_t['lbl_none'])}</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — Electro Lab Report</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: {THEME["bg_main"]}; color: {THEME["text_main"]}; line-height: 1.45;
  }}
  .lang-input {{ position: absolute; opacity: 0; pointer-events: none; }}
  .t-en {{ display: none; }}
  .lang-input:checked ~ .page .t-pl {{ display: none; }}
  .lang-input:checked ~ .page .t-en {{ display: inline; }}
  .page {{ max-width: 1180px; margin: 0 auto; padding: 24px 16px 40px; }}
  .header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding: 18px 20px; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px; margin-bottom: 16px;
  }}
  h1 {{ margin: 0; font-size: 20px; color: {THEME["accent_soft"]}; }}
  .sub {{ margin-top: 4px; font-size: 13px; color: {THEME["text_muted"]}; }}
  .lang-btn {{
    cursor: pointer; user-select: none; padding: 8px 14px; border-radius: 6px;
    background: {THEME["accent"]}; color: #fff; font-weight: 600; font-size: 13px;
  }}
  .wrap {{
    overflow-x: auto; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 8px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; word-break: break-word; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  footer {{ margin-top: 20px; text-align: center; font-size: 12px; color: {THEME["text_muted"]}; }}
</style>
</head>
<body>
<input type="checkbox" id="lang-toggle" class="lang-input"{checked_attr}>
<div class="page">
  <div class="header">
    <div>
      <h1>
        <span class="t-pl">{html.escape(pl_t["report_title"])}</span>
        <span class="t-en">{html.escape(en_t["report_title"])}</span>
      </h1>
      <div class="sub">{datetime.now().strftime("%Y-%m-%d %H:%M:%S")} • SAKS Beta {html.escape(str(APP_VERSION))}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">EN</span>
      <span class="t-en">PL</span>
    </label>
  </div>

  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_time"]}</span><span class="t-en">{en_t["col_time"]}</span></th>
          <th><span class="t-pl">{pl_t["col_mod"]}</span><span class="t-en">{en_t["col_mod"]}</span></th>
          <th><span class="t-pl">{pl_t["col_summary"]}</span><span class="t-en">{en_t["col_summary"]}</span></th>
          <th>Szczegóły / Details</th>
        </tr>
      </thead>
      <tbody>{tbody}</tbody>
    </table>
  </div>

  <footer>
    <span class="t-pl">{html.escape(pl_t["report_footer"])}</span>
    <span class="t-en">{html.escape(en_t["report_footer"])}</span>
  </footer>
</div>
</body>
</html>
"""


# -------------------- Interfejs graficzny (tkinter) --------------------

def run_gui(initial_lang: str = "pl") -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter) modułu Electro Lab."""
    import tkinter as tk
    from tkinter import filedialog, font as tkfont, messagebox, ttk

    class SaksElectroLabApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.history = []
            self._guide_idx = 0

            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            win_w = min(1140, max(900, sw - 40))
            win_h = min(720, max(560, sh - 90))
            pos_x = max(0, (sw - win_w) // 2)
            pos_y = max(0, (sh - win_h) // 2 - 15)
            self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
            self.minsize(min(860, win_w), min(520, win_h))

            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._init_vars()
            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self._update_band_result()

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _init_vars(self) -> None:
            # Ohm
            self.ohm_u_var = tk.StringVar(value="5")
            self.ohm_i_var = tk.StringVar(value="")
            self.ohm_r_var = tk.StringVar(value="220")
            self.ohm_p_var = tk.StringVar(value="")
            # LED
            self.led_vs_var = tk.StringVar(value="5")
            self.led_vf_var = tk.StringVar(value="1.8")
            self.led_if_var = tk.StringVar(value="15")
            self.led_n_var = tk.StringVar(value="1")
            # Divider & network
            self.div_vin_var = tk.StringVar(value="5")
            self.div_r1_var = tk.StringVar(value="1k")
            self.div_r2_var = tk.StringVar(value="2k")
            self.div_rl_var = tk.StringVar(value="")
            self.net_list_var = tk.StringVar(value="220, 330, 1k")
            # Bands
            self.band_mode_var = tk.IntVar(value=4)
            self.band_b1_var = tk.IntVar(value=2)
            self.band_b2_var = tk.IntVar(value=2)
            self.band_b3_var = tk.IntVar(value=0)
            self.band_mul_var = tk.IntVar(value=3)  # ×10
            self.band_tol_var = tk.IntVar(value=5)  # ±5% gold
            # MCU ADC / PWM
            self.mcu_vref_var = tk.StringVar(value="5.0")
            self.mcu_bits_var = tk.StringVar(value="10-bit (0-1023)")
            self.mcu_raw_var = tk.StringVar(value="512")
            self.mcu_volt_var = tk.StringVar(value="")
            self.mcu_pwm_var = tk.StringVar(value="128")
            self.mcu_rc_r_var = tk.StringVar(value="10k")
            self.mcu_rc_c_var = tk.StringVar(value="10u")

        def _close_app(self) -> None:
            if self.history:
                save_last_activity(self.history)
            self.destroy()

        def _record(self, mod: str, summary: str, details: dict, card_res: str, card_pwr: str = "—") -> None:
            entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "module": mod,
                "summary": summary,
                "details": details,
            }
            self.history.append(entry)
            save_last_activity(self.history)
            self.card_values["card_last"].configure(text=mod.upper())
            self.card_values["card_res"].configure(text=card_res)
            self.card_values["card_pwr"].configure(text=card_pwr)
            self.card_values["card_cnt"].configure(text=str(len(self.history)))
            self.lbl_status.configure(text=self._t("status_calc_ok").format(label=summary), fg=THEME["ok"])

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")
            style.configure("Saks.TNotebook", background=THEME["bg_main"], borderwidth=0)
            style.configure(
                "Saks.TNotebook.Tab",
                background=THEME["bg_card"],
                foreground=THEME["text_muted"],
                padding=(12, 7),
                font=("Segoe UI", 9, "bold"),
            )
            style.map(
                "Saks.TNotebook.Tab",
                background=[("selected", THEME["bg_panel"])],
                foreground=[("selected", THEME["accent_soft"])],
            )
            style.configure(
                "Saks.Vertical.TScrollbar",
                background=THEME["bg_card"],
                troughcolor=THEME["bg_main"],
                bordercolor=THEME["border"],
                arrowcolor=THEME["text_muted"],
            )

        def _make_btn(self, parent, command, variant: str = "normal") -> tk.Button:
            if variant == "primary":
                bg, hover, fg, border = THEME["accent"], THEME["accent_hover"], "#ffffff", THEME["accent"]
                weight = "bold"
            else:
                bg, hover, fg, border = THEME["bg_card"], THEME["border"], THEME["text_main"], THEME["border"]
                weight = "normal"
            btn = tk.Button(
                parent,
                command=command,
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground="#ffffff",
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=border,
                padx=12,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9, weight),
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _make_entry(self, parent, var: tk.StringVar, width: int = 18) -> tk.Entry:
            return tk.Entry(
                parent,
                textvariable=var,
                width=width,
                bg=THEME["bg_card"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 11),
            )

        def _make_result_box(self, parent, height: int = 9) -> tk.Text:
            box = tk.Text(
                parent,
                height=height,
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 10),
                padx=12,
                pady=10,
                wrap="word",
                state="disabled",
            )
            box.tag_configure("accent", foreground=THEME["accent_soft"], font=("Consolas", 10, "bold"))
            box.tag_configure("ok", foreground=THEME["ok"])
            box.tag_configure("warn", foreground=THEME["warn"], font=("Consolas", 10, "bold"))
            box.tag_configure("err", foreground=THEME["err"], font=("Consolas", 10, "bold"))
            return box

        def _set_box(self, box: tk.Text, lines: list) -> None:
            box.configure(state="normal")
            box.delete("1.0", "end")
            for text, tag in lines:
                box.insert("end", text + "\n", tag or ())
            box.configure(state="disabled")

        def _build_layout(self) -> None:
            # Nagłówek + przełącznik języka
            header = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            header.pack(fill="x", padx=14, pady=(14, 8))

            self.btn_lang = self._make_btn(header, self._toggle_language, variant="primary")
            self.btn_lang.pack(side="right", padx=14, pady=12)

            title_box = tk.Frame(header, bg=THEME["bg_panel"])
            title_box.pack(side="left", fill="x", expand=True, padx=14, pady=10)
            self.lbl_title = tk.Label(title_box, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 14, "bold"))
            self.lbl_title.pack(anchor="w")
            self.lbl_sub = tk.Label(title_box, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_sub.pack(anchor="w")

            # Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(fill="x", padx=14, pady=(0, 8))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            for col, (key, color) in enumerate((
                ("card_last", THEME["text_main"]),
                ("card_res", THEME["accent_soft"]),
                ("card_pwr", THEME["ok"]),
                ("card_cnt", THEME["warn"]),
            )):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 13, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 10))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # Stopka (pakowana PRZED notebookiem)
            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(side="bottom", fill="x", padx=14, pady=(0, 14))

            self.btn_close = self._make_btn(footer, self._close_app)
            self.btn_close.pack(side="right", padx=(12, 0))
            self.btn_html = self._make_btn(footer, self._export_html)
            self.btn_html.pack(side="right", padx=(6, 0))
            self.btn_json = self._make_btn(footer, self._export_json)
            self.btn_json.pack(side="right", padx=(6, 0))
            self.btn_txt = self._make_btn(footer, self._export_txt)
            self.btn_txt.pack(side="right", padx=(6, 0))
            self.btn_copy = self._make_btn(footer, self._copy_report)
            self.btn_copy.pack(side="right")

            self.lbl_status = tk.Label(
                footer, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w"
            )
            self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 12))

            # Zakładki
            self.notebook = ttk.Notebook(self, style="Saks.TNotebook")
            self.notebook.pack(fill="both", expand=True, padx=14, pady=(0, 8))

            self._build_tab_ohm()
            self._build_tab_led()
            self._build_tab_div()
            self._build_tab_bands()
            self._build_tab_mcu()
            self._build_tab_guide()

        def _build_tab_ohm(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="Ohm")
            inner = tk.Frame(tab, bg=THEME["bg_panel"])
            inner.pack(fill="both", expand=True, padx=18, pady=16)

            self.lbl_ohm_hint = tk.Label(inner, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w")
            self.lbl_ohm_hint.pack(fill="x", pady=(0, 12))

            grid = tk.Frame(inner, bg=THEME["bg_panel"])
            grid.pack(anchor="w", pady=(0, 12))

            self.ohm_labels = {}
            for row, (key, var) in enumerate((
                ("ohm_u", self.ohm_u_var),
                ("ohm_i", self.ohm_i_var),
                ("ohm_r", self.ohm_r_var),
                ("ohm_p", self.ohm_p_var),
            )):
                lbl = tk.Label(grid, bg=THEME["bg_panel"], fg=THEME["text_main"], font=("Segoe UI", 10), width=22, anchor="w")
                lbl.grid(row=row, column=0, pady=5, sticky="w")
                ent = self._make_entry(grid, var, width=22)
                ent.grid(row=row, column=1, pady=5, padx=(8, 0), ipady=4)
                ent.bind("<Return>", lambda _e: self._calc_ohm())
                self.ohm_labels[key] = lbl

            btns = tk.Frame(inner, bg=THEME["bg_panel"])
            btns.pack(anchor="w", pady=(4, 14))
            self.btn_ohm_calc = self._make_btn(btns, self._calc_ohm, variant="primary")
            self.btn_ohm_calc.pack(side="left", padx=(0, 8))
            self.btn_ohm_clear = self._make_btn(btns, self._clear_ohm)
            self.btn_ohm_clear.pack(side="left")

            self.txt_ohm = self._make_result_box(inner, height=10)
            self.txt_ohm.pack(fill="both", expand=True)

        def _build_tab_led(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="LED")
            inner = tk.Frame(tab, bg=THEME["bg_panel"])
            inner.pack(fill="both", expand=True, padx=18, pady=16)

            self.lbl_led_hint = tk.Label(inner, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w")
            self.lbl_led_hint.pack(fill="x", pady=(0, 10))

            # Presety napięć
            pv = tk.Frame(inner, bg=THEME["bg_panel"])
            pv.pack(anchor="w", pady=(0, 6))
            self.lbl_led_pv = tk.Label(pv, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), width=14, anchor="w")
            self.lbl_led_pv.pack(side="left")
            for txt, val in (("3.3 V (ESP)", "3.3"), ("5 V (Arduino)", "5"), ("9 V", "9"), ("12 V", "12")):
                b = self._make_btn(pv, lambda v=val: self.led_vs_var.set(v))
                b.configure(text=txt, padx=9, pady=3)
                b.pack(side="left", padx=(0, 6))

            # Presety kolorów LED
            pc = tk.Frame(inner, bg=THEME["bg_panel"])
            pc.pack(anchor="w", pady=(0, 12))
            self.lbl_led_pc = tk.Label(pc, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), width=14, anchor="w")
            self.lbl_led_pc.pack(side="left")
            for txt, vf in (
                ("Red 1.8V", "1.8"), ("Yellow 2.1V", "2.1"), ("Green 2.1V", "2.1"),
                ("Blue 3.1V", "3.1"), ("White 3.2V", "3.2"), ("IR 1.2V", "1.2"),
            ):
                b = self._make_btn(pc, lambda v=vf: self.led_vf_var.set(v))
                b.configure(text=txt, padx=8, pady=3)
                b.pack(side="left", padx=(0, 6))

            grid = tk.Frame(inner, bg=THEME["bg_panel"])
            grid.pack(anchor="w", pady=(0, 10))
            self.led_labels = {}
            for row, (key, var) in enumerate((
                ("led_vs", self.led_vs_var),
                ("led_vf", self.led_vf_var),
                ("led_if", self.led_if_var),
                ("led_n", self.led_n_var),
            )):
                lbl = tk.Label(grid, bg=THEME["bg_panel"], fg=THEME["text_main"], font=("Segoe UI", 10), width=26, anchor="w")
                lbl.grid(row=row, column=0, pady=4, sticky="w")
                ent = self._make_entry(grid, var, width=18)
                ent.grid(row=row, column=1, pady=4, padx=(8, 0), ipady=4)
                ent.bind("<Return>", lambda _e: self._calc_led())
                self.led_labels[key] = lbl

            self.btn_led_calc = self._make_btn(inner, self._calc_led, variant="primary")
            self.btn_led_calc.pack(anchor="w", pady=(4, 12))

            self.txt_led = self._make_result_box(inner, height=10)
            self.txt_led.pack(fill="both", expand=True)

        def _build_tab_div(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="Divider")
            inner = tk.Frame(tab, bg=THEME["bg_panel"])
            inner.pack(fill="both", expand=True, padx=18, pady=14)
            inner.columnconfigure(0, weight=1, uniform="half")
            inner.columnconfigure(1, weight=1, uniform="half")
            inner.rowconfigure(0, weight=1)

            # Lewa kolumna: dzielnik napięcia
            left = tk.Frame(inner, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
            li = tk.Frame(left, bg=THEME["bg_card"])
            li.pack(fill="both", expand=True, padx=14, pady=12)

            self.lbl_div_title = tk.Label(li, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 11, "bold"), anchor="w")
            self.lbl_div_title.pack(fill="x", pady=(0, 10))

            dg = tk.Frame(li, bg=THEME["bg_card"])
            dg.pack(fill="x", pady=(0, 8))
            self.div_labels = {}
            for r, (key, var) in enumerate((
                ("div_vin", self.div_vin_var),
                ("div_r1", self.div_r1_var),
                ("div_r2", self.div_r2_var),
                ("div_rload", self.div_rl_var),
            )):
                lbl = tk.Label(dg, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=28, anchor="w")
                lbl.grid(row=r, column=0, pady=4, sticky="w")
                ent = self._make_entry(dg, var, width=14)
                ent.grid(row=r, column=1, pady=4, ipady=3, sticky="ew")
                ent.bind("<Return>", lambda _e: self._calc_divider())
                self.div_labels[key] = lbl

            db = tk.Frame(li, bg=THEME["bg_card"])
            db.pack(anchor="w", pady=(4, 10))
            self.btn_div_calc = self._make_btn(db, self._calc_divider, variant="primary")
            self.btn_div_calc.pack(side="left", padx=(0, 8))
            self.btn_div_preset = self._make_btn(db, self._preset_divider_5_to_33)
            self.btn_div_preset.pack(side="left")

            self.txt_div = self._make_result_box(li, height=11)
            self.txt_div.pack(fill="both", expand=True)

            # Prawa kolumna: połączenia szeregowe / równoległe
            right = tk.Frame(inner, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
            ri = tk.Frame(right, bg=THEME["bg_card"])
            ri.pack(fill="both", expand=True, padx=14, pady=12)

            self.lbl_net_title = tk.Label(ri, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 11, "bold"), anchor="w")
            self.lbl_net_title.pack(fill="x", pady=(0, 10))

            self.lbl_net_list = tk.Label(ri, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), anchor="w")
            self.lbl_net_list.pack(fill="x", pady=(0, 6))
            ent_net = self._make_entry(ri, self.net_list_var, width=32)
            ent_net.pack(fill="x", ipady=4, pady=(0, 10))
            ent_net.bind("<Return>", lambda _e: self._calc_network())

            self.btn_net_calc = self._make_btn(ri, self._calc_network, variant="primary")
            self.btn_net_calc.pack(anchor="w", pady=(0, 12))

            self.txt_net = self._make_result_box(ri, height=11)
            self.txt_net.pack(fill="both", expand=True)

        def _build_tab_bands(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="Bands")
            inner = tk.Frame(tab, bg=THEME["bg_panel"])
            inner.pack(fill="both", expand=True, padx=18, pady=16)

            mode_bar = tk.Frame(inner, bg=THEME["bg_panel"])
            mode_bar.pack(anchor="w", pady=(0, 12))
            self.lbl_band_mode = tk.Label(mode_bar, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 10))
            self.lbl_band_mode.pack(side="left", padx=(0, 10))

            self.rb_4 = tk.Radiobutton(
                mode_bar, variable=self.band_mode_var, value=4, command=self._on_band_mode_change,
                bg=THEME["bg_panel"], fg=THEME["text_main"], selectcolor=THEME["bg_card"],
                activebackground=THEME["bg_panel"], activeforeground=THEME["accent_soft"], font=("Segoe UI", 10),
            )
            self.rb_4.pack(side="left", padx=(0, 12))
            self.rb_5 = tk.Radiobutton(
                mode_bar, variable=self.band_mode_var, value=5, command=self._on_band_mode_change,
                bg=THEME["bg_panel"], fg=THEME["text_main"], selectcolor=THEME["bg_card"],
                activebackground=THEME["bg_panel"], activeforeground=THEME["accent_soft"], font=("Segoe UI", 10),
            )
            self.rb_5.pack(side="left")

            # Wizualizacja rezystora na Canvas
            self.canvas_res = tk.Canvas(
                inner, width=620, height=150, bg=THEME["bg_main"],
                highlightthickness=1, highlightbackground=THEME["border"],
            )
            self.canvas_res.pack(fill="x", pady=(0, 14))

            # Selektory kolorów
            sel_grid = tk.Frame(inner, bg=THEME["bg_panel"])
            sel_grid.pack(fill="x", pady=(0, 12))
            for col in range(5):
                sel_grid.columnconfigure(col, weight=1, uniform="band")

            self.band_labels = {}
            self.cmb_b1 = ttk.Combobox(sel_grid, state="readonly", width=16)
            self.cmb_b2 = ttk.Combobox(sel_grid, state="readonly", width=16)
            self.cmb_b3 = ttk.Combobox(sel_grid, state="readonly", width=16)
            self.cmb_mul = ttk.Combobox(sel_grid, state="readonly", width=16)
            self.cmb_tol = ttk.Combobox(sel_grid, state="readonly", width=16)

            for col, (key, cmb, var) in enumerate((
                ("band_b1", self.cmb_b1, self.band_b1_var),
                ("band_b2", self.cmb_b2, self.band_b2_var),
                ("band_b3", self.cmb_b3, self.band_b3_var),
                ("band_mul", self.cmb_mul, self.band_mul_var),
                ("band_tol", self.cmb_tol, self.band_tol_var),
            )):
                lbl = tk.Label(sel_grid, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.grid(row=0, column=col, sticky="w", padx=4, pady=(0, 4))
                cmb.grid(row=1, column=col, sticky="ew", padx=4)
                cmb.bind("<<ComboboxSelected>>", lambda _e, c=cmb, v=var: self._on_band_pick(c, v))
                self.band_labels[key] = lbl

            self.btn_band_save = self._make_btn(inner, self._save_band_to_report, variant="primary")
            self.btn_band_save.pack(anchor="w", pady=(4, 10))

            self.txt_band = self._make_result_box(inner, height=6)
            self.txt_band.pack(fill="both", expand=True)

        def _build_tab_mcu(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="ADC/PWM")
            inner = tk.Frame(tab, bg=THEME["bg_panel"])
            inner.pack(fill="both", expand=True, padx=18, pady=14)
            inner.columnconfigure(0, weight=1, uniform="half")
            inner.columnconfigure(1, weight=1, uniform="half")
            inner.rowconfigure(0, weight=1)

            # ADC
            left = tk.Frame(inner, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
            li = tk.Frame(left, bg=THEME["bg_card"])
            li.pack(fill="both", expand=True, padx=14, pady=12)

            self.lbl_mcu_adc_title = tk.Label(li, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 11, "bold"), anchor="w")
            self.lbl_mcu_adc_title.pack(fill="x", pady=(0, 10))

            ag = tk.Frame(li, bg=THEME["bg_card"])
            ag.pack(fill="x", pady=(0, 8))
            self.mcu_adc_labels = {}

            lbl_vref = tk.Label(ag, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=26, anchor="w")
            lbl_vref.grid(row=0, column=0, pady=4, sticky="w")
            self._make_entry(ag, self.mcu_vref_var, width=14).grid(row=0, column=1, pady=4, ipady=3, sticky="ew")
            self.mcu_adc_labels["mcu_vref"] = lbl_vref

            lbl_bits = tk.Label(ag, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=26, anchor="w")
            lbl_bits.grid(row=1, column=0, pady=4, sticky="w")
            ttk.Combobox(
                ag, textvariable=self.mcu_bits_var,
                values=("10-bit (0-1023)", "12-bit (0-4095)"),
                state="readonly", width=16,
            ).grid(row=1, column=1, pady=4, sticky="ew")
            self.mcu_adc_labels["mcu_bits"] = lbl_bits

            lbl_raw = tk.Label(ag, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=26, anchor="w")
            lbl_raw.grid(row=2, column=0, pady=4, sticky="w")
            e_raw = self._make_entry(ag, self.mcu_raw_var, width=14)
            e_raw.grid(row=2, column=1, pady=4, ipady=3, sticky="ew")
            e_raw.bind("<Return>", lambda _e: self._calc_adc())
            self.mcu_adc_labels["mcu_raw"] = lbl_raw

            lbl_v = tk.Label(ag, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=26, anchor="w")
            lbl_v.grid(row=3, column=0, pady=4, sticky="w")
            e_v = self._make_entry(ag, self.mcu_volt_var, width=14)
            e_v.grid(row=3, column=1, pady=4, ipady=3, sticky="ew")
            e_v.bind("<Return>", lambda _e: self._calc_adc())
            self.mcu_adc_labels["mcu_volt"] = lbl_v

            self.btn_adc_calc = self._make_btn(li, self._calc_adc, variant="primary")
            self.btn_adc_calc.pack(anchor="w", pady=(6, 10))
            self.txt_adc = self._make_result_box(li, height=11)
            self.txt_adc.pack(fill="both", expand=True)

            # PWM + RC
            right = tk.Frame(inner, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
            ri = tk.Frame(right, bg=THEME["bg_card"])
            ri.pack(fill="both", expand=True, padx=14, pady=12)

            self.lbl_mcu_pwm_title = tk.Label(ri, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 11, "bold"), anchor="w")
            self.lbl_mcu_pwm_title.pack(fill="x", pady=(0, 10))

            pg = tk.Frame(ri, bg=THEME["bg_card"])
            pg.pack(fill="x", pady=(0, 8))
            self.mcu_pwm_labels = {}
            for r, (key, var) in enumerate((
                ("mcu_pwm_val", self.mcu_pwm_var),
                ("mcu_rc_r", self.mcu_rc_r_var),
                ("mcu_rc_c", self.mcu_rc_c_var),
            )):
                lbl = tk.Label(pg, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Segoe UI", 9), width=28, anchor="w")
                lbl.grid(row=r, column=0, pady=4, sticky="w")
                ent = self._make_entry(pg, var, width=14)
                ent.grid(row=r, column=1, pady=4, ipady=3, sticky="ew")
                ent.bind("<Return>", lambda _e: self._calc_pwm())
                self.mcu_pwm_labels[key] = lbl

            self.btn_pwm_calc = self._make_btn(ri, self._calc_pwm, variant="primary")
            self.btn_pwm_calc.pack(anchor="w", pady=(6, 10))
            self.txt_pwm = self._make_result_box(ri, height=11)
            self.txt_pwm.pack(fill="both", expand=True)

        def _build_tab_guide(self) -> None:
            tab = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab, text="Guide")

            top = tk.Frame(tab, bg=THEME["bg_panel"])
            top.pack(fill="x", padx=12, pady=(10, 6))
            self.btn_export_guide = self._make_btn(top, self._export_guide_html)
            self.btn_export_guide.pack(side="right", padx=(10, 0))
            self.lbl_guide_hint = tk.Label(top, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w")
            self.lbl_guide_hint.pack(side="left", fill="x", expand=True)

            body = tk.Frame(tab, bg=THEME["bg_panel"])
            body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
            body.columnconfigure(1, weight=1)
            body.rowconfigure(0, weight=1)

            nav_frame = tk.Frame(body, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            nav_frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))
            self.lbl_guide_nav = tk.Label(nav_frame, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 9, "bold"), anchor="w")
            self.lbl_guide_nav.pack(fill="x", padx=10, pady=(10, 6))

            self._guide_list_font = tkfont.Font(root=self, family="Segoe UI", size=9)
            self.guide_list = tk.Listbox(
                nav_frame,
                width=36,
                bg=THEME["bg_card"],
                fg=THEME["text_main"],
                selectbackground=THEME["bg_select"],
                selectforeground="#ffffff",
                relief="flat",
                borderwidth=0,
                highlightthickness=0,
                font=self._guide_list_font,
                activestyle="none",
                exportselection=False,
            )
            self.guide_list.pack(fill="both", expand=True, padx=6, pady=(0, 8))
            self.guide_list.bind("<<ListboxSelect>>", self._on_guide_select)

            text_frame = tk.Frame(body, bg=THEME["bg_main"], highlightbackground=THEME["border"], highlightthickness=1)
            text_frame.grid(row=0, column=1, sticky="nsew")
            text_frame.rowconfigure(0, weight=1)
            text_frame.columnconfigure(0, weight=1)

            self.txt_guide = tk.Text(
                text_frame,
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                relief="flat",
                wrap="word",
                padx=18,
                pady=14,
                spacing2=3,
                state="disabled",
                font=("Segoe UI", 10),
            )
            self.txt_guide.grid(row=0, column=0, sticky="nsew")
            vsb = ttk.Scrollbar(text_frame, orient="vertical", command=self.txt_guide.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            self.txt_guide.configure(yscrollcommand=vsb.set)

            self.txt_guide.tag_configure("h1", foreground=THEME["accent_soft"], font=("Segoe UI", 13, "bold"), spacing3=8)
            self.txt_guide.tag_configure("h2", foreground=THEME["text_main"], font=("Segoe UI", 10, "bold"), spacing1=10, spacing3=4)
            self.txt_guide.tag_configure("body", foreground=THEME["text_main"], font=("Segoe UI", 10), spacing3=6)
            self.txt_guide.tag_configure("bullet", foreground=THEME["text_main"], font=("Segoe UI", 10), lmargin1=14, lmargin2=26, spacing3=4)
            self.txt_guide.tag_configure(
                "code", foreground=THEME["accent_soft"], background=THEME["bg_panel"],
                font=("Consolas", 9), lmargin1=10, lmargin2=10, rmargin=10, spacing1=6, spacing3=6,
            )
            self.txt_guide.tag_configure(
                "warn", foreground="#fef3c7", background="#2d2410",
                font=("Segoe UI", 9, "bold"), lmargin1=10, lmargin2=10, rmargin=10, spacing1=6, spacing3=6,
            )
            self.txt_guide.tag_configure(
                "ok", foreground="#d1fae5", background="#0f2c27",
                font=("Segoe UI", 9), lmargin1=10, lmargin2=10, rmargin=10, spacing1=4, spacing3=4,
            )

        # -------------------- Aktualizacja języka --------------------

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))

            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))

            self.notebook.tab(0, text=self._t("tab_ohm"))
            self.notebook.tab(1, text=self._t("tab_led"))
            self.notebook.tab(2, text=self._t("tab_div"))
            self.notebook.tab(3, text=self._t("tab_bands"))
            self.notebook.tab(4, text=self._t("tab_mcu"))
            self.notebook.tab(5, text=self._t("tab_guide"))

            # Ohm
            self.lbl_ohm_hint.configure(text=self._t("ohm_hint"))
            for key, lbl in self.ohm_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_ohm_calc.configure(text=self._t("btn_calc"))
            self.btn_ohm_clear.configure(text=self._t("btn_clear"))

            # LED
            self.lbl_led_hint.configure(text=self._t("led_hint"))
            self.lbl_led_pv.configure(text=self._t("led_preset_v"))
            self.lbl_led_pc.configure(text=self._t("led_preset_c"))
            for key, lbl in self.led_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_led_calc.configure(text=self._t("btn_calc"))

            # Divider & network
            self.lbl_div_title.configure(text=self._t("div_title"))
            for key, lbl in self.div_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_div_calc.configure(text=self._t("div_calc"))
            self.btn_div_preset.configure(text=self._t("div_preset"))
            self.lbl_net_title.configure(text=self._t("net_title"))
            self.lbl_net_list.configure(text=self._t("net_list"))
            self.btn_net_calc.configure(text=self._t("net_calc"))

            # Bands
            self.lbl_band_mode.configure(text=self._t("band_mode"))
            self.rb_4.configure(text=self._t("band_4"))
            self.rb_5.configure(text=self._t("band_5"))
            for key, lbl in self.band_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_band_save.configure(text=self._t("band_save"))
            self._populate_band_combos()

            # MCU
            self.lbl_mcu_adc_title.configure(text=self._t("mcu_adc_title"))
            for key, lbl in self.mcu_adc_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_adc_calc.configure(text=self._t("mcu_btn_adc"))
            self.lbl_mcu_pwm_title.configure(text=self._t("mcu_pwm_title"))
            for key, lbl in self.mcu_pwm_labels.items():
                lbl.configure(text=self._t(key))
            self.btn_pwm_calc.configure(text=self._t("mcu_btn_pwm"))

            # Guide
            self.lbl_guide_hint.configure(text=self._t("guide_hint"))
            self.lbl_guide_nav.configure(text=self._t("guide_sections"))
            self.btn_export_guide.configure(text=self._t("btn_export_guide"))

            zero_px = max(self._guide_list_font.measure("0"), 1)
            max_px = max(
                self._guide_list_font.measure(sec["title"])
                for lang_key in ("pl", "en")
                for sec in GUIDE_SECTIONS[lang_key]
            )
            self.guide_list.configure(width=math.ceil((max_px + 28) / zero_px))

            self.guide_list.delete(0, "end")
            for sec in GUIDE_SECTIONS[self.lang]:
                self.guide_list.insert("end", sec["title"])
            self.guide_list.selection_set(self._guide_idx)
            self._render_guide_chapter(self._guide_idx)

            # Stopka
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_json.configure(text=self._t("btn_export_json"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))
            if not self.history:
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()
            self._update_band_result()

        # -------------------- Logika kalkulatorów --------------------

        def _clear_ohm(self) -> None:
            self.ohm_u_var.set("")
            self.ohm_i_var.set("")
            self.ohm_r_var.set("")
            self.ohm_p_var.set("")
            self._set_box(self.txt_ohm, [])

        def _calc_ohm(self) -> None:
            raw_vals = [
                self.ohm_u_var.get().strip(),
                self.ohm_i_var.get().strip(),
                self.ohm_r_var.get().strip(),
                self.ohm_p_var.get().strip(),
            ]
            parsed = []
            for rv in raw_vals:
                if not rv:
                    parsed.append(None)
                else:
                    num = parse_eng(rv)
                    if num is None or num <= 0:
                        messagebox.showwarning("SAKS Beta — Electro Lab", self._t("ohm_err_val"))
                        return
                    parsed.append(num)
            try:
                res = solve_ohm(*parsed)
            except ValueError as exc:
                msg = self._t("ohm_err_cnt") if str(exc) == "need_two" else self._t("ohm_err_val")
                messagebox.showwarning("SAKS Beta — Electro Lab", msg)
                return

            u_s = fmt_si(res["voltage_v"], "V", 4)
            i_s = fmt_si(res["current_a"], "A", 4)
            r_s = fmt_si(res["resistance_ohm"], "Ω", 4)
            p_s = fmt_si(res["power_w"], "W", 4)

            self._set_box(self.txt_ohm, [
                (f"Formula  : {res['formula']}", "accent"),
                (f"U        : {u_s}  ({res['voltage_v']:.6g} V)", None),
                (f"I        : {i_s}  ({res['current_a'] * 1000:.4g} mA)", None),
                (f"R        : {r_s}  ({res['resistance_ohm']:.4g} Ω)", None),
                (f"P        : {p_s}  ({res['power_w'] * 1000:.4g} mW)", None),
                ("", None),
                (f"Zalecana moc rezystora (2× zapas) / Min resistor rating: {res['recommended_wattage']}", "ok"),
            ])
            self._record(
                "ohm",
                f"U={u_s}, I={i_s}, R={r_s}, P={p_s}",
                {"U": u_s, "I": i_s, "R": r_s, "P": p_s, "rating": res["recommended_wattage"]},
                card_res=r_s,
                card_pwr=p_s,
            )

        def _calc_led(self) -> None:
            vs = parse_eng(self.led_vs_var.get())
            vf = parse_eng(self.led_vf_var.get())
            if_ma = parse_eng(self.led_if_var.get())
            n_raw = self.led_n_var.get().strip()
            if vs is None or vf is None or if_ma is None or not n_raw.isdigit():
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("led_err_val"))
                return
            try:
                res = solve_led(vs, vf, if_ma, int(n_raw))
            except ValueError as exc:
                msg = self._t("led_err_vs") if str(exc) == "vs_too_low" else self._t("led_err_val")
                messagebox.showwarning("SAKS Beta — Electro Lab", msg)
                return

            r_ex = fmt_si(res["r_exact_ohm"], "Ω", 4)
            r_12 = fmt_si(res["r_e12_ohm"], "Ω", 4)
            r_24 = fmt_si(res["r_e24_ohm"], "Ω", 4)
            p_r = fmt_si(res["p_res_w"], "W", 4)
            p_l = fmt_si(res["p_leds_w"], "W", 4)

            lines = [
                (f"R dokładny / exact   : {r_ex}", "accent"),
                (f"Najbliższy E12 (≥ R) : {r_12}", "ok"),
                (f"Najbliższy E24 (≥ R) : {r_24}", "ok"),
                (f"Prąd realny (E24)    : {res['i_real_ma']:.2f} mA", None),
                (f"Moc na rezystorze    : {p_r}  →  {res['recommended_wattage']}", None),
                (f"Moc na diodach LED   : {p_l}", None),
                ("", None),
            ]
            if res["warn_led"]:
                lines.append((self._t("lbl_warn_led"), "err"))
            elif res["warn_pin"]:
                lines.append((self._t("lbl_warn_pin"), "warn"))
            else:
                lines.append((self._t("lbl_ok_margin"), "ok"))

            self._set_box(self.txt_led, lines)
            self._record(
                "led",
                f"{res['count']}×LED ({vs:g}V→{vf:g}V @ {if_ma:g}mA) → E24 {r_24}",
                {"R_exact": r_ex, "E12": r_12, "E24": r_24, "I_real": f"{res['i_real_ma']} mA", "P_res": p_r, "rating": res["recommended_wattage"]},
                card_res=r_24,
                card_pwr=p_r,
            )

        def _preset_divider_5_to_33(self) -> None:
            self.div_vin_var.set("5")
            self.div_r1_var.set("1k")
            self.div_r2_var.set("2k")
            self.div_rl_var.set("")
            self._calc_divider()

        def _calc_divider(self) -> None:
            vin = parse_eng(self.div_vin_var.get())
            r1 = parse_eng(self.div_r1_var.get())
            r2 = parse_eng(self.div_r2_var.get())
            rl_str = self.div_rl_var.get().strip()
            rl = parse_eng(rl_str) if rl_str else None
            if vin is None or r1 is None or r2 is None or (rl_str and rl is None):
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("div_err"))
                return
            try:
                res = solve_divider(vin, r1, r2, rl)
            except ValueError:
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("div_err"))
                return

            lines = [
                (f"Vout (bez obciążenia / unloaded): {res['v_out_unloaded_v']:.4f} V", "accent"),
                (f"Prąd spoczynkowy / I_q          : {res['i_quiescent_ma']:.4f} mA", None),
                (f"Moc R1 / R2 / suma              : {fmt_si(res['p_r1_w'], 'W')} / {fmt_si(res['p_r2_w'], 'W')} / {fmt_si(res['p_total_w'], 'W')}", None),
            ]
            if res["v_out_loaded_v"] is not None:
                lines.append((f"Vout (z R_load = {fmt_si(res['r_load_ohm'], 'Ω')}) : {res['v_out_loaded_v']:.4f} V  (spadek/sag: {res['sag_pct']:.2f}%)", "warn"))
            lines.append(("", None))
            lines.append((self._t("lbl_div_note"), "warn"))
            self._set_box(self.txt_div, lines)

            v_show = f"{res['v_out_loaded_v']:.3f} V" if res["v_out_loaded_v"] is not None else f"{res['v_out_unloaded_v']:.3f} V"
            self._record(
                "divider",
                f"{vin:g}V ({fmt_si(r1, 'Ω')} / {fmt_si(r2, 'Ω')}) → {v_show}",
                {"Vin": f"{vin:g} V", "R1": fmt_si(r1, "Ω"), "R2": fmt_si(r2, "Ω"), "Vout": v_show, "I_q": f"{res['i_quiescent_ma']:.3f} mA"},
                card_res=v_show,
                card_pwr=fmt_si(res["p_total_w"], "W"),
            )

        def _calc_network(self) -> None:
            raw_parts = [p.strip() for p in self.net_list_var.get().replace(";", ",").split(",") if p.strip()]
            vals = []
            for p in raw_parts:
                num = parse_eng(p)
                if num is None or num <= 0:
                    messagebox.showwarning("SAKS Beta — Electro Lab", self._t("net_err"))
                    return
                vals.append(num)
            try:
                res = solve_network(vals)
            except ValueError:
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("net_err"))
                return

            rs = fmt_si(res["r_series_ohm"], "Ω", 4)
            rp = fmt_si(res["r_parallel_ohm"], "Ω", 4)
            rs24 = fmt_si(res["r_series_e24"], "Ω", 4)
            rp24 = fmt_si(res["r_parallel_e24"], "Ω", 4)

            self._set_box(self.txt_net, [
                (f"Wejście ({len(vals)} szt.) : " + ", ".join(fmt_si(v, "Ω") for v in vals), None),
                ("", None),
                (f"Szeregowo  Rs   : {rs}  (najbl. E24: {rs24})", "accent"),
                (f"Równolegle Rp   : {rp}  (najbl. E24: {rp24})", "ok"),
            ])
            self._record(
                "network",
                f"Rs={rs} | Rp={rp}",
                {"count": str(len(vals)), "R_series": rs, "R_parallel": rp},
                card_res=rp,
                card_pwr=rs,
            )

        # -------------------- Kody paskowe --------------------

        def _populate_band_combos(self) -> None:
            idx_lbl = 3 if self.lang == "pl" else 4
            self.cmb_b1["values"] = [b[idx_lbl] for b in DIGIT_BANDS]
            self.cmb_b2["values"] = [b[idx_lbl] for b in DIGIT_BANDS]
            self.cmb_b3["values"] = [b[idx_lbl] for b in DIGIT_BANDS]
            self.cmb_mul["values"] = [b[idx_lbl] for b in MULT_BANDS]
            self.cmb_tol["values"] = [b[idx_lbl] for b in TOL_BANDS]

            self.cmb_b1.current(self.band_b1_var.get())
            self.cmb_b2.current(self.band_b2_var.get())
            self.cmb_b3.current(self.band_b3_var.get())
            self.cmb_mul.current(self.band_mul_var.get())
            self.cmb_tol.current(self.band_tol_var.get())
            self._on_band_mode_change(redraw_only=True)

        def _on_band_mode_change(self, redraw_only: bool = False) -> None:
            is_5 = self.band_mode_var.get() == 5
            self.cmb_b3.configure(state="readonly" if is_5 else "disabled")
            if not redraw_only:
                self._update_band_result()

        def _on_band_pick(self, cmb: ttk.Combobox, var: tk.IntVar) -> None:
            idx = cmb.current()
            if idx >= 0:
                var.set(idx)
            self._update_band_result()

        def _compute_band_values(self) -> tuple:
            d1 = DIGIT_BANDS[self.band_b1_var.get()][1]
            d2 = DIGIT_BANDS[self.band_b2_var.get()][1]
            d3 = DIGIT_BANDS[self.band_b3_var.get()][1]
            mul = MULT_BANDS[self.band_mul_var.get()][1]
            tol = TOL_BANDS[self.band_tol_var.get()][1]
            is_5 = self.band_mode_var.get() == 5
            val = ((d1 * 100) + (d2 * 10) + d3) * mul if is_5 else ((d1 * 10) + d2) * mul
            return val, tol, is_5

        def _draw_resistor(self, is_5: bool) -> None:
            c = self.canvas_res
            c.delete("all")
            w = max(int(c.winfo_width()), 620)
            cy = 75
            # Wyprowadzenia metalowe
            c.create_rectangle(40, cy - 5, w - 40, cy + 5, fill="#94a3b8", outline="")
            # Korpus (beżowy dla 4 pasków, niebieski metal-film dla 5 pasków)
            body_x1, body_x2 = w // 2 - 170, w // 2 + 170
            body_color = "#2563eb" if is_5 else "#d6b98c"
            body_edge = "#1d4ed8" if is_5 else "#b59666"
            c.create_rectangle(body_x1, cy - 38, body_x2, cy + 38, fill=body_color, outline=body_edge, width=2)

            if is_5:
                xs = [body_x1 + 42, body_x1 + 92, body_x1 + 142, body_x1 + 196, body_x2 - 48]
                colors = [
                    DIGIT_BANDS[self.band_b1_var.get()][2],
                    DIGIT_BANDS[self.band_b2_var.get()][2],
                    DIGIT_BANDS[self.band_b3_var.get()][2],
                    MULT_BANDS[self.band_mul_var.get()][2],
                    TOL_BANDS[self.band_tol_var.get()][2],
                ]
            else:
                xs = [body_x1 + 52, body_x1 + 114, body_x1 + 178, body_x2 - 52]
                colors = [
                    DIGIT_BANDS[self.band_b1_var.get()][2],
                    DIGIT_BANDS[self.band_b2_var.get()][2],
                    MULT_BANDS[self.band_mul_var.get()][2],
                    TOL_BANDS[self.band_tol_var.get()][2],
                ]
            for x, col in zip(xs, colors):
                c.create_rectangle(x - 10, cy - 37, x + 10, cy + 37, fill=col, outline="#0f172a", width=1)

        def _update_band_result(self) -> None:
            val, tol, is_5 = self._compute_band_values()
            self._draw_resistor(is_5)
            v_min = val * (1.0 - tol / 100.0)
            v_max = val * (1.0 + tol / 100.0)
            self._set_box(self.txt_band, [
                (f"Rezystancja / Resistance : {fmt_si(val, 'Ω', 4)}  ±{tol:g}%", "accent"),
                (f"Zakres tolerancji / Range: {fmt_si(v_min, 'Ω', 4)}  —  {fmt_si(v_max, 'Ω', 4)}", "ok"),
                (f"Tryb / Mode              : {'5 pasków / bands (metal-film)' if is_5 else '4 paski / bands (standard)'}", None),
            ])

        def _save_band_to_report(self) -> None:
            val, tol, is_5 = self._compute_band_values()
            txt = f"{fmt_si(val, 'Ω', 4)} ±{tol:g}%"
            self._record(
                "bands",
                f"{'5-band' if is_5 else '4-band'}: {txt}",
                {"value": txt, "mode": "5-band" if is_5 else "4-band"},
                card_res=txt,
                card_pwr="—",
            )

        # -------------------- Arduino ADC / PWM --------------------

        def _calc_adc(self) -> None:
            vref = parse_eng(self.mcu_vref_var.get())
            if vref is None or vref <= 0:
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                return
            max_cnt = 4095 if "12-bit" in self.mcu_bits_var.get() else 1023
            bins = max_cnt + 1
            lsb_mv = (vref / bins) * 1000.0

            raw_str = self.mcu_raw_var.get().strip()
            v_str = self.mcu_volt_var.get().strip()

            lines = [(f"Vref = {vref:.3f} V | Zakres = 0–{max_cnt} | 1 LSB = {lsb_mv:.3f} mV", "accent")]
            summary = ""
            if v_str:
                vin = parse_eng(v_str)
                if vin is None or vin < 0 or vin > vref:
                    messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                    return
                raw_est_1023 = round((vin / vref) * max_cnt)
                raw_est_1024 = min(max_cnt, int((vin / vref) * bins))
                lines.append((f"Dla {vin:.4f} V → ADC ≈ {raw_est_1023} (skala /{max_cnt}) | {raw_est_1024} (próg /{bins})", "ok"))
                summary = f"ADC {vin:.3f}V → ~{raw_est_1023}"
                card = f"ADC {raw_est_1023}"
            else:
                if not raw_str.isdigit():
                    messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                    return
                raw = int(raw_str)
                if raw < 0 or raw > max_cnt:
                    messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                    return
                v_map = (raw / max_cnt) * vref
                v_bin = (raw / bins) * vref
                pct = (raw / max_cnt) * 100.0
                lines.append((f"ADC {raw} ({pct:.2f}%) → {v_map:.4f} V (skala /{max_cnt}) | {v_bin:.4f} V (próg /{bins})", "ok"))
                summary = f"ADC {raw}/{max_cnt} → {v_map:.3f} V"
                card = f"{v_map:.3f} V"

            lines.append(("", None))
            lines.append(("Uwaga: nota katalogowa ATmega328P definiuje próg kroku przez /1024 (V = ADC × Vref / 1024).", None))
            self._set_box(self.txt_adc, lines)
            self._record("adc", summary, {"Vref": f"{vref:g} V", "max_count": str(max_cnt), "LSB": f"{lsb_mv:.3f} mV"}, card_res=card)

        def _calc_pwm(self) -> None:
            vref = parse_eng(self.mcu_vref_var.get())
            pwm_str = self.mcu_pwm_var.get().strip()
            r = parse_eng(self.mcu_rc_r_var.get())
            c = parse_eng(self.mcu_rc_c_var.get())
            if vref is None or vref <= 0 or not pwm_str.isdigit() or r is None or r <= 0 or c is None or c <= 0:
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                return
            pwm = int(pwm_str)
            if pwm < 0 or pwm > 255:
                messagebox.showwarning("SAKS Beta — Electro Lab", self._t("mcu_err"))
                return

            duty = (pwm / 255.0) * 100.0
            v_avg = (pwm / 255.0) * vref
            tau = r * c
            fc = 1.0 / (2.0 * math.pi * r * c)

            self._set_box(self.txt_pwm, [
                (f"PWM {pwm}/255  →  wypełnienie / duty: {duty:.2f}%  |  V_avg: {v_avg:.3f} V", "accent"),
                (f"Filtr RC (R={fmt_si(r, 'Ω')}, C={fmt_si(c, 'F')})", None),
                (f"  Częstotliwość graniczna fc : {fc:.2f} Hz", "ok"),
                (f"  Stała czasowa τ = R × C    : {fmt_si(tau, 's', 4)}", "ok"),
                ("", None),
                ("Arduino Uno R3 PWM: piny 5, 6 (~976,6 Hz) | piny 3, 9, 10, 11 (~490,2 Hz).", None),
                ("Aby wygładzić tętnienia, wybierz fc ≪ f_PWM (np. 10–50× niższe).", None),
            ])
            self._record(
                "pwm_rc",
                f"PWM {pwm}/255 ({duty:.1f}%, {v_avg:.2f}V) | RC fc={fc:.2f} Hz",
                {"duty": f"{duty:.2f}%", "V_avg": f"{v_avg:.3f} V", "fc_Hz": f"{fc:.2f} Hz", "tau": fmt_si(tau, "s")},
                card_res=f"{v_avg:.2f} V",
                card_pwr=f"fc {fc:.1f} Hz",
            )

        # -------------------- Poradnik Arduino --------------------

        def _on_guide_select(self, _event=None) -> None:
            sel = self.guide_list.curselection()
            if sel:
                self._guide_idx = sel[0]
                self._render_guide_chapter(self._guide_idx)

        def _render_guide_chapter(self, idx: int) -> None:
            chapters = GUIDE_SECTIONS[self.lang]
            idx = max(0, min(idx, len(chapters) - 1))
            blocks = chapters[idx]["blocks"]
            self.txt_guide.configure(state="normal")
            self.txt_guide.delete("1.0", "end")
            for btype, text in blocks:
                prefix = "• " if btype == "bullet" else ""
                self.txt_guide.insert("end", prefix + text + "\n", btype)
            self.txt_guide.see("1.0")
            self.txt_guide.configure(state="disabled")

        # -------------------- Eksport i schowek --------------------

        def _copy_report(self) -> None:
            if not self.history:
                messagebox.showinfo("SAKS Beta — Electro Lab", self._t("lbl_none"))
                return
            self.clipboard_clear()
            self.clipboard_append(build_txt_report(self.history, self.lang))
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.history:
                messagebox.showinfo("SAKS Beta — Electro Lab", self._t("lbl_none"))
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialdir=str(DATA_DIR),
                initialfile="saks_electro_lab.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_txt_report(self.history, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_json(self) -> None:
            if not self.history:
                messagebox.showinfo("SAKS Beta — Electro Lab", self._t("lbl_none"))
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_json"),
                defaultextension=".json",
                initialdir=str(DATA_DIR),
                initialfile="saks_electro_lab.json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if out:
                payload = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "app_version": APP_VERSION,
                    "entries_count": len(self.history),
                    "history": self.history,
                }
                Path(out).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.history:
                messagebox.showinfo("SAKS Beta — Electro Lab", self._t("lbl_none"))
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialdir=str(DATA_DIR),
                initialfile="saks_electro_lab.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_html_report(self.history, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_guide_html(self) -> None:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_guide"),
                defaultextension=".html",
                initialdir=str(DATA_DIR),
                initialfile="saks_arduino_guide.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_guide_html(self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksElectroLabApp()
    app.mainloop()


def _run_cli(args) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if args.export_guide:
        out = Path(args.export_guide)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_guide_html(args.lang), encoding="utf-8")
        print(TRANSLATIONS[args.lang]["status_saved"].format(path=str(out)))
        return 0

    if args.led:
        parts = [p.strip() for p in args.led.split(",")]
        if len(parts) < 3:
            print("Usage: --led Vs,Vf,If_mA[,count]", file=sys.stderr)
            return 1
        vs, vf, if_ma = float(parts[0]), float(parts[1]), float(parts[2])
        cnt = int(parts[3]) if len(parts) >= 4 else 1
        res = solve_led(vs, vf, if_ma, cnt)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"R_exact={fmt_si(res['r_exact_ohm'], 'Ω')} | "
                f"E12={fmt_si(res['r_e12_ohm'], 'Ω')} | "
                f"E24={fmt_si(res['r_e24_ohm'], 'Ω')} | "
                f"I_real={res['i_real_ma']} mA | "
                f"P_res={fmt_si(res['p_res_w'], 'W')} ({res['recommended_wattage']})"
            )
        return 0

    # Domyślne wypisanie pełnego poradnika tekstowego w trybie CLI.
    if args.json:
        print(json.dumps(GUIDE_SECTIONS[args.lang], indent=2, ensure_ascii=False))
    else:
        for sec in GUIDE_SECTIONS[args.lang]:
            print("=" * 80)
            print(sec["title"].upper())
            print("=" * 80)
            for btype, text in sec["blocks"]:
                prefix = "  • " if btype == "bullet" else ("  [!] " if btype == "warn" else ("  [✓] " if btype == "ok" else ""))
                print(prefix + text)
            print()
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="SAKS Beta Electro Lab (Electronics Calculators & Arduino Guide)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--json", action="store_true", help="CLI mode: output JSON")
    parser.add_argument("--led", type=str, default="", help="CLI mode: calculate LED resistor (Vs,Vf,If_mA[,count])")
    parser.add_argument("--export-guide", type=str, default="", help="CLI mode: export standalone HTML guide to path")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    args = parser.parse_args()

    if args.cli or args.json or args.led or args.export_guide:
        sys.exit(_run_cli(args))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args))

    run_gui(initial_lang=args.lang)


if __name__ == "__main__":
    main()