#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog tools/): Audytor higieny kodu (PY, HTML, CSS, PHP)
Utility Module (tools/): Code Hygiene Auditor (PY, HTML, CSS, PHP) (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ast
import csv
from datetime import datetime
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import platform
import queue
import re
import shutil
import subprocess  # nosec B404
import sys
import threading
import time
import tokenize
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.parse import quote
import webbrowser

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
ACTIVITY_JSON_PATH = DATA_DIR / "code_auditor_activity.json"

SCHEMA_VERSION = 1
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_HISTORY_ENTRIES = 20
DEFAULT_MAX_LINE_LEN = 120
DEFAULT_IGNORE_DIRS = (
    ".git, __pycache__, node_modules, venv, .venv, vendor, dist, build"
)

HTML_VOID_ELEMENTS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)
HTML_FOREIGN_ROOTS = frozenset({"svg", "math"})
HTML_SAFE_SCRIPT_TYPES = frozenset(
    {"application/ld+json", "application/json", "importmap"}
)

EXT_TO_LANG = {
    ".py": "PY",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".php": "PHP",
    ".js": "JS",
}

SEV_ORDER = {"ERROR": 0, "WARNING": 1, "INFO": 2}

# Wzorce budowane z fragmentów, aby moduł nie zgłaszał samego siebie podczas audytu
_ABS_PATH_RE = re.compile(
    r"(?:[A-Za-z]:" + r"\\" + r"Users" + r"\\|"
    r"/Users/[A-Za-z0-9._-]+/|"
    r"/home/[A-Za-z0-9._-]+/)"
)
_MARKER_RE = re.compile(
    r"\b(" + "TO" + "DO|" + "FIX" + "ME|" + "HA" + "CK|" + "X" + "XX)\b"
)
_HEX_VAL_RE = re.compile(r"#([0-9A-Za-z]+)\b")
_CSS_DECL_RE = re.compile(r"^\s*[-a-zA-Z_][a-zA-Z0-9_-]*\s*:\s*(.+)$")
_CSS_HTTP_RE = re.compile(r"(?:url\s*\(\s*['\"]?|@import\s+['\"])http://", re.I)
_PHP_DANGER_RE = re.compile(
    r"(?<!->)(?<!::)\b("
    r"eval|exec|shell_exec|system|passthru|proc_open|popen|unserialize"
    r")\s*\(",
    re.I,
)
_PHP_MYSQL_RE = re.compile(r"\b(mysql_[a-z_]+)\s*\(", re.I)
_PHP_DEBUG_RE = re.compile(r"\b(var_dump|print_r|die|dd)\s*\(", re.I)
_PHP_HASH_RE = re.compile(r"(?<!->)(?<!::)\b(md5|sha1)\s*\(", re.I)
_PHP_ECHO_SUPER_RE = re.compile(
    r"\b(?:echo|print)\b[^;\n]*\$_(?:GET|POST|REQUEST|COOKIE)\b", re.I
)
_PHP_CSP_RE = re.compile(
    r"Content-Security-Policy[^\n;]*?(unsafe-inline|unsafe-eval)", re.I
)
_PHP_DISP_ERR_RE = re.compile(
    r"ini_set\s*\(\s*['\"]display_errors['\"]\s*,\s*['\"]?(?:1|on|true)['\"]?\s*\)",
    re.I,
)
_PHP_NO_SSL_RE = re.compile(
    r"CURLOPT_SSL_VERIFYPEER\s*(?:=>|,)\s*(?:false|0)\b", re.I
)
_PHP_LOC_HTTP_RE = re.compile(
    r"header\s*\(\s*['\"]Location:\s*http://", re.I
)
_PHP_HEREDOC_RE = re.compile(
    r"<<<[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[ \t]*\r?\n"
)
_JS_EVAL_RE = re.compile(r"\beval\s*\(")
_JS_INNER_HTML_RE = re.compile(r"\.\s*innerHTML\s*=")
_JS_CONSOLE_RE = re.compile(r"\bconsole\.log\s*\(")
_HTTP_URL_RE = re.compile(r"['\"]http://[^'\"]+['\"]", re.I)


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
        tmp.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(path)
        return True
    except OSError:
        return False


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _blank_keep_newlines(segment: str) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in segment)


def _offset_to_line_col(text: str, pos: int) -> tuple[int, int]:
    pos = max(0, min(pos, len(text)))
    line = text.count("\n", 0, pos) + 1
    last_nl = text.rfind("\n", 0, pos)
    col = pos + 1 if last_nl == -1 else pos - last_nl
    return line, col


def _get_snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        raw = lines[lineno - 1].strip()
        return raw[:137] + "..." if len(raw) > 140 else raw
    return ""


def _make_issue(
    severity: str,
    lang_code: str,
    rel_path: str,
    full_path: str,
    lineno: int,
    col: int,
    rule: str,
    msg_pl: str,
    msg_en: str,
    lines: list[str],
) -> dict:
    return {
        "severity": severity,
        "lang": lang_code,
        "file": rel_path,
        "full_path": full_path,
        "line": max(1, int(lineno)),
        "col": max(1, int(col)),
        "rule": rule,
        "msg_pl": msg_pl,
        "msg_en": msg_en,
        "snippet": _get_snippet(lines, lineno),
    }


def _check_balanced_delimiters(
    code: str,
    lang_code: str,
    rel_path: str,
    full_path: str,
    lines: list[str],
    rule_prefix: str,
    pairs: dict[str, str],
) -> list[dict]:
    """Sprawdza bilans nawiasów w kodzie po zamaskowaniu komentarzy i stringów."""
    issues: list[dict] = []
    closing_to_open = {v: k for k, v in pairs.items()}
    stack: list[tuple[str, int, int]] = []
    line = 1
    col = 0
    for ch in code:
        if ch == "\n":
            line += 1
            col = 0
            continue
        col += 1
        if ch in pairs:
            stack.append((ch, line, col))
        elif ch in closing_to_open:
            expected = closing_to_open[ch]
            if stack and stack[-1][0] == expected:
                stack.pop()
            else:
                match_idx = None
                for idx in range(len(stack) - 1, -1, -1):
                    if stack[idx][0] == expected:
                        match_idx = idx
                        break
                if match_idx is not None:
                    for op_ch, op_ln, op_cl in reversed(stack[match_idx + 1 :]):
                        issues.append(
                            _make_issue(
                                "ERROR",
                                lang_code,
                                rel_path,
                                full_path,
                                op_ln,
                                op_cl,
                                f"{rule_prefix}_UNCLOSED_DELIM",
                                f"Niezamknięty znak '{op_ch}' przed '{ch}' (linia {line}).",
                                f"Unclosed '{op_ch}' before '{ch}' (line {line}).",
                                lines,
                            )
                        )
                    del stack[match_idx:]
                else:
                    issues.append(
                        _make_issue(
                            "ERROR",
                            lang_code,
                            rel_path,
                            full_path,
                            line,
                            col,
                            f"{rule_prefix}_STRAY_DELIM",
                            f"Nieoczekiwany znak zamykający '{ch}' bez otwarcia.",
                            f"Unexpected closing '{ch}' without matching opener.",
                            lines,
                        )
                    )
    for op_ch, op_ln, op_cl in stack:
        issues.append(
            _make_issue(
                "ERROR",
                lang_code,
                rel_path,
                full_path,
                op_ln,
                op_cl,
                f"{rule_prefix}_UNCLOSED_DELIM",
                f"Niezamknięty znak '{op_ch}' (brak '{pairs[op_ch]}').",
                f"Unclosed '{op_ch}' (missing '{pairs[op_ch]}').",
                lines,
            )
        )
    return issues


class _HtmlAuditParser(HTMLParser):
    """Analizator struktury HTML sprawdzający pary tagów oraz zgodność z CSP."""

    def __init__(self, rel_path: str, full_path: str, lines: list[str], lang_code: str) -> None:
        super().__init__(convert_charrefs=False)
        self.rel_path = rel_path
        self.full_path = full_path
        self.lines = lines
        self.lang_code = lang_code
        self.issues: list[dict] = []
        self.stack: list[tuple[str, int, int]] = []
        self.seen_ids: dict[str, int] = {}
        self.has_doctype = False
        self.has_html_tag = False
        self.has_html_lang = False
        self.has_meta_charset = False
        self.has_title = False
        self.html_tag_line = 1

    def _add(
        self, severity: str, lineno: int, col: int, rule: str, msg_pl: str, msg_en: str
    ) -> None:
        self.issues.append(
            _make_issue(
                severity,
                self.lang_code,
                self.rel_path,
                self.full_path,
                lineno,
                col,
                rule,
                msg_pl,
                msg_en,
                self.lines,
            )
        )

    def _in_foreign(self) -> bool:
        return any(name in HTML_FOREIGN_ROOTS for name, _, _ in self.stack)

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower().startswith("doctype"):
            self.has_doctype = True

    def _check_attrs(
        self, tag: str, attrs: list[tuple[str, str | None]], lineno: int, col: int
    ) -> None:
        attr_map: dict[str, str | None] = {}
        for k, v in attrs:
            kl = k.lower()
            attr_map[kl] = v
            if kl == "style":
                self._add(
                    "WARNING",
                    lineno,
                    col,
                    "HTML_CSP_STYLE_ATTR",
                    f"Inline style=\"...\" w <{tag}> może łamać CSP bez unsafe-inline.",
                    f"Inline style=\"...\" on <{tag}> may violate CSP without unsafe-inline.",
                )
            elif kl.startswith("on") and len(kl) > 2:
                self._add(
                    "WARNING",
                    lineno,
                    col,
                    "HTML_CSP_EVENT",
                    f"Inline handler zdarzenia '{kl}' w <{tag}> (CSP bez unsafe-inline).",
                    f"Inline event handler '{kl}' on <{tag}> (CSP without unsafe-inline).",
                )
            elif kl == "id" and v:
                if v in self.seen_ids:
                    prev_ln = self.seen_ids[v]
                    self._add(
                        "WARNING",
                        lineno,
                        col,
                        "HTML_DUP_ID",
                        f"Duplikat id=\"{v}\" (wcześniej w linii {prev_ln}).",
                        f"Duplicate id=\"{v}\" (first seen at line {prev_ln}).",
                    )
                else:
                    self.seen_ids[v] = lineno

        if tag == "html":
            self.has_html_tag = True
            self.html_tag_line = lineno
            if attr_map.get("lang"):
                self.has_html_lang = True

        if tag == "meta":
            if attr_map.get("charset"):
                self.has_meta_charset = True
            http_eq = (attr_map.get("http-equiv") or "").strip().lower()
            content = (attr_map.get("content") or "").lower()
            if http_eq == "content-type" and "charset=" in content:
                self.has_meta_charset = True
            if http_eq == "content-security-policy":
                if "unsafe-inline" in content or "unsafe-eval" in content:
                    self._add(
                        "WARNING",
                        lineno,
                        col,
                        "HTML_CSP_UNSAFE",
                        "Nagłówek meta CSP zawiera 'unsafe-inline' lub 'unsafe-eval'.",
                        "Meta CSP directive contains 'unsafe-inline' or 'unsafe-eval'.",
                    )

        if tag == "img" and "alt" not in attr_map:
            self._add(
                "WARNING",
                lineno,
                col,
                "HTML_IMG_ALT",
                "Tag <img> nie ma atrybutu alt.",
                "<img> tag is missing the alt attribute.",
            )

        if tag == "a":
            target = (attr_map.get("target") or "").strip().lower()
            if target == "_blank":
                rel_tokens = set((attr_map.get("rel") or "").lower().split())
                if not (rel_tokens & {"noopener", "noreferrer"}):
                    self._add(
                        "WARNING",
                        lineno,
                        col,
                        "HTML_TARGET_BLANK",
                        "Link target=\"_blank\" bez rel=\"noopener\" lub \"noreferrer\".",
                        "Link with target=\"_blank\" lacks rel=\"noopener\" or \"noreferrer\".",
                    )

        if tag == "script":
            stype = (attr_map.get("type") or "").strip().lower()
            has_src = "src" in attr_map and bool((attr_map.get("src") or "").strip())
            if not has_src and stype not in HTML_SAFE_SCRIPT_TYPES:
                self._add(
                    "WARNING",
                    lineno,
                    col,
                    "HTML_CSP_SCRIPT",
                    "Inline <script> bez src (wymaga hash/nonce przy ścisłym CSP).",
                    "Inline <script> without src (needs hash/nonce under strict CSP).",
                )

        if tag == "style":
            self._add(
                "WARNING",
                lineno,
                col,
                "HTML_CSP_STYLE_TAG",
                "Inline blok <style> może łamać CSP bez unsafe-inline.",
                "Inline <style> block may violate CSP without unsafe-inline.",
            )

        if tag == "title" and not self._in_foreign():
            self.has_title = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        ln, cl = self.getpos()
        self._check_attrs(tag_l, attrs, ln, cl + 1)
        if tag_l not in HTML_VOID_ELEMENTS:
            self.stack.append((tag_l, ln, cl + 1))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        ln, cl = self.getpos()
        self._check_attrs(tag_l, attrs, ln, cl + 1)
        if tag_l not in HTML_VOID_ELEMENTS and not self._in_foreign():
            self._add(
                "WARNING",
                ln,
                cl + 1,
                "HTML_SELF_CLOSE",
                f"Nie-pusty element <{tag_l} /> zapisany jako samozamykający (użyj </{tag_l}>).",
                f"Non-void element <{tag_l} /> self-closed (use explicit </{tag_l}>).",
            )

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        ln, cl = self.getpos()
        if tag_l in HTML_VOID_ELEMENTS:
            self._add(
                "WARNING",
                ln,
                cl + 1,
                "HTML_VOID_CLOSE",
                f"Element pusty <{tag_l}> nie powinien mieć tagu zamykającego </{tag_l}>.",
                f"Void element <{tag_l}> must not have a closing </{tag_l}> tag.",
            )
            return

        if self.stack and self.stack[-1][0] == tag_l:
            self.stack.pop()
            return

        match_idx = None
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == tag_l:
                match_idx = idx
                break

        if match_idx is not None:
            for open_tag, open_ln, open_cl in reversed(self.stack[match_idx + 1 :]):
                self._add(
                    "ERROR",
                    open_ln,
                    open_cl,
                    "HTML_MISMATCH",
                    f"Tag <{open_tag}> nie został zamknięty przed </{tag_l}> (linia {ln}).",
                    f"Tag <{open_tag}> was not closed before </{tag_l}> (line {ln}).",
                )
            del self.stack[match_idx:]
        else:
            self._add(
                "ERROR",
                ln,
                cl + 1,
                "HTML_UNEXPECTED_CLOSE",
                f"Nieoczekiwany tag zamykający </{tag_l}> (brak otwartego <{tag_l}>).",
                f"Unexpected closing tag </{tag_l}> (no matching open <{tag_l}>).",
            )

    def finalize(self) -> list[dict]:
        for open_tag, open_ln, open_cl in self.stack:
            self._add(
                "ERROR",
                open_ln,
                open_cl,
                "HTML_UNCLOSED",
                f"Niezamknięty tag <{open_tag}> (brak </{open_tag}>).",
                f"Unclosed tag <{open_tag}> (missing </{open_tag}>).",
            )

        # Kontrola nagłówków dokumentu tylko wtedy, gdy plik wygląda na pełną stronę HTML
        if self.has_html_tag or self.has_doctype:
            if not self.has_doctype:
                self._add(
                    "INFO",
                    1,
                    1,
                    "HTML_NO_DOCTYPE",
                    "Brak deklaracji <!DOCTYPE html>.",
                    "Missing <!DOCTYPE html> declaration.",
                )
            if self.has_html_tag and not self.has_html_lang:
                self._add(
                    "WARNING",
                    self.html_tag_line,
                    1,
                    "HTML_NO_LANG",
                    "Tag <html> nie posiada atrybutu lang=\"...\".",
                    "<html> tag is missing the lang=\"...\" attribute.",
                )
            if not self.has_meta_charset:
                self._add(
                    "WARNING",
                    1,
                    1,
                    "HTML_NO_CHARSET",
                    "Brak deklaracji kodowania <meta charset=\"utf-8\">.",
                    "Missing <meta charset=\"utf-8\"> declaration.",
                )
            if not self.has_title:
                self._add(
                    "INFO",
                    1,
                    1,
                    "HTML_NO_TITLE",
                    "Brak tagu <title> w dokumencie HTML.",
                    "Missing <title> tag in HTML document.",
                )
        return self.issues


