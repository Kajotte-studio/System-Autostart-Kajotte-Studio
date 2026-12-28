#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł poradnika (katalog guide/): Poradnik muzyczny — jak czytać nuty
Guide Module (guide/): Music Guide — How to Read Sheet Music (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR

MUSIC_SCORE_URL_PL = "https://kajotte-studio.com/index_muz_score0_pl.html"
MUSIC_NUTY_URL_PL = "https://kajotte-studio.com/index_muz_nuty_pl.html"
BLOG_H_VS_B_URL_PL = "https://kajotte-studio.com/index_blog_post_17_pl.html"

MUSIC_SCORE_URL_EN = "https://kajotte-studio.com/index_muz_score0_en.html"
MUSIC_NUTY_URL_EN = "https://kajotte-studio.com/index_muz_nuty_en.html"
BLOG_H_VS_B_URL_EN = "https://kajotte-studio.com/index_blog_post_17_en.html"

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


# Skala C-dur na pięciolinii (klucz wiolinowy)
# step: 0 = dolna linia (E4), każdy stopień w górę to +1 (pół odstępu między liniami)
TREBLE_NOTES: list[dict[str, object]] = [
    {"id_pl": "C4", "id_en": "C4", "step": -2, "letter_pl": "C4", "letter": "C4", "solf": "Do", "hz": "261.6 Hz"},
    {"id_pl": "D4", "id_en": "D4", "step": -1, "letter_pl": "D4", "letter": "D4", "solf": "Re", "hz": "293.7 Hz"},
    {"id_pl": "E4", "id_en": "E4", "step": 0, "letter_pl": "E4", "letter": "E4", "solf": "Mi", "hz": "329.6 Hz"},
    {"id_pl": "F4", "id_en": "F4", "step": 1, "letter_pl": "F4", "letter": "F4", "solf": "Fa", "hz": "349.2 Hz"},
    {"id_pl": "G4", "id_en": "G4", "step": 2, "letter_pl": "G4", "letter": "G4", "solf": "Sol", "hz": "392.0 Hz"},
    {"id_pl": "A4", "id_en": "A4", "step": 3, "letter_pl": "A4", "letter": "A4", "solf": "La", "hz": "440.0 Hz"},
    {"id_pl": "H4", "id_en": "B4", "step": 4, "letter_pl": "H4", "letter": "B4", "solf": "Si", "hz": "493.9 Hz"},
    {"id_pl": "C5", "id_en": "C5", "step": 5, "letter_pl": "C5", "letter": "C5", "solf": "Do²", "hz": "523.3 Hz"},
    {"id_pl": "D5", "id_en": "D5", "step": 6, "letter_pl": "D5", "letter": "D5", "solf": "Re²", "hz": "587.3 Hz"},
    {"id_pl": "E5", "id_en": "E5", "step": 7, "letter_pl": "E5", "letter": "E5", "solf": "Mi²", "hz": "659.3 Hz"},
    {"id_pl": "F5", "id_en": "F5", "step": 8, "letter_pl": "F5", "letter": "F5", "solf": "Fa²", "hz": "698.5 Hz"},
]


TOPICS: list[dict[str, object]] = [
    {
        "id": "staff",
        "pl": "1. Pięciolinia i klucze",
        "en": "1. Staff & Clefs",
        "demo_note": 4,  # G4
        "title_pl": "Pięciolinia, pola oraz klucz wiolinowy i basowy",
        "title_en": "The 5-Line Staff, Spaces, Treble & Bass Clefs",
        "body_pl": (
            "• Pięciolinia składa się z 5 równoległych linii i 4 pól między nimi. "
            "Liczymy je zawsze od DOŁU do GÓRY (1. linia na dole, 5. na górze).\n\n"
            "• Im wyżej na pięciolinii leży nuta, tym wyższy jest dźwięk. "
            "Gdy brakuje miejsca, dopisujemy krótkie linie dodane (np. dla C4 poniżej 1. linii).\n\n"
            "• Klucz wiolinowy (klucz G): jego ślimak oplata 2. linię — wskazuje dźwięk G4 (sol). "
            "Używany dla wyższych rejestrów (skrzypce, flet, prawa ręka na fortepianie, wokal).\n\n"
            "• Klucz basowy (klucz F): dwie kropki otaczają 4. linię — wskazuje dźwięk F3 (fa). "
            "Stosowany dla niższych instrumentów i lewej ręki na fortepianie."
        ),
        "body_en": (
            "• The staff has 5 parallel lines and 4 spaces between them. "
            "Lines and spaces are always counted from BOTTOM to TOP (1st line at the bottom).\n\n"
            "• The higher a note sits on the staff, the higher its pitch. "
            "Notes outside the staff use short ledger lines (e.g., Middle C / C4 below the 1st line).\n\n"
            "• Treble Clef (G Clef): curls around the 2nd line, fixing it as G4. "
            "Used for higher instruments, vocals, and the right hand on piano.\n\n"
            "• Bass Clef (F Clef): two dots surround the 4th line, fixing it as F3. "
            "Used for lower instruments and the left hand on piano."
        ),
    },
    {
        "id": "notes",
        "pl": "2. Nazwy nut (C–H / Do–Si)",
        "en": "2. Note Names (C–B / Do–Si)",
        "demo_note": 6,  # H4 / B4
        "title_pl": "Dźwięki gamy C-dur — nazwy literowe, solmizacja oraz H vs B",
        "title_en": "C Major Scale — Letter Names, Solfege & H vs B",
        "body_pl": (
            "Kliknij dowolny przycisk nuty poniżej pięciolinii, aby zobaczyć jej dokładne położenie.\n\n"
            "• Kolejność dźwięków w górę: C (Do) → D (Re) → E (Mi) → F (Fa) → G (Sol) → A (La) → H (Si) → C (Do²).\n"
            "• Dlaczego w Polsce jest H zamiast B?\n"
            "  W polskim i niemieckim systemie 7. stopień gamy to H, a dźwięk obniżony o półton to B. "
            "W systemie anglosaskim (USA/UK) używa się litery B dla dźwięku podstawowego, a B♭ dla obniżonego. "
            "Wynika to ze średniowiecznego rozróżnienia zapisu kanciastego (b quadratum → H) i zaokrąglonego (b rotundum → B). "
            "Pełne wyjaśnienie znajdziesz pod przyciskiem „Dlaczego H zamiast B?” w lewym panelu.\n\n"
            "• Szybka ściągawka dla klucza wiolinowego:\n"
            "  – Linie od dołu: E – G – H – D – F\n"
            "  – Pola od dołu:  F – A – C – E (angielskie słowo FACE)"
        ),
        "body_en": (
            "Click any note button below the staff to preview its exact position.\n\n"
            "• Ascending note order: C (Do) → D (Re) → E (Mi) → F (Fa) → G (Sol) → A (La) → B (Si) → C5.\n"
            "• Why B is called H in Poland & Central Europe:\n"
            "  English notation uses B for the 7th degree (and B♭ when lowered), whereas Polish and German "
            "music education uses H for natural Si and B for B-flat. This dates back to medieval "
            "b quadratum (square B → H) vs b rotundum (round B → B). See the blog button on the left for details.\n\n"
            "• Quick Treble Clef memory trick:\n"
            "  – Lines (bottom to top): E – G – B – D – F (Every Good Boy Does Fine)\n"
            "  – Spaces (bottom to top): F – A – C – E (spells FACE)"
        ),
    },
    {
        "id": "rhythm",
        "pl": "3. Wartości rytmiczne i pauzy",
        "en": "3. Note Values & Rests",
        "demo_note": 2,  # E4
        "title_pl": "Czas trwania dźwięków, pauzy oraz kropka przy nucie",
        "title_en": "Note Durations, Rests, and Dotted Notes",
        "body_pl": (
            "Każda nuta mówi nie tylko JAKĄ wysokość zagrać, ale też JAK DŁUGO ma brzmieć:\n\n"
            "• Cała nuta (pusta główka bez ogonka): trwa 4 uderzenia (cały takt 4/4).\n"
            "• Półnuta (pusta główka z ogonkiem): trwa 2 uderzenia (1/2 całej nuty).\n"
            "• Ćwierćnuta (wypełniona główka z ogonkiem): trwa 1 uderzenie (podstawa w 4/4).\n"
            "• Ósemka (główka z ogonkiem i 1 chorągiewką / belką): trwa 1/2 uderzenia.\n"
            "• Szesnastka (2 chorągiewki / belki): trwa 1/4 uderzenia.\n\n"
            "• Kropka przy nucie przedłuża ją o POŁOWĘ jej wartości (np. półnuta z kropką = 2 + 1 = 3 uderzenia).\n"
            "• Każda wartość ma odpowiadającą jej pauzę (znak ciszy o tym samym czasie trwania)."
        ),
        "body_en": (
            "A note's shape tells you HOW LONG to hold the sound:\n\n"
            "• Whole note (open oval, no stem): 4 beats (a full 4/4 bar).\n"
            "• Half note (open oval with stem): 2 beats (half of a whole note).\n"
            "• Quarter note (filled oval with stem): 1 beat (the standard pulse in 4/4).\n"
            "• Eighth note (filled oval with 1 flag or beam): 1/2 beat.\n"
            "• Sixteenth note (2 flags or beams): 1/4 beat.\n\n"
            "• A dot after a note adds HALF of its original value (e.g. dotted half note = 2 + 1 = 3 beats).\n"
            "• Every note duration has a matching rest symbol representing silence for the same length."
        ),
    },
    {
        "id": "meter",
        "pl": "4. Metrum, takt i repetycje",
        "en": "4. Time Signatures & Bars",
        "demo_note": 5,  # A4
        "title_pl": "Jak czytać oznaczenia metrum i podział na takty",
        "title_en": "Understanding Time Signatures and Barlines",
        "body_pl": (
            "Metrum zapisuje się na początku utworu w postaci dwóch liczb jedna nad drugą:\n"
            "• Górna liczba mówi, ILE uderzeń mieści się w jednym takcie.\n"
            "• Dolna liczba mówi, JAKA wartość rytmiczna jest jednym uderzeniem (4 = ćwierćnuta, 8 = ósemka).\n\n"
            "Najczęstsze metrum:\n"
            "• 4/4 (często oznaczane literą C): 4 ćwierćnuty w takcie — najpopularniejsze w popie, rocku i klasyce.\n"
            "• 3/4: 3 ćwierćnuty w takcie — typowe dla walca (RAZ-dwa-trzy, RAZ-dwa-trzy).\n"
            "• 2/4: 2 ćwierćnuty w takcie — rytm marszowy lub polka.\n"
            "• 6/8: 6 ósemek w takcie — płynne, kołyszące brzmienie (dwie grupy po trzy ósemki).\n\n"
            "• Kreska taktowa oddziela takty; podwójna kreska z dwiema kropkami (:||) oznacza powtórzenie fragmentu."
        ),
        "body_en": (
            "A time signature appears at the start of a piece as two stacked numbers:\n"
            "• Top number: HOW MANY beats are in each bar (measure).\n"
            "• Bottom number: WHICH note value equals one beat (4 = quarter note, 8 = eighth note).\n\n"
            "Common time signatures:\n"
            "• 4/4 (sometimes written as C): 4 quarter-note beats per bar — standard in pop, rock, and classical.\n"
            "• 3/4: 3 quarter-note beats per bar — classic waltz feel (ONE-two-three).\n"
            "• 2/4: 2 quarter-note beats per bar — brisk march or polka feel.\n"
            "• 6/8: 6 eighth-note beats per bar — rolling feel grouped in two sets of three.\n\n"
            "• Vertical barlines separate measures; a double bar with two dots (:||) marks a repeat section."
        ),
    },
    {
        "id": "accidentals",
        "pl": "5. Znaki chromatyczne (#, ♭, ♮)",
        "en": "5. Accidentals (#, ♭, ♮)",
        "demo_note": 3,  # F4
        "title_pl": "Krzyżyk, bemol i kasownik — półtony na pięciolinii",
        "title_en": "Sharps, Flats, and Naturals",
        "body_pl": (
            "Znaki chromatyczne zmieniają wysokość dźwięku o półton (na fortepianie to najbliższy sąsiedni klawisz):\n\n"
            "• Krzyżyk (#): PODWYŻSZA dźwięk o półton (np. F staje się Fis / F#).\n"
            "• Bemol (♭): OBNIŻA dźwięk o półton (np. w Polsce H staje się B, E staje się Es).\n"
            "• Kasownik (♮): ANULUJE wcześniejszy krzyżyk lub bemol i przywraca czysty dźwięk.\n\n"
            "• Znaki przykluczowe (zaraz po kluczu) działają w całym utworze dla danej nuty na wszystkich oktawach.\n"
            "• Znaki przygodne (bezpośrednio przed nutą) działają tylko do końca bieżącego taktu."
        ),
        "body_en": (
            "Accidentals alter a note's pitch by one semitone (half step — the very next key on a piano):\n\n"
            "• Sharp (#): RAISES the pitch by one semitone (e.g., F becomes F#).\n"
            "• Flat (♭): LOWERS the pitch by one semitone (e.g., B becomes B♭, E becomes E♭).\n"
            "• Natural (♮): CANCELS a previous sharp or flat, returning the note to its natural pitch.\n\n"
            "• Key signature accidentals (right after the clef) apply to that note across the entire piece.\n"
            "• Courtesy/local accidentals (in front of a note) apply only until the end of that bar."
        ),
    },
    {
        "id": "dynamics",
        "pl": "6. Dynamika i artykulacja",
        "en": "6. Dynamics & Articulation",
        "demo_note": 7,  # C5
        "title_pl": "Głośność, tempo oraz sposób wydobycia dźwięku",
        "title_en": "Volume, Tempo, and Expression Marks",
        "body_pl": (
            "Zapis nutowy używa tradycyjnych włoskich skrótów określających głośność i charakter gry:\n\n"
            "• Dynamika (głośność):\n"
            "  pp (pianissimo) = bardzo cicho | p (piano) = cicho | mp = średnio cicho\n"
            "  mf (mezzoforte) = średnio głośno | f (forte) = głośno | ff (fortissimo) = bardzo głośno\n"
            "  crescendo (cresc. / <) = stopniowo coraz głośniej | diminuendo (dim. / >) = coraz ciszej\n\n"
            "• Artykulacja (sposób gry):\n"
            "  – Łuk (legato): graj dźwięki płynnie, łącząc je bez przerw.\n"
            "  – Kropka nad/pod nutą (staccato): graj krótko, lekko i wyraźnie oddzielnie.\n"
            "  – Fermata (łuk z kropką): zatrzymaj i przedłuż dźwięk według uznania wykonawcy."
        ),
        "body_en": (
            "Sheet music uses traditional Italian markings for volume and musical expression:\n\n"
            "• Dynamics (volume):\n"
            "  pp (pianissimo) = very soft | p (piano) = soft | mp = moderately soft\n"
            "  mf (mezzoforte) = moderately loud | f (forte) = loud | ff (fortissimo) = very loud\n"
            "  crescendo (cresc. / <) = gradually louder | diminuendo (dim. / >) = gradually softer\n\n"
            "• Articulation (how to play):\n"
            "  – Slur (legato): play smoothly and connected with no gaps.\n"
            "  – Dot above/below note (staccato): play short, detached, and crisp.\n"
            "  – Fermata (arc with a dot): hold the note longer than its written value."
        ),
    },
    {
        "id": "quiz",
        "pl": "7. Ćwiczenie: odgadnij nutę",
        "en": "7. Practice: Guess the Note",
        "demo_note": 4,
        "title_pl": "Interaktywne ćwiczenie czytania nut na pięciolinii",
        "title_en": "Interactive Treble Clef Note-Reading Drill",
        "body_pl": (
            "Sprawdź swoją znajomość pięciolinii w kluczu wiolinowym!\n\n"
            "1. Spójrz na czerwoną nutę wyświetloną na pięciolinii powyżej.\n"
            "2. Wybierz poprawną nazwę dźwięku za pomocą przycisków w panelu ćwiczenia.\n"
            "3. Po poprawnej odpowiedzi kliknij „Nowa nuta”, aby wylosować kolejny dźwięk."
        ),
        "body_en": (
            "Test your sight-reading skills on the treble staff!\n\n"
            "1. Look at the highlighted red note drawn on the staff above.\n"
            "2. Click the matching note name button in the drill panel.\n"
            "3. Click 'Next Note' for a new random pitch."
        ),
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
            val = arg.split("=", 1)[3]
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


class SaksMusicGuide:
    """Interfejs graficzny Poradnika Muzycznego dla SAKS Beta."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 920
        self.height = 685
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.active_topic_id = "staff"
        self.selected_note_idx = 4  # Domyślnie G4
        self.quiz_note_idx = 0
        self.quiz_score = 0
        self.quiz_total = 0

        self._build_ui()
        self._select_topic("staff")
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        return pl_text if self.lang == "pl" else en_text

    def _score_url(self) -> str:
        return MUSIC_SCORE_URL_PL if self.lang == "pl" else MUSIC_SCORE_URL_EN

    def _nuty_url(self) -> str:
        return MUSIC_NUTY_URL_PL if self.lang == "pl" else MUSIC_NUTY_URL_EN

    def _blog_url(self) -> str:
        return BLOG_H_VS_B_URL_PL if self.lang == "pl" else BLOG_H_VS_B_URL_EN

    def close_window(self) -> None:
        self.running = False
        self.win.destroy()

    def _open_url(self, url: str) -> None:
        """Otwiera wskazany adres WWW w domyślnej przeglądarce."""
        try:
            webbrowser.open(url, new=2)
            self.status_var.set(
                self.t(
                    f"Otwarto w przeglądarce: {url}",
                    f"Opened in browser: {url}",
                )
            )
        except webbrowser.Error as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.win)

    def _build_ui(self) -> None:
        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=82,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 80, self.width, 80, fill="#e09f3e", width=2)

        cx, cy = 46, 41
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 25, cy - 25, cx + 25, cy + 25, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 18, cy - 18, cx + 18, cy + 18, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_text(
            cx, cy, text="♫", fill="#f8fafc", font=("TkDefaultFont", 14, "bold")
        )

        self.banner_title_id = self.hero_canvas.create_text(
            88,
            23,
            text="",
            anchor="w",
            fill="#f8fafc",
            font=("TkDefaultFont", 13, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            88,
            46,
            text="",
            anchor="w",
            fill="#cbd5e1",
            font=("TkDefaultFont", 9),
        )
        self.banner_badge_id = self.hero_canvas.create_text(
            88,
            65,
            text="SAKS BETA • GUIDE MODULE",
            anchor="w",
            fill="#86efac",
            font=("Consolas", 8, "bold"),
        )

        # Przyciski online w prawym rogu banera
        banner_btns = tk.Frame(self.hero_canvas, bg="#141e30")
        self.btn_banner_score = tk.Button(
            banner_btns,
            text="",
            bg="#e09f3e",
            fg="#141e30",
            activebackground="#f4b958",
            activeforeground="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._open_url(self._score_url()),
        )
        self.btn_banner_score.pack(side="left", padx=(0, 6))

        self.btn_banner_nuty = tk.Button(
            banner_btns,
            text="",
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#7dd3fc",
            activeforeground="#0f172a",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._open_url(self._nuty_url()),
        )
        self.btn_banner_nuty.pack(side="left")

        self.hero_canvas.create_window(
            self.width - 16, 41, window=banner_btns, anchor="e"
        )

        # --- Główny obszar ---
        main_frame = tk.Frame(self.win, bg="#f5f1e8", padx=14, pady=10)
        main_frame.pack(fill="both", expand=True)

        # Dolny pasek pakowany najpierw, aby zawsze był widoczny
        bottom_bar = tk.Frame(
            main_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        bottom_bar.pack(side="bottom", fill="x", pady=(8, 0))

        self.status_var = tk.StringVar(value="")
        tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#fffdf9",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        self.btn_web_score_footer = tk.Button(
            bottom_bar,
            text="",
            bg="#1a4b8c",
            fg="#ffffff",
            activebackground="#235ea8",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self._open_url(self._score_url()),
        )
        self.btn_web_score_footer.pack(side="left", padx=(4, 4))

        self.btn_web_nuty_footer = tk.Button(
            bottom_bar,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self._open_url(self._nuty_url()),
        )
        self.btn_web_nuty_footer.pack(side="left", padx=(0, 6))

        self.btn_lang = tk.Button(
            bottom_bar,
            text="",
            width=5,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            pady=2,
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="left", padx=(0, 6))

        self.btn_close = tk.Button(
            bottom_bar,
            text="",
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            pady=2,
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="right")

        # Kontener dwukolumnowy
        content_frame = tk.Frame(main_frame, bg="#f5f1e8")
        content_frame.pack(fill="both", expand=True)

        # Lewa kolumna: Spis tematów
        left_col = tk.Frame(
            content_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            width=242,
            padx=8,
            pady=8,
        )
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        self.lbl_topics = tk.Label(
            left_col,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_topics.pack(fill="x", pady=(0, 6))

        self.topic_buttons: dict[str, tk.Button] = {}
        for topic in TOPICS:
            tid = str(topic["id"])
            btn = tk.Button(
                left_col,
                text="",
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
                padx=8,
                pady=6,
                relief="flat",
                cursor="hand2",
                command=lambda t_id=tid: self._select_topic(t_id),
            )
            btn.pack(fill="x", pady=2)
            self.topic_buttons[tid] = btn

        # Przycisk do wpisu na blogu wyjaśniającego H vs B
        self.btn_blog_h_b = tk.Button(
            left_col,
            text="",
            bg="#fdf3dc",
            fg="#7c2d12",
            activebackground="#fae8c2",
            activeforeground="#7c2d12",
            highlightbackground="#e09f3e",
            highlightthickness=1,
            font=("TkDefaultFont", 8, "bold"),
            padx=6,
            pady=5,
            cursor="hand2",
            command=lambda: self._open_url(self._blog_url()),
        )
        self.btn_blog_h_b.pack(side="bottom", fill="x", pady=(6, 0))

        # Ściągawka solmizacyjna na dole lewej kolumny
        cheat_box = tk.Frame(
            left_col,
            bg="#f8f5ee",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=7,
        )
        cheat_box.pack(side="bottom", fill="x")

        self.lbl_cheat = tk.Label(
            cheat_box,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("Consolas", 8),
            justify="left",
            anchor="w",
        )
        self.lbl_cheat.pack(fill="x")

        # Prawa kolumna: Pięciolinia + Treść poradnika
        right_col = tk.Frame(content_frame, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        # Karta 1: Interaktywna pięciolinia
        staff_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        staff_card.pack(fill="x", pady=(0, 8))

        staff_top = tk.Frame(staff_card, bg="#fffdf9")
        staff_top.pack(fill="x", pady=(0, 4))

        self.lbl_staff_head = tk.Label(
            staff_top,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_staff_head.pack(side="left")

        self.lbl_note_info = tk.Label(
            staff_top,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=1,
        )
        self.lbl_note_info.pack(side="right")

        self.staff_canvas = tk.Canvas(
            staff_card,
            width=600,
            height=118,
            bg="#fcfaf4",
            highlightbackground="#e2dcd0",
            highlightthickness=1,
        )
        self.staff_canvas.pack(fill="x", pady=(0, 6))

        # Pasek przycisków nut do podglądu (lub odpowiedzi w quizie)
        self.note_bar = tk.Frame(staff_card, bg="#fffdf9")
        self.note_bar.pack(fill="x")

        self.note_buttons: list[tk.Button] = []
        for idx, note in enumerate(TREBLE_NOTES):
            btn = tk.Button(
                self.note_bar,
                text=str(note["id_pl"] if self.lang == "pl" else note["id_en"]),
                width=4,
                bg="#f2ede2",
                fg="#141e30",
                font=("Consolas", 8, "bold"),
                cursor="hand2",
                command=lambda i=idx: self._on_note_click(i),
            )
            btn.pack(side="left", padx=2)
            self.note_buttons.append(btn)

        # Panel kontrolny quizu (widoczny tylko w trybie ćwiczenia)
        self.quiz_bar = tk.Frame(staff_card, bg="#fffdf9")
        self.lbl_quiz_feedback = tk.Label(
            self.quiz_bar,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_quiz_feedback.pack(side="left", fill="x", expand=True)

        self.btn_next_quiz = tk.Button(
            self.quiz_bar,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._next_quiz_question,
        )
        self.btn_next_quiz.pack(side="right")

        # Karta 2: Treść aktualnego działu poradnika
        text_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        text_card.pack(fill="both", expand=True)

        self.lbl_topic_title = tk.Label(
            text_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 11, "bold"),
            anchor="w",
        )
        self.lbl_topic_title.pack(fill="x", pady=(0, 6))

        text_wrap = tk.Frame(text_card, bg="#fffdf9")
        text_wrap.pack(fill="both", expand=True)

        scroll = tk.Scrollbar(text_wrap, orient="vertical")
        scroll.pack(side="right", fill="y")

        self.text_body = tk.Text(
            text_wrap,
            wrap="word",
            bg="#fcfaf4",
            fg="#1e293b",
            font=("TkDefaultFont", 10),
            relief="flat",
            padx=10,
            pady=8,
            yscrollcommand=scroll.set,
        )
        self.text_body.pack(side="left", fill="both", expand=True)
        scroll.config(command=self.text_body.yview)

        self._update_static_labels()

    def _update_static_labels(self) -> None:
        self.win.title(
            self.t(
                "SAKS Beta — Poradnik muzyczny (Jak czytać nuty)",
                "SAKS Beta — Music Guide (How to Read Sheet Music)",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "PORADNIK MUZYCZNY — JAK CZYTAĆ NUTY",
                "MUSIC GUIDE — HOW TO READ SHEET MUSIC",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Pięciolinia, klucze, wartości rytmiczne, znaki chromatyczne i ćwiczenie nutowe",
                "Staff, clefs, note values, time signatures, accidentals & sight-reading drill",
            ),
        )
        self.btn_banner_score.configure(
            text=self.t("♫ Edytor nut", "♫ Score Editor")
        )
        self.btn_banner_nuty.configure(
            text=self.t("𝄞 Biblioteka nut", "𝄞 Sheet Library")
        )
        self.btn_web_score_footer.configure(
            text=self.t("Panel muzyka", "Music Panel")
        )
        self.btn_web_nuty_footer.configure(
            text=self.t("Nuty klasyczne (SVG)", "Classical Scores (SVG)")
        )
        self.btn_blog_h_b.configure(
            text=self.t("? Dlaczego H zamiast B (Blog)", "? Why H instead of B (Blog)")
        )
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.lbl_topics.configure(text=self.t("TEMATY PORADNIKA", "GUIDE TOPICS"))
        self.btn_next_quiz.configure(text=self.t("Nowa nuta →", "Next Note →"))

        # Aktualizacja etykiet na przyciskach nut (H4 w PL / B4 w EN)
        for idx, note in enumerate(TREBLE_NOTES):
            self.note_buttons[idx].configure(
                text=str(note["id_pl"] if self.lang == "pl" else note["id_en"])
            )

        if self.lang == "pl":
            self.lbl_cheat.configure(
                text=(
                    "SOLMIZACJA (PL):\n"
                    "C = Do   D = Re   E = Mi\n"
                    "F = Fa   G = Sol  A = La\n"
                    "H = Si   (w ang. B = Si)\n\n"
                    "Pola klucza wiolinowego:\n"
                    "F – A – C – E (od dołu)"
                )
            )
        else:
            self.lbl_cheat.configure(
                text=(
                    "SOLFEGE REFERENCE (EN):\n"
                    "C = Do   D = Re   E = Mi\n"
                    "F = Fa   G = Sol  A = La\n"
                    "B = Si   (in PL: H = Si)\n\n"
                    "Treble Spaces (bottom-up):\n"
                    "F – A – C – E"
                )
            )

        self.status_var.set(f"Kajotte Studio • {self._score_url()}")

        for topic in TOPICS:
            tid = str(topic["id"])
            is_active = tid == self.active_topic_id
            self.topic_buttons[tid].configure(
                text=str(topic["pl"] if self.lang == "pl" else topic["en"]),
                bg="#1a4b8c" if is_active else "#f8f5ee",
                fg="#ffffff" if is_active else "#141e30",
            )

    def _draw_staff(self, note_idx: int, quiz_mode: bool = False) -> None:
        """Rysuje pięciolinię, klucz wiolinowy oraz wskazaną nutę na tk.Canvas."""
        c = self.staff_canvas
        c.delete("all")

        bottom_y = 78
        spacing = 12
        for line_i in range(5):
            y = bottom_y - line_i * spacing
            c.create_line(24, y, 575, y, fill="#334155", width=1.4)

        c.create_line(24, bottom_y - 4 * spacing, 24, bottom_y, fill="#141e30", width=2.5)
        c.create_line(575, bottom_y - 4 * spacing, 575, bottom_y, fill="#141e30", width=2)

        c.create_text(52, 54, text="𝄞", fill="#141e30", font=("TkDefaultFont", 44))
        c.create_text(88, 42, text="4", fill="#1a4b8c", font=("TkDefaultFont", 14, "bold"))
        c.create_text(88, 66, text="4", fill="#1a4b8c", font=("TkDefaultFont", 14, "bold"))

        note = TREBLE_NOTES[note_idx]
        step = int(note["step"])
        ny = bottom_y - step * (spacing / 2)
        nx = 300

        if step <= -2:
            c.create_line(nx - 16, bottom_y + spacing, nx + 16, bottom_y + spacing, fill="#141e30", width=1.8)

        note_color = "#dc2626" if quiz_mode else "#1a4b8c"
        c.create_oval(nx - 8, ny - 5.5, nx + 8, ny + 5.5, fill=note_color, outline="#141e30", width=1.2)
        if step < 4:
            c.create_line(nx + 7.5, ny, nx + 7.5, ny - 34, fill=note_color, width=2)
        else:
            c.create_line(nx - 7.5, ny, nx - 7.5, ny + 34, fill=note_color, width=2)

        if quiz_mode:
            c.create_text(
                nx + 28,
                ny,
                text="?",
                anchor="w",
                fill="#dc2626",
                font=("TkDefaultFont", 14, "bold"),
            )
            self.lbl_note_info.configure(
                text=self.t(
                    f"Wynik: {self.quiz_score}/{self.quiz_total}",
                    f"Score: {self.quiz_score}/{self.quiz_total}",
                )
            )
        else:
            label_txt = note["letter_pl"] if self.lang == "pl" else note["letter"]
            c.create_text(
                nx + 26,
                ny,
                text=f"{label_txt}  ({note['solf']})",
                anchor="w",
                fill="#141e30",
                font=("Consolas", 10, "bold"),
            )
            self.lbl_note_info.configure(
                text=f"{label_txt} • {note['solf']} • {note['hz']}"
            )

        for idx, btn in enumerate(self.note_buttons):
            if not quiz_mode and idx == note_idx:
                btn.configure(bg="#1a4b8c", fg="#ffffff")
            else:
                btn.configure(bg="#f2ede2", fg="#141e30")

    def _select_topic(self, topic_id: str) -> None:
        self.active_topic_id = topic_id
        self._update_static_labels()

        topic = next(t for t in TOPICS if t["id"] == topic_id)
        self.lbl_topic_title.configure(
            text=str(topic["title_pl"] if self.lang == "pl" else topic["title_en"])
        )

        self.text_body.configure(state="normal")
        self.text_body.delete("1.0", tk.END)
        self.text_body.insert(
            "1.0", str(topic["body_pl"] if self.lang == "pl" else topic["body_en"])
        )
        self.text_body.configure(state="disabled")

        if topic_id == "quiz":
            self.lbl_staff_head.configure(
                text=self.t(
                    "Ćwiczenie: jaka to nuta w kluczu wiolinowym?",
                    "Drill: Which note is shown on the treble staff?",
                )
            )
            self.quiz_bar.pack(fill="x", pady=(6, 0))
            self._next_quiz_question()
        else:
            self.quiz_bar.pack_forget()
            self.lbl_staff_head.configure(
                text=self.t(
                    "Interaktywna pięciolinia (kliknij nutę poniżej):",
                    "Interactive Staff (click a note below):",
                )
            )
            self.selected_note_idx = int(topic["demo_note"])
            self._draw_staff(self.selected_note_idx, quiz_mode=False)

    def _on_note_click(self, idx: int) -> None:
        if self.active_topic_id == "quiz":
            self._check_quiz_answer(idx)
        else:
            self.selected_note_idx = idx
            self._draw_staff(idx, quiz_mode=False)

    def _next_quiz_question(self) -> None:
        self.quiz_note_idx = random.randrange(len(TREBLE_NOTES))
        self.lbl_quiz_feedback.configure(
            text=self.t("Wybierz nazwę nuty powyżej ↑", "Choose the note name above ↑"),
            fg="#475569",
        )
        self._draw_staff(self.quiz_note_idx, quiz_mode=True)

    def _check_quiz_answer(self, chosen_idx: int) -> None:
        target = TREBLE_NOTES[self.quiz_note_idx]
        chosen = TREBLE_NOTES[chosen_idx]
        self.quiz_total += 1

        target_name = target["letter_pl"] if self.lang == "pl" else target["letter"]
        chosen_name = chosen["id_pl"] if self.lang == "pl" else chosen["id_en"]

        if chosen_idx == self.quiz_note_idx:
            self.quiz_score += 1
            self.lbl_quiz_feedback.configure(
                text=self.t(
                    f"Brawo! To {target_name} ({target['solf']}).",
                    f"Correct! That is {target_name} ({target['solf']}).",
                ),
                fg="#166534",
            )
            self._draw_staff(self.quiz_note_idx, quiz_mode=False)
        else:
            self.lbl_quiz_feedback.configure(
                text=self.t(
                    f"Pudło: wybrano {chosen_name}, poprawna to {target_name}.",
                    f"Not quite: you picked {chosen_name}, correct is {target_name}.",
                ),
                fg="#b91c1c",
            )
            self.lbl_note_info.configure(
                text=self.t(
                    f"Wynik: {self.quiz_score}/{self.quiz_total}",
                    f"Score: {self.quiz_score}/{self.quiz_total}",
                )
            )

    def toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self._select_topic(self.active_topic_id)

    def _animate(self) -> None:
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 24.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 46 - r, 41 - r, 46 + r, 41 + r)
            self.win.after(55, self._animate)
        except tk.TclError:
            self.running = False


def open_music_guide_pl(parent: tk.Misc | None = None) -> None:
    app = SaksMusicGuide(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_music_guide_en(parent: tk.Misc | None = None) -> None:
    app = SaksMusicGuide(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksMusicGuide(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()