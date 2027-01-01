#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta Web Audit (TLS/SSL Certificate & HTTP Security Headers Inspector)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import html
import http.client
import json
import os
import socket
import ssl
import subprocess # nosec B404
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
LAST_ACTIVITY_FILE = DATA_DIR / "web_audit_last.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME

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

USER_AGENT = "SAKS-Beta-WebAudit/0.1 (Read-Only)"

TRANSLATIONS = {
    "pl": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — Web Audit (SSL/TLS i nagłówki HTTP)",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — WEB AUDIT",
        "header_sub": "Pasywny audyt certyfikatu SSL/TLS, CSP i nagłówków bezpieczeństwa HTTP • GPLv3",
        "lang_btn": "EN",
        "lbl_url": "Adres URL / domena:",
        "btn_audit": "Sprawdź stronę",
        "disclaimer": "Wyłącznie pojedyncze, pasywne sprawdzenie (jak przeglądarka). Używaj dla własnych stron lub za zgodą właściciela.",
        "card_grade": "Ocena nagłówków",
        "card_tls": "Protokół TLS",
        "card_cert_days": "Ważność certyfikatu",
        "card_http": "Status HTTP",
        "tab_headers": "Nagłówki bezpieczeństwa",
        "tab_tls": "Certyfikat SSL/TLS",
        "tab_raw": "Surowe nagłówki",
        "col_header": "Nagłówek",
        "col_status": "Status",
        "col_value": "Wartość / Brak",
        "col_note": "Uwagi",
        "col_field": "Pole",
        "col_detail": "Wartość",
        "st_ok": "OK",
        "st_warn": "Uwaga",
        "st_missing": "Brak",
        "st_expired": "WYGASŁ",
        "btn_copy": "Kopiuj raport",
        "btn_export_txt": "Eksport TXT",
        "btn_export_json": "Eksport JSON",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy. Wpisz adres (np. przyklad.pl) i kliknij „Sprawdź stronę”.",
        "status_loading": "Łączenie i sprawdzanie {target}...",
        "status_ok": "Zakończono audyt: {target} • HTTP {code} • Wynik: {score}/100 ({grade})",
        "status_err": "Błąd audytu: {err}",
        "status_copied": "Skopiowano raport Web Audit do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_json": "Zapisz raport JSON",
        "dialog_save_html": "Zapisz raport HTML",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — Raport Web Audit (SSL/TLS i nagłówki HTTP)",
        "report_date": "Data wygenerowania",
        "report_target": "Adres",
        "report_footer": f"Wygenerowano modułem {SHORT_NAME} {APP_VERSION} (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Pasywne, pojedyncze zapytanie (User-Agent: " + USER_AGENT + ").",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
        "days_left": "{n} dni",
        "err_bad_url": "Podaj poprawny adres URL lub nazwę domeny.",
        "note_csp_missing": "Brak Content-Security-Policy (zalecane default-src 'self').",
        "note_csp_unsafe": "Wykryto 'unsafe-inline' lub 'unsafe-eval' w CSP.",
        "note_csp_ok": "Obecny restrykcyjny nagłówek CSP.",
        "note_csp_weak": "Obecny CSP — rozważ dodanie default-src 'self'.",
        "note_hsts_missing": "Brak HSTS (Strict-Transport-Security).",
        "note_hsts_preload": "Pełny HSTS (max-age, includeSubDomains, preload).",
        "note_hsts_ok": "HSTS aktywny (rozważ includeSubDomains i preload).",
        "note_xcto_ok": "Ochrona przed MIME sniffingiem (nosniff).",
        "note_xcto_missing": "Brak X-Content-Type-Options: nosniff.",
        "note_xfo_ok": "Ochrona przed clickjackingiem aktywna.",
        "note_xfo_missing": "Brak X-Frame-Options lub frame-ancestors w CSP.",
        "note_rp_ok": "Polityka Referrer-Policy ustawiona.",
        "note_rp_missing": "Brak Referrer-Policy (np. strict-origin-when-cross-origin).",
        "note_pp_ok": "Polityka Permissions-Policy ustawiona.",
        "note_pp_missing": "Brak Permissions-Policy (opcjonalnie, ogranicza API przeglądarki).",
        "note_coop_ok": "Cross-Origin-Opener-Policy ustawiony.",
        "note_coop_missing": "Brak Cross-Origin-Opener-Policy (np. same-origin).",
        "note_corp_ok": "Cross-Origin-Resource-Policy ustawiony.",
        "note_corp_missing": "Brak Cross-Origin-Resource-Policy (np. same-origin).",
        "tls_not_https": "Połączenie bez HTTPS — brak certyfikatu TLS.",
        "tls_subject": "Właściciel (Subject CN)",
        "tls_issuer": "Wystawca (Issuer)",
        "tls_not_before": "Ważny od",
        "tls_not_after": "Ważny do",
        "tls_days_left": "Pozostało dni",
        "tls_protocol": "Protokół TLS",
        "tls_cipher": "Szyfr (Cipher)",
        "tls_san": "Domeny SAN",
    },
    "en": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — Web Audit (SSL/TLS & HTTP Headers)",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — WEB AUDIT",
        "header_sub": "Passive SSL/TLS certificate, CSP & HTTP security headers audit • GPLv3",
        "lang_btn": "PL",
        "lbl_url": "URL / domain:",
        "btn_audit": "Inspect site",
        "disclaimer": "Single passive check only (like a browser). Use only for your own sites or with permission.",
        "card_grade": "Headers grade",
        "card_tls": "TLS protocol",
        "card_cert_days": "Certificate validity",
        "card_http": "HTTP status",
        "tab_headers": "Security headers",
        "tab_tls": "SSL/TLS certificate",
        "tab_raw": "Raw headers",
        "col_header": "Header",
        "col_status": "Status",
        "col_value": "Value / Missing",
        "col_note": "Notes",
        "col_field": "Field",
        "col_detail": "Value",
        "st_ok": "OK",
        "st_warn": "Warning",
        "st_missing": "Missing",
        "st_expired": "EXPIRED",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "status_ready": "Ready. Enter a domain (e.g. example.com) and click 'Inspect site'.",
        "status_loading": "Connecting and inspecting {target}...",
        "status_ok": "Audit complete: {target} • HTTP {code} • Score: {score}/100 ({grade})",
        "status_err": "Audit error: {err}",
        "status_copied": "Web Audit report copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_json": "Save JSON report",
        "dialog_save_html": "Save HTML report",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — Web Audit Report (SSL/TLS & HTTP Headers)",
        "report_date": "Generated at",
        "report_target": "Target",
        "report_footer": f"Generated by {SHORT_NAME} {APP_VERSION} module (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Passive single request (User-Agent: " + USER_AGENT + ").",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        "days_left": "{n} days",
        "err_bad_url": "Enter a valid URL or domain name.",
        "note_csp_missing": "Missing Content-Security-Policy (recommended: default-src 'self').",
        "note_csp_unsafe": "Found 'unsafe-inline' or 'unsafe-eval' in CSP.",
        "note_csp_ok": "Strict Content-Security-Policy header present.",
        "note_csp_weak": "CSP present — consider adding default-src 'self'.",
        "note_hsts_missing": "Missing HSTS (Strict-Transport-Security).",
        "note_hsts_preload": "Full HSTS (max-age, includeSubDomains, preload).",
        "note_hsts_ok": "HSTS enabled (consider includeSubDomains and preload).",
        "note_xcto_ok": "MIME-sniffing protection enabled (nosniff).",
        "note_xcto_missing": "Missing X-Content-Type-Options: nosniff.",
        "note_xfo_ok": "Clickjacking protection enabled.",
        "note_xfo_missing": "Missing X-Frame-Options or frame-ancestors in CSP.",
        "note_rp_ok": "Referrer-Policy configured.",
        "note_rp_missing": "Missing Referrer-Policy (e.g. strict-origin-when-cross-origin).",
        "note_pp_ok": "Permissions-Policy configured.",
        "note_pp_missing": "Missing Permissions-Policy (optional, limits browser APIs).",
        "note_coop_ok": "Cross-Origin-Opener-Policy configured.",
        "note_coop_missing": "Missing Cross-Origin-Opener-Policy (e.g. same-origin).",
        "note_corp_ok": "Cross-Origin-Resource-Policy configured.",
        "note_corp_missing": "Missing Cross-Origin-Resource-Policy (e.g. same-origin).",
        "tls_not_https": "Plain HTTP connection — no TLS certificate.",
        "tls_subject": "Subject (CN)",
        "tls_issuer": "Issuer",
        "tls_not_before": "Valid from",
        "tls_not_after": "Valid until",
        "tls_days_left": "Days left",
        "tls_protocol": "TLS protocol",
        "tls_cipher": "Cipher",
        "tls_san": "SAN domains",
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
            SHORT_NAME,
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))
            else:
                _messagebox.showerror(
                    SHORT_NAME,
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _root.destroy()
    except ImportError:
        print(
            f"{SHORT_NAME} {APP_VERSION}: uruchom moduł przez login.py / launch this module via login.py.",
            file=sys.stderr,
        )
    sys.exit(0)


def save_last_activity(snap: dict | None) -> None:
    """Zapisuje wyłącznie ostatnią migawkę audytu do data/web_audit_last.json."""
    if not snap:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LAST_ACTIVITY_FILE.write_text(
            json.dumps(snap, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


def normalize_url(raw: str) -> tuple:
    """Normalizuje wpisany adres do (full_url, scheme, host, port, path)."""
    text = raw.strip()
    if not text:
        raise ValueError("Empty URL")
    if "://" not in text:
        text = "https://" + text
    parsed = urlparse(text)
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        raise ValueError("Invalid URL")
    scheme = parsed.scheme
    host = parsed.hostname
    port = parsed.port or (443 if scheme == "https" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"
    return text, scheme, host, port, path


def _extract_dn(rdn_seq) -> str:
    parts = []
    for rdn in rdn_seq or ():
        for key, val in rdn:
            if key in ("commonName", "organizationName"):
                parts.append(val)
    return " / ".join(parts) if parts else "—"


def inspect_tls(host: str, port: int = 443, timeout: float = 6.0) -> dict:
    """Pobiera publiczny certyfikat SSL/TLS i parametry połączenia."""
    ctx = ssl.create_default_context()
    if hasattr(ctx, "minimum_version") and hasattr(ssl, "TLSVersion"):
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    else:
        ctx.options |= ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1
    with socket.create_connection((host, port), timeout=timeout) as raw_sock:
        with ctx.wrap_socket(raw_sock, server_hostname=host) as tls_sock:
            cert = tls_sock.getpeercert()
            proto = tls_sock.version() or "—"
            cipher_info = tls_sock.cipher()
            cipher = f"{cipher_info[0]} ({cipher_info[2]} bit)" if cipher_info else "—"

    not_before = cert.get("notBefore", "")
    not_after = cert.get("notAfter", "")
    days_left = None
    if not_after:
        try:
            dt_end = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            days_left = (dt_end - datetime.now(timezone.utc)).days
        except ValueError:
            days_left = None

    san = [val for key, val in cert.get("subjectAltName", ()) if key == "DNS"]
    return {
        "enabled": True,
        "subject": _extract_dn(cert.get("subject")),
        "issuer": _extract_dn(cert.get("issuer")),
        "not_before": not_before,
        "not_after": not_after,
        "days_left": days_left,
        "protocol": proto,
        "cipher": cipher,
        "san": san[:12],
    }


def evaluate_headers(headers_dict: dict) -> tuple:
    """Ocenia nagłówki bezpieczeństwa HTTP i zwraca (lista_sprawdzeń, wynik_0_100, ocena)."""
    low = {k.lower(): v for k, v in headers_dict.items()}
    checks = []
    score = 0

    # 1. CSP (30 pkt)
    csp = low.get("content-security-policy", "")
    csp_low = csp.lower()
    if not csp:
        checks.append({"header": "Content-Security-Policy", "status": "missing", "value": "—", "note_key": "note_csp_missing"})
    elif "'unsafe-inline'" in csp_low or "'unsafe-eval'" in csp_low:
        score += 15
        checks.append({"header": "Content-Security-Policy", "status": "warn", "value": csp, "note_key": "note_csp_unsafe"})
    elif "default-src" in csp_low:
        score += 30
        checks.append({"header": "Content-Security-Policy", "status": "ok", "value": csp, "note_key": "note_csp_ok"})
    else:
        score += 22
        checks.append({"header": "Content-Security-Policy", "status": "warn", "value": csp, "note_key": "note_csp_weak"})

    # 2. HSTS (20 pkt)
    hsts = low.get("strict-transport-security", "")
    hsts_low = hsts.lower()
    if not hsts:
        checks.append({"header": "Strict-Transport-Security", "status": "missing", "value": "—", "note_key": "note_hsts_missing"})
    elif "max-age=" in hsts_low and "includesubdomains" in hsts_low and "preload" in hsts_low:
        score += 20
        checks.append({"header": "Strict-Transport-Security", "status": "ok", "value": hsts, "note_key": "note_hsts_preload"})
    else:
        score += 14
        checks.append({"header": "Strict-Transport-Security", "status": "warn", "value": hsts, "note_key": "note_hsts_ok"})

    # 3. X-Content-Type-Options (15 pkt)
    xcto = low.get("x-content-type-options", "")
    if xcto.strip().lower() == "nosniff":
        score += 15
        checks.append({"header": "X-Content-Type-Options", "status": "ok", "value": xcto, "note_key": "note_xcto_ok"})
    else:
        checks.append({"header": "X-Content-Type-Options", "status": "missing", "value": xcto or "—", "note_key": "note_xcto_missing"})

    # 4. X-Frame-Options lub frame-ancestors w CSP (10 pkt)
    xfo = low.get("x-frame-options", "")
    if xfo or "frame-ancestors" in csp_low:
        score += 10
        val = xfo if xfo else "(CSP frame-ancestors)"
        checks.append({"header": "X-Frame-Options", "status": "ok", "value": val, "note_key": "note_xfo_ok"})
    else:
        checks.append({"header": "X-Frame-Options", "status": "missing", "value": "—", "note_key": "note_xfo_missing"})

    # 5. Referrer-Policy (10 pkt)
    rp = low.get("referrer-policy", "")
    if rp:
        score += 10
        checks.append({"header": "Referrer-Policy", "status": "ok", "value": rp, "note_key": "note_rp_ok"})
    else:
        checks.append({"header": "Referrer-Policy", "status": "missing", "value": "—", "note_key": "note_rp_missing"})

    # 6. Permissions-Policy (5 pkt)
    pp = low.get("permissions-policy", "")
    if pp:
        score += 5
        checks.append({"header": "Permissions-Policy", "status": "ok", "value": pp, "note_key": "note_pp_ok"})
    else:
        checks.append({"header": "Permissions-Policy", "status": "missing", "value": "—", "note_key": "note_pp_missing"})

    # 7. COOP (5 pkt)
    coop = low.get("cross-origin-opener-policy", "")
    if coop:
        score += 5
        checks.append({"header": "Cross-Origin-Opener-Policy", "status": "ok", "value": coop, "note_key": "note_coop_ok"})
    else:
        checks.append({"header": "Cross-Origin-Opener-Policy", "status": "missing", "value": "—", "note_key": "note_coop_missing"})

    # 8. CORP (5 pkt)
    corp = low.get("cross-origin-resource-policy", "")
    if corp:
        score += 5
        checks.append({"header": "Cross-Origin-Resource-Policy", "status": "ok", "value": corp, "note_key": "note_corp_ok"})
    else:
        checks.append({"header": "Cross-Origin-Resource-Policy", "status": "missing", "value": "—", "note_key": "note_corp_missing"})

    if score >= 90:
        grade = "A+" if score == 100 else "A"
    elif score >= 75:
        grade = "B"
    elif score >= 55:
        grade = "C"
    elif score >= 35:
        grade = "D"
    else:
        grade = "F"

    return checks, score, grade


def run_web_audit(raw_url: str, timeout: float = 7.0) -> dict:
    """Wykonuje pojedyncze, pasywne sprawdzenie TLS oraz nagłówków HTTP."""
    full_url, scheme, host, port, path = normalize_url(raw_url)
    tls_info = {"enabled": False, "protocol": "—", "days_left": None}
    if scheme == "https":
        tls_info = inspect_tls(host, port=port, timeout=timeout)

    req_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if scheme == "https":
        conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ssl.create_default_context())
    else:
        conn = http.client.HTTPConnection(host, port=port, timeout=timeout)

    try:
        conn.request("HEAD", path, headers=req_headers)
        resp = conn.getresponse()
        resp.read()
        if resp.status in (405, 501):
            conn.close()
            if scheme == "https":
                conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ssl.create_default_context())
            else:
                conn = http.client.HTTPConnection(host, port=port, timeout=timeout)
            conn.request("GET", path, headers=req_headers)
            resp = conn.getresponse()
            resp.read(4096)
        status_code = resp.status
        reason = resp.reason
        raw_headers = dict(resp.getheaders())
    finally:
        conn.close()

    checks, score, grade = evaluate_headers(raw_headers)
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "url": full_url,
        "host": host,
        "scheme": scheme,
        "port": port,
        "http_status": status_code,
        "http_reason": reason,
        "user_agent": USER_AGENT,
        "score": score,
        "grade": grade,
        "tls": tls_info,
        "checks": checks,
        "raw_headers": raw_headers,
    }


def build_txt_report(snap: dict, lang: str = "pl") -> str:
    t = TRANSLATIONS[lang]
    tls = snap.get("tls", {})
    lines = [
        "=" * 92,
        t["report_title"].upper(),
        "=" * 92,
        f"{t['report_date']}: {snap['timestamp']}",
        f"{t['report_target']}: {snap['url']} | HTTP {snap['http_status']} {snap['http_reason']}",
        f"{t['card_grade']}: {snap['score']}/100 ({snap['grade']})",
        t["report_readonly"],
        "-" * 92,
        t["tab_tls"].upper(),
    ]
    if tls.get("enabled"):
        lines.append(f"  {t['tls_protocol']}: {tls.get('protocol', '—')} | {t['tls_cipher']}: {tls.get('cipher', '—')}")
        lines.append(f"  {t['tls_subject']}: {tls.get('subject', '—')}")
        lines.append(f"  {t['tls_issuer']}: {tls.get('issuer', '—')}")
        lines.append(f"  {t['tls_not_after']}: {tls.get('not_after', '—')} ({t['days_left'].format(n=tls.get('days_left'))})")
    else:
        lines.append(f"  {t['tls_not_https']}")
    lines.append("-" * 92)
    lines.append(t["tab_headers"].upper())
    for ch in snap.get("checks", []):
        st = t["st_ok"] if ch["status"] == "ok" else (t["st_warn"] if ch["status"] == "warn" else t["st_missing"])
        lines.append(f"  [{st:<7}] {ch['header']:<30} | {t[ch['note_key']]}")
    lines.append("-" * 92)
    lines.append(t["report_footer"])
    lines.append("=" * 92)
    return "\n".join(lines)


def build_html_report(snap: dict, default_lang: str = "pl") -> str:
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""
    tls = snap.get("tls", {})

    check_rows = []
    for ch in snap.get("checks", []):
        cls = "st-ok" if ch["status"] == "ok" else ("st-warn" if ch["status"] == "warn" else "st-err")
        st_pl = pl_t["st_ok"] if ch["status"] == "ok" else (pl_t["st_warn"] if ch["status"] == "warn" else pl_t["st_missing"])
        st_en = en_t["st_ok"] if ch["status"] == "ok" else (en_t["st_warn"] if ch["status"] == "warn" else en_t["st_missing"])
        check_rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(ch['header'])}</td>"
            f"<td><span class='badge {cls}'><span class='t-pl'>{st_pl}</span><span class='t-en'>{st_en}</span></span></td>"
            f"<td class='mono'>{html.escape(ch['value'])}</td>"
            f"<td><span class='t-pl'>{html.escape(pl_t[ch['note_key']])}</span><span class='t-en'>{html.escape(en_t[ch['note_key']])}</span></td>"
            f"</tr>"
        )

    days_val = str(tls.get("days_left")) if tls.get("days_left") is not None else "—"

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>{SHORT_NAME} {APP_VERSION} — Web Audit Report</title>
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
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  h1 {{ margin: 0; font-size: 20px; color: {THEME["accent_soft"]}; }}
  h2 {{ margin: 22px 0 8px; font-size: 15px; color: {THEME["accent_soft"]}; }}
  .sub {{ margin-top: 4px; font-size: 13px; color: {THEME["text_muted"]}; }}
  .lang-btn {{
    cursor: pointer; user-select: none; padding: 8px 14px; border-radius: 6px;
    background: {THEME["accent"]}; color: #fff; font-weight: 600; font-size: 13px;
  }}
  .cards {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px; margin: 16px 0;
  }}
  .card {{
    background: {THEME["bg_card"]}; border: 1px solid {THEME["border"]};
    border-radius: 8px; padding: 14px 16px;
  }}
  .card-label {{ font-size: 12px; color: {THEME["text_muted"]}; margin-bottom: 4px; }}
  .card-val {{ font-size: 22px; font-weight: 700; color: {THEME["accent_soft"]}; }}
  .wrap {{
    overflow-x: auto; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 8px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; word-break: break-word; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 600; border: 1px solid transparent; white-space: nowrap;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-warn {{ color: {THEME["warn"]}; background: #2d2410; border-color: #6b531c; }}
  .st-err {{ color: {THEME["err"]}; background: #33171b; border-color: #6e2b33; }}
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
      <div class="sub">{html.escape(snap["url"])} • {html.escape(snap["timestamp"])}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{pl_t["lang_btn"]}</span>
      <span class="t-en">{en_t["lang_btn"]}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_grade"]}</span><span class="t-en">{en_t["card_grade"]}</span></div>
      <div class="card-val" style="color:{THEME['ok']}">{snap["grade"]} ({snap["score"]}/100)</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_tls"]}</span><span class="t-en">{en_t["card_tls"]}</span></div>
      <div class="card-val">{html.escape(tls.get("protocol", "—"))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_cert_days"]}</span><span class="t-en">{en_t["card_cert_days"]}</span></div>
      <div class="card-val">{html.escape(days_val)}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_http"]}</span><span class="t-en">{en_t["card_http"]}</span></div>
      <div class="card-val">{snap["http_status"]}</div>
    </div>
  </div>

  <h2><span class="t-pl">{pl_t["tab_headers"]}</span><span class="t-en">{en_t["tab_headers"]}</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_header"]}</span><span class="t-en">{en_t["col_header"]}</span></th>
          <th><span class="t-pl">{pl_t["col_status"]}</span><span class="t-en">{en_t["col_status"]}</span></th>
          <th><span class="t-pl">{pl_t["col_value"]}</span><span class="t-en">{en_t["col_value"]}</span></th>
          <th><span class="t-pl">{pl_t["col_note"]}</span><span class="t-en">{en_t["col_note"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(check_rows)}</tbody>
    </table>
  </div>

  <footer>
    <span class="t-pl">{html.escape(pl_t["report_footer"])} • {html.escape(pl_t["report_readonly"])}</span>
    <span class="t-en">{html.escape(en_t["report_footer"])} • {html.escape(en_t["report_readonly"])}</span>
  </footer>
</div>
</body>
</html>
"""


def run_gui(initial_lang: str = "pl", initial_url: str = "") -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class SaksWebAuditApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.last_snap = None
            self._closing = False
            self._busy = False

            self.url_var = tk.StringVar(value=initial_url)

            self.geometry("1180x740")
            self.minsize(940, 580)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            if self.last_snap:
                save_last_activity(self.last_snap)
            self.destroy()

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")
            style.configure(
                "Saks.Treeview",
                background=THEME["bg_panel"],
                fieldbackground=THEME["bg_panel"],
                foreground=THEME["text_main"],
                borderwidth=0,
                rowheight=26,
                font=("Consolas", 10),
            )
            style.map(
                "Saks.Treeview",
                background=[("selected", THEME["bg_select"])],
                foreground=[("selected", "#ffffff")],
            )
            style.configure(
                "Saks.Treeview.Heading",
                background=THEME["bg_card"],
                foreground=THEME["accent_soft"],
                borderwidth=1,
                bordercolor=THEME["border"],
                relief="flat",
                font=("Segoe UI", 10, "bold"),
                padding=(8, 6),
            )
            style.configure("Saks.TNotebook", background=THEME["bg_main"], borderwidth=0)
            style.configure(
                "Saks.TNotebook.Tab",
                background=THEME["bg_card"],
                foreground=THEME["text_muted"],
                padding=(14, 7),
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

        def _build_layout(self) -> None:
            # Nagłówek + przełącznik języka PL/EN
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

            # Pasek URL + przycisk sprawdzenia
            bar = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            bar.pack(fill="x", padx=14, pady=(0, 8))

            self.btn_audit = self._make_btn(bar, self._start_audit, variant="primary")
            self.btn_audit.pack(side="right", padx=12, pady=10)

            self.lbl_url = tk.Label(bar, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_url.pack(side="left", padx=(12, 8))

            entry = tk.Entry(
                bar,
                textvariable=self.url_var,
                bg=THEME["bg_card"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 11),
            )
            entry.pack(side="left", fill="x", expand=True, ipady=5, pady=10)
            entry.bind("<Return>", lambda _e: self._start_audit())

            # Informacja o pasywnym charakterze narzędzia
            self.lbl_disclaimer = tk.Label(
                self, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 8), anchor="w"
            )
            self.lbl_disclaimer.pack(fill="x", padx=16, pady=(0, 6))

            # Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(fill="x", padx=14, pady=(0, 8))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            for col, (key, color) in enumerate((
                ("card_grade", THEME["ok"]),
                ("card_tls", THEME["accent_soft"]),
                ("card_cert_days", THEME["text_main"]),
                ("card_http", THEME["accent_soft"]),
            )):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 14, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 10))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # Stopka + przycisk Zamknij (pakowana PRZED notebookiem)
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

            # Tab 1: Nagłówki bezpieczeństwa
            tab_hdr = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_hdr, text="Nagłówki")
            tab_hdr.rowconfigure(0, weight=1)
            tab_hdr.columnconfigure(0, weight=1)

            self.hdr_cols = ("header", "status", "value", "note")
            self.tree_hdr = ttk.Treeview(tab_hdr, columns=self.hdr_cols, show="headings", style="Saks.Treeview")
            self.tree_hdr.grid(row=0, column=0, sticky="nsew")
            vsb1 = ttk.Scrollbar(tab_hdr, orient="vertical", command=self.tree_hdr.yview, style="Saks.Vertical.TScrollbar")
            vsb1.grid(row=0, column=1, sticky="ns")
            self.tree_hdr.configure(yscrollcommand=vsb1.set)
            for cid, w, anc in (
                ("header", 230, "w"), ("status", 100, "center"), ("value", 360, "w"), ("note", 340, "w"),
            ):
                self.tree_hdr.column(cid, width=w, anchor=anc)
            self.tree_hdr.tag_configure("even", background=THEME["bg_panel"])
            self.tree_hdr.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_hdr.tag_configure("ok", foreground=THEME["ok"])
            self.tree_hdr.tag_configure("warn", foreground=THEME["warn"])
            self.tree_hdr.tag_configure("missing", foreground=THEME["err"])

            # Tab 2: Certyfikat SSL/TLS
            tab_tls = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_tls, text="SSL/TLS")
            tab_tls.rowconfigure(0, weight=1)
            tab_tls.columnconfigure(0, weight=1)

            self.tls_cols = ("field", "detail")
            self.tree_tls = ttk.Treeview(tab_tls, columns=self.tls_cols, show="headings", style="Saks.Treeview")
            self.tree_tls.grid(row=0, column=0, sticky="nsew")
            self.tree_tls.column("field", width=260, anchor="w")
            self.tree_tls.column("detail", width=760, anchor="w")
            self.tree_tls.tag_configure("even", background=THEME["bg_panel"])
            self.tree_tls.tag_configure("odd", background=THEME["bg_row_alt"])

            # Tab 3: Surowe nagłówki
            tab_raw = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_raw, text="Raw")
            tab_raw.rowconfigure(0, weight=1)
            tab_raw.columnconfigure(0, weight=1)

            self.txt_raw = tk.Text(
                tab_raw,
                bg=THEME["bg_panel"],
                fg=THEME["text_main"],
                relief="flat",
                font=("Consolas", 10),
                padx=12,
                pady=10,
                wrap="word",
            )
            self.txt_raw.grid(row=0, column=0, sticky="nsew")
            vsb3 = ttk.Scrollbar(tab_raw, orient="vertical", command=self.txt_raw.yview, style="Saks.Vertical.TScrollbar")
            vsb3.grid(row=0, column=1, sticky="ns")
            self.txt_raw.configure(yscrollcommand=vsb3.set, state="disabled")

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            self.lbl_url.configure(text=self._t("lbl_url"))
            self.btn_audit.configure(text=self._t("btn_audit"))
            self.lbl_disclaimer.configure(text=self._t("disclaimer"))
            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))
            self.notebook.tab(0, text=self._t("tab_headers"))
            self.notebook.tab(1, text=self._t("tab_tls"))
            self.notebook.tab(2, text=self._t("tab_raw"))
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_json.configure(text=self._t("btn_export_json"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))

            for cid, tkey in (
                ("header", "col_header"), ("status", "col_status"), ("value", "col_value"), ("note", "col_note"),
            ):
                self.tree_hdr.heading(cid, text=self._t(tkey))
            self.tree_tls.heading("field", text=self._t("col_field"))
            self.tree_tls.heading("detail", text=self._t("col_detail"))

            if self.last_snap:
                self._render_all()
            else:
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _start_audit(self) -> None:
            if self._busy or self._closing:
                return
            raw = self.url_var.get().strip()
            try:
                normalize_url(raw)
            except ValueError:
                messagebox.showwarning(f"{SHORT_NAME} {APP_VERSION} — Web Audit", self._t("err_bad_url"))
                return

            self._busy = True
            self.lbl_status.configure(text=self._t("status_loading").format(target=raw), fg=THEME["warn"])

            def worker() -> None:
                try:
                    snap = run_web_audit(raw)
                    err = None
                except (OSError, ValueError, ssl.SSLError, http.client.HTTPException) as exc:
                    snap = None
                    err = str(exc)
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_ready(snap, err))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_ready(self, snap: dict | None, err: str | None) -> None:
            self._busy = False
            if self._closing or not self.winfo_exists():
                return
            if err or not snap:
                self.lbl_status.configure(text=self._t("status_err").format(err=err), fg=THEME["err"])
                return
            self.last_snap = snap
            save_last_activity(snap)
            self._render_all()
            self.lbl_status.configure(
                text=self._t("status_ok").format(
                    target=snap["host"], code=snap["http_status"], score=snap["score"], grade=snap["grade"]
                ),
                fg=THEME["ok"],
            )

        def _render_all(self) -> None:
            snap = self.last_snap
            if not snap:
                return
            tls = snap.get("tls", {})
            days = tls.get("days_left")

            grade_color = THEME["ok"] if snap["score"] >= 75 else (THEME["warn"] if snap["score"] >= 50 else THEME["err"])
            self.card_values["card_grade"].configure(text=f"{snap['grade']} ({snap['score']}/100)", fg=grade_color)
            self.card_values["card_tls"].configure(text=tls.get("protocol", "—"))
            if days is not None:
                d_color = THEME["err"] if days < 0 else (THEME["warn"] if days < 30 else THEME["ok"])
                d_txt = self._t("st_expired") if days < 0 else self._t("days_left").format(n=days)
                self.card_values["card_cert_days"].configure(text=d_txt, fg=d_color)
            else:
                self.card_values["card_cert_days"].configure(text="—", fg=THEME["text_muted"])
            self.card_values["card_http"].configure(text=f"{snap['http_status']} {snap['http_reason']}")

            # Nagłówki
            self.tree_hdr.delete(*self.tree_hdr.get_children())
            for idx, ch in enumerate(snap.get("checks", [])):
                bg_tag = "even" if idx % 2 == 0 else "odd"
                st_txt = self._t("st_ok") if ch["status"] == "ok" else (self._t("st_warn") if ch["status"] == "warn" else self._t("st_missing"))
                self.tree_hdr.insert(
                    "", "end",
                    values=(ch["header"], st_txt, ch["value"], self._t(ch["note_key"])),
                    tags=(bg_tag, ch["status"]),
                )

            # TLS
            self.tree_tls.delete(*self.tree_tls.get_children())
            if tls.get("enabled"):
                rows = [
                    (self._t("tls_protocol"), tls.get("protocol", "—")),
                    (self._t("tls_cipher"), tls.get("cipher", "—")),
                    (self._t("tls_subject"), tls.get("subject", "—")),
                    (self._t("tls_issuer"), tls.get("issuer", "—")),
                    (self._t("tls_not_before"), tls.get("not_before", "—")),
                    (self._t("tls_not_after"), tls.get("not_after", "—")),
                    (self._t("tls_days_left"), str(days) if days is not None else "—"),
                    (self._t("tls_san"), ", ".join(tls.get("san", [])) or "—"),
                ]
            else:
                rows = [(self._t("card_tls"), self._t("tls_not_https"))]
            for idx, (k, v) in enumerate(rows):
                self.tree_tls.insert("", "end", values=(k, v), tags=("even" if idx % 2 == 0 else "odd",))

            # Raw headers
            raw_text = "\n".join(f"{k}: {v}" for k, v in snap.get("raw_headers", {}).items())
            self.txt_raw.configure(state="normal")
            self.txt_raw.delete("1.0", "end")
            self.txt_raw.insert("1.0", raw_text)
            self.txt_raw.configure(state="disabled")

        def _copy_report(self) -> None:
            if not self.last_snap:
                return
            self.clipboard_clear()
            self.clipboard_append(build_txt_report(self.last_snap, self.lang))
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialdir=str(DATA_DIR),
                initialfile="saks_web_audit.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_txt_report(self.last_snap, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_json(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_json"),
                defaultextension=".json",
                initialdir=str(DATA_DIR),
                initialfile="saks_web_audit.json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(json.dumps(self.last_snap, indent=2, ensure_ascii=False), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialdir=str(DATA_DIR),
                initialfile="saks_web_audit.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_html_report(self.last_snap, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksWebAuditApp()
    app.mainloop()


def _run_cli(args) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not args.url.strip():
        print(TRANSLATIONS[args.lang]["err_bad_url"], file=sys.stderr)
        return 1

    snap = run_web_audit(args.url)
    save_last_activity(snap)

    if args.json:
        print(json.dumps(snap, indent=2, ensure_ascii=False))
    else:
        print(build_txt_report(snap, lang=args.lang))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{SHORT_NAME} {APP_VERSION} Web Audit (SSL/TLS & Security Headers Inspector)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--json", action="store_true", help="CLI mode: output JSON snapshot")
    parser.add_argument("--url", type=str, default="", help="Target URL or domain")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    args = parser.parse_args()

    if args.cli or args.json:
        sys.exit(_run_cli(args))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args))

    run_gui(initial_lang=args.lang, initial_url=args.url)


if __name__ == "__main__":
    main()