def _check_html_broken_brackets(
    html_text: str, rel_path: str, full_path: str, lines: list[str], lang_code: str
) -> list[dict]:
    """Wykrywa urwane tagi HTML typu '</p' albo '<div class=\"x\"' bez domknięcia '>'."""
    issues: list[dict] = []
    # Maskujemy komentarze oraz bloki script/style (zachowując linie)
    masked = re.sub(
        r"<!--.*?-->",
        lambda m: _blank_keep_newlines(m.group(0)),
        html_text,
        flags=re.S,
    )
    masked = re.sub(
        r"<(script|style)\b[^>]*>.*?</\1\s*>",
        lambda m: _blank_keep_newlines(m.group(0)),
        masked,
        flags=re.S | re.I,
    )

    n = len(masked)
    i = 0
    while i < n:
        pos = masked.find("<", i)
        if pos == -1:
            break
        nxt = masked[pos + 1 : pos + 2]
        if not nxt or not (nxt.isalpha() or nxt in ("/", "!")):
            i = pos + 1
            continue
        # Skanujemy do '>' z uwzględnieniem cudzysłowów w atrybutach
        j = pos + 1
        quote_ch = ""
        found_close = False
        hit_nested = False
        while j < n:
            ch = masked[j]
            if quote_ch:
                if ch == quote_ch:
                    quote_ch = ""
            else:
                if ch in ("'", '"'):
                    quote_ch = ch
                elif ch == ">":
                    found_close = True
                    break
                elif ch == "<":
                    hit_nested = True
                    break
            j += 1
        if not found_close:
            ln, cl = _offset_to_line_col(masked, pos)
            reason_pl = (
                "napotkano kolejny '<' przed '>'" if hit_nested else "koniec pliku przed '>'"
            )
            reason_en = (
                "encountered another '<' before '>'" if hit_nested else "EOF before '>'"
            )
            issues.append(
                _make_issue(
                    "ERROR",
                    lang_code,
                    rel_path,
                    full_path,
                    ln,
                    cl,
                    "HTML_BROKEN_TAG",
                    f"Niedomknięty tag HTML (brak '>', {reason_pl}).",
                    f"Malformed HTML tag (missing '>', {reason_en}).",
                    lines,
                )
            )
            i = j
        else:
            i = j + 1
    return issues


def _audit_html_fragment(
    html_text: str, rel_path: str, full_path: str, lines: list[str], lang_code: str
) -> list[dict]:
    issues: list[dict] = []
    if "<!--" in html_text:
        unclosed_pos = html_text.rfind("<!--")
        if html_text.find("-->", unclosed_pos + 4) == -1:
            ln, cl = _offset_to_line_col(html_text, unclosed_pos)
            issues.append(
                _make_issue(
                    "ERROR",
                    lang_code,
                    rel_path,
                    full_path,
                    ln,
                    cl,
                    "HTML_UNCLOSED_COMMENT",
                    "Niezamknięty komentarz HTML (brak '-->').",
                    "Unclosed HTML comment (missing '-->').",
                    lines,
                )
            )

    issues.extend(_check_html_broken_brackets(html_text, rel_path, full_path, lines, lang_code))

    parser = _HtmlAuditParser(rel_path, full_path, lines, lang_code)
    parser.feed(html_text)
    parser.close()
    issues.extend(parser.finalize())
    return issues


def _audit_common_hygiene(
    raw_bytes: bytes,
    text: str,
    lines: list[str],
    lang_code: str,
    rel_path: str,
    full_path: str,
    max_line_len: int,
    skip_indent_lines: set[int] | None = None,
) -> list[dict]:
    issues: list[dict] = []
    skip_set = skip_indent_lines or set()

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        sev = "ERROR" if lang_code == "PHP" else "WARNING"
        issues.append(
            _make_issue(
                sev,
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_BOM",
                "Plik zawiera UTF-8 BOM (w PHP psuje header()/session_start())."
                if lang_code == "PHP"
                else "Plik zawiera znacznik UTF-8 BOM (zalecany czysty UTF-8).",
                "File contains UTF-8 BOM (breaks header()/session_start() in PHP)."
                if lang_code == "PHP"
                else "File contains UTF-8 BOM (plain UTF-8 recommended).",
                lines,
            )
        )

    crlf_count = raw_bytes.count(b"\r\n")
    bare_lf_count = raw_bytes.count(b"\n") - crlf_count
    bare_cr_count = raw_bytes.count(b"\r") - crlf_count
    if (crlf_count > 0 and bare_lf_count > 0) or bare_cr_count > 0:
        issues.append(
            _make_issue(
                "WARNING",
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_EOL_MIX",
                f"Mieszane zakończenia linii (CRLF: {crlf_count}, LF: {bare_lf_count}, CR: {bare_cr_count}).",
                f"Mixed line endings (CRLF: {crlf_count}, LF: {bare_lf_count}, CR: {bare_cr_count}).",
                lines,
            )
        )

    if text and not text.endswith("\n"):
        issues.append(
            _make_issue(
                "INFO",
                lang_code,
                rel_path,
                full_path,
                max(1, len(lines)),
                1,
                "COMMON_EOF_NL",
                "Brak pustego znaku nowej linii na końcu pliku.",
                "Missing trailing newline at end of file.",
                lines,
            )
        )

    tab_reported = 0
    trail_reported = 0
    indent_reported = 0
    long_reported = 0
    max_per_rule = 25

    for idx, line in enumerate(lines, start=1):
        if "\t" in line:
            tab_reported += 1
            if tab_reported <= max_per_rule:
                issues.append(
                    _make_issue(
                        "WARNING",
                        lang_code,
                        rel_path,
                        full_path,
                        idx,
                        line.index("\t") + 1,
                        "COMMON_TAB",
                        "Znak tabulatora (\\t) — zalecane wcięcia 4 spacjami.",
                        "Tab character (\\t) found — 4-space indentation recommended.",
                        lines,
                    )
                )
        elif idx not in skip_set:
            stripped = line.lstrip(" ")
            lead_spaces = len(line) - len(stripped)
            # Ignorujemy komentarze JSDoc/CSS zaczynające się od '* ' (wcięcie +1 spacja)
            is_doc_star = stripped.startswith("*") and lead_spaces % 4 == 1
            if lead_spaces > 0 and stripped and lead_spaces % 4 != 0 and not is_doc_star:
                indent_reported += 1
                if indent_reported <= max_per_rule:
                    issues.append(
                        _make_issue(
                            "INFO",
                            lang_code,
                            rel_path,
                            full_path,
                            idx,
                            1,
                            "COMMON_INDENT",
                            f"Wcięcie {lead_spaces} sp. nie jest wielokrotnością 4.",
                            f"Indentation of {lead_spaces} spaces is not a multiple of 4.",
                            lines,
                        )
                    )

        if line.rstrip(" \t") != line:
            trail_reported += 1
            if trail_reported <= max_per_rule:
                issues.append(
                    _make_issue(
                        "INFO",
                        lang_code,
                        rel_path,
                        full_path,
                        idx,
                        len(line.rstrip(" \t")) + 1,
                        "COMMON_TRAILING_WS",
                        "Nadmiarowe spacje na końcu linii.",
                        "Trailing whitespace at end of line.",
                        lines,
                    )
                )

        if max_line_len > 0 and len(line) > max_line_len:
            long_reported += 1
            if long_reported <= 15:
                issues.append(
                    _make_issue(
                        "INFO",
                        lang_code,
                        rel_path,
                        full_path,
                        idx,
                        max_line_len + 1,
                        "COMMON_LONG_LINE",
                        f"Długa linia ({len(line)} zn., limit {max_line_len}).",
                        f"Long line ({len(line)} chars, limit {max_line_len}).",
                        lines,
                    )
                )

        if _ABS_PATH_RE.search(line):
            issues.append(
                _make_issue(
                    "WARNING",
                    lang_code,
                    rel_path,
                    full_path,
                    idx,
                    1,
                    "COMMON_ABS_PATH",
                    "Wykryto bezwzględną ścieżkę lokalnego użytkownika.",
                    "Hardcoded local user absolute path detected.",
                    lines,
                )
            )

        m_mark = _MARKER_RE.search(line)
        if m_mark:
            issues.append(
                _make_issue(
                    "INFO",
                    lang_code,
                    rel_path,
                    full_path,
                    idx,
                    m_mark.start() + 1,
                    "COMMON_MARKER",
                    f"Znacznik roboczy '{m_mark.group(1)}' w kodzie.",
                    f"Work marker '{m_mark.group(1)}' found in code.",
                    lines,
                )
            )

    if tab_reported > max_per_rule:
        issues.append(
            _make_issue(
                "WARNING",
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_TAB",
                f"Łącznie linii z tabulatorem: {tab_reported} (pokazano {max_per_rule}).",
                f"Total lines with tabs: {tab_reported} (showing {max_per_rule}).",
                lines,
            )
        )
    if trail_reported > max_per_rule:
        issues.append(
            _make_issue(
                "INFO",
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_TRAILING_WS",
                f"Łącznie linii z końcowymi spacjami: {trail_reported} (pokazano {max_per_rule}).",
                f"Total lines with trailing spaces: {trail_reported} (showing {max_per_rule}).",
                lines,
            )
        )
    if indent_reported > max_per_rule:
        issues.append(
            _make_issue(
                "INFO",
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_INDENT",
                f"Łącznie linii z niestandardowym wcięciem: {indent_reported} (pokazano {max_per_rule}).",
                f"Total lines with non-4-space indent: {indent_reported} (showing {max_per_rule}).",
                lines,
            )
        )
    return issues


def _python_skip_indent_lines(text: str) -> set[int]:
    """Wyznacza linie wewnątrz wieloliniowych stringów i nawiasów w Pythonie."""
    skip: set[int] = set()
    bracket_depth = 0
    try:
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        for tok in tokens:
            t_type, t_str, start, end, _ = tok
            if bracket_depth > 0:
                for ln in range(start[0], end[0] + 1):
                    skip.add(ln)
            if t_type == tokenize.OP:
                if t_str in ("(", "[", "{"):
                    bracket_depth += 1
                elif t_str in (")", "]", "}"):
                    bracket_depth = max(0, bracket_depth - 1)
            elif t_type == tokenize.STRING and end[0] > start[0]:
                for ln in range(start[0] + 1, end[0] + 1):
                    skip.add(ln)
    except (tokenize.TokenError, IndentationError):
        pass
    return skip


