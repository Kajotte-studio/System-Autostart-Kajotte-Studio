#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog tools/): Szybkość dysku i nośników USB
Utility Module (tools/): Disk & USB Drive Speed (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import csv
from datetime import datetime
import json
import mmap
import os
from pathlib import Path
import platform
import queue
import random
import secrets
import shutil
import subprocess  # nosec B404
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
HISTORY_JSON_PATH = DATA_DIR / "disk_speed_bench_history.json"

SCHEMA_VERSION = 1
MAX_HISTORY_ENTRIES = 50
FREE_SPACE_MARGIN_BYTES = 64 * 1024 * 1024
RANDOM_BLOCK_SIZE = 4096
RANDOM_MAX_OPS = 512
RANDOM_MAX_PHASE_SEC = 6.0
PROFILE_BUCKETS = 32

SIZE_OPTIONS_MB = [32, 64, 128, 256, 512, 1024]
BLOCK_OPTIONS_KB = [256, 512, 1024, 4096]
PASS_OPTIONS = [1, 2, 3]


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
    px = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    py = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")


def _read_json_safe(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return None
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _write_json_atomic(path: Path, payload: dict) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(path)
        return True
    except OSError:
        return False


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _default_label_for_dir(path_str: str) -> str:
    p = Path(path_str)
    if p.drive:
        return f"Drive {p.drive}"
    if p.parts and len(p.parts) >= 3 and p.parts[1] in ("media", "mnt", "Volumes"):
        return p.parts[2][:24]
    return (p.name or path_str or "Disk")[:24]


def _fmt_bytes_gb(val: int) -> str:
    return f"{val / (1024 ** 3):.1f} GB"


def _fmt_speed(val: float | None) -> str:
    if val is None or val <= 0:
        return "—"
    return f"{val:.1f} MB/s"


def _fmt_iops(val: float | None) -> str:
    if val is None or val <= 0:
        return "—"
    if val >= 1000:
        return f"{val:,.0f}".replace(",", " ")
    return f"{val:.0f}"


def _downsample_profile(samples: list[float], buckets: int = PROFILE_BUCKETS) -> list[float]:
    if not samples:
        return []
    if len(samples) <= buckets:
        return [round(v, 1) for v in samples]
    out: list[float] = []
    step = len(samples) / buckets
    for idx in range(buckets):
        start = int(idx * step)
        end = int((idx + 1) * step)
        if end <= start:
            end = min(len(samples), start + 1)
        chunk = samples[start:end]
        out.append(round(sum(chunk) / len(chunk), 1))
    return out


class _WinDirectFile:
    """Niskopoziomowy dostęp do pliku z FILE_FLAG_NO_BUFFERING na Windows."""

    def __init__(self, path: str, mode: str, buf_size: int, random_access: bool = False) -> None:
        import ctypes
        from ctypes import wintypes

        self._ctypes = ctypes
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32.CreateFileW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        self._k32.CreateFileW.restype = wintypes.HANDLE
        self._k32.ReadFile.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.c_void_p,
        ]
        self._k32.ReadFile.restype = wintypes.BOOL
        self._k32.WriteFile.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.c_void_p,
        ]
        self._k32.WriteFile.restype = wintypes.BOOL
        self._k32.SetFilePointerEx.argtypes = [
            wintypes.HANDLE,
            ctypes.c_int64,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        self._k32.SetFilePointerEx.restype = wintypes.BOOL
        self._k32.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        self._k32.FlushFileBuffers.restype = wintypes.BOOL
        self._k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._k32.CloseHandle.restype = wintypes.BOOL

        self._dw_transferred = wintypes.DWORD(0)
        self._handle = None
        self._mm: mmap.mmap | None = None
        self._buf = None
        self.buf_size = buf_size

        generic_read = 0x80000000
        generic_write = 0x40000000
        file_share_read = 0x00000001
        create_always = 2
        open_existing = 3
        flag_no_buffering = 0x20000000
        flag_random = 0x10000000
        flag_seq = 0x08000000
        invalid_handle = ctypes.c_void_p(-1).value

        if mode == "w":
            access = generic_write
            share = 0
            disp = create_always
        elif mode == "r+":
            access = generic_read | generic_write
            share = file_share_read
            disp = open_existing
        else:
            access = generic_read
            share = file_share_read
            disp = open_existing

        flags = flag_no_buffering | (flag_random if random_access else flag_seq)
        handle = self._k32.CreateFileW(path, access, share, None, disp, flags, None)
        if not handle or handle == invalid_handle:
            raise ctypes.WinError(ctypes.get_last_error())

        self._handle = handle
        try:
            self._mm = mmap.mmap(-1, buf_size)
            self._buf = (ctypes.c_char * buf_size).from_buffer(self._mm)
        except Exception:
            self.close()
            raise

    def load_data(self, payload: bytes) -> None:
        if self._mm is None or len(payload) > self.buf_size:
            raise ValueError("Invalid direct I/O buffer payload size.")
        self._mm[0 : len(payload)] = payload

    def seek(self, offset: int) -> None:
        ok = self._k32.SetFilePointerEx(self._handle, int(offset), None, 0)
        if not ok:
            raise self._ctypes.WinError(self._ctypes.get_last_error())

    def write_buffer(self, length: int | None = None) -> int:
        nbytes = self.buf_size if length is None else length
        self._dw_transferred.value = 0
        ok = self._k32.WriteFile(
            self._handle, self._buf, nbytes, self._ctypes.byref(self._dw_transferred), None
        )
        if not ok:
            raise self._ctypes.WinError(self._ctypes.get_last_error())
        return int(self._dw_transferred.value)

    def read_buffer(self, length: int | None = None) -> int:
        nbytes = self.buf_size if length is None else length
        self._dw_transferred.value = 0
        ok = self._k32.ReadFile(
            self._handle, self._buf, nbytes, self._ctypes.byref(self._dw_transferred), None
        )
        if not ok:
            raise self._ctypes.WinError(self._ctypes.get_last_error())
        return int(self._dw_transferred.value)

    def flush(self) -> None:
        if self._handle:
            ok = self._k32.FlushFileBuffers(self._handle)
            if not ok:
                raise self._ctypes.WinError(self._ctypes.get_last_error())

    def close(self) -> None:
        if self._handle:
            try:
                self._k32.CloseHandle(self._handle)
            except OSError:
                pass
            self._handle = None
        # Najpierw zwalniamy widok ctypes wskazujący na mmap, aby uniknąć BufferError
        self._buf = None
        if self._mm is not None:
            self._mm.close()
            self._mm = None

    def __enter__(self) -> "_WinDirectFile":
        return self

    def __exit__(self, _exc_type, _exc_val, _exc_tb) -> None:
        self.close()


def _posix_drop_cache(fd: int) -> bool:
    if hasattr(os, "posix_fadvise") and hasattr(os, "POSIX_FADV_DONTNEED"):
        try:
            os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            return True
        except OSError:
            return False
    return False


def _macos_set_nocache(fd: int) -> bool:
    if platform.system() != "Darwin":
        return False
    try:
        import fcntl

        f_nocache = getattr(fcntl, "F_NOCACHE", 48)
        fcntl.fcntl(fd, f_nocache, 1)
        return True
    except (ImportError, OSError):
        return False


def _load_history_store() -> dict:
    raw = _read_json_safe(HISTORY_JSON_PATH)
    if isinstance(raw, dict) and raw.get("version") == SCHEMA_VERSION:
        if not isinstance(raw.get("history"), list):
            raw["history"] = []
        return raw
    return {
        "version": SCHEMA_VERSION,
        "updated": None,
        "last_action": None,
        "last_target_dir": str(BASE_DIR),
        "last_label": _default_label_for_dir(str(BASE_DIR)),
        "options": {
            "size_mb": 256,
            "block_kb": 1024,
            "passes": 1,
            "pattern": "random",
            "random_4k": True,
            "direct_io": True,
        },
        "last_result": None,
        "history": [],
    }


def _save_history_store(store: dict) -> bool:
    store["version"] = SCHEMA_VERSION
    store["updated"] = _now_str()
    hist = [h for h in store.get("history", []) if isinstance(h, dict)]
    store["history"] = hist[:MAX_HISTORY_ENTRIES]
    return _write_json_atomic(HISTORY_JSON_PATH, store)


TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Szybkość dysku",
        "banner_title": "SZYBKOŚĆ DYSKU",
        "banner_sub": (
            "Pomiar zapisu/odczytu sekwencyjnego oraz losowego 4K (IOPS) "
            "z omijaniem cache OS"
        ),
        "lbl_folder": "Dysk / folder:",
        "btn_browse": "Wybierz...",
        "lbl_device": "Nazwa nośnika:",
        "btn_start": "Start testu",
        "btn_stop": "Stop",
        "lbl_size": "Rozmiar:",
        "lbl_block": "Blok:",
        "lbl_passes": "Przebiegi:",
        "lbl_pattern": "Dane:",
        "pat_random": "Losowe",
        "pat_zeros": "Zera",
        "chk_rand4k": "Losowy 4K (IOPS)",
        "chk_direct": "Omijaj cache OS",
        "prog_idle": "Gotowy do pomiaru.",
        "phase_prep": "Przygotowanie bufora testowego...",
        "phase_write": "Zapis sekwencyjny (przebieg {p}/{n}): {spd:.1f} MB/s ({pct:.0f}%)",
        "phase_read": "Odczyt sekwencyjny (przebieg {p}/{n}): {spd:.1f} MB/s ({pct:.0f}%)",
        "phase_r4k_w": "Losowy zapis 4K: {iops:.0f} IOPS ({ops} op.)",
        "phase_r4k_r": "Losowy odczyt 4K: {iops:.0f} IOPS ({ops} op.)",
        "phase_cleanup": "Usuwanie pliku tymczasowego...",
        "card_seq_w": "Zapis sekwencyjny",
        "card_seq_r": "Odczyt sekwencyjny",
        "card_r4k_w": "Losowy zapis 4K",
        "card_r4k_r": "Losowy odczyt 4K",
        "card_free": "Wolne miejsce",
        "card_mode": "Tryb I/O",
        "card_time": "Czas pomiaru",
        "card_hist": "Zapisane pomiary",
        "sub_no_run": "brak pomiaru",
        "sub_minmax_fmt": "min {mn:.1f} / maks {mx:.1f} MB/s",
        "sub_single_pass": "{n} przebieg(i), blok {blk} KB",
        "sub_iops_fmt": "{iops} IOPS ({ops} op.)",
        "sub_4k_off": "test 4K wyłączony",
        "sub_free_fmt": "z {tot}",
        "sub_mode_DIRECT": "bez cache OS (direct)",
        "sub_mode_FADVISE": "czyszczenie cache (fadvise)",
        "sub_mode_NOCACHE": "bez cache OS (F_NOCACHE)",
        "sub_mode_BUFFERED": "buforowany (możliwy cache OS)",
        "sub_time_done": "zakończono: {ts}",
        "sub_hist_none": "historia pusta",
        "chart_compare": "Porównanie zapisu i odczytu (ostatnie 8 pomiarów)",
        "chart_profile": "Przebieg ostatniego testu (prędkość na odcinkach pliku)",
        "chart_iops": "Porównanie losowego 4K IOPS (ostatnie 8 pomiarów)",
        "mode_compare": "Porównanie",
        "mode_profile": "Przebieg",
        "mode_iops": "4K IOPS",
        "leg_write": "Zapis",
        "leg_read": "Odczyt",
        "no_chart_data": "Uruchom pierwszy test, aby zobaczyć wykres.",
        "no_iops_data": "Brak pomiarów zawierających test losowy 4K.",
        "hist_title": "Historia pomiarów (kliknij nagłówek, aby sortować)",
        "col_date": "Data",
        "col_label": "Nośnik",
        "col_dir": "Katalog",
        "col_size": "Rozmiar",
        "col_block": "Blok",
        "col_mode": "Tryb",
        "col_seq_w": "Zapis (MB/s)",
        "col_seq_r": "Odczyt (MB/s)",
        "col_r4k_w": "4K Zapis (IOPS)",
        "col_r4k_r": "4K Odczyt (IOPS)",
        "col_dur": "Czas (s)",
        "btn_del_sel": "Usuń wpis",
        "btn_clear_hist": "Wyczyść historię",
        "detail_empty": "Wybierz wpis w historii, aby zobaczyć szczegóły pomiaru.",
        "detail_fmt": (
            "{label} [{date}]  |  {dir}  |  {size} MB, blok {block} KB, x{passes}, "
            "dane: {pat}, tryb: {mode}\n"
            "Seq Zapis: {sw} (min {sw_min} / maks {sw_max})  |  "
            "Seq Odczyt: {sr} (min {sr_min} / maks {sr_max})  |  "
            "4K Zapis: {rw} ({rwi} IOPS)  |  4K Odczyt: {rr} ({rri} IOPS)"
        ),
        "btn_view_json": "Podgląd JSON",
        "btn_export_json": "Eksportuj JSON",
        "btn_export_csv": "Eksportuj CSV",
        "btn_export_txt": "Eksportuj TXT",
        "btn_lang": "EN",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy. Historia JSON: {path} ({state})",
        "status_done": "Zakończono: zapis {sw:.1f} MB/s, odczyt {sr:.1f} MB/s ({mode}).",
        "status_cancelled": "Przerwano test. Plik tymczasowy został usunięty.",
        "status_err": "Błąd testu: {err}",
        "ok_tag": "OK",
        "miss_tag": "BRAK",
        "warn_bad_dir": "Wskaż istniejący katalog na badanym dysku.",
        "warn_low_space": (
            "Za mało wolnego miejsca. Potrzebne: {need} MB (z zapasem 64 MB), "
            "dostępne: {free} MB."
        ),
        "warn_perm": "Brak uprawnień do zapisu w katalogu:\n{path}",
        "warn_no_data": "Brak zapisanych pomiarów do eksportu.",
        "confirm_clear": "Czy na pewno wyczyścić całą historię pomiarów?",
        "export_ok": "Zapisano plik: {name}",
        "json_win_title": "Historia — data/disk_speed_bench_history.json",
        "json_empty": "Plik JSON nie istnieje jeszcze lub jest pusty.",
        "rpt_title": "SAKS BETA — RAPORT BENCHMARKU DYSKU",
        "rpt_generated": "Wygenerowano",
        "rpt_system": "System",
        "rpt_entries": "Liczba pomiarów",
        "act_bench": "pomiar",
        "act_export_txt": "eksport TXT",
        "act_export_csv": "eksport CSV",
        "act_export_json": "eksport JSON",
        "act_delete": "usunięcie wpisu",
        "act_clear": "wyczyszczenie historii",
        "act_close": "zamknięcie",
    },
    "en": {
        "win_title": "SAKS Beta — Disk Speed",
        "banner_title": "DISK SPEED",
        "banner_sub": (
            "Sequential read/write and random 4K (IOPS) benchmark "
            "with OS cache bypass"
        ),
        "lbl_folder": "Drive / folder:",
        "btn_browse": "Browse...",
        "lbl_device": "Device label:",
        "btn_start": "Start test",
        "btn_stop": "Stop",
        "lbl_size": "Size:",
        "lbl_block": "Block:",
        "lbl_passes": "Passes:",
        "lbl_pattern": "Data:",
        "pat_random": "Random",
        "pat_zeros": "Zeros",
        "chk_rand4k": "Random 4K (IOPS)",
        "chk_direct": "Bypass OS cache",
        "prog_idle": "Ready to benchmark.",
        "phase_prep": "Preparing test buffer...",
        "phase_write": "Sequential write (pass {p}/{n}): {spd:.1f} MB/s ({pct:.0f}%)",
        "phase_read": "Sequential read (pass {p}/{n}): {spd:.1f} MB/s ({pct:.0f}%)",
        "phase_r4k_w": "Random 4K write: {iops:.0f} IOPS ({ops} ops)",
        "phase_r4k_r": "Random 4K read: {iops:.0f} IOPS ({ops} ops)",
        "phase_cleanup": "Removing temporary file...",
        "card_seq_w": "Sequential write",
        "card_seq_r": "Sequential read",
        "card_r4k_w": "Random 4K write",
        "card_r4k_r": "Random 4K read",
        "card_free": "Free space",
        "card_mode": "I/O mode",
        "card_time": "Test duration",
        "card_hist": "Saved runs",
        "sub_no_run": "no run yet",
        "sub_minmax_fmt": "min {mn:.1f} / max {mx:.1f} MB/s",
        "sub_single_pass": "{n} pass(es), {blk} KB block",
        "sub_iops_fmt": "{iops} IOPS ({ops} ops)",
        "sub_4k_off": "4K test disabled",
        "sub_free_fmt": "of {tot}",
        "sub_mode_DIRECT": "no OS cache (direct)",
        "sub_mode_FADVISE": "cache drop (fadvise)",
        "sub_mode_NOCACHE": "no OS cache (F_NOCACHE)",
        "sub_mode_BUFFERED": "buffered (OS cache possible)",
        "sub_time_done": "completed: {ts}",
        "sub_hist_none": "history is empty",
        "chart_compare": "Write vs Read comparison (last 8 runs)",
        "chart_profile": "Latest test profile (speed across file progress)",
        "chart_iops": "Random 4K IOPS comparison (last 8 runs)",
        "mode_compare": "Compare",
        "mode_profile": "Profile",
        "mode_iops": "4K IOPS",
        "leg_write": "Write",
        "leg_read": "Read",
        "no_chart_data": "Run your first benchmark to display the chart.",
        "no_iops_data": "No runs with random 4K data available.",
        "hist_title": "Measurement history (click column header to sort)",
        "col_date": "Date",
        "col_label": "Device",
        "col_dir": "Folder",
        "col_size": "Size",
        "col_block": "Block",
        "col_mode": "Mode",
        "col_seq_w": "Write (MB/s)",
        "col_seq_r": "Read (MB/s)",
        "col_r4k_w": "4K Write (IOPS)",
        "col_r4k_r": "4K Read (IOPS)",
        "col_dur": "Time (s)",
        "btn_del_sel": "Delete row",
        "btn_clear_hist": "Clear history",
        "detail_empty": "Select a history entry to view measurement details.",
        "detail_fmt": (
            "{label} [{date}]  |  {dir}  |  {size} MB, {block} KB block, x{passes}, "
            "data: {pat}, mode: {mode}\n"
            "Seq Write: {sw} (min {sw_min} / max {sw_max})  |  "
            "Seq Read: {sr} (min {sr_min} / max {sr_max})  |  "
            "4K Write: {rw} ({rwi} IOPS)  |  4K Read: {rr} ({rri} IOPS)"
        ),
        "btn_view_json": "View JSON",
        "btn_export_json": "Export JSON",
        "btn_export_csv": "Export CSV",
        "btn_export_txt": "Export TXT",
        "btn_lang": "PL",
        "btn_close": "Close",
        "status_ready": "Ready. History JSON: {path} ({state})",
        "status_done": "Done: write {sw:.1f} MB/s, read {sr:.1f} MB/s ({mode}).",
        "status_cancelled": "Benchmark cancelled. Temporary file removed.",
        "status_err": "Benchmark error: {err}",
        "ok_tag": "OK",
        "miss_tag": "MISSING",
        "warn_bad_dir": "Select an existing folder on the target drive.",
        "warn_low_space": (
            "Not enough free space. Required: {need} MB (incl. 64 MB margin), "
            "available: {free} MB."
        ),
        "warn_perm": "No write permission in folder:\n{path}",
        "warn_no_data": "No saved benchmark runs to export.",
        "confirm_clear": "Are you sure you want to clear all measurement history?",
        "export_ok": "Saved file: {name}",
        "json_win_title": "History — data/disk_speed_bench_history.json",
        "json_empty": "History JSON file does not exist yet or is empty.",
        "rpt_title": "SAKS BETA — DISK BENCHMARK REPORT",
        "rpt_generated": "Generated",
        "rpt_system": "System",
        "rpt_entries": "Saved runs",
        "act_bench": "benchmark",
        "act_export_txt": "TXT export",
        "act_export_csv": "CSV export",
        "act_export_json": "JSON export",
        "act_delete": "delete entry",
        "act_clear": "clear history",
        "act_close": "close",
    },
}


