#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog tools/): Analizator statystyk startu i logów
Utility Module (tools/): Startup Statistics and Log Analyzer (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import csv
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import subprocess  # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.parse import quote
import webbrowser

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"

AUTOSTART_LOG_PATH = BASE_DIR / "autostart_log.json"
SESSION_STATS_PATH = DATA_DIR / "login" / "session_stats.json"
SHUTDOWN_LOG_PATH = DATA_DIR / "login" / "shutdown_log.json"
SESSIONS_HISTORY_PATH = DATA_DIR / "login" / "sessions_history.json"

HISTORY_SCHEMA_VERSION = 3
MAX_SESSION_SEC = 24 * 3600
MAX_GAP_SEC = 30 * 86400
MAX_STORED_RECORDS = 500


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


def _read_json_safe(path: Path) -> dict | list | None:
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return None
        return json.loads(raw)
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


def _parse_dt(date_str: str | None, time_str: str | None) -> datetime | None:
    if not date_str or not time_str:
        return None
    try:
        return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _parse_iso_dt(ts: str | None) -> datetime | None:
    """Parsuje datę/czas z formatu ISO lub 'YYYY-MM-DD HH:MM:SS'."""
    if not ts:
        return None
    clean = str(ts).strip().replace("T", " ").split(".")[0]
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(clean, fmt)
        except ValueError:
            continue
    return None


def _format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    sec = max(0, int(round(seconds)))
    if sec < 60:
        return f"{sec} s"
    mins, rem_s = divmod(sec, 60)
    if mins < 60:
        return f"{mins} min {rem_s} s"
    hrs, rem_m = divmod(mins, 60)
    if hrs < 24:
        return f"{hrs} h {rem_m} min"
    days, rem_h = divmod(hrs, 24)
    return f"{days} d {rem_h} h {rem_m} min"


def _format_chart_value(val: float, use_hours: bool) -> str:
    if use_hours:
        return f"{val:.1f}"
    if 0 < val < 0.1:
        return "<0.1"
    if 0 < val < 1.0:
        return f"{val:.1f}"
    return str(int(round(val)))


def _fmt_dt(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt is not None else "—"


def _calc_stats(values: list[float]) -> dict:
    if not values:
        return {
            "count": 0,
            "total": None,
            "avg": None,
            "min": None,
            "max": None,
            "last": None,
        }
    return {
        "count": len(values),
        "total": sum(values),
        "avg": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
        "last": values[-1],
    }


def _load_v3_history() -> tuple[list[dict], list[dict]]:
    """Wczytuje wyłącznie historię w formacie v3 (stare pliki v1/v2 są ignorowane)."""
    raw = _read_json_safe(SESSIONS_HISTORY_PATH)
    if not isinstance(raw, dict) or raw.get("version") != HISTORY_SCHEMA_VERSION:
        return [], []
    sessions = [s for s in raw.get("sessions", []) if isinstance(s, dict)]
    gaps = [g for g in raw.get("offline_gaps", []) if isinstance(g, dict)]
    return sessions, gaps


def _merge_unique(existing: list[dict], new_items: list[dict], key_a: str, key_b: str) -> list[dict]:
    """Łączy rekordy bez duplikatów i sortuje chronologicznie."""
    seen: dict[tuple[str, str], dict] = {}
    for item in existing + new_items:
        a = str(item.get(key_a) or "").strip()
        b = str(item.get(key_b) or "").strip()
        if not a or not b:
            continue
        seen[(a, b)] = dict(item)
    merged = sorted(seen.values(), key=lambda x: (str(x.get(key_a, "")), str(x.get(key_b, ""))))
    return merged[-MAX_STORED_RECORDS:]


def collect_logs_summary() -> dict:
    """Wczytuje i analizuje autostart_log.json, session_stats.json oraz shutdown_log.json."""
    now_dt = datetime.now()

    autostart_raw = _read_json_safe(AUTOSTART_LOG_PATH)
    autostart_records: list[dict] = autostart_raw if isinstance(autostart_raw, list) else []

    session_raw = _read_json_safe(SESSION_STATS_PATH)
    session_stats: dict = session_raw if isinstance(session_raw, dict) else {}

    shutdown_raw = _read_json_safe(SHUTDOWN_LOG_PATH)
    shutdown_stats: dict = shutdown_raw if isinstance(shutdown_raw, dict) else {}
    shutdown_history: list[dict] = (
        shutdown_stats.get("history", [])
        if isinstance(shutdown_stats.get("history"), list)
        else []
    )

    boot_delays: list[float] = []
    daily_boots: dict[str, int] = {}
    hourly_boots: list[int] = [0] * 24
    os_counts: dict[str, int] = {}
    rows: list[dict] = []

    latest_start_dt: datetime | None = None
    latest_sd_dt: datetime | None = None

    for rec in autostart_records:
        if not isinstance(rec, dict):
            continue
        b_date = rec.get("boot_date")
        b_time = rec.get("boot_time")
        s_date = rec.get("session_date") or ""
        s_time = rec.get("session_time") or ""
        os_name = str(rec.get("os") or "?")

        os_counts[os_name] = os_counts.get(os_name, 0) + 1

        if s_date:
            daily_boots[s_date] = daily_boots.get(s_date, 0) + 1
        if s_time and ":" in s_time:
            try:
                hour_part, _, _ = s_time.partition(":")
                hr = int(hour_part)
                if 0 <= hr < 24:
                    hourly_boots[hr] += 1
            except ValueError:
                pass

        b_dt = _parse_dt(b_date, b_time)
        s_dt = _parse_dt(s_date, s_time)
        ev_dt = s_dt or b_dt
        if ev_dt is not None and ev_dt <= now_dt:
            if latest_start_dt is None or ev_dt > latest_start_dt:
                latest_start_dt = ev_dt

        delay_sec: float | None = None
        if b_dt and s_dt:
            diff = (s_dt - b_dt).total_seconds()
            if 0 <= diff <= 86400:
                delay_sec = diff
                boot_delays.append(diff)

        rows.append(
            {
                "kind": "autostart",
                "timestamp": f"{s_date} {s_time}".strip() or "—",
                "_dt": ev_dt,
                "boot": f"{b_date} {b_time}".strip() if (b_date and b_time) else "N/A",
                "os": os_name,
                "status": "boot_logged",
                "raw_details": "",
                "delay_sec": int(round(delay_sec)) if delay_sec is not None else None,
                "duration_sec": None,
                "pair_start": None,
                "pair_note": "none",
                "gap_sec": None,
            }
        )

    for ev in shutdown_history:
        if not isinstance(ev, dict):
            continue
        ts = str(ev.get("timestamp") or "—").replace("T", " ")
        mod = str(ev.get("module") or "SDC-1s")
        status = str(ev.get("status") or "?")
        os_name = str(ev.get("os") or "?")
        details = str(ev.get("details") or "")
        ev_dt = _parse_iso_dt(ts)
        if ev_dt is not None and ev_dt <= now_dt:
            if latest_sd_dt is None or ev_dt > latest_sd_dt:
                latest_sd_dt = ev_dt

        rows.append(
            {
                "kind": "shutdown",
                "timestamp": ts,
                "_dt": ev_dt,
                "boot": mod,
                "os": os_name,
                "status": status,
                "raw_details": details,
                "delay_sec": None,
                "duration_sec": None,
                "pair_start": None,
                "pair_note": "none",
                "gap_sec": None,
            }
        )

    # Chronologiczne parowanie: Start -> Wyłączenie (bez dublowania wierszy)
    chrono_rows = sorted(
        (r for r in rows if r["_dt"] is not None),
        key=lambda r: (r["_dt"], 0 if r["kind"] == "autostart" else 1),
    )

    paired_sessions_new: list[dict] = []
    offline_gaps_new: list[dict] = []
    unpaired_starts = 0
    unpaired_shutdowns = 0
    skipped_over_limit = 0

    pending_start: dict | None = None
    last_sd_for_gap: dict | None = None

    for r in chrono_rows:
        if r["kind"] == "autostart":
            if pending_start is not None:
                unpaired_starts += 1
            if last_sd_for_gap is not None:
                gap = (r["_dt"] - last_sd_for_gap["_dt"]).total_seconds()
                if 0 < gap <= MAX_GAP_SEC:
                    gap_int = int(round(gap))
                    r["gap_sec"] = gap_int
                    offline_gaps_new.append(
                        {
                            "shutdown_at": _fmt_dt(last_sd_for_gap["_dt"]),
                            "next_start_at": _fmt_dt(r["_dt"]),
                            "gap_sec": gap_int,
                        }
                    )
                last_sd_for_gap = None
            pending_start = r
        else:
            if pending_start is not None:
                dur = (r["_dt"] - pending_start["_dt"]).total_seconds()
                if 0 < dur <= MAX_SESSION_SEC:
                    dur_int = int(round(dur))
                    r["duration_sec"] = dur_int
                    r["pair_start"] = _fmt_dt(pending_start["_dt"])
                    r["pair_note"] = "paired"
                    os_lbl = r["os"] if r["os"] not in ("", "?") else pending_start["os"]
                    paired_sessions_new.append(
                        {
                            "start": _fmt_dt(pending_start["_dt"]),
                            "end": _fmt_dt(r["_dt"]),
                            "duration_sec": dur_int,
                            "os": os_lbl,
                            "module": r["boot"],
                        }
                    )
                elif dur > MAX_SESSION_SEC:
                    skipped_over_limit += 1
                    r["pair_note"] = "over_limit"
                else:
                    unpaired_shutdowns += 1
                    r["pair_note"] = "no_start"
                pending_start = None
            else:
                unpaired_shutdowns += 1
                r["pair_note"] = "no_start"
            last_sd_for_gap = r

    # Jeśli ostatni Start jest starszy niż 24 h i nie ma po nim wyłączenia, uznajemy go za niesparowany
    if pending_start is not None:
        if (now_dt - pending_start["_dt"]).total_seconds() > MAX_SESSION_SEC:
            unpaired_starts += 1

    saved_sessions, saved_gaps = _load_v3_history()
    sessions = _merge_unique(saved_sessions, paired_sessions_new, "start", "end")
    sessions = [
        s
        for s in sessions
        if isinstance(s.get("duration_sec"), (int, float))
        and 0 < s["duration_sec"] <= MAX_SESSION_SEC
    ]
    offline_gaps = _merge_unique(saved_gaps, offline_gaps_new, "shutdown_at", "next_start_at")
    offline_gaps = [
        g
        for g in offline_gaps
        if isinstance(g.get("gap_sec"), (int, float)) and 0 < g["gap_sec"] <= MAX_GAP_SEC
    ]

    session_durs = [float(s["duration_sec"]) for s in sessions]
    gap_durs = [float(g["gap_sec"]) for g in offline_gaps]

    sess_stats = _calc_stats(session_durs)
    gap_stats = _calc_stats(gap_durs)
    delay_stats = _calc_stats(boot_delays)

    # Stan bieżącej sesji (wyłącznie na podstawie ostatniego Startu z autostart_log.json)
    if latest_start_dt is None:
        cur_session_state = "none"
    elif latest_sd_dt is not None and latest_sd_dt >= latest_start_dt:
        cur_session_state = "closed"
    elif (now_dt - latest_start_dt).total_seconds() > MAX_SESSION_SEC:
        cur_session_state = "stale"
    else:
        cur_session_state = "active"

    # Sortowanie tabeli od najnowszych zdarzeń
    rows.sort(key=lambda r: r["timestamp"], reverse=True)

    today = now_dt.date()
    last_14_days: list[tuple[str, int]] = []
    for offset in range(13, -1, -1):
        d_str = (today - timedelta(days=offset)).strftime("%Y-%m-%d")
        last_14_days.append((d_str, daily_boots.get(d_str, 0)))

    last_session_obj = sessions[-1] if sessions else None
    last_gap_obj = offline_gaps[-1] if offline_gaps else None

    return {
        "autostart_count": len(autostart_records),
        "total_runs": int(session_stats.get("total_runs", 0)) if session_stats else 0,
        "last_start": str(session_stats.get("last_start") or "—").replace("T", " "),
        "total_shutdowns": (
            int(shutdown_stats.get("total_shutdowns", len(shutdown_history)))
            if shutdown_stats
            else 0
        ),
        "last_shutdown_raw": str(shutdown_stats.get("last_shutdown") or "—").replace("T", " "),
        "last_shutdown_dt": latest_sd_dt,
        "last_shutdown_str": _fmt_dt(latest_sd_dt),
        "latest_start_dt": latest_start_dt,
        "latest_start_str": _fmt_dt(latest_start_dt),
        "cur_session_state": cur_session_state,
        "unpaired_starts": unpaired_starts,
        "unpaired_shutdowns": unpaired_shutdowns,
        "skipped_over_limit": skipped_over_limit,
        "delay_count": delay_stats["count"],
        "avg_delay_sec": delay_stats["avg"],
        "avg_delay": _format_duration(delay_stats["avg"]),
        "min_delay": _format_duration(delay_stats["min"]),
        "max_delay": _format_duration(delay_stats["max"]),
        "sessions": sessions,
        "sess_count": sess_stats["count"],
        "sess_total_sec": sess_stats["total"],
        "sess_total": _format_duration(sess_stats["total"]),
        "sess_avg_sec": sess_stats["avg"],
        "sess_avg": _format_duration(sess_stats["avg"]),
        "sess_min_sec": sess_stats["min"],
        "sess_min": _format_duration(sess_stats["min"]),
        "sess_max_sec": sess_stats["max"],
        "sess_max": _format_duration(sess_stats["max"]),
        "sess_last": _format_duration(sess_stats["last"]),
        "last_session_obj": last_session_obj,
        "offline_gaps": offline_gaps,
        "gap_count": gap_stats["count"],
        "gap_avg_sec": gap_stats["avg"],
        "gap_avg": _format_duration(gap_stats["avg"]),
        "gap_min": _format_duration(gap_stats["min"]),
        "gap_max": _format_duration(gap_stats["max"]),
        "gap_last": _format_duration(gap_stats["last"]),
        "last_gap_obj": last_gap_obj,
        "last_14_days": last_14_days,
        "hourly_boots": hourly_boots,
        "os_counts": os_counts,
        "rows": rows,
        "files_present": {
            "autostart": AUTOSTART_LOG_PATH.is_file(),
            "session": SESSION_STATS_PATH.is_file(),
            "shutdown": SHUTDOWN_LOG_PATH.is_file(),
            "history": SESSIONS_HISTORY_PATH.is_file(),
        },
    }


def _persist_history(summary: dict) -> bool:
    """Zapisuje sparowane sesje, przerwy między sesjami oraz podsumowanie do JSON (v3)."""
    now_dt = datetime.now()
    last_sd_dt = summary.get("last_shutdown_dt")
    since_sd_sec: int | None = None
    if last_sd_dt is not None and now_dt >= last_sd_dt:
        since_sd_sec = int(round((now_dt - last_sd_dt).total_seconds()))

    def _opt_int(val: float | None) -> int | None:
        return int(round(val)) if val is not None else None

    payload = {
        "version": HISTORY_SCHEMA_VERSION,
        "updated": _fmt_dt(now_dt),
        "max_session_limit_sec": MAX_SESSION_SEC,
        "last_shutdown": _fmt_dt(last_sd_dt) if last_sd_dt is not None else None,
        "since_last_shutdown_sec": since_sd_sec,
        "stats": {
            "paired_sessions_count": summary["sess_count"],
            "unpaired_starts_count": summary["unpaired_starts"],
            "unpaired_shutdowns_count": summary["unpaired_shutdowns"],
            "skipped_over_24h_count": summary["skipped_over_limit"],
            "total_session_sec": _opt_int(summary["sess_total_sec"]) or 0,
            "avg_session_sec": _opt_int(summary["sess_avg_sec"]),
            "min_session_sec": _opt_int(summary["sess_min_sec"]),
            "max_session_sec": _opt_int(summary["sess_max_sec"]),
            "offline_gaps_count": summary["gap_count"],
            "avg_offline_gap_sec": _opt_int(summary["gap_avg_sec"]),
            "avg_boot_delay_sec": _opt_int(summary["avg_delay_sec"]),
        },
        "sessions": summary.get("sessions", []),
        "offline_gaps": summary.get("offline_gaps", []),
    }
    return _write_json_atomic(SESSIONS_HISTORY_PATH, payload)


TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Analizator statystyk startu i logów",
        "banner_title": "ANALIZATOR STATYSTYK STARTU I LOGÓW",
        "banner_sub": "Czas sesji (Start → Wyłączenie SDC), średnia, przerwy między sesjami i opóźnienie startu",
        "card_boots": "Starty (autostart)",
        "card_runs": "Uruchomienia panelu",
        "card_shutdowns": "Wyłączenia (SDC)",
        "card_delay": "Śr. czas startu",
        "card_cur_session": "Bieżąca sesja",
        "card_last_session": "Ostatnia sesja",
        "card_avg_session": "Śr. czas sesji",
        "card_since_sd": "Od ost. wyłączenia",
        "sub_boots": "autostart_log.json",
        "sub_runs": "session_stats.json",
        "sub_shutdowns": "shutdown_log.json",
        "sub_delay_fmt": "min/max: {min_d} / {max_d}",
        "sub_cur_from": "od: {ts}",
        "sub_cur_closed": "ost. zdarzenie to wyłączenie",
        "sub_cur_stale": "brak logu wył. (>24 h)",
        "sub_cur_none": "brak logów startu",
        "sub_last_none": "brak sparowanych sesji",
        "sub_avg_fmt": "z {n} par (suma: {tot})",
        "sub_avg_none": "brak sparowanych sesji",
        "sub_since_fmt": "ost.: {ts}",
        "sub_since_none": "brak logów wyłączenia",
        "meta_fmt": (
            "Sesja min / max: {min_s} / {max_s}  |  "
            "Ost. przerwa (wył. → start): {last_gap}  |  "
            "Śr. przerwa ({gap_n}): {avg_gap}  |  "
            "Niesparowane: {unp_s} startów, {unp_d} wył., {skip_24} (>24 h)"
        ),
        "chart_14d": "Aktywność startów — ostatnie 14 dni",
        "chart_24h": "Rozkład godzinowy startów (0–23h)",
        "chart_sessions": "Czas ostatnich 14 sparowanych sesji ({unit})",
        "mode_14d": "14 dni",
        "mode_24h": "Godziny",
        "mode_sessions": "Sesje",
        "unit_min": "min",
        "unit_h": "h",
        "filter_all": "Wszystkie",
        "filter_boot": "Starty",
        "filter_sd": "Wyłączenia",
        "filter_paired": "Sesje (pary)",
        "col_kind": "Typ",
        "col_ts": "Data i czas zdarzenia",
        "col_boot": "Start OS / Moduł",
        "col_detail": "Wynik / Czas sesji / Status",
        "col_os": "System",
        "csv_status": "Status kodu",
        "csv_dur_sec": "Czas (s)",
        "csv_pair_start": "Start pary",
        "csv_gap_sec": "Przerwa od wył. (s)",
        "kind_boot": "Start",
        "kind_sd": "Wyłączenie",
        "detail_delay": "Ładowanie: {val}",
        "detail_session": "Sesja: {val}",
        "detail_unpaired_sd": "brak wcześniejszego startu",
        "detail_over_limit": "pominięto (>24 h bez pary)",
        "btn_refresh": "Odśwież dane",
        "btn_export_csv": "Eksportuj CSV",
        "btn_export_txt": "Eksportuj raport TXT",
        "btn_email": "Wyślij e-mail",
        "btn_lang": "EN",
        "btn_close": "Zamknij",
        "no_data": "Brak danych do wyświetlenia w wybranym widoku.",
        "export_ok": "Zapisano plik: {name}",
        "email_opened": "Otwarto klienta poczty z raportem.",
        "email_truncated": "Raport jest długi — skopiowano pełną treść do schowka i otwarto klienta poczty (wklej Ctrl+V).",
        "email_err": "Nie udało się otworzyć klienta poczty.",
        "files_status": "Źródła: autostart ({a}) | session_stats ({s}) | shutdown ({d}) | sessions_history ({h})",
        "ok_tag": "OK",
        "miss_tag": "BRAK",
        "rpt_generated": "Wygenerowano",
        "rpt_sources": "Źródła",
        "rpt_method": "Metoda: sesja = Start (autostart_log.json) → Wyłączenie (shutdown_log.json, maks. 24 h)",
        "rpt_kpi": "PODSUMOWANIE OGÓLNE",
        "rpt_sessions": "CZAS SESJI (PAROWANIE START → WYŁĄCZENIE)",
        "rpt_gaps": "PRZERWY MIĘDZY SESJAMI (WYŁĄCZENIE → KOLEJNY START)",
        "rpt_delay": "CZAS ŁADOWANIA (START OS → AUTOSTART SAKS)",
        "rpt_os": "ROZKŁAD SYSTEMÓW OPERACYJNYCH",
        "rpt_14d": "AKTYWNOŚĆ — OSTATNIE 14 DNI",
        "rpt_24h": "ROZKŁAD GODZINOWY STARTÓW (00–23h)",
        "rpt_sess_list": "LISTA SPAROWANYCH SESJI",
        "rpt_gap_list": "LISTA PRZERW MIĘDZY SESJAMI",
        "rpt_events": "PEŁNA HISTORIA ZDARZEŃ",
        "rpt_last_start": "Ostatnie uruchomienie panelu",
        "rpt_last_sd": "Ostatnie wyłączenie (SDC)",
        "rpt_unpaired_starts": "Niesparowane starty (brak wył. w SDC)",
        "rpt_unpaired_sd": "Wyłączenia bez wcześniejszego startu",
        "rpt_skipped_24h": "Pary pominięte (różnica >24 h)",
        "rpt_cur_session": "Bieżąca sesja (do teraz)",
        "rpt_paired_count": "Liczba sparowanych sesji",
        "rpt_total_session": "Łączny czas wszystkich sesji",
        "rpt_avg_session": "Średni czas sesji",
        "rpt_last_session": "Ostatnia sesja",
        "rpt_minmax_session": "Najkrótsza / najdłuższa sesja",
        "rpt_since_sd": "Czas od ostatniego wyłączenia (do teraz)",
        "rpt_gap_count": "Liczba zapisanych przerw",
        "rpt_last_gap": "Ostatnia przerwa (wył. → start)",
        "rpt_avg_gap": "Średnia przerwa między sesjami",
        "rpt_minmax_gap": "Najkrótsza / najdłuższa przerwa",
        "rpt_delay_count": "Liczba pomiarów czasu startu",
        "rpt_delay_avg": "Średni czas startu (OS → SAKS)",
        "rpt_delay_minmax": "Najkrótszy / najdłuższy czas startu",
        "email_trunc_hint": "\n\n[...raport skrócony — pełną treść skopiowano do schowka, wklej Ctrl+V]",
    },
    "en": {
        "win_title": "SAKS Beta — Startup & Log Statistics Analyzer",
        "banner_title": "STARTUP & LOG STATISTICS ANALYZER",
        "banner_sub": "Session time (Start → SDC Shutdown), average, offline gaps & boot load delay",
        "card_boots": "Boots (autostart)",
        "card_runs": "Panel launches",
        "card_shutdowns": "Shutdowns (SDC)",
        "card_delay": "Avg. load delay",
        "card_cur_session": "Current session",
        "card_last_session": "Last session",
        "card_avg_session": "Avg. session time",
        "card_since_sd": "Since last shutdown",
        "sub_boots": "autostart_log.json",
        "sub_runs": "session_stats.json",
        "sub_shutdowns": "shutdown_log.json",
        "sub_delay_fmt": "min/max: {min_d} / {max_d}",
        "sub_cur_from": "since: {ts}",
        "sub_cur_closed": "last event is a shutdown",
        "sub_cur_stale": "no shutdown log (>24 h)",
        "sub_cur_none": "no start logs",
        "sub_last_none": "no paired sessions",
        "sub_avg_fmt": "from {n} pairs (sum: {tot})",
        "sub_avg_none": "no paired sessions",
        "sub_since_fmt": "last: {ts}",
        "sub_since_none": "no shutdown logs",
        "meta_fmt": (
            "Session min / max: {min_s} / {max_s}  |  "
            "Last gap (off → start): {last_gap}  |  "
            "Avg. gap ({gap_n}): {avg_gap}  |  "
            "Unpaired: {unp_s} starts, {unp_d} shutdowns, {skip_24} (>24 h)"
        ),
        "chart_14d": "Startup activity — last 14 days",
        "chart_24h": "Hourly boot distribution (0–23h)",
        "chart_sessions": "Last 14 paired sessions duration ({unit})",
        "mode_14d": "14 days",
        "mode_24h": "Hourly",
        "mode_sessions": "Sessions",
        "unit_min": "min",
        "unit_h": "h",
        "filter_all": "All",
        "filter_boot": "Starts",
        "filter_sd": "Shutdowns",
        "filter_paired": "Sessions (pairs)",
        "col_kind": "Type",
        "col_ts": "Event timestamp",
        "col_boot": "OS Boot / Module",
        "col_detail": "Result / Session time / Status",
        "col_os": "OS",
        "csv_status": "Status code",
        "csv_dur_sec": "Duration (s)",
        "csv_pair_start": "Pair start",
        "csv_gap_sec": "Gap since off (s)",
        "kind_boot": "Start",
        "kind_sd": "Shutdown",
        "detail_delay": "Load: {val}",
        "detail_session": "Session: {val}",
        "detail_unpaired_sd": "no preceding start",
        "detail_over_limit": "skipped (>24 h gap)",
        "btn_refresh": "Refresh",
        "btn_export_csv": "Export CSV",
        "btn_export_txt": "Export TXT Report",
        "btn_email": "Send Email",
        "btn_lang": "PL",
        "btn_close": "Close",
        "no_data": "No data to display in the selected view.",
        "export_ok": "Saved file: {name}",
        "email_opened": "Opened default email client with the report.",
        "email_truncated": "Report is long — full text copied to clipboard and email client opened (paste with Ctrl+V).",
        "email_err": "Failed to open email client.",
        "files_status": "Sources: autostart ({a}) | session_stats ({s}) | shutdown ({d}) | sessions_history ({h})",
        "ok_tag": "OK",
        "miss_tag": "MISSING",
        "rpt_generated": "Generated",
        "rpt_sources": "Sources",
        "rpt_method": "Method: session = Start (autostart_log.json) → Shutdown (shutdown_log.json, max 24 h)",
        "rpt_kpi": "GENERAL SUMMARY",
        "rpt_sessions": "SESSION TIME (START → SHUTDOWN PAIRING)",
        "rpt_gaps": "GAPS BETWEEN SESSIONS (SHUTDOWN → NEXT START)",
        "rpt_delay": "LOAD DELAY (OS BOOT → SAKS AUTOSTART)",
        "rpt_os": "OPERATING SYSTEMS BREAKDOWN",
        "rpt_14d": "ACTIVITY — LAST 14 DAYS",
        "rpt_24h": "HOURLY BOOT DISTRIBUTION (00–23h)",
        "rpt_sess_list": "PAIRED SESSIONS LIST",
        "rpt_gap_list": "OFFLINE GAPS LIST",
        "rpt_events": "FULL EVENT HISTORY",
        "rpt_last_start": "Last panel launch",
        "rpt_last_sd": "Last shutdown (SDC)",
        "rpt_unpaired_starts": "Unpaired starts (no SDC shutdown)",
        "rpt_unpaired_sd": "Shutdowns without preceding start",
        "rpt_skipped_24h": "Skipped pairs (gap >24 h)",
        "rpt_cur_session": "Current session (so far)",
        "rpt_paired_count": "Paired sessions count",
        "rpt_total_session": "Total session time",
        "rpt_avg_session": "Average session time",
        "rpt_last_session": "Last session",
        "rpt_minmax_session": "Shortest / longest session",
        "rpt_since_sd": "Time since last shutdown (now)",
        "rpt_gap_count": "Recorded gaps count",
        "rpt_last_gap": "Last gap (off → start)",
        "rpt_avg_gap": "Average gap between sessions",
        "rpt_minmax_gap": "Shortest / longest gap",
        "rpt_delay_count": "Load delay samples count",
        "rpt_delay_avg": "Avg. load delay (OS → SAKS)",
        "rpt_delay_minmax": "Shortest / longest load delay",
        "email_trunc_hint": "\n\n[...truncated — full report copied to clipboard, paste with Ctrl+V]",
    },
}