def _audit_python(
    text: str, rel_path: str, full_path: str, lines: list[str]
) -> list[dict]:
    issues: list[dict] = []
    try:
        tree = ast.parse(text, filename=rel_path)
    except SyntaxError as err:
        issues.append(
            _make_issue(
                "ERROR",
                "PY",
                rel_path,
                full_path,
                err.lineno or 1,
                err.offset or 1,
                "PY_SYNTAX",
                f"Błąd składni Python: {err.msg}",
                f"Python syntax error: {err.msg}",
                lines,
            )
        )
        return issues

    def _add(sev: str, node: ast.AST, rule: str, pl: str, en: str) -> None:
        issues.append(
            _make_issue(
                sev,
                "PY",
                rel_path,
                full_path,
                getattr(node, "lineno", 1),
                getattr(node, "col_offset", 0) + 1,
                rule,
                pl,
                en,
                lines,
            )
        )

    def _check_dup_defs(body: list[ast.stmt]) -> None:
        seen_defs: dict[str, int] = {}
        for stmt in body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if stmt.name in seen_defs:
                    _add(
                        "WARNING",
                        stmt,
                        "PY_DUP_DEF",
                        f"Duplikat definicji '{stmt.name}' (wcześniej linia {seen_defs[stmt.name]}).",
                        f"Duplicate definition '{stmt.name}' (earlier at line {seen_defs[stmt.name]}).",
                    )
                else:
                    seen_defs[stmt.name] = stmt.lineno
                if isinstance(stmt, ast.ClassDef):
                    _check_dup_defs(stmt.body)

    _check_dup_defs(tree.body)

    imported_names: list[tuple[str, ast.AST]] = []
    all_exports: set[str] = set()
    used_names: set[str] = set()
    string_hints: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "__all__":
                    if isinstance(node.value, (ast.List, ast.Tuple, ast.Set)):
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                all_exports.add(elt.value)

        elif isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if not bound.startswith("_"):
                    imported_names.append((bound, node))

        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    _add(
                        "WARNING",
                        node,
                        "PY_WILDCARD_IMPORT",
                        f"Unikaj importu gwiazdkowego 'from {node.module or ''} import *'.",
                        f"Avoid wildcard import 'from {node.module or ''} import *'.",
                    )
                else:
                    bound = alias.asname or alias.name
                    if not bound.startswith("_"):
                        imported_names.append((bound, node))

        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used_names.add(node.id)

        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            string_hints.append(node.value)

        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                _add(
                    "WARNING",
                    node,
                    "PY_BARE_EXCEPT",
                    "Gołe 'except:' łapie także KeyboardInterrupt i SystemExit.",
                    "Bare 'except:' also catches KeyboardInterrupt and SystemExit.",
                )
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                _add(
                    "INFO",
                    node,
                    "PY_EMPTY_EXCEPT",
                    "Blok except wycisza wyjątek instrukcją pass.",
                    "Except block silently suppresses exception with pass.",
                )

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_ln = getattr(node, "end_lineno", node.lineno)
            if end_ln - node.lineno > 120:
                _add(
                    "INFO",
                    node,
                    "PY_LONG_FUNC",
                    f"Funkcja '{node.name}' ma {end_ln - node.lineno + 1} linii (>120).",
                    f"Function '{node.name}' spans {end_ln - node.lineno + 1} lines (>120).",
                )
            all_defs = list(node.args.defaults) + [
                d for d in node.args.kw_defaults if d is not None
            ]
            for d_node in all_defs:
                is_mut_lit = isinstance(d_node, (ast.List, ast.Dict, ast.Set))
                is_mut_call = (
                    isinstance(d_node, ast.Call)
                    and isinstance(d_node.func, ast.Name)
                    and d_node.func.id in ("list", "dict", "set")
                )
                if is_mut_lit or is_mut_call:
                    _add(
                        "WARNING",
                        d_node,
                        "PY_MUTABLE_DEFAULT",
                        f"Mutowalny argument domyślny w funkcji '{node.name}'.",
                        f"Mutable default argument in function '{node.name}'.",
                    )

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                _add(
                    "WARNING",
                    node,
                    "PY_SECURITY",
                    f"Ryzykowne wywołanie {node.func.id}() — sprawdź źródło danych.",
                    f"Risky call to {node.func.id}() — verify input source.",
                )
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                mod = node.func.value.id
                attr = node.func.attr
                if mod == "os" and attr == "system":
                    _add(
                        "WARNING",
                        node,
                        "PY_SECURITY",
                        "os.system() jest podatne na wstrzykiwanie poleceń (użyj subprocess).",
                        "os.system() is prone to command injection (prefer subprocess).",
                    )
                elif mod == "pickle" and attr in ("load", "loads"):
                    _add(
                        "WARNING",
                        node,
                        "PY_SECURITY",
                        f"pickle.{attr}() na niezaufanych danych grozi wykonaniem kodu.",
                        f"pickle.{attr}() on untrusted data risks code execution.",
                    )
                elif mod == "yaml" and attr == "load":
                    has_loader = any(kw.arg == "Loader" for kw in node.keywords)
                    if not has_loader:
                        _add(
                            "WARNING",
                            node,
                            "PY_SECURITY",
                            "yaml.load() bez bezpiecznego Loadera (użyj safe_load).",
                            "yaml.load() without safe Loader (use safe_load).",
                        )
                elif mod == "subprocess":
                    for kw in node.keywords:
                        if (
                            kw.arg == "shell"
                            and isinstance(kw.value, ast.Constant)
                            and kw.value.value is True
                        ):
                            _add(
                                "WARNING",
                                node,
                                "PY_SECURITY",
                                "Wywołanie subprocess z shell=True zwiększa ryzyko injection.",
                                "subprocess call with shell=True increases injection risk.",
                            )

    if Path(rel_path).name != "__init__.py":
        ann_blob = " ".join(string_hints)
        for name, imp_node in imported_names:
            if name in used_names or name in all_exports:
                continue
            if ann_blob and re.search(rf"\b{re.escape(name)}\b", ann_blob):
                continue
            _add(
                "INFO",
                imp_node,
                "PY_UNUSED_IMPORT",
                f"Prawdopodobnie nieużywany import '{name}'.",
                f"Possibly unused import '{name}'.",
            )
    return issues


def _mask_css(text: str) -> tuple[str, str, list[tuple[int, int, str, str, str]]]:
    """Zwraca (css_no_comments, css_code_only, błędy_leksera)."""
    n = len(text)
    i = 0
    no_comm: list[str] = []
    code_only: list[str] = []
    errs: list[tuple[int, int, str, str, str]] = []

    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                ln, cl = _offset_to_line_col(text, i)
                errs.append(
                    (
                        ln,
                        cl,
                        "CSS_UNCLOSED_COMMENT",
                        "Niezamknięty komentarz CSS (brak '*/').",
                        "Unclosed CSS comment (missing '*/').",
                    )
                )
                blank = _blank_keep_newlines(text[i:])
                no_comm.append(blank)
                code_only.append(blank)
                break
            blank = _blank_keep_newlines(text[i : end + 2])
            no_comm.append(blank)
            code_only.append(blank)
            i = end + 2
        elif ch in ("'", '"'):
            start = i
            quote_ch = ch
            i += 1
            closed = False
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote_ch:
                    i += 1
                    closed = True
                    break
                i += 1
            seg = text[start:i]
            no_comm.append(seg)
            code_only.append(_blank_keep_newlines(seg))
            if not closed:
                ln, cl = _offset_to_line_col(text, start)
                errs.append(
                    (
                        ln,
                        cl,
                        "CSS_UNCLOSED_STR",
                        f"Niezamknięty ciąg znaków {quote_ch}... w CSS.",
                        f"Unclosed string literal {quote_ch}... in CSS.",
                    )
                )
        else:
            no_comm.append(ch)
            code_only.append(ch)
            i += 1

    return "".join(no_comm), "".join(code_only), errs


def _audit_css(
    text: str, rel_path: str, full_path: str, lines: list[str]
) -> list[dict]:
    issues: list[dict] = []
    no_comm, code_only, lex_errs = _mask_css(text)

    for ln, cl, rule, pl, en in lex_errs:
        issues.append(_make_issue("ERROR", "CSS", rel_path, full_path, ln, cl, rule, pl, en, lines))

    issues.extend(
        _check_balanced_delimiters(
            code_only, "CSS", rel_path, full_path, lines, "CSS", {"{": "}", "(": ")"}
        )
    )

    for m_http in _CSS_HTTP_RE.finditer(no_comm):
        ln, cl = _offset_to_line_col(no_comm, m_http.start())
        issues.append(
            _make_issue(
                "WARNING",
                "CSS",
                rel_path,
                full_path,
                ln,
                cl,
                "CSS_HTTP_URL",
                "Nieszyfrowany zasób http:// w CSS (ryzyko mixed content).",
                "Insecure http:// URL in CSS (mixed content risk).",
                lines,
            )
        )

    # Analiza płaskich bloków reguł { ... } bez zagnieżdżonych '{'
    for m_block in re.finditer(r"\{([^{}]*)\}", code_only):
        inner = m_block.group(1)
        block_start_ln, block_start_cl = _offset_to_line_col(code_only, m_block.start())
        if not inner.strip():
            issues.append(
                _make_issue(
                    "INFO",
                    "CSS",
                    rel_path,
                    full_path,
                    block_start_ln,
                    block_start_cl,
                    "CSS_EMPTY_BLOCK",
                    "Pusty blok reguły CSS { }.",
                    "Empty CSS rule block { }.",
                    lines,
                )
            )
            continue

        # Walidacja właściwości i wartości linia po linii wewnątrz bloku
        block_abs_start = m_block.start(1)
        inner_lines = inner.split("\n")
        seen_props: dict[str, int] = {}
        cur_offset = block_abs_start
        for idx, b_line in enumerate(inner_lines):
            ln, _ = _offset_to_line_col(code_only, cur_offset)
            cur_offset += len(b_line) + 1
            stripped = b_line.strip()
            if not stripped:
                continue

            if "!important" in stripped.lower():
                issues.append(
                    _make_issue(
                        "INFO",
                        "CSS",
                        rel_path,
                        full_path,
                        ln,
                        1,
                        "CSS_IMPORTANT",
                        "Użycie !important utrudnia utrzymanie kaskady CSS.",
                        "Usage of !important complicates CSS cascade maintenance.",
                        lines,
                    )
                )

            m_decl = _CSS_DECL_RE.match(b_line)
            if m_decl:
                val_part = m_decl.group(1).strip()
                prop_name = stripped.split(":", 1)[0].strip().lower()
                # Pomijamy pseudoklasy typu a:hover (brak ';' i dalszy tekst jest selektorem)
                if not prop_name.startswith("&") and prop_name != "":
                    if val_part.endswith(";"):
                        if prop_name in seen_props:
                            issues.append(
                                _make_issue(
                                    "INFO",
                                    "CSS",
                                    rel_path,
                                    full_path,
                                    ln,
                                    1,
                                    "CSS_DUP_PROP",
                                    f"Powtórzona właściwość '{prop_name}' (wcześniej linia {seen_props[prop_name]}).",
                                    f"Repeated property '{prop_name}' (earlier at line {seen_props[prop_name]}).",
                                    lines,
                                )
                            )
                        else:
                            seen_props[prop_name] = ln
                    elif (
                        idx + 1 < len(inner_lines)
                        and not val_part.endswith((",", "(", ":"))
                        and _CSS_DECL_RE.match(inner_lines[idx + 1])
                    ):
                        issues.append(
                            _make_issue(
                                "WARNING",
                                "CSS",
                                rel_path,
                                full_path,
                                ln,
                                len(b_line) + 1,
                                "CSS_MISSING_SEMI",
                                f"Prawdopodobny brak średnika ';' na końcu deklaracji '{prop_name}'.",
                                f"Likely missing semicolon ';' at end of '{prop_name}' declaration.",
                                lines,
                            )
                        )

                    for m_hex in _HEX_VAL_RE.finditer(val_part):
                        hx = m_hex.group(1)
                        is_valid_hex = len(hx) in (3, 4, 6, 8) and all(
                            c in "0123456789abcdefABCDEF" for c in hx
                        )
                        if not is_valid_hex:
                            issues.append(
                                _make_issue(
                                    "WARNING",
                                    "CSS",
                                    rel_path,
                                    full_path,
                                    ln,
                                    1,
                                    "CSS_BAD_HEX",
                                    f"Podejrzany kolor szesnastkowy '#{hx}'.",
                                    f"Invalid or suspicious hex color '#{hx}'.",
                                    lines,
                                )
                            )
    return issues