class DiskSpeedBenchApp:
    """Okno benchmarku szybkości dysku SAKS Beta (tylko stdlib + tkinter)."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.store = _load_history_store()

        saved_opts = self.store.get("options", {})
        if not isinstance(saved_opts, dict):
            saved_opts = {}

        init_dir = str(self.store.get("last_target_dir") or BASE_DIR)
        init_label = str(
            self.store.get("last_label") or _default_label_for_dir(init_dir)
        )
        size_mb = int(saved_opts.get("size_mb", 256))
        if size_mb not in SIZE_OPTIONS_MB:
            size_mb = 256
        block_kb = int(saved_opts.get("block_kb", 1024))
        if block_kb not in BLOCK_OPTIONS_KB:
            block_kb = 1024
        passes = int(saved_opts.get("passes", 1))
        if passes not in PASS_OPTIONS:
            passes = 1
        pat_key = str(saved_opts.get("pattern", "random"))
        if pat_key not in ("random", "zeros"):
            pat_key = "random"

        self.dir_var = tk.StringVar(value=init_dir)
        self.label_var = tk.StringVar(value=init_label)
        self.size_var = tk.StringVar(value=str(size_mb))
        self.block_var = tk.StringVar(value=str(block_kb))
        self.passes_var = tk.StringVar(value=str(passes))
        self.pattern_var = tk.StringVar(value=pat_key)
        self.rand4k_var = tk.BooleanVar(value=bool(saved_opts.get("random_4k", True)))
        self.direct_io_var = tk.BooleanVar(value=bool(saved_opts.get("direct_io", True)))

        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_text_var = tk.StringVar(value=self._t("prog_idle"))
        self.status_var = tk.StringVar(value="")

        self.chart_mode = "compare"
        self.sort_col = "date"
        self.sort_reverse = True
        self.visible_rows: list[dict] = []

        self._work_queue: queue.Queue = queue.Queue()
        self._cancel_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._poll_job: str | None = None
        self._closed = False

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(980, 680)
        _fit_and_center(self.root, 1120, 790)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._refresh_cards()
        self._draw_chart()
        self._populate_table()
        self._update_ready_status()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _current_options(self) -> dict:
        try:
            size_mb = int(self.size_var.get())
        except ValueError:
            size_mb = 256
        try:
            block_kb = int(self.block_var.get())
        except ValueError:
            block_kb = 1024
        try:
            passes = int(self.passes_var.get())
        except ValueError:
            passes = 1
        pat = self.pattern_var.get()
        if pat not in ("random", "zeros"):
            pat = "random"
        return {
            "size_mb": size_mb,
            "block_kb": block_kb,
            "passes": passes,
            "pattern": pat,
            "random_4k": bool(self.rand4k_var.get()),
            "direct_io": bool(self.direct_io_var.get()),
        }

    def _persist_store(self, action: str) -> None:
        self.store["last_action"] = action
        self.store["last_target_dir"] = self.dir_var.get().strip()
        self.store["last_label"] = self.label_var.get().strip()
        self.store["options"] = self._current_options()
        _save_history_store(self.store)

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=56, padx=16)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(
            banner,
            text=self._t("banner_title"),
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(7, 0))
        tk.Label(
            banner,
            text=self._t("banner_sub"),
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w")

        # Dolny pasek przycisków + status
        bottom = tk.Frame(self.root, bg="#ebe5d8", padx=12, pady=6)
        bottom.pack(side="bottom", fill="x")

        btn_row = tk.Frame(bottom, bg="#ebe5d8")
        btn_row.pack(side="top", fill="x", pady=(0, 4))

        tk.Button(
            btn_row,
            text=self._t("btn_close"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            command=self._on_close,
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            btn_row,
            text=self._t("btn_lang"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            command=self._toggle_language,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_txt"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_txt,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_csv"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_csv,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_json"),
            bg="#4338ca",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_json,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_view_json"),
            bg="#fffdf9",
            fg="#334155",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._open_json_viewer,
        ).pack(side="left")

        tk.Label(
            bottom,
            textvariable=self.status_var,
            bg="#ebe5d8",
            fg="#334155",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="top", fill="x")

        body = tk.Frame(self.root, bg="#f5f1e8", padx=12, pady=8)
        body.pack(fill="both", expand=True)

        # Panel konfiguracji testu
        ctrl = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        ctrl.pack(fill="x", pady=(0, 6))

        r1 = tk.Frame(ctrl, bg="#fffdf9")
        r1.pack(fill="x", pady=(0, 5))

        tk.Label(
            r1,
            text=self._t("lbl_folder"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 5))
        dir_entry = tk.Entry(
            r1,
            textvariable=self.dir_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
        )
        dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        dir_entry.bind("<FocusOut>", lambda _e: self._refresh_free_space_card())

        tk.Button(
            r1,
            text=self._t("btn_browse"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._choose_dir,
        ).pack(side="left", padx=(0, 10))

        tk.Label(
            r1,
            text=self._t("lbl_device"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 4))
        tk.Entry(
            r1,
            textvariable=self.label_var,
            width=18,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
        ).pack(side="left", padx=(0, 10))

        is_running = self._worker is not None and self._worker.is_alive()
        self.btn_start = tk.Button(
            r1,
            text=self._t("btn_start"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=14,
            state="disabled" if is_running else "normal",
            command=self._start_benchmark,
        )
        self.btn_start.pack(side="left", padx=(0, 4))
        self.btn_stop = tk.Button(
            r1,
            text=self._t("btn_stop"),
            bg="#991b1b",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            state="normal" if is_running else "disabled",
            command=self._stop_benchmark,
        )
        self.btn_stop.pack(side="left")

        r2 = tk.Frame(ctrl, bg="#fffdf9")
        r2.pack(fill="x", pady=(0, 5))

        tk.Label(
            r2, text=self._t("lbl_size"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 3))
        ttk.Combobox(
            r2,
            textvariable=self.size_var,
            values=[str(v) for v in SIZE_OPTIONS_MB],
            width=5,
            state="readonly",
        ).pack(side="left")
        tk.Label(
            r2, text="MB", bg="#fffdf9", fg="#64748b", font=("Consolas", 8)
        ).pack(side="left", padx=(2, 10))

        tk.Label(
            r2, text=self._t("lbl_block"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 3))
        ttk.Combobox(
            r2,
            textvariable=self.block_var,
            values=[str(v) for v in BLOCK_OPTIONS_KB],
            width=5,
            state="readonly",
        ).pack(side="left")
        tk.Label(
            r2, text="KB", bg="#fffdf9", fg="#64748b", font=("Consolas", 8)
        ).pack(side="left", padx=(2, 10))

        tk.Label(
            r2, text=self._t("lbl_passes"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 3))
        ttk.Combobox(
            r2,
            textvariable=self.passes_var,
            values=[str(v) for v in PASS_OPTIONS],
            width=3,
            state="readonly",
        ).pack(side="left", padx=(0, 10))

        tk.Label(
            r2, text=self._t("lbl_pattern"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 3))
        tk.Radiobutton(
            r2,
            text=self._t("pat_random"),
            variable=self.pattern_var,
            value="random",
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left")
        tk.Radiobutton(
            r2,
            text=self._t("pat_zeros"),
            variable=self.pattern_var,
            value="zeros",
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 10))

        tk.Checkbutton(
            r2,
            text=self._t("chk_direct"),
            variable=self.direct_io_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="right", padx=(6, 0))
        tk.Checkbutton(
            r2,
            text=self._t("chk_rand4k"),
            variable=self.rand4k_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="right")

        r3 = tk.Frame(ctrl, bg="#fffdf9")
        r3.pack(fill="x")
        self.prog_bar = ttk.Progressbar(
            r3, variable=self.progress_var, maximum=100.0, mode="determinate"
        )
        self.prog_bar.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(
            r3,
            textvariable=self.progress_text_var,
            bg="#fffdf9",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            width=46,
            anchor="e",
        ).pack(side="right")

        # Karty KPI (2 × 4)
        kpi_grid = tk.Frame(body, bg="#f5f1e8")
        kpi_grid.pack(fill="x", pady=(0, 6))
        self.kpi_vars: dict[str, tk.StringVar] = {}
        self.kpi_subs: dict[str, tk.StringVar] = {}
        kpi_defs = [
            (0, 0, "seq_w", self._t("card_seq_w"), "#1a4b8c"),
            (0, 1, "seq_r", self._t("card_seq_r"), "#2b5b44"),
            (0, 2, "r4k_w", self._t("card_r4k_w"), "#b45309"),
            (0, 3, "r4k_r", self._t("card_r4k_r"), "#0f766e"),
            (1, 0, "free", self._t("card_free"), "#334155"),
            (1, 1, "mode", self._t("card_mode"), "#4338ca"),
            (1, 2, "time", self._t("card_time"), "#6b21a8"),
            (1, 3, "hist", self._t("card_hist"), "#475569"),
        ]
        for row_i, col_i, key, lbl, color in kpi_defs:
            card = tk.Frame(
                kpi_grid,
                bg="#fffdf9",
                highlightbackground="#d6cfc2",
                highlightthickness=1,
                padx=10,
                pady=4,
            )
            card.grid(
                row=row_i,
                column=col_i,
                sticky="ew",
                padx=(0 if col_i == 0 else 6, 0),
                pady=(0 if row_i == 0 else 4, 0),
            )
            kpi_grid.columnconfigure(col_i, weight=1, uniform="kpi")
            tk.Label(
                card,
                text=lbl,
                bg="#fffdf9",
                fg="#64748b",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
            ).pack(fill="x")
            val_var = tk.StringVar(value="—")
            self.kpi_vars[key] = val_var
            tk.Label(
                card,
                textvariable=val_var,
                bg="#fffdf9",
                fg=color,
                font=("Consolas", 11, "bold"),
                anchor="w",
            ).pack(fill="x")
            sub_var = tk.StringVar(value="")
            self.kpi_subs[key] = sub_var
            tk.Label(
                card,
                textvariable=sub_var,
                bg="#fffdf9",
                fg="#64748b",
                font=("Consolas", 7),
                anchor="w",
            ).pack(fill="x")

        # Wykres Canvas (3 tryby)
        chart_card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        chart_card.pack(fill="x", pady=(0, 6))
        chart_hdr = tk.Frame(chart_card, bg="#fffdf9")
        chart_hdr.pack(fill="x", pady=(0, 3))

        self.chart_title_var = tk.StringVar(value=self._t("chart_compare"))
        tk.Label(
            chart_hdr,
            textvariable=self.chart_title_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")

        self.mode_buttons: dict[str, tk.Button] = {}
        for m_key, lbl_key in [
            ("iops", "mode_iops"),
            ("profile", "mode_profile"),
            ("compare", "mode_compare"),
        ]:
            active = m_key == self.chart_mode
            btn = tk.Button(
                chart_hdr,
                text=self._t(lbl_key),
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
                padx=8,
                command=lambda mk=m_key: self._set_chart_mode(mk),
            )
            btn.pack(side="right", padx=(4, 0))
            self.mode_buttons[m_key] = btn

        self.chart_canvas = tk.Canvas(
            chart_card,
            height=152,
            bg="#f8fafc",
            highlightthickness=1,
            highlightbackground="#e2e8f0",
        )
        self.chart_canvas.pack(fill="x")
        self.chart_canvas.bind("<Configure>", lambda _e: self._draw_chart())

        # Historia pomiarów (Treeview)
        hist_card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        hist_card.pack(fill="both", expand=True)

        hist_hdr = tk.Frame(hist_card, bg="#fffdf9")
        hist_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(
            hist_hdr,
            text=self._t("hist_title"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")
        tk.Button(
            hist_hdr,
            text=self._t("btn_clear_hist"),
            bg="#fef2f2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            padx=7,
            command=self._clear_history,
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            hist_hdr,
            text=self._t("btn_del_sel"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=7,
            command=self._delete_selected_entry,
        ).pack(side="right")

        tree_frame = tk.Frame(hist_card, bg="#fffdf9")
        tree_frame.pack(fill="both", expand=True)
        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = tk.Scrollbar(tree_frame, orient="horizontal")

        cols = (
            "date",
            "label",
            "dir",
            "size",
            "block",
            "mode",
            "seq_w",
            "seq_r",
            "r4k_w",
            "r4k_r",
            "dur",
        )
        self.tree = ttk.Treeview(
            tree_frame,
            columns=cols,
            show="headings",
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
        )
        y_scroll.config(command=self.tree.yview)
        x_scroll.config(command=self.tree.xview)

        for col, lbl_key, w, anchor, stretch in [
            ("date", "col_date", 128, "center", False),
            ("label", "col_label", 125, "w", False),
            ("dir", "col_dir", 160, "w", True),
            ("size", "col_size", 68, "e", False),
            ("block", "col_block", 68, "e", False),
            ("mode", "col_mode", 78, "center", False),
            ("seq_w", "col_seq_w", 92, "e", False),
            ("seq_r", "col_seq_r", 92, "e", False),
            ("r4k_w", "col_r4k_w", 96, "e", False),
            ("r4k_r", "col_r4k_r", 96, "e", False),
            ("dur", "col_dur", 64, "e", False),
        ]:
            self.tree.heading(
                col,
                text=self._t(lbl_key),
                command=lambda ck=col: self._sort_by(ck),
            )
            self.tree.column(col, width=w, anchor=anchor, stretch=stretch)

        self.tree.tag_configure("odd", background="#f8fafc")
        self.tree.tag_configure("even", background="#ffffff")
        self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(side="bottom", fill="x")
        self.tree.pack(side="left", fill="both", expand=True)

        self.detail_var = tk.StringVar(value=self._t("detail_empty"))
        tk.Label(
            hist_card,
            textvariable=self.detail_var,
            bg="#f8fafc",
            fg="#1e293b",
            font=("Consolas", 8),
            anchor="w",
            justify="left",
            padx=8,
            pady=4,
            highlightthickness=1,
            highlightbackground="#e2e8f0",
        ).pack(fill="x", pady=(4, 0))

    def _choose_dir(self) -> None:
        initial = self.dir_var.get().strip() or str(BASE_DIR)
        if not Path(initial).is_dir():
            initial = str(BASE_DIR)
        chosen = filedialog.askdirectory(parent=self.root, initialdir=initial)
        if chosen:
            self.dir_var.set(chosen)
            self.label_var.set(_default_label_for_dir(chosen))
            self._refresh_free_space_card()

    def _update_ready_status(self) -> None:
        state = self._t("ok_tag") if HISTORY_JSON_PATH.is_file() else self._t("miss_tag")
        self.status_var.set(
            self._t("status_ready").format(
                path="data/disk_speed_bench_history.json", state=state
            )
        )

    def _refresh_free_space_card(self) -> None:
        target = Path(self.dir_var.get().strip())
        if target.is_dir():
            try:
                usage = shutil.disk_usage(target)
                self.kpi_vars["free"].set(_fmt_bytes_gb(usage.free))
                self.kpi_subs["free"].set(
                    self._t("sub_free_fmt").format(tot=_fmt_bytes_gb(usage.total))
                )
                return
            except OSError:
                pass
        self.kpi_vars["free"].set("—")
        self.kpi_subs["free"].set("")

    def _refresh_cards(self) -> None:
        self._refresh_free_space_card()
        hist = self.store.get("history", [])
        self.kpi_vars["hist"].set(str(len(hist)))
        if self.store.get("updated"):
            self.kpi_subs["hist"].set(str(self.store["updated"]))
        else:
            self.kpi_subs["hist"].set(self._t("sub_hist_none"))

        last = self.store.get("last_result")
        if not isinstance(last, dict):
            for key in ("seq_w", "seq_r", "r4k_w", "r4k_r", "mode", "time"):
                self.kpi_vars[key].set("—")
                self.kpi_subs[key].set(self._t("sub_no_run"))
            return

        sw = last.get("seq_write_mb_s")
        sr = last.get("seq_read_mb_s")
        passes = int(last.get("passes", 1))
        blk_kb = int(last.get("block_kb", 1024))

        self.kpi_vars["seq_w"].set(_fmt_speed(sw))
        if passes > 1 and last.get("seq_write_min") is not None:
            self.kpi_subs["seq_w"].set(
                self._t("sub_minmax_fmt").format(
                    mn=last["seq_write_min"], mx=last["seq_write_max"]
                )
            )
        else:
            self.kpi_subs["seq_w"].set(
                self._t("sub_single_pass").format(n=passes, blk=blk_kb)
            )

        self.kpi_vars["seq_r"].set(_fmt_speed(sr))
        if passes > 1 and last.get("seq_read_min") is not None:
            self.kpi_subs["seq_r"].set(
                self._t("sub_minmax_fmt").format(
                    mn=last["seq_read_min"], mx=last["seq_read_max"]
                )
            )
        else:
            self.kpi_subs["seq_r"].set(
                self._t("sub_single_pass").format(n=passes, blk=blk_kb)
            )

        rw_mb = last.get("rand4k_write_mb_s")
        rr_mb = last.get("rand4k_read_mb_s")
        if rw_mb is not None:
            self.kpi_vars["r4k_w"].set(_fmt_speed(rw_mb))
            self.kpi_subs["r4k_w"].set(
                self._t("sub_iops_fmt").format(
                    iops=_fmt_iops(last.get("rand4k_write_iops")),
                    ops=last.get("rand4k_write_ops", 0),
                )
            )
        else:
            self.kpi_vars["r4k_w"].set("—")
            self.kpi_subs["r4k_w"].set(self._t("sub_4k_off"))

        if rr_mb is not None:
            self.kpi_vars["r4k_r"].set(_fmt_speed(rr_mb))
            self.kpi_subs["r4k_r"].set(
                self._t("sub_iops_fmt").format(
                    iops=_fmt_iops(last.get("rand4k_read_iops")),
                    ops=last.get("rand4k_read_ops", 0),
                )
            )
        else:
            self.kpi_vars["r4k_r"].set("—")
            self.kpi_subs["r4k_r"].set(self._t("sub_4k_off"))

        io_mode = str(last.get("io_mode") or "BUFFERED")
        self.kpi_vars["mode"].set(io_mode)
        sub_key = f"sub_mode_{io_mode}"
        self.kpi_subs["mode"].set(TEXTS[self.lang].get(sub_key, io_mode))

        self.kpi_vars["time"].set(f"{float(last.get('duration_sec', 0.0)):.2f} s")
        self.kpi_subs["time"].set(
            self._t("sub_time_done").format(ts=last.get("timestamp", "—"))
        )

    def _start_benchmark(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            return

        target_str = self.dir_var.get().strip()
        target = Path(target_str)
        if not target.is_dir():
            messagebox.showwarning("SAKS Beta", self._t("warn_bad_dir"), parent=self.root)
            return

        opts = self._current_options()
        total_bytes = opts["size_mb"] * 1024 * 1024
        try:
            usage = shutil.disk_usage(target)
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)
            return

        needed = total_bytes + FREE_SPACE_MARGIN_BYTES
        if usage.free < needed:
            messagebox.showwarning(
                "SAKS Beta",
                self._t("warn_low_space").format(
                    need=needed // (1024 * 1024),
                    free=usage.free // (1024 * 1024),
                ),
                parent=self.root,
            )
            return

        # Szybki test uprawnień do zapisu przed uruchomieniem wątku roboczego
        probe = target / f".saks_probe_{os.getpid()}_{secrets.token_hex(3)}.tmp"
        try:
            probe.write_bytes(b"")
            probe.unlink(missing_ok=True)
        except OSError:
            messagebox.showerror(
                "SAKS Beta",
                self._t("warn_perm").format(path=str(target)),
                parent=self.root,
            )
            return

        label = self.label_var.get().strip() or _default_label_for_dir(target_str)
        self.label_var.set(label)

        self._cancel_event.clear()
        self._work_queue = queue.Queue()
        self.progress_var.set(0.0)
        self.progress_text_var.set(self._t("phase_prep"))
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")

        self._worker = threading.Thread(
            target=self._bench_worker,
            args=(target, label, opts),
            daemon=True,
        )
        self._worker.start()
        self._schedule_poll()

    def _stop_benchmark(self) -> None:
        self._cancel_event.set()
        self.btn_stop.configure(state="disabled")

    def _bench_worker(self, target: Path, label: str, opts: dict) -> None:
        t_all_start = time.perf_counter()
        total_bytes = opts["size_mb"] * 1024 * 1024
        block_bytes = opts["block_kb"] * 1024
        passes = opts["passes"]
        use_random = opts["pattern"] == "random"
        do_rand4k = opts["random_4k"]
        want_direct = opts["direct_io"]
        is_windows = platform.system() == "Windows"
        is_macos = platform.system() == "Darwin"

        # Zapewniamy, że rozmiar pliku jest dokładną wielokrotnością rozmiaru bloku
        num_blocks = max(1, total_bytes // block_bytes)
        actual_bytes = num_blocks * block_bytes
        tmp_path = target / f".saks_disk_bench_{os.getpid()}_{secrets.token_hex(4)}.tmp"

        # Dane generujemy poza pomiarem czasu, aby testować dysk, nie CPU
        chunk_data = os.urandom(block_bytes) if use_random else (b"\x00" * block_bytes)
        r4k_data = os.urandom(RANDOM_BLOCK_SIZE) if use_random else (b"\x00" * RANDOM_BLOCK_SIZE)

        total_stages = (passes * 2) + (2 if do_rand4k else 0)
        stage_idx = 0

        def _push_progress(frac_in_stage: float, msg: str) -> None:
            pct = ((stage_idx + max(0.0, min(1.0, frac_in_stage))) / total_stages) * 100.0
            self._work_queue.put(("progress", pct, msg))

        def _run_seq_write() -> tuple[float, list[float], str]:
            samples: list[float] = []
            used_mode = "BUFFERED"
            t0 = time.perf_counter()
            if want_direct and is_windows:
                try:
                    with _WinDirectFile(str(tmp_path), "w", block_bytes) as wf:
                        wf.load_data(chunk_data)
                        t0 = time.perf_counter()
                        for bi in range(num_blocks):
                            if self._cancel_event.is_set():
                                break
                            tc0 = time.perf_counter()
                            wf.write_buffer(block_bytes)
                            tc_dt = max(time.perf_counter() - tc0, 1e-6)
                            samples.append((block_bytes / (1024 * 1024)) / tc_dt)
                            if bi == 0 or (bi + 1) % max(1, num_blocks // 40) == 0 or bi + 1 == num_blocks:
                                elapsed = max(time.perf_counter() - t0, 1e-6)
                                done_mb = ((bi + 1) * block_bytes) / (1024 * 1024)
                                _push_progress(
                                    (bi + 1) / num_blocks,
                                    self._t("phase_write").format(
                                        p=p_idx + 1,
                                        n=passes,
                                        spd=done_mb / elapsed,
                                        pct=((bi + 1) / num_blocks) * 100.0,
                                    ),
                                )
                        wf.flush()
                    return (
                        (actual_bytes / (1024 * 1024)) / max(time.perf_counter() - t0, 1e-6),
                        samples,
                        "DIRECT",
                    )
                except OSError:
                    samples.clear()

            with open(tmp_path, "wb", buffering=0) as f:
                if want_direct and is_macos:
                    if _macos_set_nocache(f.fileno()):
                        used_mode = "NOCACHE"
                t0 = time.perf_counter()
                for bi in range(num_blocks):
                    if self._cancel_event.is_set():
                        break
                    tc0 = time.perf_counter()
                    f.write(chunk_data)
                    tc_dt = max(time.perf_counter() - tc0, 1e-6)
                    samples.append((block_bytes / (1024 * 1024)) / tc_dt)
                    if bi == 0 or (bi + 1) % max(1, num_blocks // 40) == 0 or bi + 1 == num_blocks:
                        elapsed = max(time.perf_counter() - t0, 1e-6)
                        done_mb = ((bi + 1) * block_bytes) / (1024 * 1024)
                        _push_progress(
                            (bi + 1) / num_blocks,
                            self._t("phase_write").format(
                                p=p_idx + 1,
                                n=passes,
                                spd=done_mb / elapsed,
                                pct=((bi + 1) / num_blocks) * 100.0,
                            ),
                        )
                f.flush()
                os.fsync(f.fileno())
                if want_direct and not is_windows and not is_macos:
                    if _posix_drop_cache(f.fileno()):
                        used_mode = "FADVISE"
            return (
                (actual_bytes / (1024 * 1024)) / max(time.perf_counter() - t0, 1e-6),
                samples,
                used_mode,
            )

        def _run_seq_read() -> tuple[float, list[float], str]:
            samples: list[float] = []
            used_mode = "BUFFERED"
            if want_direct and is_windows:
                try:
                    with _WinDirectFile(str(tmp_path), "r", block_bytes) as rf:
                        t0 = time.perf_counter()
                        for bi in range(num_blocks):
                            if self._cancel_event.is_set():
                                break
                            tc0 = time.perf_counter()
                            got = rf.read_buffer(block_bytes)
                            if got == 0:
                                break
                            tc_dt = max(time.perf_counter() - tc0, 1e-6)
                            samples.append((got / (1024 * 1024)) / tc_dt)
                            if bi == 0 or (bi + 1) % max(1, num_blocks // 40) == 0 or bi + 1 == num_blocks:
                                elapsed = max(time.perf_counter() - t0, 1e-6)
                                done_mb = ((bi + 1) * block_bytes) / (1024 * 1024)
                                _push_progress(
                                    (bi + 1) / num_blocks,
                                    self._t("phase_read").format(
                                        p=p_idx + 1,
                                        n=passes,
                                        spd=done_mb / elapsed,
                                        pct=((bi + 1) / num_blocks) * 100.0,
                                    ),
                                )
                    return (
                        (actual_bytes / (1024 * 1024)) / max(time.perf_counter() - t0, 1e-6),
                        samples,
                        "DIRECT",
                    )
                except OSError:
                    samples.clear()

            read_buf = bytearray(block_bytes)
            mv = memoryview(read_buf)
            with open(tmp_path, "rb", buffering=0) as f:
                if want_direct:
                    if is_macos and _macos_set_nocache(f.fileno()):
                        used_mode = "NOCACHE"
                    elif not is_windows and not is_macos and _posix_drop_cache(f.fileno()):
                        used_mode = "FADVISE"
                t0 = time.perf_counter()
                for bi in range(num_blocks):
                    if self._cancel_event.is_set():
                        break
                    tc0 = time.perf_counter()
                    got = f.readinto(mv)
                    if not got:
                        break
                    tc_dt = max(time.perf_counter() - tc0, 1e-6)
                    samples.append((got / (1024 * 1024)) / tc_dt)
                    if bi == 0 or (bi + 1) % max(1, num_blocks // 40) == 0 or bi + 1 == num_blocks:
                        elapsed = max(time.perf_counter() - t0, 1e-6)
                        done_mb = ((bi + 1) * block_bytes) / (1024 * 1024)
                        _push_progress(
                            (bi + 1) / num_blocks,
                            self._t("phase_read").format(
                                p=p_idx + 1,
                                n=passes,
                                spd=done_mb / elapsed,
                                pct=((bi + 1) / num_blocks) * 100.0,
                            ),
                        )
            return (
                (actual_bytes / (1024 * 1024)) / max(time.perf_counter() - t0, 1e-6),
                samples,
                used_mode,
            )

        def _run_random_4k(is_write: bool) -> tuple[float, float, int]:
            total_slots = max(1, actual_bytes // RANDOM_BLOCK_SIZE)
            rng = random.SystemRandom()
            ops_done = 0
            t0 = time.perf_counter()

            def _loop_win() -> int:
                nonlocal ops_done, t0
                with _WinDirectFile(
                    str(tmp_path), "r+" if is_write else "r", RANDOM_BLOCK_SIZE, random_access=True
                ) as df:
                    if is_write:
                        df.load_data(r4k_data)
                    t0 = time.perf_counter()
                    while ops_done < RANDOM_MAX_OPS:
                        if self._cancel_event.is_set():
                            break
                        elapsed = time.perf_counter() - t0
                        if elapsed >= RANDOM_MAX_PHASE_SEC:
                            break
                        off = rng.randrange(0, total_slots) * RANDOM_BLOCK_SIZE
                        df.seek(off)
                        if is_write:
                            df.write_buffer(RANDOM_BLOCK_SIZE)
                        else:
                            df.read_buffer(RANDOM_BLOCK_SIZE)
                        ops_done += 1
                        if ops_done == 1 or ops_done % 16 == 0:
                            dt = max(time.perf_counter() - t0, 1e-6)
                            frac = max(ops_done / RANDOM_MAX_OPS, dt / RANDOM_MAX_PHASE_SEC)
                            key = "phase_r4k_w" if is_write else "phase_r4k_r"
                            _push_progress(
                                frac,
                                self._t(key).format(iops=ops_done / dt, ops=ops_done),
                            )
                    if is_write:
                        df.flush()
                return ops_done

            used_win = False
            if want_direct and is_windows:
                try:
                    _loop_win()
                    used_win = True
                except OSError:
                    ops_done = 0

            if not used_win:
                f_mode = "r+b" if is_write else "rb"
                buf4k = bytearray(RANDOM_BLOCK_SIZE)
                mv4k = memoryview(buf4k)
                with open(tmp_path, f_mode, buffering=0) as f:
                    if want_direct:
                        if is_macos:
                            _macos_set_nocache(f.fileno())
                        elif not is_windows:
                            _posix_drop_cache(f.fileno())
                    t0 = time.perf_counter()
                    while ops_done < RANDOM_MAX_OPS:
                        if self._cancel_event.is_set():
                            break
                        elapsed = time.perf_counter() - t0
                        if elapsed >= RANDOM_MAX_PHASE_SEC:
                            break
                        off = rng.randrange(0, total_slots) * RANDOM_BLOCK_SIZE
                        f.seek(off)
                        if is_write:
                            f.write(r4k_data)
                        else:
                            f.readinto(mv4k)
                        ops_done += 1
                        if ops_done == 1 or ops_done % 16 == 0:
                            dt = max(time.perf_counter() - t0, 1e-6)
                            frac = max(ops_done / RANDOM_MAX_OPS, dt / RANDOM_MAX_PHASE_SEC)
                            key = "phase_r4k_w" if is_write else "phase_r4k_r"
                            _push_progress(
                                frac,
                                self._t(key).format(iops=ops_done / dt, ops=ops_done),
                            )
                    if is_write:
                        f.flush()
                        os.fsync(f.fileno())

            total_dt = max(time.perf_counter() - t0, 1e-6)
            iops = ops_done / total_dt
            mb_s = (ops_done * RANDOM_BLOCK_SIZE) / (1024 * 1024) / total_dt
            return mb_s, iops, ops_done

        seq_writes: list[float] = []
        seq_reads: list[float] = []
        write_prof: list[float] = []
        read_prof: list[float] = []
        modes_seen: set[str] = set()
        r4k_w_mb: float | None = None
        r4k_w_iops: float | None = None
        r4k_w_ops = 0
        r4k_r_mb: float | None = None
        r4k_r_iops: float | None = None
        r4k_r_ops = 0

        try:
            for p_idx in range(passes):
                if self._cancel_event.is_set():
                    break
                sw, wp, wm = _run_seq_write()
                modes_seen.add(wm)
                if self._cancel_event.is_set():
                    break
                seq_writes.append(sw)
                if p_idx == 0:
                    write_prof = _downsample_profile(wp)
                stage_idx += 1

                sr, rp, rm = _run_seq_read()
                modes_seen.add(rm)
                if self._cancel_event.is_set():
                    break
                seq_reads.append(sr)
                if p_idx == 0:
                    read_prof = _downsample_profile(rp)
                stage_idx += 1

            if do_rand4k and not self._cancel_event.is_set():
                r4k_w_mb, r4k_w_iops, r4k_w_ops = _run_random_4k(is_write=True)
                stage_idx += 1
            if do_rand4k and not self._cancel_event.is_set():
                r4k_r_mb, r4k_r_iops, r4k_r_ops = _run_random_4k(is_write=False)
                stage_idx += 1

            if self._cancel_event.is_set():
                self._work_queue.put(("cancelled",))
                return

            if "DIRECT" in modes_seen and len(modes_seen) == 1:
                final_mode = "DIRECT"
            elif "NOCACHE" in modes_seen and "BUFFERED" not in modes_seen:
                final_mode = "NOCACHE"
            elif "FADVISE" in modes_seen and "BUFFERED" not in modes_seen:
                final_mode = "FADVISE"
            else:
                final_mode = "BUFFERED"

            avg_sw = sum(seq_writes) / len(seq_writes)
            avg_sr = sum(seq_reads) / len(seq_reads)
            result = {
                "timestamp": _now_str(),
                "label": label,
                "target_dir": str(target),
                "size_mb": actual_bytes // (1024 * 1024),
                "block_kb": opts["block_kb"],
                "passes": passes,
                "pattern": opts["pattern"],
                "io_mode": final_mode,
                "seq_write_mb_s": round(avg_sw, 2),
                "seq_write_min": round(min(seq_writes), 2),
                "seq_write_max": round(max(seq_writes), 2),
                "seq_read_mb_s": round(avg_sr, 2),
                "seq_read_min": round(min(seq_reads), 2),
                "seq_read_max": round(max(seq_reads), 2),
                "rand4k_write_mb_s": round(r4k_w_mb, 2) if r4k_w_mb is not None else None,
                "rand4k_write_iops": round(r4k_w_iops, 1) if r4k_w_iops is not None else None,
                "rand4k_write_ops": r4k_w_ops,
                "rand4k_read_mb_s": round(r4k_r_mb, 2) if r4k_r_mb is not None else None,
                "rand4k_read_iops": round(r4k_r_iops, 1) if r4k_r_iops is not None else None,
                "rand4k_read_ops": r4k_r_ops,
                "write_profile": write_prof,
                "read_profile": read_prof,
                "duration_sec": round(time.perf_counter() - t_all_start, 2),
            }
            self._work_queue.put(("done", result))
        except OSError as err:
            self._work_queue.put(("error", str(err)))
        finally:
            self._work_queue.put(("cleanup",))
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _schedule_poll(self) -> None:
        if self._closed:
            return
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except tk.TclError:
                pass
        try:
            self._poll_job = self.root.after(80, self._poll_queue)
        except tk.TclError:
            self._poll_job = None

    def _poll_queue(self) -> None:
        self._poll_job = None
        if self._closed:
            return
        finished = False
        try:
            while True:
                item = self._work_queue.get_nowait()
                ev = item[0]
                if ev == "progress":
                    _, pct, msg = item
                    self.progress_var.set(pct)
                    self.progress_text_var.set(msg)
                elif ev == "cleanup":
                    self.progress_text_var.set(self._t("phase_cleanup"))
                elif ev == "cancelled":
                    finished = True
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    self.progress_var.set(0.0)
                    self.progress_text_var.set(self._t("prog_idle"))
                    self.status_var.set(self._t("status_cancelled"))
                elif ev == "error":
                    finished = True
                    err_msg = item[1]
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    self.progress_var.set(0.0)
                    self.progress_text_var.set(self._t("prog_idle"))
                    self.status_var.set(self._t("status_err").format(err=err_msg))
                    messagebox.showerror("SAKS Beta", err_msg, parent=self.root)
                elif ev == "done":
                    finished = True
                    res = item[1]
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    self.progress_var.set(100.0)
                    self.progress_text_var.set(self._t("prog_idle"))

                    # Do historii zapisujemy lekki wpis bez pełnych profili próbek
                    entry = {
                        k: v
                        for k, v in res.items()
                        if k not in ("write_profile", "read_profile")
                    }
                    self.store["last_result"] = res
                    hist = [h for h in self.store.get("history", []) if isinstance(h, dict)]
                    hist.insert(0, entry)
                    self.store["history"] = hist[:MAX_HISTORY_ENTRIES]
                    self._persist_store("bench")

                    self._refresh_cards()
                    self._draw_chart()
                    self._populate_table()
                    self.status_var.set(
                        self._t("status_done").format(
                            sw=res["seq_write_mb_s"],
                            sr=res["seq_read_mb_s"],
                            mode=res["io_mode"],
                        )
                    )
        except queue.Empty:
            pass

        if not finished and self._worker is not None and self._worker.is_alive():
            self._schedule_poll()

    def _set_chart_mode(self, mode: str) -> None:
        self.chart_mode = mode
        for mk, btn in self.mode_buttons.items():
            active = mk == mode
            btn.configure(
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
            )
        self._draw_chart()

    def _draw_legend(self, c: tk.Canvas, w: int, c_write: str, c_read: str) -> None:
        lx = w - 16
        c.create_text(
            lx, 11, text=self._t("leg_read"), anchor="e", fill="#334155", font=("Consolas", 8)
        )
        c.create_rectangle(lx - 58, 7, lx - 48, 15, fill=c_read, outline="")
        c.create_text(
            lx - 68, 11, text=self._t("leg_write"), anchor="e", fill="#334155", font=("Consolas", 8)
        )
        c.create_rectangle(lx - 122, 7, lx - 112, 15, fill=c_write, outline="")

    def _draw_chart(self) -> None:
        c = self.chart_canvas
        c.delete("all")
        w = max(460, c.winfo_width())
        h = max(140, c.winfo_height())

        if self.chart_mode == "compare":
            self.chart_title_var.set(self._t("chart_compare"))
            self._draw_grouped_bars(
                c,
                w,
                h,
                key_w="seq_write_mb_s",
                key_r="seq_read_mb_s",
                c_write="#1a4b8c",
                c_read="#2b5b44",
                unit="MB/s",
                empty_key="no_chart_data",
            )
        elif self.chart_mode == "iops":
            self.chart_title_var.set(self._t("chart_iops"))
            self._draw_grouped_bars(
                c,
                w,
                h,
                key_w="rand4k_write_iops",
                key_r="rand4k_read_iops",
                c_write="#b45309",
                c_read="#0f766e",
                unit="IOPS",
                empty_key="no_iops_data",
            )
        else:
            self.chart_title_var.set(self._t("chart_profile"))
            self._draw_profile_chart(c, w, h)

    def _draw_grouped_bars(
        self,
        c: tk.Canvas,
        w: int,
        h: int,
        key_w: str,
        key_r: str,
        c_write: str,
        c_read: str,
        unit: str,
        empty_key: str,
    ) -> None:
        hist = [
            e
            for e in self.store.get("history", [])
            if isinstance(e, dict)
            and e.get(key_w) is not None
            and e.get(key_r) is not None
        ]
        # Ostatnie 8 pomiarów w kolejności od najstarszego (lewa) do najnowszego (prawa)
        subset = list(reversed(hist[:8]))
        if not subset:
            c.create_text(
                w / 2, h / 2, text=self._t(empty_key), fill="#64748b", font=("TkDefaultFont", 9)
            )
            return

        self._draw_legend(c, w, c_write, c_read)
        max_val = max(
            max(float(e.get(key_w) or 0.0), float(e.get(key_r) or 0.0)) for e in subset
        )
        max_val = max(max_val, 1.0)

        pad_l, pad_r, pad_t, pad_b = 58, 18, 24, 26
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        for frac in (0.0, 0.5, 1.0):
            yy = pad_t + plot_h - frac * plot_h
            c.create_line(
                pad_l, yy, w - pad_r, yy, fill="#cbd5e1" if frac > 0 else "#94a3b8",
                dash=(2, 2) if frac > 0 else (),
            )
            val_lbl = f"{max_val * frac:.0f}"
            c.create_text(
                pad_l - 6, yy, text=val_lbl, anchor="e", fill="#64748b", font=("Consolas", 7)
            )
        c.create_text(
            pad_l - 6, pad_t - 11, text=unit, anchor="e", fill="#64748b", font=("Consolas", 7)
        )
        c.create_line(pad_l, pad_t, pad_l, pad_t + plot_h, fill="#94a3b8")

        group_w = plot_w / max(1, len(subset))
        bar_w = max(8, min(32, group_w * 0.3))
        gap = max(2, min(6, bar_w * 0.2))

        for idx, entry in enumerate(subset):
            vw = float(entry.get(key_w) or 0.0)
            vr = float(entry.get(key_r) or 0.0)
            xc = pad_l + idx * group_w + group_w / 2
            bw_h = (vw / max_val) * plot_h
            br_h = (vr / max_val) * plot_h

            wx0 = xc - gap / 2 - bar_w
            wx1 = xc - gap / 2
            rx0 = xc + gap / 2
            rx1 = xc + gap / 2 + bar_w
            y_base = pad_t + plot_h

            if vw > 0:
                c.create_rectangle(wx0, y_base - bw_h, wx1, y_base, fill=c_write, outline="")
                c.create_text(
                    (wx0 + wx1) / 2,
                    y_base - bw_h - 6,
                    text=f"{vw:.0f}",
                    fill="#141e30",
                    font=("Consolas", 7, "bold"),
                )
            if vr > 0:
                c.create_rectangle(rx0, y_base - br_h, rx1, y_base, fill=c_read, outline="")
                c.create_text(
                    (rx0 + rx1) / 2,
                    y_base - br_h - 6,
                    text=f"{vr:.0f}",
                    fill="#141e30",
                    font=("Consolas", 7, "bold"),
                )

            lbl = str(entry.get("label") or "Disk")
            short = lbl if len(lbl) <= 13 else lbl[:12] + "…"
            c.create_text(xc, y_base + 11, text=short, fill="#334155", font=("Consolas", 7))

    def _draw_profile_chart(self, c: tk.Canvas, w: int, h: int) -> None:
        last = self.store.get("last_result")
        wp = last.get("write_profile", []) if isinstance(last, dict) else []
        rp = last.get("read_profile", []) if isinstance(last, dict) else []
        if not wp and not rp:
            c.create_text(
                w / 2, h / 2, text=self._t("no_chart_data"), fill="#64748b", font=("TkDefaultFont", 9)
            )
            return

        c_write, c_read = "#1a4b8c", "#2b5b44"
        self._draw_legend(c, w, c_write, c_read)
        max_val = max(max(wp, default=0.0), max(rp, default=0.0), 1.0)
        pad_l, pad_r, pad_t, pad_b = 58, 18, 24, 24
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        for frac in (0.0, 0.5, 1.0):
            yy = pad_t + plot_h - frac * plot_h
            c.create_line(
                pad_l, yy, w - pad_r, yy, fill="#cbd5e1" if frac > 0 else "#94a3b8",
                dash=(2, 2) if frac > 0 else (),
            )
            c.create_text(
                pad_l - 6, yy, text=f"{max_val * frac:.0f}", anchor="e",
                fill="#64748b", font=("Consolas", 7),
            )
        c.create_text(
            pad_l - 6, pad_t - 11, text="MB/s", anchor="e", fill="#64748b", font=("Consolas", 7)
        )
        c.create_line(pad_l, pad_t, pad_l, pad_t + plot_h, fill="#94a3b8")

        for pct_lbl, fx in [("0%", 0.0), ("25%", 0.25), ("50%", 0.5), ("75%", 0.75), ("100%", 1.0)]:
            c.create_text(
                pad_l + fx * plot_w,
                pad_t + plot_h + 11,
                text=pct_lbl,
                fill="#64748b",
                font=("Consolas", 7),
            )

        def _plot_series(vals: list[float], color: str) -> None:
            if not vals:
                return
            pts: list[float] = []
            denom = max(1, len(vals) - 1)
            for idx, v in enumerate(vals):
                px = pad_l + (idx / denom) * plot_w
                py = pad_t + plot_h - (v / max_val) * plot_h
                pts.extend([px, py])
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=2)
            for idx in range(0, len(pts), 2):
                px, py = pts[idx], pts[idx + 1]
                c.create_oval(px - 2, py - 2, px + 2, py + 2, fill=color, outline="")

        _plot_series(wp, c_write)
        _plot_series(rp, c_read)

    def _sort_by(self, col: str) -> None:
        if self.sort_col == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_col = col
            self.sort_reverse = col in ("date", "seq_w", "seq_r", "r4k_w", "r4k_r")
        self._populate_table()

    def _populate_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        hist = [h for h in self.store.get("history", []) if isinstance(h, dict)]

        key_map = {
            "date": lambda x: str(x.get("timestamp") or ""),
            "label": lambda x: str(x.get("label") or "").lower(),
            "dir": lambda x: str(x.get("target_dir") or "").lower(),
            "size": lambda x: int(x.get("size_mb") or 0),
            "block": lambda x: int(x.get("block_kb") or 0),
            "mode": lambda x: str(x.get("io_mode") or ""),
            "seq_w": lambda x: float(x.get("seq_write_mb_s") or 0.0),
            "seq_r": lambda x: float(x.get("seq_read_mb_s") or 0.0),
            "r4k_w": lambda x: float(x.get("rand4k_write_iops") or -1.0),
            "r4k_r": lambda x: float(x.get("rand4k_read_iops") or -1.0),
            "dur": lambda x: float(x.get("duration_sec") or 0.0),
        }
        hist.sort(key=key_map.get(self.sort_col, key_map["date"]), reverse=self.sort_reverse)
        self.visible_rows = hist

        for idx, entry in enumerate(hist):
            tag = "even" if idx % 2 == 0 else "odd"
            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    entry.get("timestamp", "—"),
                    entry.get("label", "—"),
                    entry.get("target_dir", "—"),
                    f"{entry.get('size_mb', 0)} MB",
                    f"{entry.get('block_kb', 0)} KB",
                    entry.get("io_mode", "—"),
                    f"{float(entry.get('seq_write_mb_s') or 0):.1f}",
                    f"{float(entry.get('seq_read_mb_s') or 0):.1f}",
                    _fmt_iops(entry.get("rand4k_write_iops")),
                    _fmt_iops(entry.get("rand4k_read_iops")),
                    f"{float(entry.get('duration_sec') or 0):.2f}",
                ),
                tags=(tag,),
            )

        if not hist:
            self.detail_var.set(self._t("detail_empty"))

    def _on_select_row(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        try:
            e = self.visible_rows[int(sel[0])]
        except (ValueError, IndexError):
            return
        pat_txt = self._t("pat_random") if e.get("pattern") == "random" else self._t("pat_zeros")
        self.detail_var.set(
            self._t("detail_fmt").format(
                label=e.get("label", "—"),
                date=e.get("timestamp", "—"),
                dir=e.get("target_dir", "—"),
                size=e.get("size_mb", 0),
                block=e.get("block_kb", 0),
                passes=e.get("passes", 1),
                pat=pat_txt,
                mode=e.get("io_mode", "—"),
                sw=_fmt_speed(e.get("seq_write_mb_s")),
                sw_min=f"{float(e.get('seq_write_min') or 0):.1f}",
                sw_max=f"{float(e.get('seq_write_max') or 0):.1f}",
                sr=_fmt_speed(e.get("seq_read_mb_s")),
                sr_min=f"{float(e.get('seq_read_min') or 0):.1f}",
                sr_max=f"{float(e.get('seq_read_max') or 0):.1f}",
                rw=_fmt_speed(e.get("rand4k_write_mb_s")),
                rwi=_fmt_iops(e.get("rand4k_write_iops")),
                rr=_fmt_speed(e.get("rand4k_read_mb_s")),
                rri=_fmt_iops(e.get("rand4k_read_iops")),
            )
        )

    def _delete_selected_entry(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        try:
            target_entry = self.visible_rows[int(sel[0])]
        except (ValueError, IndexError):
            return
        hist = self.store.get("history", [])
        if target_entry in hist:
            hist.remove(target_entry)
            self.store["history"] = hist
            self._persist_store("delete")
            self._refresh_cards()
            self._draw_chart()
            self._populate_table()
            self.detail_var.set(self._t("detail_empty"))

    def _clear_history(self) -> None:
        if not self.store.get("history"):
            return
        if not messagebox.askyesno("SAKS Beta", self._t("confirm_clear"), parent=self.root):
            return
        self.store["history"] = []
        self.store["last_result"] = None
        self._persist_store("clear")
        self._refresh_cards()
        self._draw_chart()
        self._populate_table()
        self.detail_var.set(self._t("detail_empty"))

    def _ensure_history(self) -> bool:
        if not self.store.get("history"):
            messagebox.showinfo("SAKS Beta", self._t("warn_no_data"), parent=self.root)
            return False
        return True

    def _export_txt(self) -> None:
        if not self._ensure_history():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".txt",
            initialfile="saks_disk_benchmark.txt",
            filetypes=[("Text", "*.txt"), ("All files", "*.*")],
        )
        if not chosen:
            return
        hist = self.store.get("history", [])
        lines = [
            "================================================================",
            f"  {self._t('rpt_title')}",
            f"  {self._t('rpt_generated')}: {_now_str()}",
            f"  {self._t('rpt_system')}: {platform.system()} {platform.release()}",
            f"  {self._t('rpt_entries')}: {len(hist)}",
            "================================================================",
            "",
        ]
        for idx, e in enumerate(hist, start=1):
            pat_txt = self._t("pat_random") if e.get("pattern") == "random" else self._t("pat_zeros")
            lines.extend(
                [
                    f"#{idx}  {e.get('label', '—')}  [{e.get('timestamp', '—')}]",
                    f"    {self._t('col_dir')}: {e.get('target_dir', '—')}",
                    (
                        f"    {self._t('col_size')}: {e.get('size_mb', 0)} MB | "
                        f"{self._t('col_block')}: {e.get('block_kb', 0)} KB | "
                        f"x{e.get('passes', 1)} | {pat_txt} | {e.get('io_mode', '—')}"
                    ),
                    (
                        f"    Seq W: {_fmt_speed(e.get('seq_write_mb_s'))} "
                        f"({e.get('seq_write_min', 0)}-{e.get('seq_write_max', 0)}) | "
                        f"Seq R: {_fmt_speed(e.get('seq_read_mb_s'))} "
                        f"({e.get('seq_read_min', 0)}-{e.get('seq_read_max', 0)})"
                    ),
                    (
                        f"    4K W: {_fmt_speed(e.get('rand4k_write_mb_s'))} "
                        f"({_fmt_iops(e.get('rand4k_write_iops'))} IOPS) | "
                        f"4K R: {_fmt_speed(e.get('rand4k_read_mb_s'))} "
                        f"({_fmt_iops(e.get('rand4k_read_iops'))} IOPS)"
                    ),
                    f"    {self._t('col_dur')}: {float(e.get('duration_sec') or 0):.2f} s",
                    "",
                ]
            )
        try:
            Path(chosen).write_text("\n".join(lines), encoding="utf-8")
            self._persist_store("export_txt")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_csv(self) -> None:
        if not self._ensure_history():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".csv",
            initialfile="saks_disk_benchmark.csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            with open(chosen, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(
                    [
                        "timestamp",
                        "label",
                        "target_dir",
                        "size_mb",
                        "block_kb",
                        "passes",
                        "pattern",
                        "io_mode",
                        "seq_write_mb_s",
                        "seq_read_mb_s",
                        "rand4k_write_mb_s",
                        "rand4k_write_iops",
                        "rand4k_read_mb_s",
                        "rand4k_read_iops",
                        "duration_sec",
                    ]
                )
                for e in self.store.get("history", []):
                    writer.writerow(
                        [
                            e.get("timestamp", ""),
                            e.get("label", ""),
                            e.get("target_dir", ""),
                            e.get("size_mb", ""),
                            e.get("block_kb", ""),
                            e.get("passes", ""),
                            e.get("pattern", ""),
                            e.get("io_mode", ""),
                            e.get("seq_write_mb_s", ""),
                            e.get("seq_read_mb_s", ""),
                            e.get("rand4k_write_mb_s", ""),
                            e.get("rand4k_write_iops", ""),
                            e.get("rand4k_read_mb_s", ""),
                            e.get("rand4k_read_iops", ""),
                            e.get("duration_sec", ""),
                        ]
                    )
            self._persist_store("export_csv")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_json(self) -> None:
        if not self._ensure_history():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".json",
            initialfile="saks_disk_benchmark.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            Path(chosen).write_text(
                json.dumps(self.store, indent=4, ensure_ascii=False), encoding="utf-8"
            )
            self._persist_store("export_json")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _open_json_viewer(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("json_win_title"))
        win.configure(bg="#f5f1e8")
        _fit_and_center(win, 700, 480)
        win.transient(self.root)

        frame = tk.Frame(win, bg="#f5f1e8", padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        y_scroll = tk.Scrollbar(frame, orient="vertical")
        txt = tk.Text(
            frame,
            wrap="none",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 9),
            yscrollcommand=y_scroll.set,
        )
        y_scroll.config(command=txt.yview)
        y_scroll.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)

        if HISTORY_JSON_PATH.is_file():
            try:
                content = HISTORY_JSON_PATH.read_text(encoding="utf-8")
            except OSError as err:
                content = str(err)
        else:
            content = self._t("json_empty")

        txt.insert("1.0", content)
        txt.configure(state="disabled")

        tk.Button(
            win,
            text=self._t("btn_close"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            command=win.destroy,
        ).pack(pady=(0, 8))

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self._refresh_cards()
        self._draw_chart()
        self._populate_table()
        self._update_ready_status()

    def _on_close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._cancel_event.set()
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except tk.TclError:
                pass
            self._poll_job = None
        if self._worker is not None and self._worker.is_alive():
            self._worker.join(timeout=2.0)
        self._persist_store("close")
        self.root.destroy()


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno(
            "SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen(  # nosec B603
                    [sys.executable, str(_login)], cwd=str(_login.parent)
                )
            else:
                messagebox.showerror(
                    "SAKS Beta", "Nie znaleziono login.py / Could not find login.py."
                )
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    DiskSpeedBenchApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()