class AutostartStatsApp:
    """Okno analizatora statystyk startu i logów SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.chart_mode = "14d"
        self.filter_mode = "all"
        self.summary: dict = {}
        self._tick_job: str | None = None
        self._closed = False

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(900, 640)
        _fit_and_center(self.root, 1020, 740)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self.refresh_data()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _cancel_tick(self) -> None:
        if self._tick_job is not None:
            try:
                self.root.after_cancel(self._tick_job)
            except tk.TclError:
                pass
            self._tick_job = None

    def _schedule_tick(self) -> None:
        if self._closed:
            return
        self._cancel_tick()
        try:
            self._tick_job = self.root.after(1000, self._tick_live)
        except tk.TclError:
            self._tick_job = None

    def _tick_live(self) -> None:
        self._tick_job = None
        if self._closed or not self.summary:
            return
        self._update_live_cards()
        self._schedule_tick()

    def _update_live_cards(self) -> None:
        now_dt = datetime.now()
        s = self.summary
        if s.get("cur_session_state") == "active" and s.get("latest_start_dt") is not None:
            elapsed = (now_dt - s["latest_start_dt"]).total_seconds()
            if elapsed > MAX_SESSION_SEC:
                self.kpi_vars["cur_session"].set(">24 h")
                self.kpi_subs["cur_session"].set(self._t("sub_cur_stale"))
            else:
                self.kpi_vars["cur_session"].set(_format_duration(elapsed))
                self.kpi_subs["cur_session"].set(
                    self._t("sub_cur_from").format(ts=s["latest_start_str"])
                )
        elif s.get("cur_session_state") == "closed":
            self.kpi_vars["cur_session"].set("—")
            self.kpi_subs["cur_session"].set(self._t("sub_cur_closed"))
        elif s.get("cur_session_state") == "stale":
            self.kpi_vars["cur_session"].set("—")
            self.kpi_subs["cur_session"].set(self._t("sub_cur_stale"))
        else:
            self.kpi_vars["cur_session"].set("—")
            self.kpi_subs["cur_session"].set(self._t("sub_cur_none"))

        last_sd_dt = s.get("last_shutdown_dt")
        if last_sd_dt is not None and now_dt >= last_sd_dt:
            self.kpi_vars["since_sd"].set(_format_duration((now_dt - last_sd_dt).total_seconds()))
        else:
            self.kpi_vars["since_sd"].set("—")

    def _on_close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._cancel_tick()
        if self.summary:
            _persist_history(self.summary)
        self.root.destroy()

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
            text=self._t("btn_email"),
            bg="#fef3c7",
            fg="#92400e",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._send_email_report,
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
            text=self._t("btn_refresh"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            command=self.refresh_data,
        ).pack(side="right", padx=4)

        self.status_var = tk.StringVar(value="")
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

        kpi_grid = tk.Frame(body, bg="#f5f1e8")
        kpi_grid.pack(fill="x", pady=(0, 6))

        self.kpi_vars: dict[str, tk.StringVar] = {}
        self.kpi_subs: dict[str, tk.StringVar] = {}
        kpi_defs = [
            (0, 0, "boots", self._t("card_boots"), "#1a4b8c"),
            (0, 1, "runs", self._t("card_runs"), "#2b5b44"),
            (0, 2, "shutdowns", self._t("card_shutdowns"), "#991b1b"),
            (0, 3, "delay", self._t("card_delay"), "#334155"),
            (1, 0, "cur_session", self._t("card_cur_session"), "#0f766e"),
            (1, 1, "last_session", self._t("card_last_session"), "#4338ca"),
            (1, 2, "avg_session", self._t("card_avg_session"), "#6b21a8"),
            (1, 3, "since_sd", self._t("card_since_sd"), "#b45309"),
        ]
        for row_i, col_i, key, lbl, color in kpi_defs:
            card = tk.Frame(
                kpi_grid,
                bg="#fffdf9",
                highlightbackground="#d6cfc2",
                highlightthickness=1,
                padx=10,
                pady=5,
            )
            card.grid(
                row=row_i,
                column=col_i,
                sticky="ew",
                padx=(0 if col_i == 0 else 6, 0),
                pady=(0 if row_i == 0 else 5, 0),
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
                font=("Consolas", 12, "bold"),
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

        self.meta_var = tk.StringVar(value="")
        self.meta_lbl = tk.Label(
            body,
            textvariable=self.meta_var,
            bg="#fffdf9",
            fg="#334155",
            font=("Consolas", 8),
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=4,
            anchor="w",
            justify="left",
        )
        self.meta_lbl.pack(fill="x", pady=(0, 8))
        self.meta_lbl.bind(
            "<Configure>",
            lambda e: self.meta_lbl.configure(wraplength=max(400, e.width - 24)),
        )

        chart_card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        chart_card.pack(fill="x", pady=(0, 8))

        chart_hdr = tk.Frame(chart_card, bg="#fffdf9")
        chart_hdr.pack(fill="x", pady=(0, 4))

        self.chart_title_var = tk.StringVar(value=self._t("chart_14d"))
        tk.Label(
            chart_hdr,
            textvariable=self.chart_title_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")

        # Pakowane od prawej do lewej, aby wyświetlić: [14 dni] [Godziny] [Sesje]
        self.btn_mode_sessions = tk.Button(
            chart_hdr,
            text=self._t("mode_sessions"),
            bg="#1a4b8c" if self.chart_mode == "sessions" else "#e7e0d2",
            fg="#ffffff" if self.chart_mode == "sessions" else "#141e30",
            font=("TkDefaultFont", 8, "bold" if self.chart_mode == "sessions" else "normal"),
            padx=8,
            command=lambda: self._set_chart_mode("sessions"),
        )
        self.btn_mode_sessions.pack(side="right", padx=(4, 0))

        self.btn_mode_24h = tk.Button(
            chart_hdr,
            text=self._t("mode_24h"),
            bg="#1a4b8c" if self.chart_mode == "24h" else "#e7e0d2",
            fg="#ffffff" if self.chart_mode == "24h" else "#141e30",
            font=("TkDefaultFont", 8, "bold" if self.chart_mode == "24h" else "normal"),
            padx=8,
            command=lambda: self._set_chart_mode("24h"),
        )
        self.btn_mode_24h.pack(side="right", padx=(4, 0))

        self.btn_mode_14d = tk.Button(
            chart_hdr,
            text=self._t("mode_14d"),
            bg="#1a4b8c" if self.chart_mode == "14d" else "#e7e0d2",
            fg="#ffffff" if self.chart_mode == "14d" else "#141e30",
            font=("TkDefaultFont", 8, "bold" if self.chart_mode == "14d" else "normal"),
            padx=8,
            command=lambda: self._set_chart_mode("14d"),
        )
        self.btn_mode_14d.pack(side="right")

        self.chart_canvas = tk.Canvas(
            chart_card,
            height=138,
            bg="#f8fafc",
            highlightthickness=1,
            highlightbackground="#e2e8f0",
        )
        self.chart_canvas.pack(fill="x")
        self.chart_canvas.bind("<Configure>", lambda _e: self._draw_chart())

        table_card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        table_card.pack(fill="both", expand=True)

        filter_row = tk.Frame(table_card, bg="#fffdf9")
        filter_row.pack(fill="x", pady=(0, 4))

        self.filter_buttons: dict[str, tk.Button] = {}
        for f_key, lbl_key in [
            ("all", "filter_all"),
            ("autostart", "filter_boot"),
            ("shutdown", "filter_sd"),
            ("paired", "filter_paired"),
        ]:
            btn = tk.Button(
                filter_row,
                text=self._t(lbl_key),
                bg="#1a4b8c" if f_key == self.filter_mode else "#e7e0d2",
                fg="#ffffff" if f_key == self.filter_mode else "#141e30",
                font=("TkDefaultFont", 8, "bold" if f_key == self.filter_mode else "normal"),
                padx=8,
                command=lambda fk=f_key: self._set_filter_mode(fk),
            )
            btn.pack(side="left", padx=(0, 4))
            self.filter_buttons[f_key] = btn

        tree_frame = tk.Frame(table_card, bg="#fffdf9")
        tree_frame.pack(fill="both", expand=True)

        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        self.tree = ttk.Treeview(
            tree_frame,
            columns=("kind", "ts", "boot", "detail", "os"),
            show="headings",
            yscrollcommand=y_scroll.set,
        )
        y_scroll.config(command=self.tree.yview)

        for col, lbl_key, w, stretch in [
            ("kind", "col_kind", 95, False),
            ("ts", "col_ts", 155, False),
            ("boot", "col_boot", 155, False),
            ("detail", "col_detail", 270, True),
            ("os", "col_os", 140, False),
        ]:
            self.tree.heading(col, text=self._t(lbl_key))
            self.tree.column(col, width=w, anchor="w", stretch=stretch)

        self.tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")

    def _format_row_detail(self, r: dict) -> str:
        if r["kind"] == "autostart":
            if r["delay_sec"] is not None:
                return self._t("detail_delay").format(val=_format_duration(r["delay_sec"]))
            return "—"

        base = r["raw_details"] or r["status"]
        note = r["pair_note"]
        if note == "paired" and r["duration_sec"] is not None:
            ses_txt = self._t("detail_session").format(val=_format_duration(r["duration_sec"]))
            return f"{ses_txt} | {base}" if base else ses_txt
        if note == "over_limit":
            return f"{base} ({self._t('detail_over_limit')})"
        if note == "no_start":
            return f"{base} ({self._t('detail_unpaired_sd')})"
        return base

    def refresh_data(self) -> None:
        self.summary = collect_logs_summary()
        _persist_history(self.summary)
        self.summary["files_present"]["history"] = SESSIONS_HISTORY_PATH.is_file()

        s = self.summary
        self.kpi_vars["boots"].set(str(s["autostart_count"]))
        self.kpi_subs["boots"].set(self._t("sub_boots"))

        self.kpi_vars["runs"].set(str(s["total_runs"]))
        self.kpi_subs["runs"].set(self._t("sub_runs"))

        self.kpi_vars["shutdowns"].set(str(s["total_shutdowns"]))
        self.kpi_subs["shutdowns"].set(self._t("sub_shutdowns"))

        self.kpi_vars["delay"].set(s["avg_delay"])
        self.kpi_subs["delay"].set(
            self._t("sub_delay_fmt").format(min_d=s["min_delay"], max_d=s["max_delay"])
        )

        self.kpi_vars["last_session"].set(s["sess_last"])
        last_obj = s.get("last_session_obj")
        if last_obj is not None:
            st_short = str(last_obj.get("start", ""))[5:16]
            en_short = str(last_obj.get("end", ""))[5:16]
            self.kpi_subs["last_session"].set(f"{st_short} → {en_short}")
        else:
            self.kpi_subs["last_session"].set(self._t("sub_last_none"))

        self.kpi_vars["avg_session"].set(s["sess_avg"])
        if s["sess_count"] > 0:
            self.kpi_subs["avg_session"].set(
                self._t("sub_avg_fmt").format(n=s["sess_count"], tot=s["sess_total"])
            )
        else:
            self.kpi_subs["avg_session"].set(self._t("sub_avg_none"))

        if s["last_shutdown_dt"] is not None:
            self.kpi_subs["since_sd"].set(
                self._t("sub_since_fmt").format(ts=s["last_shutdown_str"])
            )
        else:
            self.kpi_subs["since_sd"].set(self._t("sub_since_none"))

        self.meta_var.set(
            self._t("meta_fmt").format(
                min_s=s["sess_min"],
                max_s=s["sess_max"],
                last_gap=s["gap_last"],
                gap_n=s["gap_count"],
                avg_gap=s["gap_avg"],
                unp_s=s["unpaired_starts"],
                unp_d=s["unpaired_shutdowns"],
                skip_24=s["skipped_over_limit"],
            )
        )

        fp = s["files_present"]
        ok_t, miss_t = self._t("ok_tag"), self._t("miss_tag")
        self.status_var.set(
            self._t("files_status").format(
                a=ok_t if fp["autostart"] else miss_t,
                s=ok_t if fp["session"] else miss_t,
                d=ok_t if fp["shutdown"] else miss_t,
                h=ok_t if fp["history"] else miss_t,
            )
        )

        self._update_live_cards()
        self._schedule_tick()
        self._draw_chart()
        self._populate_table()

    def _set_chart_mode(self, mode: str) -> None:
        self.chart_mode = mode
        mode_buttons = {
            "14d": self.btn_mode_14d,
            "24h": self.btn_mode_24h,
            "sessions": self.btn_mode_sessions,
        }
        for m_key, btn in mode_buttons.items():
            active = m_key == mode
            btn.configure(
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
            )
        self._draw_chart()

    def _set_filter_mode(self, mode: str) -> None:
        self.filter_mode = mode
        for fk, btn in self.filter_buttons.items():
            active = fk == mode
            btn.configure(
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
            )
        self._populate_table()

    def _draw_chart(self) -> None:
        c = self.chart_canvas
        c.delete("all")
        if not self.summary:
            return

        w = max(400, c.winfo_width())
        h = max(130, c.winfo_height())
        pad_l, pad_r, pad_t, pad_b = 38, 16, 18, 24

        if self.chart_mode == "14d":
            self.chart_title_var.set(self._t("chart_14d"))
            data: list[tuple[str, float, str]] = [
                (d[5:], float(cnt), str(cnt))
                for d, cnt in self.summary["last_14_days"]
            ]
            bar_color = "#1a4b8c"
            max_val = max((val for _, val, _ in data), default=0.0)
            max_lbl = str(int(max_val))
        elif self.chart_mode == "24h":
            self.chart_title_var.set(self._t("chart_24h"))
            data = [
                (f"{hr:02d}", float(cnt), str(cnt))
                for hr, cnt in enumerate(self.summary["hourly_boots"])
            ]
            bar_color = "#e09f3e"
            max_val = max((val for _, val, _ in data), default=0.0)
            max_lbl = str(int(max_val))
        else:
            recent = self.summary.get("sessions", [])[-14:]
            max_sec = max((float(s.get("duration_sec", 0)) for s in recent), default=0.0)
            use_hours = max_sec >= 7200
            divisor = 3600.0 if use_hours else 60.0
            unit = self._t("unit_h") if use_hours else self._t("unit_min")
            self.chart_title_var.set(self._t("chart_sessions").format(unit=unit))

            data = []
            for s in recent:
                val = float(s.get("duration_sec", 0)) / divisor
                val_txt = _format_chart_value(val, use_hours)
                lbl = str(s.get("end", ""))[5:10] or "—"
                data.append((lbl, val, val_txt))

            bar_color = "#0f766e"
            max_val = max((val for _, val, _ in data), default=0.0)
            max_lbl = _format_chart_value(max_val, use_hours)

        if max_val <= 0:
            c.create_text(
                w / 2,
                h / 2,
                text=self._t("no_data"),
                fill="#64748b",
                font=("TkDefaultFont", 9),
            )
            return

        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b
        n = len(data)
        step = plot_w / max(1, n)
        bar_w = max(6, step * 0.62)

        c.create_line(pad_l, pad_t + plot_h, w - pad_r, pad_t + plot_h, fill="#94a3b8")
        c.create_line(pad_l, pad_t, pad_l, pad_t + plot_h, fill="#94a3b8")
        c.create_text(
            pad_l - 6, pad_t + 4, text=max_lbl, anchor="e", fill="#64748b", font=("Consolas", 7)
        )
        c.create_text(
            pad_l - 6, pad_t + plot_h, text="0", anchor="e", fill="#64748b", font=("Consolas", 7)
        )

        for idx, (lbl, val, val_txt) in enumerate(data):
            x_center = pad_l + idx * step + step / 2
            x0 = x_center - bar_w / 2
            x1 = x_center + bar_w / 2
            bar_h = (val / max_val) * plot_h
            y0 = pad_t + plot_h - bar_h
            y1 = pad_t + plot_h

            if val > 0:
                c.create_rectangle(x0, y0, x1, y1, fill=bar_color, outline="")
                c.create_text(
                    x_center, y0 - 7, text=val_txt, fill="#141e30", font=("Consolas", 7, "bold")
                )

            if self.chart_mode != "24h" or idx % 2 == 0:
                c.create_text(x_center, y1 + 11, text=lbl, fill="#475569", font=("Consolas", 7))

    def _populate_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in self.summary.get("rows", []):
            if self.filter_mode == "autostart" and r["kind"] != "autostart":
                continue
            if self.filter_mode == "shutdown" and r["kind"] != "shutdown":
                continue
            if self.filter_mode == "paired" and r["pair_note"] != "paired":
                continue
            kind_lbl = self._t("kind_boot") if r["kind"] == "autostart" else self._t("kind_sd")
            self.tree.insert(
                "",
                tk.END,
                values=(kind_lbl, r["timestamp"], r["boot"], self._format_row_detail(r), r["os"]),
            )

    def _build_report_text(self) -> str:
        s = self.summary
        now_dt = datetime.now()
        fp = s["files_present"]
        ok_t, miss_t = self._t("ok_tag"), self._t("miss_tag")

        if s["cur_session_state"] == "active" and s["latest_start_dt"] is not None:
            cur_sec = (now_dt - s["latest_start_dt"]).total_seconds()
            cur_sess_txt = (
                f"{_format_duration(cur_sec)} ({self._t('sub_cur_from').format(ts=s['latest_start_str'])})"
                if cur_sec <= MAX_SESSION_SEC
                else f">24 h ({self._t('sub_cur_stale')})"
            )
        elif s["cur_session_state"] == "closed":
            cur_sess_txt = f"— ({self._t('sub_cur_closed')})"
        elif s["cur_session_state"] == "stale":
            cur_sess_txt = f"— ({self._t('sub_cur_stale')})"
        else:
            cur_sess_txt = f"— ({self._t('sub_cur_none')})"

        last_sd_dt = s.get("last_shutdown_dt")
        since_sd_txt = (
            _format_duration((now_dt - last_sd_dt).total_seconds())
            if last_sd_dt is not None and now_dt >= last_sd_dt
            else "—"
        )

        last_obj = s.get("last_session_obj")
        last_sess_txt = (
            f"{_format_duration(last_obj['duration_sec'])} ({last_obj['start']} → {last_obj['end']})"
            if last_obj is not None
            else "—"
        )

        lines = [
            "================================================================",
            f"  {self._t('banner_title')}",
            f"  {self._t('rpt_generated')}: {_fmt_dt(now_dt)}",
            (
                f"  {self._t('rpt_sources')}: autostart_log.json ({ok_t if fp['autostart'] else miss_t}), "
                f"session_stats.json ({ok_t if fp['session'] else miss_t}), "
                f"shutdown_log.json ({ok_t if fp['shutdown'] else miss_t}), "
                f"sessions_history.json ({ok_t if fp['history'] else miss_t})"
            ),
            f"  {self._t('rpt_method')}",
            "================================================================",
            "",
            f"[{self._t('rpt_kpi')}]",
            f"- {self._t('card_boots')}: {s['autostart_count']}",
            f"- {self._t('card_runs')}: {s['total_runs']}",
            f"- {self._t('card_shutdowns')}: {s['total_shutdowns']}",
            f"- {self._t('rpt_last_start')}: {s['last_start']}",
            f"- {self._t('rpt_last_sd')}: {s['last_shutdown_str']}",
            f"- {self._t('rpt_unpaired_starts')}: {s['unpaired_starts']}",
            f"- {self._t('rpt_unpaired_sd')}: {s['unpaired_shutdowns']}",
            f"- {self._t('rpt_skipped_24h')}: {s['skipped_over_limit']}",
            "",
            f"[{self._t('rpt_sessions')}]",
            f"- {self._t('rpt_cur_session')}: {cur_sess_txt}",
            f"- {self._t('rpt_paired_count')}: {s['sess_count']}",
            f"- {self._t('rpt_total_session')}: {s['sess_total']}",
            f"- {self._t('rpt_avg_session')}: {s['sess_avg']}",
            f"- {self._t('rpt_last_session')}: {last_sess_txt}",
            f"- {self._t('rpt_minmax_session')}: {s['sess_min']} / {s['sess_max']}",
            "",
            f"[{self._t('rpt_gaps')}]",
            f"- {self._t('rpt_since_sd')}: {since_sd_txt}",
            f"- {self._t('rpt_gap_count')}: {s['gap_count']}",
            f"- {self._t('rpt_last_gap')}: {s['gap_last']}",
            f"- {self._t('rpt_avg_gap')}: {s['gap_avg']}",
            f"- {self._t('rpt_minmax_gap')}: {s['gap_min']} / {s['gap_max']}",
            "",
            f"[{self._t('rpt_delay')}]",
            f"- {self._t('rpt_delay_count')}: {s['delay_count']}",
            f"- {self._t('rpt_delay_avg')}: {s['avg_delay']}",
            f"- {self._t('rpt_delay_minmax')}: {s['min_delay']} / {s['max_delay']}",
            "",
            f"[{self._t('rpt_os')}]",
        ]

        total_os_hits = sum(s.get("os_counts", {}).values())
        if s.get("os_counts"):
            for os_name, cnt in sorted(s["os_counts"].items(), key=lambda x: -x[1]):
                pct = (cnt / total_os_hits * 100.0) if total_os_hits > 0 else 0.0
                lines.append(f"- {os_name}: {cnt} ({pct:.1f}%)")
        else:
            lines.append("- —")

        lines.extend(["", f"[{self._t('rpt_14d')}]"])
        for d, cnt in s.get("last_14_days", []):
            bar = "█" * min(cnt, 20) if cnt > 0 else ""
            lines.append(f"- {d}: {cnt} {bar}".rstrip())

        lines.extend(["", f"[{self._t('rpt_24h')}]"])
        for hr, cnt in enumerate(s.get("hourly_boots", [])):
            bar = "█" * min(cnt, 20) if cnt > 0 else ""
            lines.append(f"- {hr:02d}:00–{hr:02d}:59: {cnt} {bar}".rstrip())

        lines.extend(["", f"[{self._t('rpt_sess_list')}]"])
        if s.get("sessions"):
            for sess in reversed(s["sessions"]):
                lines.append(
                    f"- {sess['start']} → {sess['end']} | "
                    f"{_format_duration(sess['duration_sec'])} | "
                    f"{sess.get('module', 'SDC-1s')} | {sess.get('os', '?')}"
                )
        else:
            lines.append("- —")

        lines.extend(["", f"[{self._t('rpt_gap_list')}]"])
        if s.get("offline_gaps"):
            for g in reversed(s["offline_gaps"]):
                lines.append(
                    f"- {g['shutdown_at']} → {g['next_start_at']} | "
                    f"{_format_duration(g['gap_sec'])}"
                )
        else:
            lines.append("- —")

        lines.extend(["", f"[{self._t('rpt_events')}]"])
        if s.get("rows"):
            for r in s["rows"]:
                kind_lbl = self._t("kind_boot") if r["kind"] == "autostart" else self._t("kind_sd")
                lines.append(
                    f"[{kind_lbl.upper()}] {r['timestamp']} | {r['boot']} | "
                    f"{self._format_row_detail(r)} | {r['status']} | {r['os']}"
                )
        else:
            lines.append("- —")

        return "\n".join(lines) + "\n"

    def _export_csv(self) -> None:
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".csv",
            initialfile="saks_autostart_stats.csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            with open(chosen, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(
                    [
                        self._t("col_kind"),
                        self._t("col_ts"),
                        self._t("col_boot"),
                        self._t("col_detail"),
                        self._t("col_os"),
                        self._t("csv_status"),
                        self._t("csv_dur_sec"),
                        self._t("csv_pair_start"),
                        self._t("csv_gap_sec"),
                    ]
                )
                for r in self.summary.get("rows", []):
                    kind_lbl = (
                        self._t("kind_boot") if r["kind"] == "autostart" else self._t("kind_sd")
                    )
                    dur_val = r["delay_sec"] if r["kind"] == "autostart" else r["duration_sec"]
                    writer.writerow(
                        [
                            kind_lbl,
                            r["timestamp"],
                            r["boot"],
                            self._format_row_detail(r),
                            r["os"],
                            r["status"],
                            "" if dur_val is None else dur_val,
                            r["pair_start"] or "",
                            "" if r["gap_sec"] is None else r["gap_sec"],
                        ]
                    )
            messagebox.showinfo(
                "SAKS Beta", self._t("export_ok").format(name=Path(chosen).name), parent=self.root
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_txt(self) -> None:
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".txt",
            initialfile="saks_autostart_report.txt",
            filetypes=[("Text", "*.txt"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            Path(chosen).write_text(self._build_report_text(), encoding="utf-8")
            messagebox.showinfo(
                "SAKS Beta", self._t("export_ok").format(name=Path(chosen).name), parent=self.root
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _send_email_report(self) -> None:
        report = self._build_report_text()
        subject = f"SAKS Beta — {self._t('banner_title')} ({datetime.now().strftime('%Y-%m-%d')})"
        enc_subj = quote(subject, safe="")
        hint = self._t("email_trunc_hint")

        max_url_len = 1850
        full_url = f"mailto:?subject={enc_subj}&body={quote(report, safe='')}"
        truncated = len(full_url) > max_url_len

        if truncated:
            self.root.clipboard_clear()
            self.root.clipboard_append(report)
            self.root.update()
            prefix_len = len(f"mailto:?subject={enc_subj}&body=") + len(quote(hint, safe=""))
            low, high = 0, len(report)
            best = ""
            while low <= high:
                mid = (low + high) // 2
                candidate = report[:mid]
                if prefix_len + len(quote(candidate, safe="")) <= max_url_len:
                    best = candidate
                    low = mid + 1
                else:
                    high = mid - 1
            mailto_url = f"mailto:?subject={enc_subj}&body={quote(best + hint, safe='')}"
        else:
            mailto_url = full_url

        try:
            webbrowser.open(mailto_url)
            self.status_var.set(
                self._t("email_truncated") if truncated else self._t("email_opened")
            )
        except (OSError, webbrowser.Error, tk.TclError):
            self.status_var.set(self._t("email_err"))

    def _toggle_language(self) -> None:
        self._cancel_tick()
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self.refresh_data()


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno(
            "SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent))  # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta", "Nie znaleziono login.py / Could not find login.py."
                )
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    AutostartStatsApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()