def _scan_and_mask_php(
    text: str, rel_path: str, full_path: str, lines: list[str]
) -> dict:
    """Rozdziela PHP i HTML w jednym pliku, zachowując dokładne numery linii."""
    n = len(text)
    i = 0
    in_php = False
    php_blocks = 0
    last_close_pos = -1

    html_buf: list[str] = []
    php_no_comm: list[str] = []
    php_code: list[str] = []
    issues: list[dict] = []

    def _add(sev: str, pos: int, rule: str, pl: str, en: str) -> None:
        ln, cl = _offset_to_line_col(text, pos)
        issues.append(_make_issue(sev, "PHP", rel_path, full_path, ln, cl, rule, pl, en, lines))

    while i < n:
        if not in_php:
            pos = text.find("<?", i)
            if pos == -1:
                seg = text[i:]
                html_buf.append(seg)
                blank = _blank_keep_newlines(seg)
                php_no_comm.append(blank)
                php_code.append(blank)
                break

            before = text[i:pos]
            html_buf.append(before)
            blank_b = _blank_keep_newlines(before)
            php_no_comm.append(blank_b)
            php_code.append(blank_b)

            after5 = text[pos : pos + 5].lower()
            next5 = text[pos + 5 : pos + 6]
            if after5 == "<?php" and (not next5 or not (next5.isalnum() or next5 == "_")):
                in_php = True
                php_blocks += 1
                html_buf.append("     ")
                php_no_comm.append("     ")
                php_code.append("     ")
                i = pos + 5
            elif text[pos : pos + 3] == "<?=":
                in_php = True
                php_blocks += 1
                html_buf.append("   ")
                php_no_comm.append("   ")
                php_code.append("   ")
                i = pos + 3
            elif after5 == "<?xml" and (not next5 or not (next5.isalnum() or next5 == "_")):
                html_buf.append(text[pos : pos + 5])
                php_no_comm.append("     ")
                php_code.append("     ")
                i = pos + 5
            else:
                _add(
                    "WARNING",
                    pos,
                    "PHP_SHORT_TAG",
                    "Krótki tag otwierający '<?' obniża przenośność (użyj '<?php').",
                    "Short open tag '<?' reduces portability (use '<?php').",
                )
                in_php = True
                php_blocks += 1
                html_buf.append("  ")
                php_no_comm.append("  ")
                php_code.append("  ")
                i = pos + 2
        else:
            # Zamykanie PHP poza stringiem / komentarzem blokowym
            if text[i : i + 2] == "?>":
                in_php = False
                last_close_pos = i + 2
                html_buf.append("  ")
                php_no_comm.append("  ")
                php_code.append("  ")
                i += 2
                continue

            ch = text[i]
            # Komentarz jednoliniowy // lub # (pomijamy atrybuty PHP 8 '#[')
            is_line_comm = (ch == "/" and i + 1 < n and text[i + 1] == "/") or (
                ch == "#" and (i + 1 >= n or text[i + 1] != "[")
            )
            if is_line_comm:
                start = i
                end_nl = text.find("\n", i)
                end_php = text.find("?>", i)
                if end_php != -1 and (end_nl == -1 or end_php < end_nl):
                    seg = text[start:end_php]
                    blank = _blank_keep_newlines(seg)
                    html_buf.append(blank)
                    php_no_comm.append(blank)
                    php_code.append(blank)
                    i = end_php
                elif end_nl != -1:
                    seg = text[start:end_nl]
                    blank = _blank_keep_newlines(seg)
                    html_buf.append(blank)
                    php_no_comm.append(blank)
                    php_code.append(blank)
                    i = end_nl
                else:
                    seg = text[start:]
                    blank = _blank_keep_newlines(seg)
                    html_buf.append(blank)
                    php_no_comm.append(blank)
                    php_code.append(blank)
                    break
                continue

            # Komentarz blokowy /* ... */
            if ch == "/" and i + 1 < n and text[i + 1] == "*":
                end = text.find("*/", i + 2)
                if end == -1:
                    _add(
                        "ERROR",
                        i,
                        "PHP_UNCLOSED_COMMENT",
                        "Niezamknięty komentarz /* ... */ w PHP.",
                        "Unclosed /* ... */ comment in PHP.",
                    )
                    seg = text[i:]
                    blank = _blank_keep_newlines(seg)
                    html_buf.append(blank)
                    php_no_comm.append(blank)
                    php_code.append(blank)
                    break
                seg = text[i : end + 2]
                blank = _blank_keep_newlines(seg)
                html_buf.append(blank)
                php_no_comm.append(blank)
                php_code.append(blank)
                i = end + 2
                continue

            # Heredoc / Nowdoc
            if ch == "<" and text[i : i + 3] == "<<<":
                m_hd = _PHP_HEREDOC_RE.match(text, i)
                if m_hd:
                    label = m_hd.group(2)
                    start = i
                    j = m_hd.end()
                    close_re = re.compile(rf"^[ \t]*{re.escape(label)}\b", re.M)
                    m_cl = close_re.search(text, j)
                    if m_cl:
                        end_pos = m_cl.end()
                    else:
                        _add(
                            "ERROR",
                            start,
                            "PHP_UNCLOSED_STR",
                            f"Niezamknięty blok heredoc/nowdoc '<<<{label}'.",
                            f"Unclosed heredoc/nowdoc block '<<<{label}'.",
                        )
                        end_pos = n
                    seg = text[start:end_pos]
                    blank = _blank_keep_newlines(seg)
                    html_buf.append(blank)
                    php_no_comm.append(seg)
                    php_code.append(blank)
                    i = end_pos
                    continue

            # Stringi '...' oraz "..."
            if ch in ("'", '"'):
                start = i
                quote_ch = ch
                i += 1
                closed = False
                while i < n:
                    if text[i] == "\\":
                        i += 2
                        continue
                    if text[i] == quote_ch:
                        i += 1
                        closed = True
                        break
                    i += 1
                seg = text[start:i]
                blank = _blank_keep_newlines(seg)
                html_buf.append(blank)
                php_no_comm.append(seg)
                php_code.append(blank)
                if not closed:
                    _add(
                        "ERROR",
                        start,
                        "PHP_UNCLOSED_STR",
                        f"Niezamknięty ciąg znaków {quote_ch}... w PHP.",
                        f"Unclosed string literal {quote_ch}... in PHP.",
                    )
                continue

            html_buf.append("\n" if ch == "\n" else " ")
            php_no_comm.append(ch)
            php_code.append(ch)
            i += 1

    return {
        "html_text": "".join(html_buf),
        "php_no_comm": "".join(php_no_comm),
        "php_code": "".join(php_code),
        "php_blocks": php_blocks,
        "last_close_pos": last_close_pos,
        "issues": issues,
    }


def _audit_php(
    text: str,
    rel_path: str,
    full_path: str,
    lines: list[str],
    check_html_in_php: bool,
    php_bin: str | None,
) -> list[dict]:
    parsed = _scan_and_mask_php(text, rel_path, full_path, lines)
    issues: list[dict] = list(parsed["issues"])
    html_text = parsed["html_text"]
    php_no_comm = parsed["php_no_comm"]
    php_code = parsed["php_code"]

    issues.extend(
        _check_balanced_delimiters(
            php_code,
            "PHP",
            rel_path,
            full_path,
            lines,
            "PHP",
            {"{": "}", "(": ")", "[": "]"},
        )
    )

    # Sprawdzenie czystego PHP z zamykającym '?>' i spacjami po nim
    has_html_outside = bool(html_text.strip())
    if parsed["last_close_pos"] != -1 and not has_html_outside:
        tail = text[parsed["last_close_pos"] :]
        if tail.strip() == "":
            if tail:
                ln, cl = _offset_to_line_col(text, parsed["last_close_pos"])
                issues.append(
                    _make_issue(
                        "WARNING",
                        "PHP",
                        rel_path,
                        full_path,
                        ln,
                        cl,
                        "PHP_TRAILING_AFTER_CLOSE",
                        "Białe znaki po końcowym '?>' mogą wywołać błąd headers already sent.",
                        "Whitespace after closing '?>' can trigger headers already sent.",
                        lines,
                    )
                )
            else:
                ln, cl = _offset_to_line_col(text, max(0, parsed["last_close_pos"] - 2))
                issues.append(
                    _make_issue(
                        "INFO",
                        "PHP",
                        rel_path,
                        full_path,
                        ln,
                        cl,
                        "PHP_CLOSING_TAG",
                        "W pliku z samym PHP zaleca się pomijanie końcowego '?>' (PSR-12).",
                        "Omitting closing '?>' is recommended in pure PHP files (PSR-12).",
                        lines,
                    )
                )

    for m in _PHP_DANGER_RE.finditer(php_code):
        ln, cl = _offset_to_line_col(php_code, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_SECURITY",
                f"Ryzykowna funkcja PHP '{m.group(1)}()' — sprawdź walidację danych.",
                f"Risky PHP function '{m.group(1)}()' — verify input validation.",
                lines,
            )
        )

    for m in _PHP_MYSQL_RE.finditer(php_code):
        ln, cl = _offset_to_line_col(php_code, m.start())
        issues.append(
            _make_issue(
                "ERROR",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_DEPRECATED_MYSQL",
                f"Usunięta funkcja '{m.group(1)}()' — użyj PDO lub mysqli.",
                f"Removed function '{m.group(1)}()' — use PDO or mysqli.",
                lines,
            )
        )

    for m in _PHP_DEBUG_RE.finditer(php_code):
        ln, cl = _offset_to_line_col(php_code, m.start())
        issues.append(
            _make_issue(
                "INFO",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_DEBUG",
                f"Pozostałość debugowania '{m.group(1)}()'.",
                f"Debug leftover '{m.group(1)}()'.",
                lines,
            )
        )

    for m in _PHP_HASH_RE.finditer(php_code):
        ln, cl = _offset_to_line_col(php_code, m.start())
        issues.append(
            _make_issue(
                "INFO",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_WEAK_HASH",
                f"Słaby algorytm '{m.group(1)}()' (do haseł używaj password_hash()).",
                f"Weak hash '{m.group(1)}()' (use password_hash() for passwords).",
                lines,
            )
        )

    for m in _PHP_ECHO_SUPER_RE.finditer(php_code):
        ln, cl = _offset_to_line_col(php_code, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_XSS_RISK",
                "Bezpośrednie wypisywanie danych z żądania (użyj htmlspecialchars).",
                "Direct output of request input (escape with htmlspecialchars).",
                lines,
            )
        )

    for m in _PHP_CSP_RE.finditer(php_no_comm):
        ln, cl = _offset_to_line_col(php_no_comm, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_CSP_UNSAFE",
                f"Nagłówek CSP w PHP zawiera '{m.group(1)}'.",
                f"PHP CSP header contains '{m.group(1)}'.",
                lines,
            )
        )

    for m in _PHP_DISP_ERR_RE.finditer(php_no_comm):
        ln, cl = _offset_to_line_col(php_no_comm, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_DISPLAY_ERRORS",
                "Włączone display_errors w kodzie (ryzyko ujawnienia ścieżek na produkcji).",
                "display_errors enabled in code (may leak server paths in production).",
                lines,
            )
        )

    for m in _PHP_NO_SSL_RE.finditer(php_no_comm):
        ln, cl = _offset_to_line_col(php_no_comm, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_SSL_OFF",
                "Wyłączona weryfikacja certyfikatu SSL w cURL (CURLOPT_SSL_VERIFYPEER).",
                "Disabled SSL certificate check in cURL (CURLOPT_SSL_VERIFYPEER).",
                lines,
            )
        )

    for m in _PHP_LOC_HTTP_RE.finditer(php_no_comm):
        ln, cl = _offset_to_line_col(php_no_comm, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "PHP",
                rel_path,
                full_path,
                ln,
                cl,
                "PHP_HTTP_REDIRECT",
                "Przekierowanie Location na nieszyfrowane http://.",
                "Location redirect uses insecure http://.",
                lines,
            )
        )

    # Kontrola HTML obecnego w szablonie PHP poza blokami <?php ... ?>
    if check_html_in_php and "<" in html_text and re.search(r"<[A-Za-z/!]", html_text):
        issues.extend(_audit_html_fragment(html_text, rel_path, full_path, lines, "PHP"))

    # Opcjonalna kontrola składni przez lokalne CLI php -l
    if php_bin:
        try:
            proc = subprocess.run(  # nosec B603
                [php_bin, "-l", full_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if proc.returncode != 0:
                raw_out = (proc.stdout + " " + proc.stderr).strip()
                m_ln = re.search(r"on line\s+(\d+)", raw_out, re.I)
                err_ln = int(m_ln.group(1)) if m_ln else 1
                msg = raw_out.splitlines()[0][:180] if raw_out else "PHP lint error"
                issues.append(
                    _make_issue(
                        "ERROR",
                        "PHP",
                        rel_path,
                        full_path,
                        err_ln,
                        1,
                        "PHP_LINT",
                        f"Błąd składni (php -l): {msg}",
                        f"Syntax error (php -l): {msg}",
                        lines,
                    )
                )
        except (OSError, subprocess.SubprocessError):
            pass

    return issues


def _mask_js(text: str) -> tuple[str, str, list[tuple[int, int, str, str, str]]]:
    n = len(text)
    i = 0
    no_comm: list[str] = []
    code_only: list[str] = []
    errs: list[tuple[int, int, str, str, str]] = []
    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            end_nl = text.find("\n", i)
            seg = text[i:] if end_nl == -1 else text[i:end_nl]
            blank = _blank_keep_newlines(seg)
            no_comm.append(blank)
            code_only.append(blank)
            i = n if end_nl == -1 else end_nl
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                ln, cl = _offset_to_line_col(text, i)
                errs.append(
                    (
                        ln,
                        cl,
                        "JS_UNCLOSED_COMMENT",
                        "Niezamknięty komentarz /* ... */ w JS.",
                        "Unclosed /* ... */ comment in JS.",
                    )
                )
                blank = _blank_keep_newlines(text[i:])
                no_comm.append(blank)
                code_only.append(blank)
                break
            blank = _blank_keep_newlines(text[i : end + 2])
            no_comm.append(blank)
            code_only.append(blank)
            i = end + 2
        elif ch in ("'", '"', "`"):
            start = i
            quote_ch = ch
            i += 1
            closed = False
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote_ch:
                    i += 1
                    closed = True
                    break
                i += 1
            seg = text[start:i]
            no_comm.append(seg)
            code_only.append(_blank_keep_newlines(seg))
            if not closed:
                ln, cl = _offset_to_line_col(text, start)
                errs.append(
                    (
                        ln,
                        cl,
                        "JS_UNCLOSED_STR",
                        f"Niezamknięty ciąg znaków {quote_ch}... w JS.",
                        f"Unclosed string literal {quote_ch}... in JS.",
                    )
                )
        else:
            no_comm.append(ch)
            code_only.append(ch)
            i += 1
    return "".join(no_comm), "".join(code_only), errs


def _audit_js(text: str, rel_path: str, full_path: str, lines: list[str]) -> list[dict]:
    issues: list[dict] = []
    no_comm, code_only, lex_errs = _mask_js(text)
    for ln, cl, rule, pl, en in lex_errs:
        issues.append(_make_issue("ERROR", "JS", rel_path, full_path, ln, cl, rule, pl, en, lines))

    issues.extend(
        _check_balanced_delimiters(
            code_only,
            "JS",
            rel_path,
            full_path,
            lines,
            "JS",
            {"{": "}", "(": ")", "[": "]"},
        )
    )
    for m in _JS_EVAL_RE.finditer(code_only):
        ln, cl = _offset_to_line_col(code_only, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "JS",
                rel_path,
                full_path,
                ln,
                cl,
                "JS_EVAL",
                "eval() w JavaScript stanowi ryzyko bezpieczeństwa i łamie CSP.",
                "eval() in JavaScript poses a security risk and breaks CSP.",
                lines,
            )
        )
    for m in _JS_INNER_HTML_RE.finditer(code_only):
        ln, cl = _offset_to_line_col(code_only, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "JS",
                rel_path,
                full_path,
                ln,
                cl,
                "JS_INNER_HTML",
                "Użycie innerHTML — upewnij się, że treść nie pochodzi bezpośrednio od użytkownika.",
                "innerHTML assignment — verify content is sanitized against XSS.",
                lines,
            )
        )
    for m in _JS_CONSOLE_RE.finditer(code_only):
        ln, cl = _offset_to_line_col(code_only, m.start())
        issues.append(
            _make_issue(
                "INFO",
                "JS",
                rel_path,
                full_path,
                ln,
                cl,
                "JS_CONSOLE_LOG",
                "Pozostałość debugowania console.log().",
                "Debug leftover console.log().",
                lines,
            )
        )
    for m in _HTTP_URL_RE.finditer(no_comm):
        ln, cl = _offset_to_line_col(no_comm, m.start())
        issues.append(
            _make_issue(
                "WARNING",
                "JS",
                rel_path,
                full_path,
                ln,
                cl,
                "JS_HTTP_URL",
                "Nieszyfrowany adres http:// w stringu JavaScript.",
                "Insecure http:// URL in JavaScript string.",
                lines,
            )
        )
    return issues


