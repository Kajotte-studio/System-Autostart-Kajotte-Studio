#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Generator kodów QR ISO/IEC 18004 (0 zależności zewnętrznych)
Pure-Python ISO/IEC 18004 QR Code Generator (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import math
import os
from pathlib import Path
import struct
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
import zlib

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DEFAULT_EXPORT_DIR = BASE_DIR / "data" / "tools"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME


def _detect_initial_lang() -> str:
    """Ustala język startowy z argumentu --lang lub zmiennej środowiskowej SAKS_LANG."""
    for idx, arg in enumerate(sys.argv[1:], start=1):
        lowered = arg.strip().lower()
        if lowered in ("--lang=en", "-en", "en"):
            return "en"
        if lowered in ("--lang=pl", "-pl", "pl"):
            return "pl"
        if lowered == "--lang" and idx + 1 < len(sys.argv):
            nxt = sys.argv[idx + 1].strip().lower()
            if nxt.startswith("en"):
                return "en"
            if nxt.startswith("pl"):
                return "pl"

    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


# ==============================================================================
# SILNIK KODOWANIA QR (ISO/IEC 18004, WERSJE 1–12, TRYB BAJTOWY UTF-8)
# ==============================================================================
GF_EXP = [0] * 512
GF_LOG = [0] * 256

_gf_x = 1
for _gf_i in range(255):
    GF_EXP[_gf_i] = _gf_x
    GF_LOG[_gf_x] = _gf_i
    _gf_x <<= 1
    if _gf_x & 0x100:
        _gf_x ^= 0x11D
for _gf_i in range(255, 512):
    GF_EXP[_gf_i] = GF_EXP[_gf_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return GF_EXP[GF_LOG[a] + GF_LOG[b]]


def _rs_generator_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        factor = [1, GF_EXP[i]]
        nxt = [0] * (len(poly) + 1)
        for p_idx, p_val in enumerate(poly):
            for f_idx, f_val in enumerate(factor):
                nxt[p_idx + f_idx] ^= _gf_mul(p_val, f_val)
        poly = nxt
    return poly


def _rs_compute_remainder(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    buf = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = buf[i]
        if coef != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], coef)
    return buf[len(data):]


# Współrzędne środków wzorców wyrównania (Alignment Patterns) dla wersji 1..12
ALIGNMENT_COORDS: dict[int, tuple[int, ...]] = {
    1: (),
    2: (6, 18),
    3: (6, 22),
    4: (6, 26),
    5: (6, 30),
    6: (6, 34),
    7: (6, 22, 38),
    8: (6, 24, 42),
    9: (6, 26, 46),
    10: (6, 28, 50),
    11: (6, 30, 54),
    12: (6, 32, 58),
}

# Konfiguracja bloków danych i korekcji błędów:
# (wersja, poziom_ecc) -> tuple par (liczba_bloków, bajty_danych_w_bloku, bajty_ec_w_bloku)
QR_BLOCK_SPECS: dict[tuple[int, str], tuple[tuple[int, int, int], ...]] = {
    (1, "L"): ((1, 19, 7),),
    (1, "M"): ((1, 16, 10),),
    (1, "Q"): ((1, 13, 13),),
    (1, "H"): ((1, 9, 17),),
    (2, "L"): ((1, 34, 10),),
    (2, "M"): ((1, 28, 16),),
    (2, "Q"): ((1, 22, 22),),
    (2, "H"): ((1, 16, 28),),
    (3, "L"): ((1, 55, 15),),
    (3, "M"): ((1, 44, 26),),
    (3, "Q"): ((2, 17, 18),),
    (3, "H"): ((2, 13, 22),),
    (4, "L"): ((1, 80, 20),),
    (4, "M"): ((2, 32, 18),),
    (4, "Q"): ((2, 24, 26),),
    (4, "H"): ((4, 9, 16),),
    (5, "L"): ((1, 108, 26),),
    (5, "M"): ((2, 43, 24),),
    (5, "Q"): ((2, 15, 18), (2, 16, 18)),
    (5, "H"): ((2, 11, 22), (2, 12, 22)),
    (6, "L"): ((2, 68, 18),),
    (6, "M"): ((4, 27, 16),),
    (6, "Q"): ((4, 19, 24),),
    (6, "H"): ((4, 15, 28),),
    (7, "L"): ((2, 78, 20),),
    (7, "M"): ((4, 31, 18),),
    (7, "Q"): ((2, 14, 18), (4, 15, 18)),
    (7, "H"): ((4, 13, 26), (1, 14, 26)),
    (8, "L"): ((2, 97, 24),),
    (8, "M"): ((2, 38, 22), (2, 39, 22)),
    (8, "Q"): ((4, 18, 22), (2, 19, 22)),
    (8, "H"): ((4, 14, 26), (2, 15, 26)),
    (9, "L"): ((2, 116, 30),),
    (9, "M"): ((3, 36, 22), (2, 37, 22)),
    (9, "Q"): ((4, 16, 20), (4, 17, 20)),
    (9, "H"): ((4, 12, 24), (4, 13, 24)),
    (10, "L"): ((2, 68, 18), (2, 69, 18)),
    (10, "M"): ((4, 43, 26), (1, 44, 26)),
    (10, "Q"): ((6, 19, 24), (2, 20, 24)),
    (10, "H"): ((6, 15, 28), (2, 16, 28)),
    (11, "L"): ((4, 81, 20),),
    (11, "M"): ((1, 50, 30), (4, 51, 30)),
    (11, "Q"): ((4, 22, 28), (4, 23, 28)),
    (11, "H"): ((3, 12, 24), (8, 13, 24)),
    (12, "L"): ((2, 92, 24), (2, 93, 24)),
    (12, "M"): ((6, 36, 22), (2, 37, 22)),
    (12, "Q"): ((4, 20, 26), (6, 21, 26)),
    (12, "H"): ((7, 14, 28), (4, 15, 28)),
}

ECC_FORMAT_BITS = {"L": 0b01, "M": 0b00, "Q": 0b11, "H": 0b10}
ECC_PERCENT_LABEL = {"L": "7%", "M": "15%", "Q": "25%", "H": "30%"}
MAX_VERSION = 12


def get_max_byte_capacity(ecc: str) -> int:
    """Zwraca maksymalną pojemność w bajtach UTF-8 dla wersji 12 i wybranego poziomu ECC."""
    specs = QR_BLOCK_SPECS[(MAX_VERSION, ecc)]
    total_data_cw = sum(cnt * d_cw for cnt, d_cw, _ in specs)
    # Nagłówek w wersji 12: 4 bity trybu + 16 bitów licznika + 4 bity terminatora = 3 bajty
    return total_data_cw - 3


class QRMatrixResult:
    """Wynik wygenerowania macierzy kodu QR wraz z metadanymi."""

    def __init__(
        self,
        matrix: list[list[int]],
        version: int,
        ecc: str,
        mask_id: int,
        byte_len: int,
    ) -> None:
        self.matrix = matrix
        self.size = len(matrix)
        self.version = version
        self.ecc = ecc
        self.mask_id = mask_id
        self.byte_len = byte_len

    def is_finder_zone(self, r: int, c: int) -> bool:
        """Sprawdza, czy moduł należy do jednego z 3 znaczników pozycji (7x7)."""
        n = self.size
        if r < 7 and c < 7:
            return True
        if r < 7 and c >= n - 7:
            return True
        if r >= n - 7 and c < 7:
            return True
        return False


def _select_version(byte_len: int, ecc: str) -> int:
    """Dobiera najniższą wersję QR (1..12) mieszczącą zadaną liczbę bajtów."""
    for ver in range(1, MAX_VERSION + 1):
        specs = QR_BLOCK_SPECS[(ver, ecc)]
        total_data_cw = sum(cnt * d_cw for cnt, d_cw, _ in specs)
        count_bits = 8 if ver <= 9 else 16
        required_bits = 4 + count_bits + (byte_len * 8)
        if required_bits <= total_data_cw * 8:
            return ver
    raise ValueError("PAYLOAD_TOO_LONG")


def _encode_data_codewords(raw_bytes: bytes, version: int, ecc: str) -> list[int]:
    """Koduje strumień bajtów UTF-8 do słów kodowych danych wraz z dopełnieniem."""
    specs = QR_BLOCK_SPECS[(version, ecc)]
    total_data_cw = sum(cnt * d_cw for cnt, d_cw, _ in specs)
    total_bits_cap = total_data_cw * 8
    count_bits = 8 if version <= 9 else 16

    bits: list[int] = []

    def _push_bits(val: int, length: int) -> None:
        for shift in range(length - 1, -1, -1):
            bits.append((val >> shift) & 1)

    # 1. Tryb bajtowy: 0100
    _push_bits(0b0100, 4)
    # 2. Licznik bajtów
    _push_bits(len(raw_bytes), count_bits)
    # 3. Bajty danych
    for b in raw_bytes:
        _push_bits(b, 8)
    # 4. Terminator (maks. 4 zera)
    term_len = min(4, total_bits_cap - len(bits))
    _push_bits(0, term_len)
    # 5. Wyrównanie do pełnego bajtu
    while len(bits) % 8 != 0:
        bits.append(0)

    codewords: list[int] = []
    for idx in range(0, len(bits), 8):
        byte_val = 0
        for b_off in range(8):
            byte_val = (byte_val << 1) | bits[idx + b_off]
        codewords.append(byte_val)

    # 6. Bajty wypełniające 0xEC i 0x11
    pad_bytes = (0xEC, 0x11)
    pad_idx = 0
    while len(codewords) < total_data_cw:
        codewords.append(pad_bytes[pad_idx % 2])
        pad_idx += 1

    return codewords


def _interleave_blocks(data_cw: list[int], version: int, ecc: str) -> list[int]:
    """Dzieli dane na bloki, wyznacza korekcję Reeda-Solomona i przeplata słowa kodowe."""
    specs = QR_BLOCK_SPECS[(version, ecc)]
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []

    cursor = 0
    for count, d_len, ec_len in specs:
        for _ in range(count):
            blk = data_cw[cursor: cursor + d_len]
            cursor += d_len
            data_blocks.append(blk)
            ec_blocks.append(_rs_compute_remainder(blk, ec_len))

    result: list[int] = []
    max_d = max(len(b) for b in data_blocks)
    for i in range(max_d):
        for blk in data_blocks:
            if i < len(blk):
                result.append(blk[i])

    max_ec = max(len(b) for b in ec_blocks)
    for i in range(max_ec):
        for blk in ec_blocks:
            if i < len(blk):
                result.append(blk[i])

    return result


def _build_base_matrix(version: int) -> tuple[list[list[int]], list[list[bool]]]:
    """Tworzy szkielet macierzy QR ze wzorcami pozycji, synchronizacji i wyrównania."""
    n = 17 + 4 * version
    modules = [[0] * n for _ in range(n)]
    is_func = [[False] * n for _ in range(n)]

    def _set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < n and 0 <= c < n:
            modules[r][c] = val
            is_func[r][c] = True

    # 1. Trzy wzorce pozycji (7x7) + separatory (8x8)
    finder_origins = ((0, 0), (0, n - 7), (n - 7, 0))
    for r0, c0 in finder_origins:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r0 + dr, c0 + dc
                if 0 <= rr < n and 0 <= cc < n:
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        is_border = dr in (0, 6) or dc in (0, 6)
                        is_center = 2 <= dr <= 4 and 2 <= dc <= 4
                        _set_func(rr, cc, 1 if (is_border or is_center) else 0)
                    else:
                        _set_func(rr, cc, 0)

    # 2. Pasy synchronizacji (Timing Patterns)
    for i in range(8, n - 8):
        bit = 1 if (i % 2 == 0) else 0
        if not is_func[6][i]:
            _set_func(6, i, bit)
        if not is_func[i][6]:
            _set_func(i, 6, bit)

    # 3. Wzorce wyrównania (Alignment Patterns 5x5)
    coords = ALIGNMENT_COORDS[version]
    for r_center in coords:
        for c_center in coords:
            if is_func[r_center][c_center]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (max(abs(dr), abs(dc)) != 1) else 0
                    _set_func(r_center + dr, c_center + dc, val)

    # 4. Zarezerwuj obszary Format Info oraz ciemny moduł
    for i in range(9):
        if i != 6:
            _set_func(8, i, 0)
            _set_func(i, 8, 0)
    for i in range(1, 8):
        _set_func(n - i, 8, 0)
    for i in range(1, 9):
        _set_func(8, n - i, 0)
    _set_func(n - 8, 8, 1)  # Stały ciemny moduł

    # 5. Zarezerwuj obszary Version Info dla wersji >= 7
    if version >= 7:
        for i in range(6):
            for j in range(3):
                _set_func(n - 11 + j, i, 0)
                _set_func(i, n - 11 + j, 0)

    return modules, is_func


def _place_codewords(
    modules: list[list[int]],
    is_func: list[list[bool]],
    codewords: list[int],
) -> None:
    """Umieszcza bity danych i korekcji błędów ścieżką zygzakową od prawego dolnego rogu."""
    n = len(modules)
    bits: list[int] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bits.append((cw >> shift) & 1)

    bit_idx = 0
    total_bits = len(bits)
    col = n - 1
    upward = True

    while col > 0:
        if col == 6:
            col -= 1
        for step in range(n):
            row = (n - 1 - step) if upward else step
            for dc in (0, 1):
                c = col - dc
                if not is_func[row][c]:
                    modules[row][c] = bits[bit_idx] if bit_idx < total_bits else 0
                    bit_idx += 1
        upward = not upward
        col -= 2


def _mask_condition(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _write_format_and_version(
    matrix: list[list[int]],
    version: int,
    ecc: str,
    mask_id: int,
) -> None:
    """Zapisuje 15-bitowe informacje o formacie (BCH) oraz informacje o wersji."""
    n = len(matrix)
    fmt_data = (ECC_FORMAT_BITS[ecc] << 3) | mask_id
    d = fmt_data << 10
    for i in range(4, -1, -1):
        if d & (1 << (i + 10)):
            d ^= 0x537 << i
    fmt_bits = ((fmt_data << 10) | d) ^ 0x5412

    # Kopia 1 (wokół lewego górnego znacznika)
    tl_coords = (
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    )
    for idx, (r, c) in enumerate(tl_coords):
        matrix[r][c] = (fmt_bits >> (14 - idx)) & 1

    # Kopia 2 (lewy dolny oraz prawy górny znacznik)
    for idx in range(7):
        matrix[n - 1 - idx][8] = (fmt_bits >> (14 - idx)) & 1
    matrix[n - 8][8] = 1
    for idx in range(8):
        matrix[8][n - 8 + idx] = (fmt_bits >> (7 - idx)) & 1

    # Informacja o wersji dla V >= 7 (BCH 18,6)
    if version >= 7:
        vd = version << 12
        for i in range(5, -1, -1):
            if vd & (1 << (i + 12)):
                vd ^= 0x1F25 << i
        ver_bits = (version << 12) | vd
        for i in range(18):
            bit = (ver_bits >> i) & 1
            matrix[n - 11 + (i % 3)][i // 3] = bit
            matrix[i // 3][n - 11 + (i % 3)] = bit


def _compute_penalty(matrix: list[list[int]]) -> int:
    """Oblicza łączny wynik kary maskowania według 4 reguł ISO/IEC 18004."""
    n = len(matrix)
    penalty = 0

    # Reguła 1: ciągi >= 5 identycznych modułów w wierszach i kolumnach
    for r in range(n):
        run_val = matrix[r][0]
        run_len = 1
        for c in range(1, n):
            if matrix[r][c] == run_val:
                run_len += 1
            else:
                if run_len >= 5:
                    penalty += 3 + (run_len - 5)
                run_val = matrix[r][c]
                run_len = 1
        if run_len >= 5:
            penalty += 3 + (run_len - 5)

    for c in range(n):
        run_val = matrix[0][c]
        run_len = 1
        for r in range(1, n):
            if matrix[r][c] == run_val:
                run_len += 1
            else:
                if run_len >= 5:
                    penalty += 3 + (run_len - 5)
                run_val = matrix[r][c]
                run_len = 1
        if run_len >= 5:
            penalty += 3 + (run_len - 5)

    # Reguła 2: bloki 2x2 o tym samym kolorze
    for r in range(n - 1):
        row0 = matrix[r]
        row1 = matrix[r + 1]
        for c in range(n - 1):
            v = row0[c]
            if v == row0[c + 1] and v == row1[c] and v == row1[c + 1]:
                penalty += 3

    # Reguła 3: wzorce przypominające znacznik pozycji (1:1:3:1:1 z marginesem 4 zer)
    pat_a = (1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0)
    pat_b = (0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1)
    for r in range(n):
        row = tuple(matrix[r])
        for c in range(n - 10):
            seg = row[c: c + 11]
            if seg == pat_a or seg == pat_b:
                penalty += 40

    for c in range(n):
        col = tuple(matrix[r][c] for r in range(n))
        for r in range(n - 10):
            seg = col[r: r + 11]
            if seg == pat_a or seg == pat_b:
                penalty += 40

    # Reguła 4: proporcja ciemnych modułów względem 50%
    dark_count = sum(sum(row) for row in matrix)
    total_modules = n * n
    percent = (dark_count * 100.0) / total_modules
    penalty += int(abs(percent - 50.0) // 5) * 10

    return penalty


def generate_qr(text: str, ecc: str = "M") -> QRMatrixResult:
    """Generuje optymalną macierz kodu QR dla podanego tekstu UTF-8."""
    raw_bytes = text.encode("utf-8")
    version = _select_version(len(raw_bytes), ecc)
    data_cw = _encode_data_codewords(raw_bytes, version, ecc)
    final_cw = _interleave_blocks(data_cw, version, ecc)

    base_matrix, is_func = _build_base_matrix(version)
    _place_codewords(base_matrix, is_func, final_cw)

    n = len(base_matrix)
    best_mask = 0
    best_penalty = 10**12
    best_matrix: list[list[int]] = base_matrix

    for mask_id in range(8):
        cand = [row[:] for row in base_matrix]
        for r in range(n):
            for c in range(n):
                if not is_func[r][c] and _mask_condition(mask_id, r, c):
                    cand[r][c] ^= 1
        _write_format_and_version(cand, version, ecc, mask_id)
        score = _compute_penalty(cand)
        if score < best_penalty:
            best_penalty = score
            best_mask = mask_id
            best_matrix = cand

    return QRMatrixResult(
        matrix=best_matrix,
        version=version,
        ecc=ecc,
        mask_id=best_mask,
        byte_len=len(raw_bytes),
    )


# ==============================================================================
# EKSPORT DO PNG, SVG ORAZ BLOKÓW UNICODE (0 ZALEŻNOŚCI ZEWNĘTRZNYCH)
# ==============================================================================
def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return (15, 23, 42)
    return (
        int(cleaned[0:2], 16),
        int(cleaned[2:4], 16),
        int(cleaned[4:6], 16),
    )


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def render_qr_to_png_bytes(
    qr: QRMatrixResult,
    scale: int = 12,
    margin: int = 4,
    fg_hex: str = "#0f172a",
    bg_hex: str = "#ffffff",
    shape: str = "square",
) -> bytes:
    """Buduje kompletny plik PNG (RGB 8-bit) bezpośrednio przez zlib i struct."""
    fg = _hex_to_rgb(fg_hex)
    bg = _hex_to_rgb(bg_hex)
    fg_bytes = bytes(fg)
    bg_bytes = bytes(bg)

    total_mods = qr.size + 2 * margin
    img_px = total_mods * scale

    # Prekalkulacja wzorca jednego modułu (scale x scale pikseli)
    corner_cut = max(2, scale // 4)
    center = (scale - 1) / 2.0
    dot_r2 = (scale * 0.43) ** 2

    square_cell: list[bytes] = [fg_bytes * scale for _ in range(scale)]
    rounded_cell: list[bytes] = []
    dot_cell: list[bytes] = []

    for py in range(scale):
        row_round = bytearray()
        row_dot = bytearray()
        for px in range(scale):
            # Zaokrąglony kwadrat
            in_tl = px < corner_cut and py < corner_cut and (px + py) < corner_cut
            in_tr = px >= scale - corner_cut and py < corner_cut and ((scale - 1 - px) + py) < corner_cut
            in_bl = px < corner_cut and py >= scale - corner_cut and (px + (scale - 1 - py)) < corner_cut
            in_br = (
                px >= scale - corner_cut
                and py >= scale - corner_cut
                and ((scale - 1 - px) + (scale - 1 - py)) < corner_cut
            )
            row_round.extend(bg_bytes if (in_tl or in_tr or in_bl or in_br) else fg_bytes)

            # Kropka
            dx = px - center
            dy = py - center
            row_dot.extend(fg_bytes if (dx * dx + dy * dy) <= dot_r2 else bg_bytes)

        rounded_cell.append(bytes(row_round))
        dot_cell.append(bytes(row_dot))

    empty_cell: list[bytes] = [bg_bytes * scale for _ in range(scale)]

    raw_scanlines = bytearray()
    for mod_r in range(total_mods):
        qr_r = mod_r - margin
        in_qr_r = 0 <= qr_r < qr.size

        # Przygotuj wzorce dla wszystkich kolumn w tym wierszu modułów
        row_cells: list[list[bytes]] = []
        for mod_c in range(total_mods):
            qr_c = mod_c - margin
            if not (in_qr_r and 0 <= qr_c < qr.size) or qr.matrix[qr_r][qr_c] == 0:
                row_cells.append(empty_cell)
            else:
                # Znaczniki pozycji zachowują pełną ostrość (lub lekkie zaokrąglenie) dla niezawodnego skanowania
                if qr.is_finder_zone(qr_r, qr_c):
                    row_cells.append(rounded_cell if shape != "square" else square_cell)
                elif shape == "dots":
                    row_cells.append(dot_cell)
                elif shape == "rounded":
                    row_cells.append(rounded_cell)
                else:
                    row_cells.append(square_cell)

        for py in range(scale):
            raw_scanlines.append(0)  # Filter type 0 (None)
            for cell in row_cells:
                raw_scanlines.extend(cell[py])

    ihdr = struct.pack(">IIBBBBB", img_px, img_px, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw_scanlines), level=9)

    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def render_qr_to_svg(
    qr: QRMatrixResult,
    margin: int = 4,
    fg_hex: str = "#0f172a",
    bg_hex: str = "#ffffff",
    shape: str = "square",
) -> str:
    """Generuje czysty, skalowalny plik wektorowy SVG."""
    total = qr.size + 2 * margin
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{total * 12}" height="{total * 12}" shape-rendering="geometricPrecision">',
        f'  <rect width="{total}" height="{total}" fill="{bg_hex}"/>',
        f'  <g fill="{fg_hex}">',
    ]

    for r in range(qr.size):
        for c in range(qr.size):
            if qr.matrix[r][c] == 0:
                continue
            x = c + margin
            y = r + margin
            if qr.is_finder_zone(r, c):
                if shape == "square":
                    lines.append(f'    <rect x="{x}" y="{y}" width="1" height="1"/>')
                else:
                    lines.append(f'    <rect x="{x}" y="{y}" width="1" height="1" rx="0.24" ry="0.24"/>')
            elif shape == "dots":
                lines.append(f'    <circle cx="{x + 0.5}" cy="{y + 0.5}" r="0.43"/>')
            elif shape == "rounded":
                lines.append(f'    <rect x="{x}" y="{y}" width="1" height="1" rx="0.28" ry="0.28"/>')
            else:
                lines.append(f'    <rect x="{x}" y="{y}" width="1" height="1"/>')

    lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_qr_to_unicode_blocks(qr: QRMatrixResult, margin: int = 2) -> str:
    """Renderuje kod QR jako kompaktową grafikę znakową Unicode (półbloki ▀ ▄ █)."""
    total = qr.size + 2 * margin
    grid = [[0] * total for _ in range(total)]
    for r in range(qr.size):
        for c in range(qr.size):
            grid[r + margin][c + margin] = qr.matrix[r][c]

    lines: list[str] = []
    for r in range(0, total, 2):
        row_chars: list[str] = []
        for c in range(total):
            top = grid[r][c]
            bot = grid[r + 1][c] if (r + 1) < total else 0
            if top == 1 and bot == 1:
                row_chars.append("█")
            elif top == 1 and bot == 0:
                row_chars.append("▀")
            elif top == 0 and bot == 1:
                row_chars.append("▄")
            else:
                row_chars.append(" ")
        lines.append("".join(row_chars))
    return "\n".join(lines)


# ==============================================================================
# INTERFEJS GRAFICZNY (TKINTER)
# ==============================================================================
TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "win_title": f"{SHORT_NAME} — Generator kodów QR",
        "banner_title": f"GENERATOR KODÓW QR {SHORT_NAME}",
        "banner_sub": f"Silnik ISO/IEC 18004 • {SHORT_NAME} {APP_VERSION} • Eksport PNG / SVG",
        "badge_spec": "ISO 18004 • 0 DEPS",
        "tab_text": "Tekst / URL",
        "tab_wifi": "Sieć Wi-Fi",
        "tab_vcard": "Wizytówka vCard",
        "tab_contact": "E-mail / SMS",
        "lbl_text_input": "Treść do zakodowania (link, tekst, klucz, identyfikator):",
        "btn_clear": "Wyczyść",
        "btn_sample": "Przykład Kajotte Studio",
        "wifi_ssid": "Nazwa sieci (SSID):",
        "wifi_pass": "Hasło sieci Wi-Fi:",
        "wifi_enc": "Szyfrowanie:",
        "wifi_enc_none": "Brak (otwarta)",
        "wifi_hidden": "Sieć ukryta (Hidden SSID)",
        "vc_name": "Imię i nazwisko / Nazwa:",
        "vc_phone": "Telefon:",
        "vc_email": "Adres e-mail:",
        "vc_org": "Firma / Projekt:",
        "vc_url": "Strona WWW:",
        "ct_type": "Rodzaj wiadomości:",
        "ct_email": "Wiadomość e-mail (mailto)",
        "ct_sms": "Wiadomość SMS",
        "ct_to": "Odbiorca (e-mail lub nr tel.):",
        "ct_subj": "Temat (dla e-mail):",
        "ct_body": "Treść wiadomości:",
        "sec_style": "Parametry techniczne i styl graficzny",
        "lbl_ecc": "Korekcja błędów (ECC):",
        "lbl_shape": "Styl modułów:",
        "shape_square": "Kwadrat",
        "shape_rounded": "Zaokrąglony",
        "shape_dots": "Kropki",
        "lbl_scale": "Skala PNG:",
        "lbl_margin": "Margines:",
        "lbl_presets": "Paleta:",
        "lbl_fg_color": "Kolor kodu",
        "lbl_bg_color": "Kolor tła",
        "sec_preview": "Podgląd wektorowy na żywo",
        "btn_save_png": "Zapisz PNG",
        "btn_save_svg": "Zapisz SVG",
        "btn_copy_payload": "Kopiuj treść",
        "btn_copy_ascii": "Kopiuj ASCII",
        "close_btn": "Zamknij",
        "status_ready": "Gotowy • Silnik ISO/IEC 18004 aktywny (0 bibliotek zewnętrznych)",
        "status_saved_png": "Zapisano plik PNG:",
        "status_saved_svg": "Zapisano plik SVG:",
        "status_copied_payload": "Skopiowano sformatowaną treść kodu QR do schowka.",
        "status_copied_ascii": "Skopiowano kod QR w blokach Unicode do schowka.",
        "status_empty": "Wprowadź dane w wybranym szablonie, aby wygenerować kod QR.",
        "status_too_long": "Przekroczono limit pojemności (maks. 370 bajtów UTF-8 dla wersji 12).",
        "preview_empty": "Wpisz tekst lub wybierz szablon po lewej stronie",
        "telem_fmt": "Wersja: V{ver} ({sz}×{sz})  •  ECC: {ecc} ({pct})  •  Maska: #{mask}  •  PNG: {px}×{px} px",
        "telem_empty": "Brak aktywnej macierzy QR",
    },
    "en": {
        "win_title": f"{SHORT_NAME} — QR Code Studio",
        "banner_title": f"{SHORT_NAME} QR CODE STUDIO",
        "banner_sub": f"ISO/IEC 18004 Engine • {SHORT_NAME} {APP_VERSION} • PNG / SVG Export",
        "badge_spec": "ISO 18004 • 0 DEPS",
        "tab_text": "Text / URL",
        "tab_wifi": "Wi-Fi Network",
        "tab_vcard": "vCard Contact",
        "tab_contact": "E-mail / SMS",
        "lbl_text_input": "Content to encode (URL, text, token, identifier):",
        "btn_clear": "Clear",
        "btn_sample": "Kajotte Studio Sample",
        "wifi_ssid": "Network Name (SSID):",
        "wifi_pass": "Wi-Fi Password:",
        "wifi_enc": "Encryption:",
        "wifi_enc_none": "None (Open)",
        "wifi_hidden": "Hidden Network (Hidden SSID)",
        "vc_name": "Full Name / Title:",
        "vc_phone": "Phone Number:",
        "vc_email": "E-mail Address:",
        "vc_org": "Organization / Project:",
        "vc_url": "Website URL:",
        "ct_type": "Message Type:",
        "ct_email": "E-mail Message (mailto)",
        "ct_sms": "SMS Text Message",
        "ct_to": "Recipient (e-mail or phone):",
        "ct_subj": "Subject (for e-mail):",
        "ct_body": "Message Body:",
        "sec_style": "Technical Parameters & Visual Style",
        "lbl_ecc": "Error Correction:",
        "lbl_shape": "Module Style:",
        "shape_square": "Square",
        "shape_rounded": "Rounded",
        "shape_dots": "Dots",
        "lbl_scale": "PNG Scale:",
        "lbl_margin": "Quiet Zone:",
        "lbl_presets": "Palette:",
        "lbl_fg_color": "Code Color",
        "lbl_bg_color": "Background",
        "sec_preview": "Live Vector Preview",
        "btn_save_png": "Save PNG",
        "btn_save_svg": "Save SVG",
        "btn_copy_payload": "Copy Payload",
        "btn_copy_ascii": "Copy ASCII",
        "close_btn": "Close",
        "status_ready": "Ready • ISO/IEC 18004 engine active (0 external packages)",
        "status_saved_png": "Saved PNG file:",
        "status_saved_svg": "Saved SVG file:",
        "status_copied_payload": "Copied formatted QR payload to clipboard.",
        "status_copied_ascii": "Copied Unicode block QR code to clipboard.",
        "status_empty": "Enter data in the selected template to generate a QR code.",
        "status_too_long": "Capacity exceeded (max 370 UTF-8 bytes for Version 12).",
        "preview_empty": "Enter text or fill in a template on the left",
        "telem_fmt": "Version: V{ver} ({sz}×{sz})  •  ECC: {ecc} ({pct})  •  Mask: #{mask}  •  PNG: {px}×{px} px",
        "telem_empty": "No active QR matrix",
    },
}

COLOR_PRESETS: tuple[tuple[str, str, str], ...] = (
    ("Classic", "#0f172a", "#ffffff"),
    ("SAKS", "#141e30", "#fffdf9"),
    ("Emerald", "#14532d", "#f0fdf4"),
    ("Amber", "#7c2d12", "#fffbeb"),
    ("Night", "#f8fafc", "#0f172a"),
)


class QRGeneratorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = _detect_initial_lang()

        self.active_mode = "text"
        self.ecc_var = tk.StringVar(value="M")
        self.shape_var = tk.StringVar(value="square")
        self.scale_var = tk.IntVar(value=12)
        self.margin_var = tk.IntVar(value=4)
        self.fg_color = "#0f172a"
        self.bg_color = "#ffffff"

        # Zmienne formularzy szablonów
        self.wifi_ssid_var = tk.StringVar()
        self.wifi_pass_var = tk.StringVar()
        self.wifi_enc_var = tk.StringVar(value="WPA")
        self.wifi_hidden_var = tk.BooleanVar(value=False)

        self.vc_name_var = tk.StringVar()
        self.vc_phone_var = tk.StringVar()
        self.vc_email_var = tk.StringVar()
        self.vc_org_var = tk.StringVar()
        self.vc_url_var = tk.StringVar()

        self.ct_type_var = tk.StringVar(value="email")
        self.ct_to_var = tk.StringVar()
        self.ct_subj_var = tk.StringVar()

        self.byte_counter_var = tk.StringVar(value="0 / 290 B")
        self.telem_var = tk.StringVar()
        self.status_var = tk.StringVar()

        self.current_qr: QRMatrixResult | None = None
        self.current_payload: str = ""

        self._configure_window()
        self._build_ui()
        self._bind_traces()
        self._load_default_sample()
        self._refresh_texts()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _configure_window(self) -> None:
        width, height = 1040, 690
        self.root.update_idletasks()
        sx = self.root.winfo_screenwidth()
        sy = self.root.winfo_screenheight()
        px = max(0, (sx // 2) - (width // 2))
        py = max(0, (sy // 2) - (height // 2))
        self.root.geometry(f"{width}x{height}+{px}+{py}")
        self.root.resizable(False, False)
        self.root.configure(bg="#f5f1e8")

    def _build_ui(self) -> None:
        # --- Górny baner ---
        banner = tk.Frame(self.root, bg="#141e30", height=62, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)

        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        title_box = tk.Frame(banner, bg="#141e30")
        title_box.pack(side="left", fill="y", pady=8)

        self.lbl_banner_title = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
            anchor="w",
        )
        self.lbl_banner_title.pack(anchor="w")

        self.lbl_banner_sub = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
            anchor="w",
        )
        self.lbl_banner_sub.pack(anchor="w")

        controls_box = tk.Frame(banner, bg="#141e30")
        controls_box.pack(side="right", pady=14)

        self.lbl_badge_spec = tk.Label(
            controls_box,
            text="",
            bg="#1e2f4d",
            fg="#86efac",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=4,
        )
        self.lbl_badge_spec.pack(side="left", padx=(0, 8))

        self.btn_lang = tk.Button(
            controls_box,
            text="PL / EN",
            width=7,
            bg="#e09f3e",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left")

        # --- Dolny pasek statusu ---
        bottom_bar = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=7)
        bottom_bar.pack(side="bottom", fill="x")

        self.lbl_status = tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="darkgreen",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            bottom_bar,
            text="",
            width=14,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            command=self.root.destroy,
        )
        self.btn_close.pack(side="right")

        # --- Główny obszar roboczy (2 kolumny) ---
        main_area = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=10)
        main_area.pack(side="top", fill="both", expand=True)

        left_col = tk.Frame(main_area, bg="#f5f1e8", width=550)
        left_col.pack(side="left", fill="both", expand=False, padx=(0, 12))
        left_col.pack_propagate(False)

        right_col = tk.Frame(main_area, bg="#f5f1e8")
        right_col.pack(side="right", fill="both", expand=True)

        # ======================================================================
        # LEWA KOLUMNA: SZABLONY DANYCH + PARAMETRY STYLU
        # ======================================================================
        tabs_bar = tk.Frame(left_col, bg="#f5f1e8")
        tabs_bar.pack(fill="x", pady=(0, 6))

        self.mode_buttons: dict[str, tk.Button] = {}
        for mode_code in ("text", "wifi", "vcard", "contact"):
            btn = tk.Button(
                tabs_bar,
                text="",
                font=("TkDefaultFont", 8, "bold"),
                pady=6,
                cursor="hand2",
                command=lambda m=mode_code: self._switch_mode(m),
            )
            btn.pack(side="left", fill="x", expand=True, padx=(0, 4 if mode_code != "contact" else 0))
            self.mode_buttons[mode_code] = btn

        # Karta formularza aktywnego szablonu
        self.form_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
            height=245,
        )
        self.form_card.pack(fill="x", pady=(0, 8))
        self.form_card.pack_propagate(False)

        self._build_mode_frames()

        # Karta ustawień technicznych i kolorów
        style_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        style_card.pack(fill="both", expand=True)

        self.lbl_sec_style = tk.Label(
            style_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_sec_style.pack(fill="x", pady=(0, 8))

        # Wiersz 1: Korekcja błędów ECC
        row_ecc = tk.Frame(style_card, bg="#fffdf9")
        row_ecc.pack(fill="x", pady=(0, 7))

        self.lbl_ecc = tk.Label(
            row_ecc,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            width=21,
            anchor="w",
        )
        self.lbl_ecc.pack(side="left")

        self.ecc_buttons: dict[str, tk.Button] = {}
        for ecc_code, label_txt in (
            ("L", "L (7%)"),
            ("M", "M (15%)"),
            ("Q", "Q (25%)"),
            ("H", "H (30%)"),
        ):
            b = tk.Button(
                row_ecc,
                text=label_txt,
                font=("Consolas", 8, "bold"),
                width=8,
                cursor="hand2",
                command=lambda e=ecc_code: self._set_ecc(e),
            )
            b.pack(side="left", padx=(0, 4))
            self.ecc_buttons[ecc_code] = b

        # Wiersz 2: Styl modułów (Square / Rounded / Dots)
        row_shape = tk.Frame(style_card, bg="#fffdf9")
        row_shape.pack(fill="x", pady=(0, 7))

        self.lbl_shape = tk.Label(
            row_shape,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            width=21,
            anchor="w",
        )
        self.lbl_shape.pack(side="left")

        self.shape_buttons: dict[str, tk.Button] = {}
        for sh_code in ("square", "rounded", "dots"):
            b = tk.Button(
                row_shape,
                text="",
                font=("TkDefaultFont", 8, "bold"),
                width=11,
                cursor="hand2",
                command=lambda s=sh_code: self._set_shape(s),
            )
            b.pack(side="left", padx=(0, 4))
            self.shape_buttons[sh_code] = b

        # Wiersz 3: Skala PNG i margines
        row_dims = tk.Frame(style_card, bg="#fffdf9")
        row_dims.pack(fill="x", pady=(0, 8))

        self.lbl_scale = tk.Label(
            row_dims,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            width=21,
            anchor="w",
        )
        self.lbl_scale.pack(side="left")

        self.scale_buttons: dict[int, tk.Button] = {}
        for sc in (8, 12, 16, 24):
            b = tk.Button(
                row_dims,
                text=f"{sc}px",
                font=("Consolas", 8, "bold"),
                width=5,
                cursor="hand2",
                command=lambda v=sc: self._set_scale(v),
            )
            b.pack(side="left", padx=(0, 3))
            self.scale_buttons[sc] = b

        self.lbl_margin = tk.Label(
            row_dims,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=6,
        )
        self.lbl_margin.pack(side="left")

        self.margin_buttons: dict[int, tk.Button] = {}
        for mg in (2, 4, 6):
            b = tk.Button(
                row_dims,
                text=str(mg),
                font=("Consolas", 8, "bold"),
                width=3,
                cursor="hand2",
                command=lambda v=mg: self._set_margin(v),
            )
            b.pack(side="left", padx=(0, 3))
            self.margin_buttons[mg] = b

        # Wiersz 4: Palety kolorystyczne i próbniki
        row_colors = tk.Frame(style_card, bg="#fffdf9")
        row_colors.pack(fill="x", pady=(2, 0))

        self.lbl_presets = tk.Label(
            row_colors,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            width=9,
            anchor="w",
        )
        self.lbl_presets.pack(side="left")

        for p_name, p_fg, p_bg in COLOR_PRESETS:
            swatch = tk.Button(
                row_colors,
                text="■",
                bg=p_bg,
                fg=p_fg,
                font=("TkDefaultFont", 10, "bold"),
                width=3,
                relief="solid",
                bd=1,
                cursor="hand2",
                command=lambda f=p_fg, b=p_bg: self._apply_palette(f, b),
            )
            swatch.pack(side="left", padx=(0, 4))

        self.btn_fg_pick = tk.Button(
            row_colors,
            text="",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            cursor="hand2",
            command=self._pick_fg_color,
        )
        self.btn_fg_pick.pack(side="right", padx=(4, 0))

        self.btn_bg_pick = tk.Button(
            row_colors,
            text="",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            cursor="hand2",
            command=self._pick_bg_color,
        )
        self.btn_bg_pick.pack(side="right")

        # ======================================================================
        # PRAWA KOLUMNA: PODGLĄD WEKTOROWY NA ŻYWO I EKSPORT
        # ======================================================================
        preview_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        preview_card.pack(fill="both", expand=True)

        top_prev_bar = tk.Frame(preview_card, bg="#fffdf9")
        top_prev_bar.pack(fill="x", pady=(0, 6))

        self.lbl_sec_preview = tk.Label(
            top_prev_bar,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_sec_preview.pack(side="left")

        tk.Label(
            top_prev_bar,
            textvariable=self.byte_counter_var,
            bg="#f2ede2",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=2,
        ).pack(side="right")

        # Płótno podglądu kodu QR
        canvas_holder = tk.Frame(
            preview_card,
            bg="#ede8dc",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        canvas_holder.pack(pady=(2, 8))

        self.qr_canvas = tk.Canvas(
            canvas_holder,
            width=372,
            height=372,
            bg="#ffffff",
            highlightthickness=0,
        )
        self.qr_canvas.pack()

        # Pasek telemetrii technicznej
        tk.Label(
            preview_card,
            textvariable=self.telem_var,
            bg="#f2ede2",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            pady=5,
            padx=8,
        ).pack(fill="x", pady=(0, 8))

        # Przyciski eksportu i kopiowania
        export_row1 = tk.Frame(preview_card, bg="#fffdf9")
        export_row1.pack(fill="x", pady=(0, 5))

        self.btn_save_png = tk.Button(
            export_row1,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            pady=6,
            cursor="hand2",
            command=self._save_png_file,
        )
        self.btn_save_png.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.btn_save_svg = tk.Button(
            export_row1,
            text="",
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            pady=6,
            cursor="hand2",
            command=self._save_svg_file,
        )
        self.btn_save_svg.pack(side="left", fill="x", expand=True, padx=(5, 0))

        export_row2 = tk.Frame(preview_card, bg="#fffdf9")
        export_row2.pack(fill="x")

        self.btn_copy_payload = tk.Button(
            export_row2,
            text="",
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            pady=4,
            cursor="hand2",
            command=self._copy_payload,
        )
        self.btn_copy_payload.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.btn_copy_ascii = tk.Button(
            export_row2,
            text="",
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            pady=4,
            cursor="hand2",
            command=self._copy_ascii,
        )
        self.btn_copy_ascii.pack(side="left", fill="x", expand=True, padx=(5, 0))

        self.root.bind("<Escape>", lambda _e: self.root.destroy())

    def _build_mode_frames(self) -> None:
        self.mode_frames: dict[str, tk.Frame] = {}

        # 1. Tryb: Tekst / URL
        f_text = tk.Frame(self.form_card, bg="#fffdf9")
        self.mode_frames["text"] = f_text

        self.lbl_text_input = tk.Label(
            f_text,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_text_input.pack(fill="x", pady=(0, 4))

        txt_wrap = tk.Frame(f_text, bg="#fffdf9")
        txt_wrap.pack(fill="both", expand=True, pady=(0, 6))

        sc = tk.Scrollbar(txt_wrap, orient="vertical")
        self.txt_payload = tk.Text(
            txt_wrap,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 10),
            relief="solid",
            bd=1,
            wrap="word",
            height=7,
            yscrollcommand=sc.set,
        )
        sc.configure(command=self.txt_payload.yview)
        self.txt_payload.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")
        self.txt_payload.bind("<KeyRelease>", lambda _e: self._on_input_changed())

        bar_text = tk.Frame(f_text, bg="#fffdf9")
        bar_text.pack(fill="x")

        self.btn_sample = tk.Button(
            bar_text,
            text="",
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            cursor="hand2",
            command=self._load_default_sample,
        )
        self.btn_sample.pack(side="left")

        self.btn_clear = tk.Button(
            bar_text,
            text="",
            bg="#fee2e2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            padx=10,
            cursor="hand2",
            command=self._clear_active_inputs,
        )
        self.btn_clear.pack(side="right")

        # 2. Tryb: Sieć Wi-Fi
        f_wifi = tk.Frame(self.form_card, bg="#fffdf9")
        self.mode_frames["wifi"] = f_wifi

        self.lbl_wifi_ssid = tk.Label(f_wifi, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.lbl_wifi_ssid.pack(fill="x")
        tk.Entry(f_wifi, textvariable=self.wifi_ssid_var, bg="#f8fafc", font=("Consolas", 10), relief="solid", bd=1).pack(fill="x", pady=(2, 8))

        self.lbl_wifi_pass = tk.Label(f_wifi, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.lbl_wifi_pass.pack(fill="x")
        tk.Entry(f_wifi, textvariable=self.wifi_pass_var, bg="#f8fafc", font=("Consolas", 10), relief="solid", bd=1).pack(fill="x", pady=(2, 8))

        row_enc = tk.Frame(f_wifi, bg="#fffdf9")
        row_enc.pack(fill="x", pady=(2, 6))

        self.lbl_wifi_enc = tk.Label(row_enc, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"))
        self.lbl_wifi_enc.pack(side="left", padx=(0, 8))

        for enc_val, enc_lbl in (("WPA", "WPA/WPA2"), ("WEP", "WEP"), ("nopass", "Open")):
            tk.Radiobutton(
                row_enc,
                text=enc_lbl,
                variable=self.wifi_enc_var,
                value=enc_val,
                bg="#fffdf9",
                activebackground="#fffdf9",
                font=("TkDefaultFont", 8),
                command=self._on_input_changed,
            ).pack(side="left", padx=(0, 8))

        self.chk_wifi_hidden = tk.Checkbutton(
            f_wifi,
            text="",
            variable=self.wifi_hidden_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
            anchor="w",
            command=self._on_input_changed,
        )
        self.chk_wifi_hidden.pack(fill="x")

        # 3. Tryb: Wizytówka vCard
        f_vc = tk.Frame(self.form_card, bg="#fffdf9")
        self.mode_frames["vcard"] = f_vc

        vc_fields = (
            ("vc_name", self.vc_name_var),
            ("vc_phone", self.vc_phone_var),
            ("vc_email", self.vc_email_var),
            ("vc_org", self.vc_org_var),
            ("vc_url", self.vc_url_var),
        )
        self.vc_labels: dict[str, tk.Label] = {}
        for key, var in vc_fields:
            row = tk.Frame(f_vc, bg="#fffdf9")
            row.pack(fill="x", pady=3)
            lbl = tk.Label(row, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), width=20, anchor="w")
            lbl.pack(side="left")
            tk.Entry(row, textvariable=var, bg="#f8fafc", font=("Consolas", 9), relief="solid", bd=1).pack(side="left", fill="x", expand=True)
            self.vc_labels[key] = lbl

        # 4. Tryb: E-mail / SMS
        f_ct = tk.Frame(self.form_card, bg="#fffdf9")
        self.mode_frames["contact"] = f_ct

        row_ct_type = tk.Frame(f_ct, bg="#fffdf9")
        row_ct_type.pack(fill="x", pady=(0, 6))

        self.lbl_ct_type = tk.Label(row_ct_type, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"))
        self.lbl_ct_type.pack(side="left", padx=(0, 8))

        self.rb_ct_email = tk.Radiobutton(
            row_ct_type, text="", variable=self.ct_type_var, value="email",
            bg="#fffdf9", activebackground="#fffdf9", font=("TkDefaultFont", 8),
            command=self._on_input_changed,
        )
        self.rb_ct_email.pack(side="left", padx=(0, 8))

        self.rb_ct_sms = tk.Radiobutton(
            row_ct_type, text="", variable=self.ct_type_var, value="sms",
            bg="#fffdf9", activebackground="#fffdf9", font=("TkDefaultFont", 8),
            command=self._on_input_changed,
        )
        self.rb_ct_sms.pack(side="left")

        self.lbl_ct_to = tk.Label(f_ct, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.lbl_ct_to.pack(fill="x")
        tk.Entry(f_ct, textvariable=self.ct_to_var, bg="#f8fafc", font=("Consolas", 9), relief="solid", bd=1).pack(fill="x", pady=(1, 5))

        self.lbl_ct_subj = tk.Label(f_ct, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.lbl_ct_subj.pack(fill="x")
        tk.Entry(f_ct, textvariable=self.ct_subj_var, bg="#f8fafc", font=("Consolas", 9), relief="solid", bd=1).pack(fill="x", pady=(1, 5))

        self.lbl_ct_body = tk.Label(f_ct, text="", bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold"), anchor="w")
        self.lbl_ct_body.pack(fill="x")
        self.txt_ct_body = tk.Text(f_ct, bg="#f8fafc", fg="#141e30", font=("Consolas", 9), relief="solid", bd=1, height=3, wrap="word")
        self.txt_ct_body.pack(fill="both", expand=True, pady=(1, 0))
        self.txt_ct_body.bind("<KeyRelease>", lambda _e: self._on_input_changed())

    def _bind_traces(self) -> None:
        for var in (
            self.wifi_ssid_var,
            self.wifi_pass_var,
            self.vc_name_var,
            self.vc_phone_var,
            self.vc_email_var,
            self.vc_org_var,
            self.vc_url_var,
            self.ct_to_var,
            self.ct_subj_var,
        ):
            var.trace_add("write", lambda *_args: self._on_input_changed())

    # ==========================================================================
    # LOGIKA BUDOWANIA TREŚCI I AKTUALIZACJI WIDOKU
    # ==========================================================================
    def _load_default_sample(self) -> None:
        self._switch_mode("text")
        self.txt_payload.delete("1.0", tk.END)
        self.txt_payload.insert("1.0", "https://kajotte-studio.com")
        self._on_input_changed()

    def _clear_active_inputs(self) -> None:
        self.txt_payload.delete("1.0", tk.END)
        self._on_input_changed()

    def _switch_mode(self, mode: str) -> None:
        self.active_mode = mode
        for f in self.mode_frames.values():
            f.pack_forget()
        self.mode_frames[mode].pack(fill="both", expand=True)
        self._update_option_buttons()
        self._on_input_changed()

    def _set_ecc(self, ecc: str) -> None:
        self.ecc_var.set(ecc)
        self._update_option_buttons()
        self._on_input_changed()

    def _set_shape(self, shape: str) -> None:
        self.shape_var.set(shape)
        self._update_option_buttons()
        self._render_canvas_preview()

    def _set_scale(self, scale: int) -> None:
        self.scale_var.set(scale)
        self._update_option_buttons()
        self._update_telemetry()

    def _set_margin(self, margin: int) -> None:
        self.margin_var.set(margin)
        self._update_option_buttons()
        self._render_canvas_preview()
        self._update_telemetry()

    def _apply_palette(self, fg: str, bg: str) -> None:
        self.fg_color = fg
        self.bg_color = bg
        self._update_color_buttons()
        self._render_canvas_preview()

    def _pick_fg_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.fg_color, parent=self.root)
        if chosen and chosen[1]:
            self.fg_color = chosen[1]
            self._update_color_buttons()
            self._render_canvas_preview()

    def _pick_bg_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.bg_color, parent=self.root)
        if chosen and chosen[1]:
            self.bg_color = chosen[1]
            self._update_color_buttons()
            self._render_canvas_preview()

    def _update_color_buttons(self) -> None:
        self.btn_fg_pick.configure(bg=self.fg_color, fg=self.bg_color)
        self.btn_bg_pick.configure(bg=self.bg_color, fg=self.fg_color)

    def _update_option_buttons(self) -> None:
        for m_code, btn in self.mode_buttons.items():
            active = m_code == self.active_mode
            btn.configure(
                bg="#141e30" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
            )

        for e_code, btn in self.ecc_buttons.items():
            active = e_code == self.ecc_var.get()
            btn.configure(
                bg="#1a4b8c" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
            )

        for s_code, btn in self.shape_buttons.items():
            active = s_code == self.shape_var.get()
            btn.configure(
                bg="#2b5b44" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
            )

        for sc, btn in self.scale_buttons.items():
            active = sc == self.scale_var.get()
            btn.configure(
                bg="#141e30" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
            )

        for mg, btn in self.margin_buttons.items():
            active = mg == self.margin_var.get()
            btn.configure(
                bg="#141e30" if active else "#e7e0d2",
                fg="#ffffff" if active else "#141e30",
            )

    def _build_payload_string(self) -> str:
        mode = self.active_mode
        if mode == "text":
            return self.txt_payload.get("1.0", tk.END).rstrip("\r\n")

        if mode == "wifi":
            ssid = self.wifi_ssid_var.get().strip()
            if not ssid:
                return ""
            enc = self.wifi_enc_var.get()
            pwd = self.wifi_pass_var.get()
            hidden = "true" if self.wifi_hidden_var.get() else "false"
            esc_ssid = ssid.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace(":", "\\:")
            esc_pwd = pwd.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace(":", "\\:")
            if enc == "nopass":
                return f"WIFI:T:nopass;S:{esc_ssid};H:{hidden};;"
            return f"WIFI:T:{enc};S:{esc_ssid};P:{esc_pwd};H:{hidden};;"

        if mode == "vcard":
            name = self.vc_name_var.get().strip()
            phone = self.vc_phone_var.get().strip()
            email = self.vc_email_var.get().strip()
            org = self.vc_org_var.get().strip()
            url = self.vc_url_var.get().strip()
            if not any((name, phone, email, org, url)):
                return ""
            lines = ["BEGIN:VCARD", "VERSION:3.0"]
            if name:
                lines.append(f"FN:{name}")
            if org:
                lines.append(f"ORG:{org}")
            if phone:
                lines.append(f"TEL:{phone}")
            if email:
                lines.append(f"EMAIL:{email}")
            if url:
                lines.append(f"URL:{url}")
            lines.append("END:VCARD")
            return "\n".join(lines)

        # Tryb contact (email / sms)
        to_val = self.ct_to_var.get().strip()
        subj = self.ct_subj_var.get().strip()
        body = self.txt_ct_body.get("1.0", tk.END).strip()
        if not to_val and not body:
            return ""
        if self.ct_type_var.get() == "sms":
            return f"SMSTO:{to_val}:{body}"
        params: list[str] = []
        if subj:
            params.append(f"subject={subj}")
        if body:
            params.append(f"body={body}")
        query = f"?{'&'.join(params)}" if params else ""
        return f"mailto:{to_val}{query}"

    def _on_input_changed(self) -> None:
        payload = self._build_payload_string()
        self.current_payload = payload
        ecc = self.ecc_var.get()
        max_b = get_max_byte_capacity(ecc)
        byte_len = len(payload.encode("utf-8"))
        self.byte_counter_var.set(f"{byte_len} / {max_b} B")

        if not payload:
            self.current_qr = None
            self._render_canvas_preview()
            self._update_telemetry()
            self.lbl_status.configure(fg="#64748b")
            self.status_var.set(self._t("status_empty"))
            return

        try:
            self.current_qr = generate_qr(payload, ecc=ecc)
            self._render_canvas_preview()
            self._update_telemetry()
            self.lbl_status.configure(fg="darkgreen")
            self.status_var.set(self._t("status_ready"))
        except ValueError:
            self.current_qr = None
            self._render_canvas_preview()
            self._update_telemetry()
            self.lbl_status.configure(fg="#991b1b")
            self.status_var.set(self._t("status_too_long"))

    def _render_canvas_preview(self) -> None:
        self.qr_canvas.delete("all")
        cw = int(self.qr_canvas["width"])
        ch = int(self.qr_canvas["height"])
        self.qr_canvas.configure(bg=self.bg_color)

        if self.current_qr is None:
            self.qr_canvas.create_text(
                cw // 2,
                ch // 2,
                text=self._t("preview_empty"),
                fill="#64748b",
                font=("TkDefaultFont", 9),
                width=cw - 40,
                justify="center",
            )
            return

        qr = self.current_qr
        margin = self.margin_var.get()
        total_mods = qr.size + 2 * margin
        mod_px = cw / total_mods
        shape = self.shape_var.get()

        for r in range(qr.size):
            for c in range(qr.size):
                if qr.matrix[r][c] == 0:
                    continue
                x0 = (c + margin) * mod_px
                y0 = (r + margin) * mod_px
                x1 = x0 + mod_px
                y1 = y0 + mod_px

                if shape == "dots" and not qr.is_finder_zone(r, c):
                    pad = mod_px * 0.08
                    self.qr_canvas.create_oval(
                        x0 + pad,
                        y0 + pad,
                        x1 - pad,
                        y1 - pad,
                        fill=self.fg_color,
                        outline="",
                    )
                elif shape == "rounded":
                    pad = mod_px * 0.05
                    self.qr_canvas.create_rectangle(
                        x0 + pad,
                        y0 + pad,
                        x1 - pad,
                        y1 - pad,
                        fill=self.fg_color,
                        outline="",
                    )
                else:
                    # Lekkie nakładanie +0.35 px eliminuje mikroszczeliny subpikselowe w Tkinter Canvas
                    self.qr_canvas.create_rectangle(
                        x0,
                        y0,
                        x1 + 0.35,
                        y1 + 0.35,
                        fill=self.fg_color,
                        outline="",
                    )

    def _update_telemetry(self) -> None:
        if self.current_qr is None:
            self.telem_var.set(self._t("telem_empty"))
            return
        qr = self.current_qr
        px_dim = (qr.size + 2 * self.margin_var.get()) * self.scale_var.get()
        self.telem_var.set(
            self._t("telem_fmt").format(
                ver=qr.version,
                sz=qr.size,
                ecc=qr.ecc,
                pct=ECC_PERCENT_LABEL[qr.ecc],
                mask=qr.mask_id,
                px=px_dim,
            )
        )

    # ==========================================================================
    # EKSPORT I SCHOWEK
    # ==========================================================================
    def _save_png_file(self) -> None:
        if self.current_qr is None:
            return
        DEFAULT_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        target = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DEFAULT_EXPORT_DIR),
            defaultextension=".png",
            initialfile=f"saks_qr_v{self.current_qr.version}.png",
            filetypes=[("PNG Image", "*.png")],
        )
        if not target:
            return

        png_bytes = render_qr_to_png_bytes(
            self.current_qr,
            scale=self.scale_var.get(),
            margin=self.margin_var.get(),
            fg_hex=self.fg_color,
            bg_hex=self.bg_color,
            shape=self.shape_var.get(),
        )
        Path(target).write_bytes(png_bytes)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_saved_png')} {target}")

    def _save_svg_file(self) -> None:
        if self.current_qr is None:
            return
        DEFAULT_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        target = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DEFAULT_EXPORT_DIR),
            defaultextension=".svg",
            initialfile=f"saks_qr_v{self.current_qr.version}.svg",
            filetypes=[("SVG Vector", "*.svg")],
        )
        if not target:
            return

        svg_text = render_qr_to_svg(
            self.current_qr,
            margin=self.margin_var.get(),
            fg_hex=self.fg_color,
            bg_hex=self.bg_color,
            shape=self.shape_var.get(),
        )
        Path(target).write_text(svg_text, encoding="utf-8")
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_saved_svg')} {target}")

    def _copy_payload(self) -> None:
        if not self.current_payload:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.current_payload)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(self._t("status_copied_payload"))

    def _copy_ascii(self) -> None:
        if self.current_qr is None:
            return
        art = render_qr_to_unicode_blocks(self.current_qr, margin=2)
        self.root.clipboard_clear()
        self.root.clipboard_append(art)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(self._t("status_copied_ascii"))

    # ==========================================================================
    # TŁUMACZENIA PL / EN
    # ==========================================================================
    def _refresh_texts(self) -> None:
        self.root.title(self._t("win_title"))
        self.lbl_banner_title.configure(text=self._t("banner_title"))
        self.lbl_banner_sub.configure(text=self._t("banner_sub"))
        self.lbl_badge_spec.configure(text=self._t("badge_spec"))
        self.btn_close.configure(text=self._t("close_btn"))

        self.mode_buttons["text"].configure(text=self._t("tab_text"))
        self.mode_buttons["wifi"].configure(text=self._t("tab_wifi"))
        self.mode_buttons["vcard"].configure(text=self._t("tab_vcard"))
        self.mode_buttons["contact"].configure(text=self._t("tab_contact"))

        self.lbl_text_input.configure(text=self._t("lbl_text_input"))
        self.btn_sample.configure(text=self._t("btn_sample"))
        self.btn_clear.configure(text=self._t("btn_clear"))

        self.lbl_wifi_ssid.configure(text=self._t("wifi_ssid"))
        self.lbl_wifi_pass.configure(text=self._t("wifi_pass"))
        self.lbl_wifi_enc.configure(text=self._t("wifi_enc"))
        self.chk_wifi_hidden.configure(text=self._t("wifi_hidden"))

        for key, lbl in self.vc_labels.items():
            lbl.configure(text=self._t(key))

        self.lbl_ct_type.configure(text=self._t("ct_type"))
        self.rb_ct_email.configure(text=self._t("ct_email"))
        self.rb_ct_sms.configure(text=self._t("ct_sms"))
        self.lbl_ct_to.configure(text=self._t("ct_to"))
        self.lbl_ct_subj.configure(text=self._t("ct_subj"))
        self.lbl_ct_body.configure(text=self._t("ct_body"))

        self.lbl_sec_style.configure(text=self._t("sec_style"))
        self.lbl_ecc.configure(text=self._t("lbl_ecc"))
        self.lbl_shape.configure(text=self._t("lbl_shape"))
        self.shape_buttons["square"].configure(text=self._t("shape_square"))
        self.shape_buttons["rounded"].configure(text=self._t("shape_rounded"))
        self.shape_buttons["dots"].configure(text=self._t("shape_dots"))
        self.lbl_scale.configure(text=self._t("lbl_scale"))
        self.lbl_margin.configure(text=self._t("lbl_margin"))
        self.lbl_presets.configure(text=self._t("lbl_presets"))
        self.btn_fg_pick.configure(text=self._t("lbl_fg_color"))
        self.btn_bg_pick.configure(text=self._t("lbl_bg_color"))

        self.lbl_sec_preview.configure(text=self._t("sec_preview"))
        self.btn_save_png.configure(text=self._t("btn_save_png"))
        self.btn_save_svg.configure(text=self._t("btn_save_svg"))
        self.btn_copy_payload.configure(text=self._t("btn_copy_payload"))
        self.btn_copy_ascii.configure(text=self._t("btn_copy_ascii"))

        self._update_option_buttons()
        self._update_color_buttons()
        self._update_telemetry()
        if self.current_qr is not None:
            self.lbl_status.configure(fg="darkgreen")
            self.status_var.set(self._t("status_ready"))

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self._refresh_texts()


if __name__ == "__main__":
    # Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()

        if messagebox.askyesno(
            SHORT_NAME,
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
            else:
                messagebox.showerror(
                    SHORT_NAME,
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    QRGeneratorApp(_app_root)
    _app_root.mainloop()