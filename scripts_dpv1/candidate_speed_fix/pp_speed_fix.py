"""SCRATCH candidate (Doug 2026-11-30): read the SPD column of each PP race line by POSITION.

The live parser (brisnet_pp_parser.extract_speed_figures) walks the text after "E2/" and keeps the last number in
25-130. When SPD is blank or under 25 it keeps the late-pace figure, and when the post and start digits are glued
("1 10" -> 110) it keeps those. In the PDF, SPD is its own column: bold (font PP2B), right-aligned at x ~290, under
the "SPD" heading. This reads exactly that cell, from the same left-crop text lines the parser already uses.

Live code is NOT edited. The live module is loaded and only `extract_speed_figures` is replaced, in this process,
when the switch is on.

    BENTER_PP_SPEED_FIX = on | off      default OFF = the live parser, untouched
"""
import os
import re
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
sys.path.insert(0, str(H.parents[1] / "scripts"))
import brisnet_pp_parser as bp  # noqa: E402

SPD_X0, SPD_X1 = 276.0, 292.0          # 2c ends at 274, PP starts at 295
DIST_X0, DIST_X1 = 48.0, 69.0          # DIST column, left of the going
_LIVE_EXTRACT = bp.extract_speed_figures
stats = {}


def _key(s):
    return re.sub(r"\s+", "", s)


def switch_on() -> bool:
    v = (os.environ.get("BENTER_PP_SPEED_FIX") or "off").strip().lower()
    if v not in ("on", "off"):
        raise ValueError(f"BENTER_PP_SPEED_FIX={v!r}: use on or off")
    return v == "on"


_SUP = "".join(bp._SUP_DIGITS)


def spd_cells(pdf_pages) -> dict:
    """{race line text without spaces: [SPD cell text, distance cell text]}, from the left-crop lines.
    One text with two different cells: 'conflict'."""
    out = {}
    for page in pdf_pages:
        left = page.crop((0, 0, page.width * 0.52, page.height))
        for ln in left.extract_text_lines(return_chars=True, strip=False):
            if bp._pp_line_date(ln["text"]) is None:
                continue
            ch = sorted(ln["chars"], key=lambda c: c["x0"])
            cell = "".join(c["text"] for c in ch if c["x0"] >= SPD_X0 and c["x1"] <= SPD_X1
                           and c["fontname"].endswith("PP2B")).strip()
            dist = "".join(c["text"] for c in ch if DIST_X0 <= c["x0"] < DIST_X1).strip()
            k = _key(ln["text"])
            out[k] = [cell, dist] if k not in out or out[k] == [cell, dist] else "conflict"
    return out


def spd_value(cell, dist):
    """The figure, or None. A minus figure is none (Brisnet prints no lifetime best for it). A race whose distance is
    printed in yards (three superscript digits, no furlongs: 870y, 1000y sprints) carries a figure on another scale that
    the PP's own lifetime best leaves out, so it is none too."""
    if not re.search(r"\d", dist) and len(re.findall("[" + re.escape(_SUP) + "]", dist)) >= 3:
        return None
    return int(cell) if re.fullmatch(r"[0-9]{1,3}", cell) and 1 <= int(cell) <= 130 else None


def spd_map(pdf_pages) -> dict:
    return cells_to_map(spd_cells(pdf_pages))


def cells_to_map(cells) -> dict:
    return {k: (v if v == "conflict" else spd_value(*v)) for k, v in cells.items()}


def make_extract(smap):
    def extract_speed_figures(block_lines):
        races = {}
        for line in block_lines:
            d = bp._pp_line_date(line)
            if d is None or d in races:
                continue
            v = smap.get(_key(line), "missing")
            tag = v if v in ("missing", "conflict") else ("blank" if v is None else "read")
            stats[tag] = stats.get(tag, 0) + 1
            if not isinstance(v, int):
                continue
            if '(T)' in line or bp._TURF_GOING_RE.search(line):      # surface rule: the live parser's, unchanged
                surf = 'T'
            elif re.search(r'\bAW\b|Tapeta|Polytrack|All.?Weather', line):
                surf = 'AW'
            else:
                surf = 'D'
            races[d] = (v, surf)
        return [races[d] for d in sorted(races, reverse=True)]
    return extract_speed_figures


def read_cells(path) -> dict:
    import pdfplumber
    with pdfplumber.open(Path(path)) as pdf:
        return spd_cells(pdf.pages)


def parse_pp_file(path, track=None):
    """Live parse_pp_file; with the switch on, SPD comes from its own column (pdfplumber reader only)."""
    bp.extract_speed_figures = _LIVE_EXTRACT
    if not switch_on():
        return bp.parse_pp_file(path, track)
    if bp.text_reader_for(path) != "pdfplumber":
        raise RuntimeError("speed fix needs the standard reader (pdfplumber)")
    bp.extract_speed_figures = make_extract(cells_to_map(read_cells(path)))
    try:
        return bp.parse_pp_file(path, track)
    finally:
        bp.extract_speed_figures = _LIVE_EXTRACT