def audit_single_file(
    file_path: Path,
    root_dir: Path,
    max_line_len: int,
    check_html_in_php: bool,
    php_bin: str | None,
) -> tuple[str, int, list[dict]]:
    """Audytuje pojedynczy plik i zwraca (język, liczba_linii, lista_uwag)."""
    ext = file_path.suffix.lower()
    lang_code = EXT_TO_LANG.get(ext, "TXT")
    try:
        rel_path = file_path.relative_to(root_dir).as_posix()
    except ValueError:
        rel_path = file_path.name
    full_path = str(file_path)

    try:
        size = file_path.stat().st_size
    except OSError as err:
        return (
            lang_code,
            0,
            [
                _make_issue(
                    "ERROR",
                    lang_code,
                    rel_path,
                    full_path,
                    1,
                    1,
                    "COMMON_IO",
                    f"Nie można odczytać pliku: {err}",
                    f"Cannot read file: {err}",
                    [],
                )
            ],
        )

    if size > MAX_FILE_BYTES:
        return (
            lang_code,
            0,
            [
                _make_issue(
                    "INFO",
                    lang_code,
                    rel_path,
                    full_path,
                    1,
                    1,
                    "COMMON_TOO_LARGE",
                    f"Pominięto plik ({size // 1024} KB > limit {MAX_FILE_BYTES // 1024} KB).",
                    f"Skipped large file ({size // 1024} KB > {MAX_FILE_BYTES // 1024} KB limit).",
                    [],
                )
            ],
        )

    try:
        raw_bytes = file_path.read_bytes()
    except OSError as err:
        return (
            lang_code,
            0,
            [
                _make_issue(
                    "ERROR",
                    lang_code,
                    rel_path,
                    full_path,
                    1,
                    1,
                    "COMMON_IO",
                    f"Błąd odczytu pliku: {err}",
                    f"File read error: {err}",
                    [],
                )
            ],
        )

    issues: list[dict] = []
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as err:
        text = raw_bytes.decode("utf-8", errors="replace")
        issues.append(
            _make_issue(
                "ERROR",
                lang_code,
                rel_path,
                full_path,
                1,
                1,
                "COMMON_ENCODING",
                f"Niepoprawne kodowanie UTF-8: {err.reason} (bajt {err.start}).",
                f"Invalid UTF-8 encoding: {err.reason} (byte {err.start}).",
                text.splitlines(),
            )
        )

    norm_text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = norm_text.split("\n")
    if lines and lines[-1] == "" and norm_text.endswith("\n"):
        lines.pop()

    skip_indent: set[int] = set()
    if lang_code == "PY":
        skip_indent = _python_skip_indent_lines(norm_text)

    issues.extend(
        _audit_common_hygiene(
            raw_bytes,
            norm_text,
            lines,
            lang_code,
            rel_path,
            full_path,
            max_line_len,
            skip_indent_lines=skip_indent,
        )
    )

    if lang_code == "PY":
        issues.extend(_audit_python(norm_text, rel_path, full_path, lines))
    elif lang_code == "HTML":
        issues.extend(_audit_html_fragment(norm_text, rel_path, full_path, lines, "HTML"))
    elif lang_code == "CSS":
        issues.extend(_audit_css(norm_text, rel_path, full_path, lines))
    elif lang_code == "PHP":
        issues.extend(
            _audit_php(norm_text, rel_path, full_path, lines, check_html_in_php, php_bin)
        )
    elif lang_code == "JS":
        issues.extend(_audit_js(norm_text, rel_path, full_path, lines))

    return lang_code, len(lines), issues


def _load_activity_store() -> dict:
    raw = _read_json_safe(ACTIVITY_JSON_PATH)
    if isinstance(raw, dict) and raw.get("version") == SCHEMA_VERSION:
        return raw
    return {
        "version": SCHEMA_VERSION,
        "updated": None,
        "last_action": None,
        "last_target_dir": str(BASE_DIR),
        "options": {
            "languages": ["PY", "HTML", "CSS", "PHP"],
            "ignore_dirs": DEFAULT_IGNORE_DIRS,
            "max_line_len": DEFAULT_MAX_LINE_LEN,
            "show_info": True,
            "check_html_in_php": True,
            "use_php_lint": False,
        },
        "last_scan_summary": None,
        "recent_history": [],
    }


def _save_activity(
    action: str,
    target_dir: str,
    options: dict,
    scan_summary: dict | None = None,
) -> bool:
    store = _load_activity_store()
    now_s = _now_str()
    store["version"] = SCHEMA_VERSION
    store["updated"] = now_s
    store["last_action"] = action
    if target_dir:
        store["last_target_dir"] = target_dir
    store["options"] = options

    if scan_summary is not None:
        store["last_scan_summary"] = scan_summary
        prev_sum = scan_summary
    else:
        prev_sum = store.get("last_scan_summary")

    entry = {
        "timestamp": now_s,
        "action": action,
        "target_dir": target_dir,
        "files_scanned": prev_sum.get("files_scanned", 0) if isinstance(prev_sum, dict) else 0,
        "errors": prev_sum.get("errors", 0) if isinstance(prev_sum, dict) else 0,
        "warnings": prev_sum.get("warnings", 0) if isinstance(prev_sum, dict) else 0,
        "info": prev_sum.get("info", 0) if isinstance(prev_sum, dict) else 0,
    }
    history = [h for h in store.get("recent_history", []) if isinstance(h, dict)]
    history.insert(0, entry)
    store["recent_history"] = history[:MAX_HISTORY_ENTRIES]
    return _write_json_atomic(ACTIVITY_JSON_PATH, store)


TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Audytor higieny kodu (PY, HTML, CSS, PHP)",
        "banner_title": "AUDYTOR HIGIENY KODU",
        "banner_sub": (
            "Kontrola Python, HTML (pary tagów i CSP), CSS, PHP + JS "
            "— raport TXT/CSV/JSON, e-mail i zapis aktywności"
        ),
        "lbl_folder": "Katalog:",
        "btn_browse": "Wybierz...",
        "btn_scan": "Skanuj",
        "btn_stop": "Stop",
        "lbl_langs": "Języki:",
        "lbl_ignore": "Ignorowane:",
        "lbl_max_line": "Maks. linia:",
        "chk_info": "Pokaż INFO",
        "chk_html_in_php": "HTML w PHP",
        "chk_php_lint": "php -l",
        "chk_php_lint_na": "php -l (brak PHP)",
        "card_files": "Przeskanowane pliki",
        "card_errors": "Błędy (ERROR)",
        "card_warnings": "Ostrzeżenia (WARN)",
        "card_info": "Informacje (INFO)",
        "card_affected": "Pliki z uwagami",
        "card_lines": "Łącznie linii kodu",
        "card_time": "Czas skanu",
        "card_activity": "Ostatnia aktywność",
        "sub_files_fmt": "PY:{PY} HTML:{HTML} CSS:{CSS} PHP:{PHP}",
        "sub_errors": "składnia, tagi, BOM",
        "sub_warnings": "CSP, bezpieczeństwo, taby",
        "sub_info": "styl, długość, TODO",
        "sub_affected_fmt": "{pct:.0f}% wszystkich plików",
        "sub_lines_fmt": "średnio {avg} linii/plik",
        "sub_time_idle": "gotowy do skanu",
        "sub_time_done": "zakończono: {ts}",
        "sub_activity_none": "brak zapisanej aktywności",
        "chart_lang": "Liczba uwag według języka",
        "chart_rule": "Najczęstsze reguły (Top 10)",
        "chart_file": "Pliki z największą liczbą uwag (Top 10)",
        "mode_lang": "Wg języka",
        "mode_rule": "Top reguły",
        "mode_file": "Top pliki",
        "no_chart_data": "Brak uwag do pokazania na wykresie.",
        "filter_sev_all": "Wszystkie",
        "filter_lang_all": "Wszystkie",
        "lbl_search": "Szukaj:",
        "lbl_shown_fmt": "Widoczne: {shown} / {total}",
        "col_sev": "Poziom",
        "col_lang": "Język",
        "col_file": "Plik",
        "col_line": "Linia",
        "col_col": "Kol.",
        "col_rule": "Reguła",
        "col_msg": "Opis problemu",
        "csv_snippet": "Fragment linii",
        "detail_empty": "Kliknij wiersz, aby zobaczyć fragment kodu (dwuklik otwiera plik).",
        "detail_fmt": "{file}:{line}:{col}  [{rule}]  {msg}\n> {snippet}",
        "btn_view_json": "Podgląd JSON",
        "btn_export_json": "Eksportuj JSON",
        "btn_export_csv": "Eksportuj CSV",
        "btn_export_txt": "Eksportuj TXT",
        "btn_email": "Wyślij e-mail",
        "btn_lang": "EN",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy. Aktywność JSON: {path} ({state})",
        "status_scanning": "Skanowanie ({done}/{total}): {name}",
        "status_cancelled": "Przerwano skanowanie. Przeanalizowano {done} plików.",
        "status_done": "Zakończono: {files} plików, {issues} uwag ({errs} błędów) w {sec:.2f} s.",
        "status_bad_dir": "Wskaż istniejący katalog do przeskanowania.",
        "status_no_lang": "Zaznacz co najmniej jeden język.",
        "ok_tag": "OK",
        "miss_tag": "BRAK",
        "export_ok": "Zapisano plik: {name}",
        "email_opened": "Otwarto klienta poczty z raportem.",
        "email_truncated": (
            "Raport jest długi — skopiowano pełną treść do schowka i otwarto pocztę (wklej Ctrl+V)."
        ),
        "email_err": "Nie udało się otworzyć klienta poczty.",
        "no_report_warn": "Najpierw uruchom skanowanie katalogu.",
        "json_win_title": "Ostatnia aktywność — data/code_auditor_activity.json",
        "json_empty": "Plik JSON nie istnieje jeszcze lub jest pusty.",
        "rpt_title": "SAKS BETA — RAPORT AUDYTU KODU",
        "rpt_generated": "Wygenerowano",
        "rpt_target": "Katalog",
        "rpt_duration": "Czas skanu",
        "rpt_options": "Ustawienia",
        "rpt_kpi": "PODSUMOWANIE OGÓLNE",
        "rpt_by_lang": "ROZKŁAD WG JĘZYKA",
        "rpt_top_rules": "NAJCZĘSTSZE REGUŁY (TOP 15)",
        "rpt_files_summary": "PLIKI Z UWAGAMI",
        "rpt_issues": "PEŁNA LISTA UWAG",
        "rpt_no_issues": "Nie znaleziono żadnych uwag.",
        "rpt_files_scanned": "Przeskanowane pliki",
        "rpt_files_affected": "Pliki z uwagami",
        "rpt_lines_total": "Łącznie linii kodu",
        "rpt_errors": "Błędy (ERROR)",
        "rpt_warnings": "Ostrzeżenia (WARNING)",
        "rpt_info": "Informacje (INFO)",
        "rpt_php_lint_used": "Użyto php -l",
        "rpt_yes": "tak",
        "rpt_no": "nie",
        "email_trunc_hint": (
            "\n\n[...raport skrócony — pełną treść skopiowano do schowka, wklej Ctrl+V]"
        ),
        "err_open_file": "Nie udało się otworzyć lokalizacji pliku.",
        "act_scan": "skan",
        "act_export_txt": "eksport TXT",
        "act_export_csv": "eksport CSV",
        "act_export_json": "eksport JSON",
        "act_email": "e-mail",
        "act_close": "zamknięcie",
    },
    "en": {
        "win_title": "SAKS Beta — Code Hygiene Auditor (PY, HTML, CSS, PHP)",
        "banner_title": "CODE HYGIENE AUDITOR",
        "banner_sub": (
            "Checks Python, HTML (tag pairing & CSP), CSS, PHP + JS "
            "— TXT/CSV/JSON reports, email & activity log"
        ),
        "lbl_folder": "Folder:",
        "btn_browse": "Browse...",
        "btn_scan": "Scan",
        "btn_stop": "Stop",
        "lbl_langs": "Languages:",
        "lbl_ignore": "Ignore dirs:",
        "lbl_max_line": "Max line:",
        "chk_info": "Show INFO",
        "chk_html_in_php": "HTML in PHP",
        "chk_php_lint": "php -l",
        "chk_php_lint_na": "php -l (no PHP)",
        "card_files": "Files scanned",
        "card_errors": "Errors (ERROR)",
        "card_warnings": "Warnings (WARN)",
        "card_info": "Info notices (INFO)",
        "card_affected": "Files with issues",
        "card_lines": "Total lines of code",
        "card_time": "Scan time",
        "card_activity": "Last activity",
        "sub_files_fmt": "PY:{PY} HTML:{HTML} CSS:{CSS} PHP:{PHP}",
        "sub_errors": "syntax, tags, BOM",
        "sub_warnings": "CSP, security, tabs",
        "sub_info": "style, line length, markers",
        "sub_affected_fmt": "{pct:.0f}% of scanned files",
        "sub_lines_fmt": "avg {avg} lines/file",
        "sub_time_idle": "ready to scan",
        "sub_time_done": "completed: {ts}",
        "sub_activity_none": "no saved activity yet",
        "chart_lang": "Issues by language",
        "chart_rule": "Most frequent rules (Top 10)",
        "chart_file": "Files with most issues (Top 10)",
        "mode_lang": "By lang",
        "mode_rule": "Top rules",
        "mode_file": "Top files",
        "no_chart_data": "No issues to display in chart.",
        "filter_sev_all": "All",
        "filter_lang_all": "All",
        "lbl_search": "Search:",
        "lbl_shown_fmt": "Visible: {shown} / {total}",
        "col_sev": "Level",
        "col_lang": "Lang",
        "col_file": "File",
        "col_line": "Line",
        "col_col": "Col",
        "col_rule": "Rule",
        "col_msg": "Description",
        "csv_snippet": "Line snippet",
        "detail_empty": "Click a row to preview the code snippet (double-click opens file).",
        "detail_fmt": "{file}:{line}:{col}  [{rule}]  {msg}\n> {snippet}",
        "btn_view_json": "View JSON",
        "btn_export_json": "Export JSON",
        "btn_export_csv": "Export CSV",
        "btn_export_txt": "Export TXT",
        "btn_email": "Send Email",
        "btn_lang": "PL",
        "btn_close": "Close",
        "status_ready": "Ready. Activity JSON: {path} ({state})",
        "status_scanning": "Scanning ({done}/{total}): {name}",
        "status_cancelled": "Scan cancelled. Analyzed {done} files.",
        "status_done": "Done: {files} files, {issues} issues ({errs} errors) in {sec:.2f} s.",
        "status_bad_dir": "Choose an existing folder to scan.",
        "status_no_lang": "Select at least one language.",
        "ok_tag": "OK",
        "miss_tag": "MISSING",
        "export_ok": "Saved file: {name}",
        "email_opened": "Opened default email client with the report.",
        "email_truncated": (
            "Report is long — full text copied to clipboard and email opened (paste Ctrl+V)."
        ),
        "email_err": "Failed to open email client.",
        "no_report_warn": "Run a folder scan first.",
        "json_win_title": "Last activity — data/code_auditor_activity.json",
        "json_empty": "Activity JSON file does not exist yet or is empty.",
        "rpt_title": "SAKS BETA — CODE AUDIT REPORT",
        "rpt_generated": "Generated",
        "rpt_target": "Folder",
        "rpt_duration": "Scan duration",
        "rpt_options": "Options",
        "rpt_kpi": "GENERAL SUMMARY",
        "rpt_by_lang": "BREAKDOWN BY LANGUAGE",
        "rpt_top_rules": "MOST FREQUENT RULES (TOP 15)",
        "rpt_files_summary": "FILES WITH ISSUES",
        "rpt_issues": "FULL ISSUES LIST",
        "rpt_no_issues": "No issues found.",
        "rpt_files_scanned": "Files scanned",
        "rpt_files_affected": "Files with issues",
        "rpt_lines_total": "Total lines of code",
        "rpt_errors": "Errors (ERROR)",
        "rpt_warnings": "Warnings (WARNING)",
        "rpt_info": "Info notices (INFO)",
        "rpt_php_lint_used": "php -l used",
        "rpt_yes": "yes",
        "rpt_no": "no",
        "email_trunc_hint": (
            "\n\n[...truncated — full report copied to clipboard, paste with Ctrl+V]"
        ),
        "err_open_file": "Failed to open file location.",
        "act_scan": "scan",
        "act_export_txt": "TXT export",
        "act_export_csv": "CSV export",
        "act_export_json": "JSON export",
        "act_email": "email",
        "act_close": "close",
    },
}


class CodeAuditorApp:
    """Okno audytora higieny kodu SAKS Beta (Python, HTML, CSS, PHP, opcj. JS)."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.php_bin = shutil.which("php")
        self.activity_store = _load_activity_store()

        saved_opts = self.activity_store.get("options", {})
        if not isinstance(saved_opts, dict):
            saved_opts = {}
        saved_langs = set(saved_opts.get("languages", ["PY", "HTML", "CSS", "PHP"]))

        self.dir_var = tk.StringVar(
            value=str(self.activity_store.get("last_target_dir") or BASE_DIR)
        )
        self.ignore_var = tk.StringVar(
            value=str(saved_opts.get("ignore_dirs") or DEFAULT_IGNORE_DIRS)
        )
        self.max_line_var = tk.StringVar(
            value=str(saved_opts.get("max_line_len", DEFAULT_MAX_LINE_LEN))
        )
        self.show_info_var = tk.BooleanVar(value=bool(saved_opts.get("show_info", True)))
        self.html_in_php_var = tk.BooleanVar(
            value=bool(saved_opts.get("check_html_in_php", True))
        )
        self.php_lint_var = tk.BooleanVar(
            value=bool(saved_opts.get("use_php_lint", False)) and bool(self.php_bin)
        )
        self.lang_vars: dict[str, tk.BooleanVar] = {
            "PY": tk.BooleanVar(value="PY" in saved_langs),
            "HTML": tk.BooleanVar(value="HTML" in saved_langs),
            "CSS": tk.BooleanVar(value="CSS" in saved_langs),
            "PHP": tk.BooleanVar(value="PHP" in saved_langs),
            "JS": tk.BooleanVar(value="JS" in saved_langs),
        }

        self.search_var = tk.StringVar(value="")
        self.sev_filter = "ALL"
        self.lang_filter = "ALL"
        self.chart_mode = "lang"
        self.sort_col = "sev"
        self.sort_reverse = False

        self.report: dict | None = None
        self.visible_rows: list[dict] = []
        self._scan_queue: queue.Queue = queue.Queue()
        self._cancel_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._poll_job: str | None = None
        self._closed = False

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(980, 680)
        _fit_and_center(self.root, 1140, 790)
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
            max_len = max(0, int(self.max_line_var.get().strip()))
        except ValueError:
            max_len = DEFAULT_MAX_LINE_LEN
        selected = [k for k, v in self.lang_vars.items() if v.get()]
        return {
            "languages": selected,
            "ignore_dirs": self.ignore_var.get().strip(),
            "max_line_len": max_len,
            "show_info": bool(self.show_info_var.get()),
            "check_html_in_php": bool(self.html_in_php_var.get()),
            "use_php_lint": bool(self.php_lint_var.get() and self.php_bin),
        }

    def _persist_activity(self, action: str, scan_summary: dict | None = None) -> None:
        _save_activity(
            action=action,
            target_dir=self.dir_var.get().strip(),
            options=self._current_options(),
            scan_summary=scan_summary,
        )
        self.activity_store = _load_activity_store()
        if not self._closed:
            self._update_activity_card()

    def _action_label(self, action: str | None) -> str:
        if not action:
            return "—"
        return TEXTS[self.lang].get(f"act_{action}", action)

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
            command=self._open_activity_viewer,
        ).pack(side="left")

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

        # Panel sterowania skanem
        ctrl = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        ctrl.pack(fill="x", pady=(0, 6))

        dir_row = tk.Frame(ctrl, bg="#fffdf9")
        dir_row.pack(fill="x", pady=(0, 4))

        tk.Label(
            dir_row,
            text=self._t("lbl_folder"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 6))
        tk.Entry(
            dir_row,
            textvariable=self.dir_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            dir_row,
            text=self._t("btn_browse"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._choose_dir,
        ).pack(side="left", padx=(0, 4))

        is_running = self._worker is not None and self._worker.is_alive()
        self.btn_scan = tk.Button(
            dir_row,
            text=self._t("btn_scan"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=14,
            state="disabled" if is_running else "normal",
            command=self._start_scan,
        )
        self.btn_scan.pack(side="left", padx=(0, 4))
        self.btn_stop = tk.Button(
            dir_row,
            text=self._t("btn_stop"),
            bg="#991b1b",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            state="normal" if is_running else "disabled",
            command=self._stop_scan,
        )
        self.btn_stop.pack(side="left")

        opt_row = tk.Frame(ctrl, bg="#fffdf9")
        opt_row.pack(fill="x")

        tk.Label(
            opt_row,
            text=self._t("lbl_langs"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 4))
        for code, lbl in [
            ("PY", "Python"),
            ("HTML", "HTML"),
            ("CSS", "CSS"),
            ("PHP", "PHP"),
            ("JS", "JS"),
        ]:
            tk.Checkbutton(
                opt_row,
                text=lbl,
                variable=self.lang_vars[code],
                bg="#fffdf9",
                activebackground="#fffdf9",
                font=("TkDefaultFont", 8),
            ).pack(side="left", padx=(0, 4))

        tk.Label(
            opt_row,
            text=self._t("lbl_max_line"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(10, 4))
        tk.Entry(
            opt_row,
            textvariable=self.max_line_var,
            width=5,
            bg="#f8fafc",
            font=("Consolas", 8),
        ).pack(side="left", padx=(0, 8))

        tk.Checkbutton(
            opt_row,
            text=self._t("chk_html_in_php"),
            variable=self.html_in_php_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))

        tk.Checkbutton(
            opt_row,
            text=self._t("chk_php_lint") if self.php_bin else self._t("chk_php_lint_na"),
            variable=self.php_lint_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
            state="normal" if self.php_bin else "disabled",
        ).pack(side="left", padx=(0, 4))

        tk.Checkbutton(
            opt_row,
            text=self._t("chk_info"),
            variable=self.show_info_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
            command=self._populate_table,
        ).pack(side="right")

        ign_row = tk.Frame(ctrl, bg="#fffdf9")
        ign_row.pack(fill="x", pady=(3, 0))
        tk.Label(
            ign_row,
            text=self._t("lbl_ignore"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 6))
        tk.Entry(
            ign_row,
            textvariable=self.ignore_var,
            bg="#f8fafc",
            fg="#475569",
            font=("Consolas", 8),
        ).pack(side="left", fill="x", expand=True)

        # Karty KPI (2 rzędy × 4 karty)
        kpi_grid = tk.Frame(body, bg="#f5f1e8")
        kpi_grid.pack(fill="x", pady=(0, 6))
        self.kpi_vars: dict[str, tk.StringVar] = {}
        self.kpi_subs: dict[str, tk.StringVar] = {}
        kpi_defs = [
            (0, 0, "files", self._t("card_files"), "#1a4b8c"),
            (0, 1, "errors", self._t("card_errors"), "#991b1b"),
            (0, 2, "warnings", self._t("card_warnings"), "#b45309"),
            (0, 3, "info", self._t("card_info"), "#334155"),
            (1, 0, "affected", self._t("card_affected"), "#6b21a8"),
            (1, 1, "lines", self._t("card_lines"), "#2b5b44"),
            (1, 2, "time", self._t("card_time"), "#0f766e"),
            (1, 3, "activity", self._t("card_activity"), "#4338ca"),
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

        self.chart_title_var = tk.StringVar(value=self._t("chart_lang"))
        tk.Label(
            chart_hdr,
            textvariable=self.chart_title_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")

        self.mode_buttons: dict[str, tk.Button] = {}
        for m_key, lbl_key in [
            ("file", "mode_file"),
            ("rule", "mode_rule"),
            ("lang", "mode_lang"),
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
            height=112,
            bg="#f8fafc",
            highlightthickness=1,
            highlightbackground="#e2e8f0",
        )
        self.chart_canvas.pack(fill="x")
        self.chart_canvas.bind("<Configure>", lambda _e: self._draw_chart())

        # Tabela wyników + filtry + podgląd linii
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

        self.sev_buttons: dict[str, tk.Button] = {}
        for s_key, lbl in [
            ("ALL", self._t("filter_sev_all")),
            ("ERROR", "ERROR"),
            ("WARNING", "WARNING"),
            ("INFO", "INFO"),
        ]:
            active = s_key == self.sev_filter
            btn = tk.Button(
                filter_row,
                text=lbl,
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
                padx=7,
                command=lambda sk=s_key: self._set_sev_filter(sk),
            )
            btn.pack(side="left", padx=(0, 3))
            self.sev_buttons[s_key] = btn

        tk.Frame(filter_row, bg="#d6cfc2", width=1, height=18).pack(side="left", padx=6)

        self.lang_buttons: dict[str, tk.Button] = {}
        for l_key, lbl in [
            ("ALL", self._t("filter_lang_all")),
            ("PY", "PY"),
            ("HTML", "HTML"),
            ("CSS", "CSS"),
            ("PHP", "PHP"),
            ("JS", "JS"),
        ]:
            active = l_key == self.lang_filter
            btn = tk.Button(
                filter_row,
                text=lbl,
                bg="#2b5b44" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
                padx=6,
                command=lambda lk=l_key: self._set_lang_filter(lk),
            )
            btn.pack(side="left", padx=(0, 3))
            self.lang_buttons[l_key] = btn

        self.shown_var = tk.StringVar(value=self._t("lbl_shown_fmt").format(shown=0, total=0))
        tk.Label(
            filter_row,
            textvariable=self.shown_var,
            bg="#fffdf9",
            fg="#64748b",
            font=("Consolas", 8),
        ).pack(side="right", padx=(6, 0))

        search_entry = tk.Entry(
            filter_row,
            textvariable=self.search_var,
            width=20,
            bg="#f8fafc",
            font=("Consolas", 8),
        )
        search_entry.pack(side="right", padx=(4, 0))
        search_entry.bind("<KeyRelease>", lambda _e: self._populate_table())
        tk.Label(
            filter_row,
            text=self._t("lbl_search"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8),
        ).pack(side="right", padx=(8, 0))

        tree_frame = tk.Frame(table_card, bg="#fffdf9")
        tree_frame.pack(fill="both", expand=True)

        y_scroll = tk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = tk.Scrollbar(tree_frame, orient="horizontal")
        self.tree = ttk.Treeview(
            tree_frame,
            columns=("sev", "lang", "file", "line", "col", "rule", "msg"),
            show="headings",
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
        )
        y_scroll.config(command=self.tree.yview)
        x_scroll.config(command=self.tree.xview)

        for col, lbl_key, w, anchor, stretch in [
            ("sev", "col_sev", 78, "center", False),
            ("lang", "col_lang", 54, "center", False),
            ("file", "col_file", 210, "w", False),
            ("line", "col_line", 52, "e", False),
            ("col", "col_col", 46, "e", False),
            ("rule", "col_rule", 155, "w", False),
            ("msg", "col_msg", 340, "w", True),
        ]:
            self.tree.heading(
                col,
                text=self._t(lbl_key),
                command=lambda ck=col: self._sort_by(ck),
            )
            self.tree.column(col, width=w, anchor=anchor, stretch=stretch)

        self.tree.tag_configure("ERROR", background="#fef2f2", foreground="#991b1b")
        self.tree.tag_configure("WARNING", background="#fffbeb", foreground="#92400e")
        self.tree.tag_configure("INFO", background="#f8fafc", foreground="#334155")
        self.tree.bind("<<TreeviewSelect>>", self._on_select_row)
        self.tree.bind("<Double-1>", self._on_double_click_row)

        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(side="bottom", fill="x")
        self.tree.pack(side="left", fill="both", expand=True)

        self.detail_var = tk.StringVar(value=self._t("detail_empty"))
        tk.Label(
            table_card,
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

    def _update_ready_status(self) -> None:
        state = self._t("ok_tag") if ACTIVITY_JSON_PATH.is_file() else self._t("miss_tag")
        self.status_var.set(
            self._t("status_ready").format(
                path="data/code_auditor_activity.json", state=state
            )
        )

    def _update_activity_card(self) -> None:
        ts = self.activity_store.get("updated")
        act = self.activity_store.get("last_action")
        if ts:
            self.kpi_vars["activity"].set(self._action_label(act))
            self.kpi_subs["activity"].set(str(ts))
        else:
            self.kpi_vars["activity"].set("—")
            self.kpi_subs["activity"].set(self._t("sub_activity_none"))

    def _refresh_cards(self) -> None:
        self._update_activity_card()
        if not self.report:
            self.kpi_vars["files"].set("0")
            self.kpi_subs["files"].set(
                self._t("sub_files_fmt").format(PY=0, HTML=0, CSS=0, PHP=0)
            )
            self.kpi_vars["errors"].set("0")
            self.kpi_subs["errors"].set(self._t("sub_errors"))
            self.kpi_vars["warnings"].set("0")
            self.kpi_subs["warnings"].set(self._t("sub_warnings"))
            self.kpi_vars["info"].set("0")
            self.kpi_subs["info"].set(self._t("sub_info"))
            self.kpi_vars["affected"].set("0")
            self.kpi_subs["affected"].set(self._t("sub_affected_fmt").format(pct=0))
            self.kpi_vars["lines"].set("0")
            self.kpi_subs["lines"].set(self._t("sub_lines_fmt").format(avg=0))
            self.kpi_vars["time"].set("—")
            self.kpi_subs["time"].set(self._t("sub_time_idle"))
            return

        r = self.report
        by_lang = r["files_by_lang"]
        files_n = r["files_scanned"]
        affected_n = r["files_affected"]
        pct = (affected_n / files_n * 100.0) if files_n > 0 else 0.0
        avg_ln = int(round(r["total_lines"] / files_n)) if files_n > 0 else 0

        self.kpi_vars["files"].set(str(files_n))
        self.kpi_subs["files"].set(
            self._t("sub_files_fmt").format(
                PY=by_lang.get("PY", 0),
                HTML=by_lang.get("HTML", 0),
                CSS=by_lang.get("CSS", 0),
                PHP=by_lang.get("PHP", 0),
            )
        )
        self.kpi_vars["errors"].set(str(r["errors"]))
        self.kpi_subs["errors"].set(self._t("sub_errors"))
        self.kpi_vars["warnings"].set(str(r["warnings"]))
        self.kpi_subs["warnings"].set(self._t("sub_warnings"))
        self.kpi_vars["info"].set(str(r["info"]))
        self.kpi_subs["info"].set(self._t("sub_info"))
        self.kpi_vars["affected"].set(str(affected_n))
        self.kpi_subs["affected"].set(self._t("sub_affected_fmt").format(pct=pct))
        self.kpi_vars["lines"].set(f"{r['total_lines']:,}".replace(",", " "))
        self.kpi_subs["lines"].set(self._t("sub_lines_fmt").format(avg=avg_ln))
        self.kpi_vars["time"].set(f"{r['duration_sec']:.2f} s")
        self.kpi_subs["time"].set(self._t("sub_time_done").format(ts=r["timestamp"]))

    def _start_scan(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        target = Path(self.dir_var.get().strip())
        if not target.is_dir():
            messagebox.showwarning("SAKS Beta", self._t("status_bad_dir"), parent=self.root)
            return

        opts = self._current_options()
        if not opts["languages"]:
            messagebox.showwarning("SAKS Beta", self._t("status_no_lang"), parent=self.root)
            return

        allowed_exts = {ext for ext, lc in EXT_TO_LANG.items() if lc in opts["languages"]}
        ignore_set = {
            part.strip().lower() for part in opts["ignore_dirs"].split(",") if part.strip()
        }
        php_bin = self.php_bin if opts["use_php_lint"] else None

        self._cancel_event.clear()
        self._scan_queue = queue.Queue()
        self.btn_scan.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.status_var.set(self._t("status_scanning").format(done=0, total="?", name="..."))

        self._worker = threading.Thread(
            target=self._scan_worker,
            args=(
                target,
                allowed_exts,
                ignore_set,
                opts["max_line_len"],
                opts["check_html_in_php"],
                php_bin,
                opts,
            ),
            daemon=True,
        )
        self._worker.start()
        self._schedule_poll()

    def _stop_scan(self) -> None:
        self._cancel_event.set()
        self.btn_stop.configure(state="disabled")

    def _scan_worker(
        self,
        target: Path,
        allowed_exts: set[str],
        ignore_set: set[str],
        max_line_len: int,
        check_html_in_php: bool,
        php_bin: str | None,
        opts: dict,
    ) -> None:
        t0 = time.perf_counter()
        files: list[Path] = []
        for cur_root, dirs, filenames in os.walk(target):
            if self._cancel_event.is_set():
                break
            dirs[:] = sorted(d for d in dirs if d.lower() not in ignore_set)
            for fname in sorted(filenames):
                fp = Path(cur_root) / fname
                if fp.suffix.lower() in allowed_exts:
                    files.append(fp)

        total = len(files)
        all_issues: list[dict] = []
        files_by_lang: dict[str, int] = {}
        issues_by_lang: dict[str, int] = {}
        issues_by_rule: dict[str, int] = {}
        issues_by_file: dict[str, int] = {}
        total_lines = 0
        scanned = 0
        affected_files: set[str] = set()

        for fp in files:
            if self._cancel_event.is_set():
                break
            lang_code, line_cnt, file_issues = audit_single_file(
                fp, target, max_line_len, check_html_in_php, php_bin
            )
            scanned += 1
            total_lines += line_cnt
            files_by_lang[lang_code] = files_by_lang.get(lang_code, 0) + 1
            if file_issues:
                rel = file_issues[0]["file"]
                affected_files.add(rel)
                issues_by_file[rel] = issues_by_file.get(rel, 0) + len(file_issues)
                for iss in file_issues:
                    all_issues.append(iss)
                    lc = iss["lang"]
                    rl = iss["rule"]
                    issues_by_lang[lc] = issues_by_lang.get(lc, 0) + 1
                    issues_by_rule[rl] = issues_by_rule.get(rl, 0) + 1

            if scanned == 1 or scanned % 10 == 0 or scanned == total:
                self._scan_queue.put(("progress", scanned, total, fp.name))

        errors = sum(1 for i in all_issues if i["severity"] == "ERROR")
        warnings = sum(1 for i in all_issues if i["severity"] == "WARNING")
        info = sum(1 for i in all_issues if i["severity"] == "INFO")

        all_issues.sort(
            key=lambda x: (SEV_ORDER.get(x["severity"], 9), x["file"], x["line"], x["col"])
        )

        report = {
            "timestamp": _now_str(),
            "target_dir": str(target),
            "duration_sec": time.perf_counter() - t0,
            "cancelled": self._cancel_event.is_set(),
            "options": opts,
            "files_scanned": scanned,
            "files_affected": len(affected_files),
            "total_lines": total_lines,
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "files_by_lang": files_by_lang,
            "issues_by_lang": issues_by_lang,
            "issues_by_rule": issues_by_rule,
            "issues_by_file": issues_by_file,
            "issues": all_issues,
        }
        self._scan_queue.put(("done", report))

    def _schedule_poll(self) -> None:
        if self._closed:
            return
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except tk.TclError:
                pass
        try:
            self._poll_job = self.root.after(80, self._poll_scan_queue)
        except tk.TclError:
            self._poll_job = None

    def _poll_scan_queue(self) -> None:
        self._poll_job = None
        if self._closed:
            return
        finished = False
        try:
            while True:
                item = self._scan_queue.get_nowait()
                if item[0] == "progress":
                    _, done, total, name = item
                    self.status_var.set(
                        self._t("status_scanning").format(done=done, total=total, name=name)
                    )
                elif item[0] == "done":
                    finished = True
                    self.report = item[1]
                    self.btn_scan.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    r = self.report
                    summary_for_json = {
                        "timestamp": r["timestamp"],
                        "duration_sec": round(r["duration_sec"], 3),
                        "files_scanned": r["files_scanned"],
                        "files_with_issues": r["files_affected"],
                        "total_lines": r["total_lines"],
                        "errors": r["errors"],
                        "warnings": r["warnings"],
                        "info": r["info"],
                        "by_language": r["issues_by_lang"],
                        "cancelled": r["cancelled"],
                    }
                    self._persist_activity("scan", scan_summary=summary_for_json)
                    self._refresh_cards()
                    self._draw_chart()
                    self._populate_table()
                    if r["cancelled"]:
                        self.status_var.set(
                            self._t("status_cancelled").format(done=r["files_scanned"])
                        )
                    else:
                        self.status_var.set(
                            self._t("status_done").format(
                                files=r["files_scanned"],
                                issues=len(r["issues"]),
                                errs=r["errors"],
                                sec=r["duration_sec"],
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

    def _draw_chart(self) -> None:
        c = self.chart_canvas
        c.delete("all")
        if self.chart_mode == "lang":
            self.chart_title_var.set(self._t("chart_lang"))
        elif self.chart_mode == "rule":
            self.chart_title_var.set(self._t("chart_rule"))
        else:
            self.chart_title_var.set(self._t("chart_file"))

        w = max(400, c.winfo_width())
        h = max(105, c.winfo_height())
        if not self.report or not self.report["issues"]:
            c.create_text(
                w / 2,
                h / 2,
                text=self._t("no_chart_data"),
                fill="#64748b",
                font=("TkDefaultFont", 9),
            )
            return

        if self.chart_mode == "lang":
            order = ["PY", "HTML", "CSS", "PHP", "JS"]
            data = [
                (k, self.report["issues_by_lang"].get(k, 0))
                for k in order
                if self.report["files_by_lang"].get(k, 0) > 0
                or self.report["issues_by_lang"].get(k, 0) > 0
            ]
            color = "#1a4b8c"
        elif self.chart_mode == "rule":
            data = sorted(
                self.report["issues_by_rule"].items(), key=lambda x: (-x[1], x[0])
            )[:10]
            data = [(k.replace("COMMON_", "C_"), v) for k, v in data]
            color = "#e09f3e"
        else:
            data = sorted(
                self.report["issues_by_file"].items(), key=lambda x: (-x[1], x[0])
            )[:10]
            data = [(Path(k).name[:14], v) for k, v in data]
            color = "#0f766e"

        max_val = max((v for _, v in data), default=0)
        if max_val <= 0:
            c.create_text(
                w / 2,
                h / 2,
                text=self._t("no_chart_data"),
                fill="#64748b",
                font=("TkDefaultFont", 9),
            )
            return

        pad_l, pad_r, pad_t, pad_b = 38, 16, 16, 22
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b
        step = plot_w / max(1, len(data))
        bar_w = max(8, min(56, step * 0.6))

        c.create_line(pad_l, pad_t + plot_h, w - pad_r, pad_t + plot_h, fill="#94a3b8")
        c.create_line(pad_l, pad_t, pad_l, pad_t + plot_h, fill="#94a3b8")
        c.create_text(
            pad_l - 6, pad_t + 4, text=str(max_val), anchor="e", fill="#64748b", font=("Consolas", 7)
        )
        c.create_text(
            pad_l - 6, pad_t + plot_h, text="0", anchor="e", fill="#64748b", font=("Consolas", 7)
        )

        for idx, (lbl, val) in enumerate(data):
            xc = pad_l + idx * step + step / 2
            x0, x1 = xc - bar_w / 2, xc + bar_w / 2
            bh = (val / max_val) * plot_h
            y0, y1 = pad_t + plot_h - bh, pad_t + plot_h
            if val > 0:
                c.create_rectangle(x0, y0, x1, y1, fill=color, outline="")
                c.create_text(
                    xc, y0 - 7, text=str(val), fill="#141e30", font=("Consolas", 7, "bold")
                )
            short = lbl if len(lbl) <= 13 else lbl[:12] + "…"
            c.create_text(xc, y1 + 10, text=short, fill="#475569", font=("Consolas", 7))

    def _set_sev_filter(self, sev: str) -> None:
        self.sev_filter = sev
        for sk, btn in self.sev_buttons.items():
            active = sk == sev
            btn.configure(
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
            )
        self._populate_table()

    def _set_lang_filter(self, lc: str) -> None:
        self.lang_filter = lc
        for lk, btn in self.lang_buttons.items():
            active = lk == lc
            btn.configure(
                bg="#2b5b44" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
                font=("TkDefaultFont", 8, "bold" if active else "normal"),
            )
        self._populate_table()

    def _sort_by(self, col: str) -> None:
        if self.sort_col == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_col = col
            self.sort_reverse = False
        self._populate_table()

    def _issue_msg(self, iss: dict) -> str:
        return iss["msg_pl"] if self.lang == "pl" else iss["msg_en"]

    def _populate_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.visible_rows = []
        if not self.report:
            self.shown_var.set(self._t("lbl_shown_fmt").format(shown=0, total=0))
            self.detail_var.set(self._t("detail_empty"))
            return

        show_info = bool(self.show_info_var.get())
        q = self.search_var.get().strip().lower()
        all_items = self.report["issues"]
        filtered: list[dict] = []

        for iss in all_items:
            if not show_info and iss["severity"] == "INFO":
                continue
            if self.sev_filter != "ALL" and iss["severity"] != self.sev_filter:
                continue
            if self.lang_filter != "ALL" and iss["lang"] != self.lang_filter:
                continue
            if q:
                hay = f"{iss['file']} {iss['rule']} {self._issue_msg(iss)} {iss['snippet']}".lower()
                if q not in hay:
                    continue
            filtered.append(iss)

        key_map = {
            "sev": lambda x: (SEV_ORDER.get(x["severity"], 9), x["file"], x["line"]),
            "lang": lambda x: (x["lang"], SEV_ORDER.get(x["severity"], 9), x["file"]),
            "file": lambda x: (x["file"].lower(), x["line"], x["col"]),
            "line": lambda x: (x["line"], x["col"], x["file"]),
            "col": lambda x: (x["col"], x["line"]),
            "rule": lambda x: (x["rule"], x["file"], x["line"]),
            "msg": lambda x: (self._issue_msg(x).lower(), x["file"]),
        }
        filtered.sort(key=key_map.get(self.sort_col, key_map["sev"]), reverse=self.sort_reverse)

        for idx, iss in enumerate(filtered):
            self.visible_rows.append(iss)
            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    iss["severity"],
                    iss["lang"],
                    iss["file"],
                    iss["line"],
                    iss["col"],
                    iss["rule"],
                    self._issue_msg(iss),
                ),
                tags=(iss["severity"],),
            )

        self.shown_var.set(
            self._t("lbl_shown_fmt").format(shown=len(filtered), total=len(all_items))
        )
        if not filtered:
            self.detail_var.set(self._t("detail_empty"))

    def _on_select_row(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        try:
            iss = self.visible_rows[int(sel[0])]
        except (ValueError, IndexError):
            return
        self.detail_var.set(
            self._t("detail_fmt").format(
                file=iss["file"],
                line=iss["line"],
                col=iss["col"],
                rule=iss["rule"],
                msg=self._issue_msg(iss),
                snippet=iss["snippet"] or "—",
            )
        )

    def _on_double_click_row(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        try:
            iss = self.visible_rows[int(sel[0])]
        except (ValueError, IndexError):
            return
        full_p = iss["full_path"]
        code_bin = shutil.which("code")
        try:
            if code_bin:
                subprocess.Popen(  # nosec B603
                    [code_bin, "-g", f"{full_p}:{iss['line']}:{iss['col']}"]
                )
            else:
                parent_dir = str(Path(full_p).parent)
                sys_name = platform.system()
                if sys_name == "Windows":
                    os.startfile(parent_dir)  # nosec B606
                elif sys_name == "Darwin":
                    subprocess.Popen(["open", parent_dir])  # nosec B603
                else:
                    subprocess.Popen(["xdg-open", parent_dir])  # nosec B603
        except OSError:
            self.status_var.set(self._t("err_open_file"))

    def _build_report_text(self) -> str:
        r = self.report
        if not r:
            return ""
        opts = r["options"]
        lines = [
            "================================================================",
            f"  {self._t('rpt_title')}",
            f"  {self._t('rpt_generated')}: {r['timestamp']}",
            f"  {self._t('rpt_target')}: {r['target_dir']}",
            f"  {self._t('rpt_duration')}: {r['duration_sec']:.2f} s",
            (
                f"  {self._t('rpt_options')}: langs={', '.join(opts['languages'])} | "
                f"max_line={opts['max_line_len']} | "
                f"{self._t('rpt_php_lint_used')}="
                f"{self._t('rpt_yes') if opts['use_php_lint'] else self._t('rpt_no')}"
            ),
            "================================================================",
            "",
            f"[{self._t('rpt_kpi')}]",
            f"- {self._t('rpt_files_scanned')}: {r['files_scanned']}",
            f"- {self._t('rpt_files_affected')}: {r['files_affected']}",
            f"- {self._t('rpt_lines_total')}: {r['total_lines']}",
            f"- {self._t('rpt_errors')}: {r['errors']}",
            f"- {self._t('rpt_warnings')}: {r['warnings']}",
            f"- {self._t('rpt_info')}: {r['info']}",
            "",
            f"[{self._t('rpt_by_lang')}]",
        ]
        for lc in ["PY", "HTML", "CSS", "PHP", "JS"]:
            fc = r["files_by_lang"].get(lc, 0)
            ic = r["issues_by_lang"].get(lc, 0)
            if fc > 0 or ic > 0:
                lines.append(f"- {lc}: {fc} files | {ic} issues")

        lines.extend(["", f"[{self._t('rpt_top_rules')}]"])
        top_rules = sorted(
            r["issues_by_rule"].items(), key=lambda x: (-x[1], x[0])
        )[:15]
        if top_rules:
            for rl, cnt in top_rules:
                lines.append(f"- {rl}: {cnt}")
        else:
            lines.append("- —")

        lines.extend(["", f"[{self._t('rpt_files_summary')}]"])
        top_files = sorted(r["issues_by_file"].items(), key=lambda x: (-x[1], x[0]))
        if top_files:
            for fn, cnt in top_files:
                lines.append(f"- {fn}: {cnt}")
        else:
            lines.append("- —")

        lines.extend(["", f"[{self._t('rpt_issues')}]"])
        if not r["issues"]:
            lines.append(f"- {self._t('rpt_no_issues')}")
        else:
            cur_file = None
            for iss in r["issues"]:
                if iss["file"] != cur_file:
                    cur_file = iss["file"]
                    lines.append(f"\n  >> {cur_file}")
                lines.append(
                    f"     [{iss['severity']}] {iss['line']}:{iss['col']} "
                    f"[{iss['rule']}] {self._issue_msg(iss)}"
                )
                if iss["snippet"]:
                    lines.append(f"         | {iss['snippet']}")

        return "\n".join(lines) + "\n"

    def _ensure_report(self) -> bool:
        if not self.report:
            messagebox.showinfo("SAKS Beta", self._t("no_report_warn"), parent=self.root)
            return False
        return True

    def _export_txt(self) -> None:
        if not self._ensure_report():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".txt",
            initialfile="saks_code_audit_report.txt",
            filetypes=[("Text", "*.txt"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            Path(chosen).write_text(self._build_report_text(), encoding="utf-8")
            self._persist_activity("export_txt")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_csv(self) -> None:
        if not self._ensure_report():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".csv",
            initialfile="saks_code_audit.csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            with open(chosen, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(
                    [
                        self._t("col_sev"),
                        self._t("col_lang"),
                        self._t("col_file"),
                        self._t("col_line"),
                        self._t("col_col"),
                        self._t("col_rule"),
                        self._t("col_msg"),
                        self._t("csv_snippet"),
                    ]
                )
                for iss in self.report["issues"]:
                    writer.writerow(
                        [
                            iss["severity"],
                            iss["lang"],
                            iss["file"],
                            iss["line"],
                            iss["col"],
                            iss["rule"],
                            self._issue_msg(iss),
                            iss["snippet"],
                        ]
                    )
            self._persist_activity("export_csv")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_json(self) -> None:
        if not self._ensure_report():
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".json",
            initialfile="saks_code_audit.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            payload = dict(self.report)
            payload["issues"] = [
                {
                    "severity": i["severity"],
                    "lang": i["lang"],
                    "file": i["file"],
                    "line": i["line"],
                    "col": i["col"],
                    "rule": i["rule"],
                    "message": self._issue_msg(i),
                    "snippet": i["snippet"],
                }
                for i in self.report["issues"]
            ]
            Path(chosen).write_text(
                json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
            )
            self._persist_activity("export_json")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _send_email_report(self) -> None:
        if not self._ensure_report():
            return
        report_txt = self._build_report_text()
        subject = (
            f"SAKS Beta — {self._t('banner_title')} "
            f"({datetime.now().strftime('%Y-%m-%d')})"
        )
        enc_subj = quote(subject, safe="")
        hint = self._t("email_trunc_hint")

        max_url_len = 1850
        full_url = f"mailto:?subject={enc_subj}&body={quote(report_txt, safe='')}"
        truncated = len(full_url) > max_url_len

        if truncated:
            self.root.clipboard_clear()
            self.root.clipboard_append(report_txt)
            self.root.update()
            prefix_len = len(f"mailto:?subject={enc_subj}&body=") + len(quote(hint, safe=""))
            low, high = 0, len(report_txt)
            best = ""
            while low <= high:
                mid = (low + high) // 2
                cand = report_txt[:mid]
                if prefix_len + len(quote(cand, safe="")) <= max_url_len:
                    best = cand
                    low = mid + 1
                else:
                    high = mid - 1
            mailto_url = f"mailto:?subject={enc_subj}&body={quote(best + hint, safe='')}"
        else:
            mailto_url = full_url

        try:
            webbrowser.open(mailto_url)
            self._persist_activity("email")
            self.status_var.set(
                self._t("email_truncated") if truncated else self._t("email_opened")
            )
        except (OSError, webbrowser.Error, tk.TclError):
            self.status_var.set(self._t("email_err"))

    def _open_activity_viewer(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("json_win_title"))
        win.configure(bg="#f5f1e8")
        _fit_and_center(win, 680, 480)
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

        if ACTIVITY_JSON_PATH.is_file():
            try:
                content = ACTIVITY_JSON_PATH.read_text(encoding="utf-8")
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
        self._persist_activity("close")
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
    CodeAuditorApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()