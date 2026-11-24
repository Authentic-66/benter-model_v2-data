"""Equibase result-chart PDF parser.

Phase 3A — Benter Model v2.

Reads a single Equibase standard result-chart PDF (or a directory of them) and
emits a structured dict / JSON document per source file. Designed to be format-
agnostic across years and tracks: parses the chart's logical structure rather
than relying on coordinate positions.

Honest extraction policy:
  * Missing fields become NULL — never imputed, never substituted with defaults.
  * Trip comments are preserved as raw text.
  * Speed figures are NULL when absent (most Equibase standard charts do not
    include them; the PP files in Phase 3B will).
  * Pace calls are stored as raw `<position><margin>` tokens. Feature
    engineering in Phase 3D decides what to do with them.

Filename handling: both `20190101-usa-gp-a-d.standard.pdf` (2019-2023) and
`01.01.26 GP Results.pdf` (2024-2026) are supported. Date and track are first
read from filename, then verified against the chart header text. Header wins
on conflict.

Usage:
  # Parse one PDF, print summary
  python equibase_pdf_parser.py parse <path.pdf> [--json out.json]

  # Parse a directory tree, write per-PDF JSON sidecars to a cache dir
  python equibase_pdf_parser.py batch <directory> --cache <cache_dir> [--limit N]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterable

import pdfplumber

PARSER_VERSION = "0.2.2-cand1.4"
# 1.4 CANDIDATE COPY (scripts_dpv1/candidate_1_4). The live parser is
# scripts/equibase_pdf_parser.py (0.1.0) and is NOT changed. Differences, each
# marked "1.4 fix":
#   (a) bare `FinalTime:` fallback when there is no FractionalTimes line
#       (GIL / SWF / ATO hand-timed or short races);
#   (b) Fairmount 2022-24 race header "FanDuel Sportsbook and Horse Racing"
#       (mixed case) accepted as a track name;
#   (c) "Forty" in distance words ("One Mile And Forty Yards", TAM).
#   (d) 0.2.1, 2026-11-23: every distance text on disk converts. "Fourth"
#       (One And One/Three Fourth Miles), numerators Thirteen-Fifteen
#       (One And Thirteen Sixteenth Miles), the tens, and Hundred/Thousand
#       yard counts (QH/Arabian "Three Hundred And Fifty Yards"). The
#       Hundred/Thousand path runs only when one of those words is present,
#       so every text that converted before converts the same.
#   (e) 0.2.2, 2026-11-23: W/P/S amounts. The first payout row is the official
#       winner; when it shows fewer amounts than there are money columns and no
#       other row shows more, its amounts are read from the LEFT (Win first).
#       Before, every row was read from the right, so a lone $2.40 under
#       "Win Place" was filed as the place payout (PRM 2022-05-13 R6).
#   (f) 0.2.2: horse-table header without an "Odds" column (non-wagering
#       races, e.g. ARP 2022-08-14 R9) is accepted; its rows load as
#       odds-missing rows. Before, the race loaded with no entries.
#   Horse identity with the country-of-foaling suffix is NOT a parser change:
#   see load_with_candidate.py (the parser already returns horse_country).
# Requirement: identical output to 0.1.0 on every live-DB chart
# (scripts_dpv1/candidate_1_4/reparse_identity.py).

log = logging.getLogger("equibase_parser")


# ---------------------------------------------------------------------------
# Filename / date normalization
# ---------------------------------------------------------------------------

# 2019-2023 standard: 20190101-usa-gp-a-d.standard.pdf
_FN_STANDARD = re.compile(
    r"^(?P<y>\d{4})(?P<m>\d{2})(?P<d>\d{2})-(?P<country>[a-z]{2,3})-(?P<track>[a-z]{2,4})",
    re.IGNORECASE,
)
# 2024-2026 doug naming: 01.01.26 GP Results.pdf
_FN_DOUG = re.compile(
    r"^(?P<m>\d{1,2})\.(?P<d>\d{1,2})\.(?P<y>\d{2,4})\s+(?P<track>[A-Za-z]{2,4})\s+Results",
    re.IGNORECASE,
)
# 2026 alternate doug naming: GP020126.pdf, GP041626USA.pdf
_FN_COMPACT = re.compile(
    r"^(?P<track>[A-Z]{2,4})(?P<m>\d{2})(?P<d>\d{2})(?P<y>\d{2})(?:USA)?\.pdf$",
    re.IGNORECASE,
)


@dataclass
class FilenameInfo:
    track_code: str | None = None
    date_iso: str | None = None
    naming_convention: str = "unknown"


def parse_filename(path: Path) -> FilenameInfo:
    """Extract (track_code, ISO date) from filename. Returns blanks on failure."""
    name = path.name
    if (m := _FN_STANDARD.match(name)):
        return FilenameInfo(
            track_code=m.group("track").upper(),
            date_iso=f"{m.group('y')}-{m.group('m')}-{m.group('d')}",
            naming_convention="equibase_standard",
        )
    if (m := _FN_DOUG.match(name)):
        y = m.group("y")
        if len(y) == 2:
            y = "20" + y  # 26 → 2026; safe inside the 21st century
        return FilenameInfo(
            track_code=m.group("track").upper(),
            date_iso=f"{y}-{int(m.group('m')):02d}-{int(m.group('d')):02d}",
            naming_convention="doug_short",
        )
    if (m := _FN_COMPACT.match(name)):
        y = m.group("y")
        if len(y) == 2:
            y = "20" + y
        return FilenameInfo(
            track_code=m.group("track").upper(),
            date_iso=f"{y}-{int(m.group('m')):02d}-{int(m.group('d')):02d}",
            naming_convention="doug_compact",
        )
    return FilenameInfo()


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

_MONTHS = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11,
    "December": 12,
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "Jun": 6, "Jul": 7,
    "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def normalize_name(name: str) -> str:
    """Canonical key for dedup: lowercase, strip punctuation/whitespace."""
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def strip_country_code(name: str) -> tuple[str, str | None]:
    """Split a bloodstock name into (base_name, country_code or None)."""
    m = re.search(r"\(([A-Z]{2,3})\)\s*$", name.strip())
    if m:
        return name[: m.start()].strip(), m.group(1)
    return name.strip(), None


def insert_spaces(camel: str) -> str:
    """Add spaces before capital letters in a CamelCase token.

    `JerseyRose` → `Jersey Rose`, `MrsRamonaG` → `Mrs Ramona G`,
    `D'wildcat` → `D'wildcat` (unchanged, no internal caps).
    """
    # don't split inside apostrophe contractions or single-letter trailing tokens
    out = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", camel)
    out = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", out)
    return out.strip()


def parse_comma_name(name: str) -> str:
    """`Ortiz,Jr.,Irad` → `Ortiz, Jr., Irad`. Just adds spaces after commas."""
    return re.sub(r",(?=\S)", ", ", name).strip()


def to_int(s: str | None) -> int | None:
    if s is None:
        return None
    s = s.replace(",", "").replace("$", "").strip()
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


def to_float(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.replace(",", "").replace("$", "").replace("*", "").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_date_long(text: str) -> str | None:
    """`January 1, 2019` → `2019-01-01`."""
    m = re.search(r"(?P<mon>[A-Za-z]+)\s*(?P<d>\d{1,2}),\s*(?P<y>\d{4})", text)
    if not m:
        return None
    mon = _MONTHS.get(m.group("mon"))
    if mon is None:
        return None
    return f"{int(m.group('y')):04d}-{mon:02d}-{int(m.group('d')):02d}"


# ---------------------------------------------------------------------------
# Distance normalization
# ---------------------------------------------------------------------------

_WORD_TO_NUM = {
    "One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5, "Six": 6,
    "Seven": 7, "Eight": 8, "Nine": 9, "Ten": 10, "Eleven": 11, "Twelve": 12,
    "Half": 0.5, "Quarter": 0.25, "Sixteenth": 1 / 16, "Eighth": 0.125,
    "Sixteen": 16, "Seventy": 70,
    "Forty": 40,  # 1.4 fix (c): "One Mile And Forty Yards"
    # 1.4 fix (d), 0.2.1
    "Fourth": 0.25, "Thirteen": 13, "Fourteen": 14, "Fifteen": 15,
    "Twenty": 20, "Thirty": 30, "Fifty": 50, "Sixty": 60, "Eighty": 80, "Ninety": 90,
}

_CARDINAL_SMALL = {k: v for k, v in _WORD_TO_NUM.items() if isinstance(v, int)}


def _cardinal(parts: list[str]) -> int | None:
    """1.4 fix (d): 'Three Hundred Fifty' -> 350, 'One Thousand' -> 1000 ('And' already dropped)."""
    total = cur = 0
    for w in parts:
        if w in _CARDINAL_SMALL:
            cur += _CARDINAL_SMALL[w]
        elif w == "Hundred":
            cur = (cur or 1) * 100
        elif w == "Thousand":
            total += (cur or 1) * 1000
            cur = 0
        else:
            return None
    return (total + cur) or None

# Yards per unit
_UNIT_YARDS = {
    "Furlong": 220,
    "Furlongs": 220,
    "Mile": 1760,
    "Miles": 1760,
    "Yards": 1,
    "Yard": 1,
}


def _wps_target_cols(idx: int, amounts: list, wps_payouts: list, money_columns: list,
                     top_ok: bool = False) -> list:
    """1.4 fix (e): which money columns a payout row's amounts belong to.

    Rows are read from the right (2nd = Place+Show, 3rd = Show), except the
    official winner's row: when it has fewer amounts than columns and no other
    row has more amounts, it is read from the left (Win first). It counts as the
    winner's row only when top_ok: it is the first line of the payout table
    (an earlier line that did not parse would make a lower row look first;
    PRM 2025-05-19 R2) and its horse was not disqualified (a horse DQ'd from 1st
    is printed first with its place amount; MNR 2025-10-20 R3)."""
    if not amounts:
        return []
    if idx == 0 and top_ok and len(amounts) < len(money_columns):
        others = [sum(1 for k in ("win_payout", "place_payout", "show_payout") if p.get(k) is not None)
                  for p in wps_payouts[1:]]
        if all(n <= len(amounts) for n in others):
            return money_columns[:len(amounts)]
    return money_columns[-len(amounts):]


def _words_to_number(words: list[str]) -> float | None:
    """Convert ['One','And','One','Sixteenth'] → 1.0625 etc.

    Handles 'One And One Half', 'Five And One Half', 'One And Seventy', etc.
    Pretty fragile; falls back to None on anything weird.
    """
    if not words:
        return None
    parts = [w for w in words if w not in ("And", "and")]
    if "Hundred" in parts or "Thousand" in parts:  # 1.4 fix (d)
        return _cardinal(parts)
    total = 0.0
    i = 0
    while i < len(parts):
        w = parts[i]
        if w in _WORD_TO_NUM:
            v = _WORD_TO_NUM[w]
            # Look ahead for "One Half" / "Three Eighths" patterns
            if i + 1 < len(parts) and parts[i + 1] in _WORD_TO_NUM:
                v2 = _WORD_TO_NUM[parts[i + 1]]
                if v2 < 1:  # combining whole + fraction OR numerator + unit
                    total += v * v2
                    i += 2
                    continue
            total += v
            i += 1
            continue
        return None
    return total if total else None


def normalize_distance(text: str) -> tuple[int | None, str | None]:
    """Convert a distance string like 'Five And One Half Furlongs On The Dirt'
    or 'About Seven And One Half Furlongs On The Turf' or 'One And One
    Sixteenth Miles On The Turf' into (yards, surface).

    Returns (yards_or_None, surface_or_None)."""
    s = text.strip()
    # Surface — must come first since "On The X" is a stable token
    surface = None
    surface_map = [
        ("All Weather", "AllWeather"),
        ("AllWeather", "AllWeather"),
        ("Tapeta Course", "Tapeta"),
        ("TapetaCourse", "Tapeta"),
        ("Tapeta", "Tapeta"),
        ("Turf", "Turf"),
        ("Dirt", "Dirt"),
        ("Main Track", "Dirt"),
    ]
    for keyword, sname in surface_map:
        if re.search(rf"On\s*The\s*{re.escape(keyword)}", s, re.IGNORECASE):
            surface = sname
            break

    # Strip "About " prefix and surface tail
    s_clean = re.sub(r"^About\s+", "", s, flags=re.IGNORECASE)
    s_clean = re.split(r"\s*On\s*The\s*", s_clean, maxsplit=1, flags=re.IGNORECASE)[0]

    # Some descriptions are like "Five And One Half Furlongs", "Seventy Yards" (rare),
    # or "One And One Sixteenth Miles And Seventy Yards"
    # We split on "And" only between unit boundaries.
    # Tokenize CamelCase to words
    words = insert_spaces(s_clean).split()
    # Find unit positions
    unit_positions = [(i, w) for i, w in enumerate(words) if w in _UNIT_YARDS]
    if not unit_positions:
        return None, surface

    yards_total = 0
    last_pos = 0
    for pos, unit in unit_positions:
        chunk = words[last_pos:pos]
        n = _words_to_number(chunk)
        if n is None:
            return None, surface
        yards_total += int(round(n * _UNIT_YARDS[unit]))
        last_pos = pos + 1
        # skip an "And" after the unit if present
        if last_pos < len(words) and words[last_pos] in ("And", "and"):
            last_pos += 1
    return yards_total, surface


# ---------------------------------------------------------------------------
# Race-block splitting
# ---------------------------------------------------------------------------

_HEADER_RE = re.compile(
    # 1.4 fix (b): Fairmount 2022-24 prints a mixed-case header,
    # "FanDuelSportsbookandHorse Racing - August 6, 2022 - Race 1".
    r"(?P<track>FanDuel\s*Sportsbook\s*and\s*Horse\s*Racing|[A-Z][A-Z\s\.&'-]*?)\s*-\s*(?P<date>[A-Z][a-z]+\s*\d{1,2},\s*\d{4})\s*-\s*Race\s*(?P<num>\d+)",
)


def split_into_races(full_text: str) -> list[dict[str, Any]]:
    """Find each race block in the concatenated PDF text.

    Returns a list of {header: match-dict, body: str} segments.
    """
    matches = list(_HEADER_RE.finditer(full_text))
    if not matches:
        return []

    blocks: list[dict[str, Any]] = []
    for i, m in enumerate(matches):
        body_start = m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        body = full_text[body_start:body_end]
        blocks.append(
            {
                "track_text": m.group("track").strip(),
                "date_text": m.group("date").strip(),
                "race_num": int(m.group("num")),
                "body": body,
            }
        )
    return blocks


# ---------------------------------------------------------------------------
# Horse-row parsing
# ---------------------------------------------------------------------------

_HORSE_NAME_PAREN = re.compile(r"^(?P<name>.+?)\((?P<jockey>[^()]+)\)$")
_RUNRECORD_RE = re.compile(r"^(?:---|\d{1,2}[A-Za-z]{3}\d{2}\d{1,2}[A-Z]{2,4}\d{1,2})$")
_ODDS_RE = re.compile(r"^\d+\.\d+\*?$")
# A call/Fin token: position 1-14, then a margin (Nose/Head/Neck, whole
# lengths, or lengths plus a quarter/half/three-quarter fraction).
_GLUED_FIN_RE = re.compile(
    r"^(?:1[0-4]|[1-9])(?:Nose|Head|Neck|[1-9]\d?|(?:[1-9]\d?)?[13]/[24])?$")
_INT_RE = re.compile(r"^\d+$")
# Equipment is either letter codes (`L`, `Lb`, `Lbf`) or "--" meaning none.
_EQUIPMENT_RE = re.compile(r"^(?:[A-Za-z]+|--)$")
_CALL_HEADER_RE = re.compile(
    r"LastRaced\s+Pgm\s+HorseName\(Jockey\)\s+Wgt\s*M/E\s+PP\s+(?P<calls>.+?)\s+Odds\s+Comments?",
)
# 1.4 fix (f): a non-wagering race's table has no Odds column at all. Used only
# when "Odds" is nowhere in the header (QH tables say "Fin Odds Ind.Time Sp.In.
# Comments" and must still fail to match, as before).
_CALL_HEADER_NO_ODDS_RE = re.compile(
    r"LastRaced\s+Pgm\s+HorseName\(Jockey\)\s+Wgt\s*M/E\s+PP\s+(?P<calls>.+?)\s+Comments?",
)


@dataclass
class CallHeader:
    """Order of pace columns in this race's horse table, e.g. ['Start','1/4','3/8','Str','Fin']."""

    columns: list[str]
    has_odds: bool = True  # 1.4 fix (f): False for a non-wagering race's table

    @property
    def n_calls(self) -> int:
        return len(self.columns)


def parse_call_header(header_line: str) -> CallHeader | None:
    """Read 'Start 1/4 3/8 Str Fin' from inside the header line."""
    has_odds = "Odds" in header_line
    m = (_CALL_HEADER_RE if has_odds else _CALL_HEADER_NO_ODDS_RE).search(header_line)
    if not m:
        return None
    cols = m.group("calls").split()
    return CallHeader(columns=cols, has_odds=has_odds)


def split_horsename_jockey(token: str) -> tuple[str, str | None]:
    """`Liberale(FR)(Lopez,Paco)` → ('Liberale(FR)', 'Lopez, Paco').

    Find the LAST top-level paren group: that's the jockey.
    Everything before is the (possibly country-coded) horse name.
    """
    # find last balanced (...) at end
    if not token.endswith(")"):
        return token, None
    depth = 0
    last_open = None
    for i in range(len(token) - 1, -1, -1):
        c = token[i]
        if c == ")":
            depth += 1
        elif c == "(":
            depth -= 1
            if depth == 0:
                last_open = i
                break
    if last_open is None:
        return token, None
    jockey_raw = token[last_open + 1 : -1]
    horse_raw = token[:last_open]
    return horse_raw, parse_comma_name(jockey_raw)


def parse_pace_token(tok: str, field_size: int | None = None) -> tuple[int | None, str | None]:
    """Split a chart pace token into (position, margin_text).

    Examples:
      `64` → (6, '4'),  `1Head` → (1, 'Head'),  `21/2` → (2, '1/2'),
      `15` → (1, '5'),  `2Nose` → (2, 'Nose'),  `7` → (7, None),
      `10` → (10, None),  `101/2` → (10, '1/2'),  `11` → (11, None)

    Disambiguation: a 2-digit token `1X` could mean either "position 1 by X
    lengths" or "position 1X (10-19) by no margin". We use field_size when
    available — positions can never exceed field_size, so `15` in a 7-horse
    race must be position 1 by 5 lengths.
    """
    if tok == "---" or tok == "":
        return None, None
    # Special: exact 2-digit tokens 10..14 are bare positions only when the
    # field is that large and they aren't followed by anything.
    if tok in ("10", "11", "12", "13", "14"):
        n = int(tok)
        if field_size is not None and n > field_size:
            # Must be position 1, margin = second digit
            return 1, tok[1]
        return n, None
    # `10X..14X` where X is more chars: position 10-14, margin X
    m = re.match(r"^(1[0-4])([A-Za-z].*|\d+/\d+|\d+)$", tok)
    if m:
        pos = int(m.group(1))
        margin = m.group(2)
        if field_size is not None and pos > field_size:
            # field too small for pos 10+, fall through to single-digit parse
            pass
        else:
            return pos, margin
    # Single digit position with margin
    m = re.match(r"^([1-9])([A-Za-z].*|\d+/\d+|\d+)?$", tok)
    if m:
        return int(m.group(1)), m.group(2)
    return None, tok


def margin_to_lengths(margin: str | None) -> float | None:
    """Convert margin text into lengths.

    'Head' → 0.1, 'Neck' → 0.25, 'Nose' → 0.05, '1/2' → 0.5, '11/2' → 1.5,
    '213/4' would mean 21 3/4 = 21.75, etc. Returns None when no margin
    information is present (don't impute zero).
    """
    if margin is None or margin == "":
        return None
    m = margin.lower().strip()
    fixed = {"head": 0.1, "neck": 0.25, "nose": 0.05}
    if m in fixed:
        return fixed[m]
    # number with optional fraction: '11/2' = 1 + 1/2, '13/4' = 1 + 3/4
    # but also '1/2' = 0.5 alone
    mat = re.match(r"^(\d+)?(\d/\d)?$", margin)
    if mat:
        whole = int(mat.group(1) or 0)
        frac = 0.0
        if mat.group(2):
            a, b = mat.group(2).split("/")
            frac = int(a) / int(b)
        return whole + frac
    # try generic '21/2' = 2.5 etc by greedy splitting last 'a/b'
    mat = re.match(r"^(\d+?)(\d+)/(\d+)$", margin)
    if mat:
        return int(mat.group(1)) + int(mat.group(2)) / int(mat.group(3))
    return None


def equipment_flags(code: str | None) -> dict[str, int]:
    """Parse Equibase M/E codes.

    L = Lasix, b = blinkers, f = front bandages,
    B = first-time blinkers (uppercase), F = first-time front bandages.
    """
    if not code:
        return {
            "has_lasix": 0, "has_blinkers": 0, "has_front_bandages": 0,
            "first_time_blinkers": 0, "first_time_bandages": 0,
        }
    return {
        "has_lasix": int("L" in code or "l" in code),
        "has_blinkers": int("b" in code or "B" in code),
        "has_front_bandages": int("f" in code or "F" in code),
        "first_time_blinkers": int("B" in code),
        "first_time_bandages": int("F" in code),
    }


def parse_horse_row(row: str, header: CallHeader) -> dict[str, Any] | None:
    """Parse a single horse data line into a dict.

    Strategy: tokenize on whitespace, then identify each field by anchor:
      1. last token group: trip comment (after odds)
      2. odds: first token matching `\\d+\\.\\d+\\*?`
      3. horse(jockey) token: the one ending in ')'
      4. weight: first int after horse token
      5. equipment: optional letter-only token between weight and PP
      6. PP, Start, then N call columns, then odds, then comments
    """
    tokens = row.split()
    if len(tokens) < 6:
        return None

    # find horse(jockey) token — contains a '('
    horse_idx = None
    for i, t in enumerate(tokens):
        if "(" in t and t.endswith(")"):
            horse_idx = i
            break
    if horse_idx is None or horse_idx < 1:
        return None

    last_raced_tokens = tokens[:horse_idx - 1]
    pgm = tokens[horse_idx - 1]
    horse_token = tokens[horse_idx]

    last_raced = " ".join(last_raced_tokens) if last_raced_tokens else None
    horse_raw, jockey = split_horsename_jockey(horse_token)
    horse_name = insert_spaces(horse_raw)
    horse_clean, country = strip_country_code(horse_name)
    # The chart prints a disqualified horse as `DQ-<Name>`. The prefix is not
    # part of the name: left on, the loader files the run under a phantom horse.
    disqualified = horse_clean.startswith("DQ-")
    if disqualified:
        horse_clean = horse_clean[3:].strip()

    # Right of horse token
    rest = tokens[horse_idx + 1 :]
    if not rest:
        return None
    weight = to_int(rest[0])
    if weight is None:
        return None
    rest = rest[1:]
    # Equipment is optional letters-only or "--"; otherwise PP/integer.
    # "--" is the chart's placeholder for "no equipment" (common in chart years
    # where every horse gets neither Lasix nor blinkers).
    equipment = None
    if rest and _EQUIPMENT_RE.match(rest[0]) and not _INT_RE.match(rest[0]):
        if rest[0] != "--":
            equipment = rest[0]
        # else: leave equipment None — flags will all be 0
        rest = rest[1:]

    # Find odds token from left so we can split call columns ↔ comments.
    # In rare rows, pdfplumber glues the Fin-call token and odds together with
    # no whitespace (e.g. `10101/2122.60` for Fin=10 by 10 1/2L + odds 122.60).
    # Fall back to splitting such a glued token.
    odds_idx = None
    odds_token = None
    for i, t in enumerate(rest):
        if _ODDS_RE.match(t):
            odds_idx = i
            odds_token = t
            break
    if odds_idx is None:
        # Try the glued case: a token `<fin><odds>`. Odds carry two decimals
        # and 1-3 integer digits (long shots run past 100-1); try each and keep
        # the splits whose prefix is a well-formed Fin token. Use the split
        # only when exactly one works -- `81111.80` (8th by 1 at 111.80, or
        # 8th by 11 at 11.80) stays unparsed rather than guessed.
        for i, t in enumerate(rest):
            splits = set()
            for odds_int in (r"\d", r"[1-9]\d", r"[1-9]\d\d"):
                mg = re.match(rf"^(.+?)({odds_int}\.\d\d\*?)$", t)
                if mg and _GLUED_FIN_RE.match(mg.group(1)):
                    splits.add((mg.group(1), mg.group(2)))
            if len(splits) == 1:
                (split,) = splits
                rest[i:i + 1] = list(split)
                odds_idx = i + 1
                odds_token = split[1]
                break
    odds_missing = odds_idx is None
    if odds_missing:
        # No odds at all: a non-starter (bets refunded) or a horse running for
        # purse money only. Read the row by the header's column count; the
        # race-level pass decides from the footnotes whether to keep it.
        n_calls = len(header.columns) if header.columns else 0
        odds_idx = 1 + n_calls  # PP + Start (if any) + call columns
        if n_calls == 0 or len(rest) < odds_idx or not all(
                t == "---" or _GLUED_FIN_RE.match(t) for t in rest[1:odds_idx]):
            return None
        is_fav = False
        odds_value = None
    else:
        is_fav = odds_token.endswith("*")
        odds_value = to_float(odds_token)

    # Expected layout in `rest`: PP, [Start], *call_columns, ODDS, *comment.
    # "Start" appears in the header for most races but is omitted in some
    # distance races where the first call is taken at 1/4 mile (so the start
    # position simply isn't recorded). Honor whichever header we're given.
    if odds_idx < 1:
        return None
    pp = to_int(rest[0])
    has_start_col = bool(header.columns) and header.columns[0].lower() == "start"
    if has_start_col:
        if odds_idx < 2:
            return None
        start = to_int(rest[1])
        call_values = rest[2:odds_idx]
    else:
        start = None
        call_values = rest[1:odds_idx]
    comment_tokens = rest[odds_idx:] if odds_missing else rest[odds_idx + 1 :]
    trip_comment = " ".join(comment_tokens) if comment_tokens else None

    # Map call columns to header labels. Header may start with "Start" or
    # directly with the first fractional call.
    pace_calls: dict[str, str] = {}
    if header.columns:
        if has_start_col:
            pace_calls["Start"] = str(start) if start is not None else None
            call_labels_after_start = header.columns[1:]
        else:
            call_labels_after_start = header.columns
        for label, val in zip(call_labels_after_start, call_values):
            pace_calls[label] = val
        # extra unmatched values are stored under numeric keys (defensive)
        if len(call_values) > len(call_labels_after_start):
            for i, val in enumerate(call_values[len(call_labels_after_start) :], start=1):
                pace_calls[f"_extra_{i}"] = val

    # Defer finish-pos / beaten-lengths derivation: we need to know field_size
    # to disambiguate "1X" tokens. parse_race_block does this in a second pass.
    finish_pos: int | None = None
    margin_text: str | None = None
    beaten_lengths: float | None = None

    eq_flags = equipment_flags(equipment)

    return {
        "program_num": pgm,
        "horse_name": horse_clean,
        "horse_country": country,
        "disqualified": int(disqualified),
        "odds_missing": int(odds_missing),
        "non_betting": 0,  # set by parse_race_block from the footnotes
        "jockey": jockey,
        "last_raced_raw": last_raced,
        "weight_lbs": weight,
        "equipment": equipment,
        **eq_flags,
        "post_pos": pp,
        "start_pos": start,
        "pace_calls": pace_calls,
        "finish_pos": finish_pos,
        "winning_margin_text": margin_text,
        "beaten_lengths": beaten_lengths,
        "final_odds": odds_value,
        "is_favorite": int(is_fav),
        "trip_comment": trip_comment,
        "speed_figure": None,  # not present in standard charts
    }


# ---------------------------------------------------------------------------
# Race-block field extraction
# ---------------------------------------------------------------------------

@dataclass
class RaceParseWarnings:
    items: list[str] = field(default_factory=list)

    def add(self, msg: str) -> None:
        self.items.append(msg)


def _line_iter(body: str) -> list[str]:
    return [ln.rstrip() for ln in body.splitlines() if ln.strip()]


def _extract_simple(pattern: str, text: str, flags: int = 0) -> str | None:
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None


def _parse_purse(text: str) -> int | None:
    m = re.search(r"Purse:\s*\$?([\d,]+)", text)
    return to_int(m.group(1)) if m else None


def _parse_value_of_race(text: str) -> tuple[int | None, str | None]:
    # Strict comma-grouping so that `$22,4701st$12,600,...` cleanly splits into
    # value=22,470 and breakdown=`1st$12,600,...`.
    m = re.search(r"ValueofRace:\s*\$?(\d{1,3}(?:,\d{3})*|\d+)\s*(.*)", text)
    if not m:
        return None, None
    return to_int(m.group(1)), m.group(2).strip() or None


def _parse_available_money(text: str) -> int | None:
    m = re.search(r"AvailableMoney:\s*\$?([\d,]+)", text)
    return to_int(m.group(1)) if m else None


def _parse_track_record(text: str) -> tuple[str | None, str | None, str | None]:
    """`CurrentTrackRecord:(DiscreetDancer-1:02.34-December3,2011)`."""
    m = re.search(
        r"CurrentTrackRecord:\s*\(([^-]+)-([\d:.]+)-([A-Za-z]+\s*\d{1,2},\s*\d{4})\)",
        text,
    )
    if not m:
        return None, None, None
    return insert_spaces(m.group(1).strip()), m.group(2).strip(), parse_date_long(m.group(3))


def _parse_weather(text: str) -> tuple[str | None, int | None, str | None]:
    m = re.search(r"Weather:\s*([A-Za-z]+),(\d+)\W+Track:\s*([A-Za-z]+)", text)
    if not m:
        return None, None, None
    return m.group(1), to_int(m.group(2)), m.group(3)


def _parse_off_at(text: str) -> tuple[str | None, str | None, str | None]:
    # Split into independent extractions — combining them in one regex causes
    # non-greedy matching to settle for the shortest match without TimingMethod.
    off_at = None
    start_note = None
    timing = None

    mo = re.search(r"Offat:\s*(\d[\d:]*)", text)
    if mo:
        off_at = mo.group(1)

    # Start note: from "Start:" up to either TimingMethod or end-of-line.
    ms = re.search(r"Start:(.+?)(?:\s*TimingMethod:|\n|$)", text)
    if ms:
        start_note = ms.group(1).strip() or None

    # Timing method runs to the end of the line — explicitly stop at newline
    # so we don't suck in the table header that follows on the next line.
    mt = re.search(r"TimingMethod:\s*([^\n\r]+)", text)
    if mt:
        timing = mt.group(1).strip()

    return off_at, start_note, timing


def _parse_fractionals(text: str) -> tuple[list[str], str | None, str | None]:
    """`FractionalTimes:22.56 46.23 59.21 FinalTime:1:05.90 TimefromGate:1:03.65`."""
    m = re.search(
        r"FractionalTimes:\s*([\d:.\s]+?)\s*FinalTime:\s*([\d:.]+)(?:\s*TimefromGate:\s*([\d:.]+))?",
        text,
    )
    if not m:
        return [], None, None
    fracs = [t for t in m.group(1).split() if t]
    return fracs, m.group(2), m.group(3)


def _parse_split_times(text: str) -> list[str]:
    m = re.search(r"SplitTimes:\s*(.+?)$", text, re.MULTILINE)
    if not m:
        return []
    return re.findall(r"\(([^)]+)\)", m.group(1))


def _parse_run_up(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"Run-Up:\s*(\d+)feet(?:TemporaryRail:\s*(\d+)feet)?", text)
    if not m:
        return None, None
    return to_int(m.group(1)), to_int(m.group(2)) if m.group(2) else None


def _parse_distance_line(text: str) -> tuple[str | None, int | None, str | None]:
    # Prefer the form with a track record (clean delimiter). Some races (esp.
    # newer AllWeather meets, or surfaces with no record yet) omit
    # CurrentTrackRecord — fall back to end-of-line.
    m = re.search(r"Distance:\s*(.+?)CurrentTrackRecord:", text)
    if not m:
        m = re.search(r"Distance:\s*(.+?)(?:\n|Purse:|AvailableMoney:)", text)
    if not m:
        return None, None, None
    raw = m.group(1).strip()
    distance_text = insert_spaces(raw)
    yards, surface = normalize_distance(distance_text)
    return distance_text, yards, surface


def _parse_claiming_price(text: str) -> int | None:
    """Pull top claiming price from the conditions line.

    `ClaimingPrice:$12,500` or `ClaimingPrice:$30,000-$25,000`.
    """
    m = re.search(r"ClaimingPrice:\s*\$([\d,]+)", text)
    return to_int(m.group(1)) if m else None


def _parse_winner_pedigree(text: str) -> dict[str, Any]:
    """`Winner: JerseyRose,BayFilly,byMuchoMachoManoutofSweetRedemption,byD'wildcat.FoaledMar17,2016inKentucky.`."""
    out: dict[str, Any] = {}
    m = re.search(
        r"Winner:\s*(?P<name>[^,]+?),(?P<color_sex>[^,]+),by(?P<sire>.+?)outof(?P<dam>.+?),by(?P<dam_sire>.+?)\.Foaled\s*(?P<foaled>[A-Za-z]+\s*\d{1,2},\s*\d{4})(?:\s*in\s*(?P<place>[A-Za-z\s]+?)\.)?",
        text,
    )
    if not m:
        return out
    out["name"] = insert_spaces(m.group("name").strip())
    color_sex = insert_spaces(m.group("color_sex").strip())
    # color is everything except the last word (which is sex)
    parts = color_sex.split()
    if len(parts) >= 2:
        out["color"] = " ".join(parts[:-1])
        out["sex"] = parts[-1]
    out["sire"] = insert_spaces(m.group("sire").strip().lstrip("="))
    out["dam"] = insert_spaces(m.group("dam").strip().lstrip("="))
    out["dam_sire"] = insert_spaces(m.group("dam_sire").strip().lstrip("="))
    out["foaled_date"] = parse_date_long(m.group("foaled"))
    out["foaled_place"] = m.group("place").strip() if m.group("place") else None
    return out


def _parse_breeder_owner_trainer(text: str) -> dict[str, str | None]:
    def _clean(s: str | None) -> str | None:
        if s is None:
            return None
        return insert_spaces(parse_comma_name(s))
    return {
        "breeder": _clean(_extract_simple(r"Breeder:\s*(.+?)$", text, re.MULTILINE)),
        "owner_winner": _clean(_extract_simple(r"^Owner:\s*(.+?)$", text, re.MULTILINE)),
        "trainer_winner": _clean(_extract_simple(r"^Trainer:\s*(.+?)$", text, re.MULTILINE)),
    }


def _parse_scratched(text: str) -> list[dict[str, str | None]]:
    m = re.search(r"ScratchedHorse\(s\):\s*(.+?)(?:TotalWPSPool|Pgm\s+Horse|PastPerformance|Trainers:|Owners:|$)",
                  text, re.DOTALL)
    if not m:
        return []
    raw = m.group(1).strip().rstrip(",").replace("\n", "")
    out: list[dict[str, str | None]] = []
    # Match `Name(Reason)` repeatedly. Allow ',' or end-of-string after the
    # close-paren so the final scratched horse isn't dropped.
    for tok in re.finditer(r"([A-Za-z][A-Za-z'\-\.\s]*?)\(([^)]+)\)", raw):
        name, reason = tok.group(1), tok.group(2)
        out.append({"name": insert_spaces(name.strip()), "reason": reason.strip()})
    return out


def _parse_dead_heats(text: str, pgms: list[str]) -> dict[str, int]:
    """`Dead Heats:` block → {program_num: shared position}.

    The block reads `DeadHeats: 1stplace-#5Slewssongofthenile` with one
    `Nthplace-#<pgm><Name>` line per horse. Program number and name run
    together, so the pgm is the longest known program number that prefixes
    the text and is not followed by a lowercase letter (`#1AAbby` is 1A,
    `#1Abby` is 1).
    """
    m = re.search(r"DeadHeats:(.*)", text, re.DOTALL)
    if not m:
        return {}
    out: dict[str, int] = {}
    known = sorted(set(pgms), key=len, reverse=True)
    for i, ln in enumerate(m.group(1).splitlines()):
        hit = re.match(r"\s*(\d+)(?:st|nd|rd|th)place-#(\S+)", ln)
        if not hit:
            if i == 0:
                continue
            break
        rest = hit.group(2)
        for p in known:
            if rest.startswith(p) and not rest[len(p):len(p) + 1].islower():
                out[p] = int(hit.group(1))
                break
    return out


def _parse_disqualifications(text: str, entries: list[dict[str, Any]]) -> list[tuple[str, int, int]]:
    """`Disqualification(s):` block → [(program_num, from_pos, to_pos)].

    The block reads `Disqualification(s): #3CashierCheckfrom1to5`, one DQ per
    line. Program number and name run together, so the pgm is the known
    program number whose horse name the rest of the text spells out (falling
    back to the dead-heat prefix rule).
    """
    m = re.search(r"Disqualification\(s\):(.*)", text, re.DOTALL)
    if not m:
        return []
    names = {e["program_num"]: re.sub(r"[^A-Z0-9]", "", e["horse_name"].upper()) for e in entries}
    known = sorted(names, key=len, reverse=True)
    out: list[tuple[str, int, int]] = []
    for i, ln in enumerate(m.group(1).splitlines()):
        hit = re.match(r"\s*#(\S+?)from(\d+)to(\d+)\s*$", ln)
        if not hit:
            if i == 0:
                continue
            break
        rest = hit.group(1)
        flat = re.sub(r"[^A-Z0-9]", "", rest.upper())
        pgm = next((p for p in known if flat == p.upper() + names[p]), None)
        if pgm is None:
            pgm = next((p for p in known if rest.startswith(p)
                        and not rest[len(p):len(p) + 1].islower()), None)
        if pgm is not None:
            out.append((pgm, int(hit.group(2)), int(hit.group(3))))
    return out


_ORDERED_EXOTICS = ("EXACTA", "TRIFECTA", "SUPERFECTA", "SUPERHIGHFIVE")


def _tote_mismatches(order: dict[str, int], forced: dict[str, int], n_money: int,
                     exotics: list[dict[str, Any]]) -> int:
    """How many tote records (WPS rows, ordered exotics) disagree with `order`.

    `forced` is the WPS-implied position per pgm (1 win, 2 place, 3 show);
    every horse `order` puts inside the money must have a WPS row. An ordered
    exotic's winning numbers must read as `order`, ties (dead heats) allowed.
    """
    bad = sum(order.get(p) != f for p, f in forced.items())
    bad += sum(1 for p, pos in order.items() if pos <= n_money and p not in forced)
    for x in exotics:
        nm = re.sub(r"[^A-Z]", "", (x.get("wager_name") or "").upper())
        if nm not in _ORDERED_EXOTICS:
            continue
        slots = [s.split("/") for s in (x.get("winning_numbers") or "").split("-")]
        seen: list[int] = []
        for slot in slots:
            ps = [order.get(p) for p in slot]
            if any(v is None for v in ps):
                bad += 1
                break
            if any(v != 1 + sum(s < v for s in seen) for v in ps):
                bad += 1
                break
            seen.extend(ps)
    return bad


def _official_positions(entries: list[dict[str, Any]], body: str, footnotes: str | None,
                        forced: dict[str, int], money_columns: list[str],
                        exotics: list[dict[str, Any]], warnings: RaceParseWarnings) -> None:
    """Set `official_finish_pos`: the order the tote paid on.

    `finish_pos` is crossing order (the training label). Betting is graded on
    the official order instead:
    * an on-track DQ (stewards' inquiry or objection) moves the horse to its
      placing and the tote pays on that order;
    * a post-race DQ (e.g. a positive test) is announced after the tote paid as
      run, so the official order for betting stays as run;
    * a non-betting interest (ran for purse money only) is not in the order at
      all: NULL, and the betting horses behind it move up.
    The decision is per DQ, since one race can hold both kinds (CT 2022-02-03
    R7: an on-track DQ from 3rd and a later ruling against the winner). Every
    subset of the race's DQs is applied and checked against the WPS table and
    the ordered exotics, and the subset the tote agrees with best is used.
    When several agree equally (a DQ that only moves horses outside every paid
    position), a footnote naming a positive test or a commission ruling means
    as run (fewest DQs applied), anything else the stewards' placing (most).
    """
    crossing = {e["program_num"]: e["finish_pos"] for e in entries if e.get("finish_pos") is not None}
    betting_out = [e["program_num"] for e in entries if e.get("non_betting")]

    def without_non_betting(o: dict[str, int]) -> dict[str, int]:
        nb = [o[p] for p in betting_out if p in o]
        return {p: v - sum(1 for x in nb if x < v) for p, v in o.items() if p not in betting_out}

    def placed(applied: list[tuple[str, int, int]]) -> dict[str, int]:
        # Stewards' placing: take the DQ'd horses out, close up the order, then
        # put each back at its placing (lowest first), pushing the rest down.
        out_pgms = {p for p, _, _ in applied}
        o = {p: pos - sum(1 for d in out_pgms if d in crossing and crossing[d] < pos)
             for p, pos in crossing.items() if p not in out_pgms}
        for p, _, to in sorted(applied, key=lambda d: d[2]):
            o = {q: v + 1 if v >= to else v for q, v in o.items()}
            o[p] = to
        return without_non_betting(o)

    order = without_non_betting(crossing)
    dqs = _parse_disqualifications(body, entries)
    if dqs:
        for p, frm, _ in dqs:
            if crossing.get(p) != frm:
                # The DQ line is the chart's own statement of where the horse
                # crossed. A disagreement is a misread Fin token (a 1st by 1 1/2
                # in a 10+ field read as `11/2` = 11th): use the DQ line.
                warnings.add(f"dq_from_mismatch:pgm={p}:{frm}!={crossing.get(p)}")
                crossing[p] = frm
        order = without_non_betting(crossing)
        n_money = len(money_columns)
        scored = []
        for mask in range(1 << len(dqs)):
            applied = [d for i, d in enumerate(dqs) if mask >> i & 1]
            o = placed(applied)
            scored.append((_tote_mismatches(o, forced, n_money, exotics), len(applied), o))
        best = min(s[0] for s in scored)
        tied = [s for s in scored if s[0] == best]
        notes = re.sub(r"[^A-Z]", "", (footnotes or "").upper())
        as_run_note = bool(re.search(r"POSITIVETEST|COMMISSION|POSTRACE", notes))
        if len(tied) == 1:
            how = "tote"
        elif as_run_note:
            how = "footnote"
        else:
            how = "default"
        pick = min(tied, key=lambda s: s[1]) if as_run_note else max(tied, key=lambda s: s[1])
        order = pick[2]
        warnings.add(f"official:{pick[1]}of{len(dqs)}_applied:{how}")
        if best > 0:
            warnings.add(f"official_tote_mismatch:{best}")
    for e in entries:
        e["official_finish_pos"] = order.get(e["program_num"])


def _parse_total_wps_pool(text: str) -> int | None:
    m = re.search(r"TotalWPSPool:\s*\$([\d,]+)", text)
    return to_int(m.group(1)) if m else None


def _parse_payouts_block(text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Returns (wps_payouts, exotics, money_columns).

    Payouts block sits between the `Pgm Horse Win [Place] [Show] WagerType ...`
    header line and `PastPerformanceRunningLinePreview` (or similar terminator).

    The `money_columns` list documents which of Win/Place/Show actually exist
    in this chart (small fields without Show, very small fields with only Win).
    Caller uses it to align variable-length amount rows to the correct columns.
    """
    m = re.search(
        r"Pgm\s+Horse\s+(?P<cols>Win(?:\s+Place(?:\s+Show)?)?)\s+WagerType\s+WinningNumbers\s+Payoff\s+Pool(?:\s+Carryover)?\s*\n(?P<block>.+?)(?:PastPerformance|Trainers:|Footnotes)",
        text,
        re.DOTALL,
    )
    wps: list[dict[str, Any]] = []
    exotics: list[dict[str, Any]] = []
    if not m:
        return wps, exotics, ["Win", "Place", "Show"]
    money_columns = m.group("cols").split()
    block = m.group("block")

    block_lines = block.splitlines()
    for li, raw_line in enumerate(block_lines):
        line = raw_line.strip()
        if not line:
            continue
        # Try to split into left-side (WPS) and right-side (exotic). The left
        # side starts with `<pgm> <horsename>` and 1-3 dollar amounts; the right
        # starts with `$<amt>WagerType`.
        # The pdfplumber output puts both halves on the same line separated by
        # spaces. We find the start of the right side by looking for the first
        # `$\d` token; that's where the exotic begins.
        right_match = re.search(r"(\$[\d.]+\S+\s+[\d\-A-Za-z()/]+\s+[\d,.]+(?:\s+[\d,]+)?(?:\s+[\d,]+)?)\s*$", line)
        if right_match:
            right = right_match.group(1).strip()
            left = line[: right_match.start()].strip()
        else:
            right = None
            left = line

        if left:
            # left may be "<pgm> <horse name tokens...> <win> <place> <show>"
            # tokens at the end are dollar amounts (1, 2, or 3 of them)
            ltoks = left.split()
            # collect trailing decimal/integer money tokens
            money_tail: list[str] = []
            while ltoks and re.match(r"^\d+(?:\.\d+)?$", ltoks[-1]):
                money_tail.insert(0, ltoks.pop())
            if ltoks and money_tail:
                pgm = ltoks[0]
                horse_tokens = ltoks[1:] or []
                horse_name = insert_spaces(" ".join(horse_tokens))
                horse_name, _country = strip_country_code(horse_name)
                wps_entry = {"pgm": pgm, "horse_name": horse_name.strip()}
                # money_tail is win/place/show in order
                if len(money_tail) >= 1:
                    wps_entry["win_payout"] = to_float(money_tail[0])
                if len(money_tail) >= 2:
                    wps_entry["place_payout"] = to_float(money_tail[1])
                if len(money_tail) >= 3:
                    wps_entry["show_payout"] = to_float(money_tail[2])
                # 1.4 fix (e): non-empty lines above this one; popped in parse_race_block
                wps_entry["_line"] = sum(1 for x in block_lines[:li] if x.strip())
                wps.append(wps_entry)

        if right:
            # Right-side exotic: `$<base><Name> <numbers> <payoff> <pool> [carryover]`
            # `/` in the numbers = alternatives in one leg, e.g. a Pick 4
            # `2-9-5/7-9` where a scratch substitute made 5 or 7 count.
            rm = re.match(
                r"\$(?P<base>[\d.]+)(?P<name>[A-Za-z][A-Za-z0-9\-\s/]*?)\s+(?P<nums>[\d\-A-Za-z()/]+?)\s+(?P<payoff>[\d,]+(?:\.\d+)?)(?:\s+(?P<pool>[\d,]+))?(?:\s+(?P<carry>[\d,]+))?\s*$",
                right,
            )
            if rm:
                name_raw = rm.group("name").strip()
                # split qualifier like "(3correct)" off the numbers
                nums_raw = rm.group("nums")
                qual_match = re.search(r"\(([^)]+)\)$", nums_raw)
                qualifier = None
                if qual_match:
                    qualifier = qual_match.group(1)
                    nums_raw = nums_raw[: qual_match.start()]
                else:
                    # A long ticket wraps its "(Ncorrect)" onto the next
                    # line: either "...-5(4" + "correct)" or "...-6/11" +
                    # "(5correct)".
                    nxt = block_lines[li + 1].strip() if li + 1 < len(block_lines) else ""
                    open_m = re.search(r"\((\d+)$", nums_raw)
                    if open_m and re.fullmatch(r"correct\)", nxt):
                        qualifier = open_m.group(1) + "correct"
                        nums_raw = nums_raw[: open_m.start()]
                    elif not open_m:
                        whole = re.fullmatch(r"\((\d+correct)\)", nxt)
                        if whole:
                            qualifier = whole.group(1)
                wager_name_clean = insert_spaces(name_raw.replace("-", " ")).strip() or name_raw
                exotics.append(
                    {
                        "wager_type": f"${rm.group('base')} {wager_name_clean}",
                        "base_amount": to_float(rm.group("base")),
                        "wager_name": wager_name_clean,
                        "winning_numbers": nums_raw,
                        "qualifier": qualifier,
                        "payoff": to_float(rm.group("payoff")),
                        "pool": to_int(rm.group("pool")),
                        "carryover": to_int(rm.group("carry")),
                    }
                )
    return wps, exotics, money_columns


def _parse_trainers_list(text: str) -> dict[str, str]:
    """`Trainers: 4-Ritvo,Katherine;6-Gold,Stanley;1-Bates,Larry;...`"""
    m = re.search(r"Trainers:\s*(.+?)(?:Owners:|Footnotes|$)", text, re.DOTALL)
    if not m:
        return {}
    out: dict[str, str] = {}
    raw = m.group(1).replace("\n", "").rstrip(" ;")
    for chunk in raw.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        # `4-Ritvo,Katherine`  OR  `4-Joseph,Jr.,Saffie`
        m2 = re.match(r"([0-9A-Za-z]+)\s*-\s*(.+)", chunk)
        if m2:
            out[m2.group(1).strip()] = parse_comma_name(m2.group(2))
    return out


def _parse_owners_list(text: str) -> dict[str, str]:
    m = re.search(r"Owners:\s*(.+?)(?:Footnotes|$)", text, re.DOTALL)
    if not m:
        return {}
    out: dict[str, str] = {}
    raw = m.group(1).replace("\n", "").rstrip(" ;")
    for chunk in raw.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        m2 = re.match(r"([0-9A-Za-z]+)\s*-\s*(.+)", chunk)
        if m2:
            out[m2.group(1).strip()] = m2.group(2).strip()
    return out


def _parse_claimed(text: str) -> list[dict[str, str | None]]:
    """`1ClaimedHorse(s): Mertz NewTrainer:LuisOlivares NewOwner:RubenValdes`.

    Multiple claims appear stacked, e.g.:
      `2ClaimedHorse(s): DaybyDay NewTrainer:Elizabeth NewOwner:Imaginary
       MisschiefMaas NewTrainer:Saffie NewOwner:Collarmele`
    """
    m = re.search(
        r"\d+ClaimedHorse\(s\):\s*(.+?)(?:ClaimingPrices:|ScratchedHorse|TotalWPSPool)",
        text,
        re.DOTALL,
    )
    if not m:
        return []
    out: list[dict[str, str | None]] = []
    block = m.group(1)
    for ch in re.finditer(
        r"([A-Za-z][A-Za-z'\-\(\)\s]+?)\s*NewTrainer:\s*(.+?)\s*NewOwner:\s*(.+?)(?=\s*[A-Z][A-Za-z'\-\(\)]+\s*NewTrainer:|$)",
        block,
        re.DOTALL,
    ):
        out.append(
            {
                "horse_name": insert_spaces(ch.group(1).strip()),
                "new_trainer": insert_spaces(parse_comma_name(ch.group(2).strip())),
                "new_owner": insert_spaces(ch.group(3).strip()),
            }
        )
    return out


def _parse_claiming_prices(text: str) -> dict[str, int]:
    """`ClaimingPrices: 4-JerseyRose:$12,500;6-Mertz:$12,500;...`"""
    m = re.search(r"ClaimingPrices:\s*(.+?)(?:ScratchedHorse|TotalWPSPool|Pgm\s+Horse)", text, re.DOTALL)
    if not m:
        return {}
    out: dict[str, int] = {}
    raw = m.group(1).replace("\n", "").rstrip(" ;")
    for chunk in raw.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        # `4-JerseyRose:$12,500`
        m2 = re.match(r"([0-9A-Za-z]+)\s*-\s*[^:]+:\s*\$?([\d,]+)", chunk)
        if m2:
            price = to_int(m2.group(2))
            if price is not None:
                out[m2.group(1).strip()] = price
    return out


def _parse_footnotes(text: str) -> str | None:
    m = re.search(
        r"Footnotes\|ViewGlossaryOfTerms\s*(.+?)(?:Copyright\d+|DenotesOBSGraduate|$)",
        text,
        re.DOTALL,
    )
    if not m:
        return None
    return m.group(1).strip()


def _parse_horse_table(body: str, warnings: RaceParseWarnings) -> tuple[CallHeader | None, list[dict[str, Any]]]:
    """Locate the horse table header line, then the rows under it up to
    `FractionalTimes:`.
    """
    lines = body.splitlines()
    header_idx = None
    header = None
    for i, ln in enumerate(lines):
        if "LastRaced" in ln and "HorseName(Jockey)" in ln and "M/E" in ln:
            header = parse_call_header(ln)
            header_idx = i
            break
    if header is None or header_idx is None:
        warnings.add("horse_table_header_not_found")
        return None, []

    entries: list[dict[str, Any]] = []
    for ln in lines[header_idx + 1 :]:
        s = ln.strip()
        if not s:
            continue
        if s.startswith("FractionalTimes:"):
            break
        # Some lines might be artifacts. Try to parse — skip on failure.
        row = parse_horse_row(s, header)
        if row is None:
            warnings.add(f"horse_row_unparsed:{s[:60]}")
            continue
        entries.append(row)
    return header, entries


# ---------------------------------------------------------------------------
# Top-level race assembly
# ---------------------------------------------------------------------------

def parse_race_block(track_text: str, date_iso: str | None, race_num: int, body: str) -> dict[str, Any]:
    """Turn one race block into a structured dict."""
    warnings = RaceParseWarnings()

    distance_text, distance_yards, surface = _parse_distance_line(body)
    purse = _parse_purse(body)
    available_money = _parse_available_money(body)
    value_of_race, value_breakdown = _parse_value_of_race(body)
    tr_holder, tr_time, tr_date = _parse_track_record(body)
    weather, temp, condition = _parse_weather(body)
    off_at, start_note, timing_method = _parse_off_at(body)
    fracs, final_time, time_from_gate = _parse_fractionals(body)
    if final_time is None:
        # 1.4 fix (a): no FractionalTimes line, only a bare "FinalTime:1:19.46".
        m_ft = re.search(r"FinalTime:\s*(\d[\d:.]*\d)", body)
        if m_ft:
            final_time = m_ft.group(1)
    splits = _parse_split_times(body)
    run_up, temp_rail = _parse_run_up(body)
    winner = _parse_winner_pedigree(body)
    bot = _parse_breeder_owner_trainer(body)
    scratched = _parse_scratched(body)
    total_wps_pool = _parse_total_wps_pool(body)
    wps_payouts, exotics, money_columns = _parse_payouts_block(body)
    # 1.4 fix (e): is the first parsed payout row the first line of the table?
    wps_top_line = bool(wps_payouts) and wps_payouts[0].get("_line") == 0
    for _p in wps_payouts:
        _p.pop("_line", None)
    trainers_by_pgm = _parse_trainers_list(body)
    owners_by_pgm = _parse_owners_list(body)
    claimed = _parse_claimed(body)
    claiming_by_pgm = _parse_claiming_prices(body)
    footnotes = _parse_footnotes(body)

    # Race-type lines come BEFORE the conditions paragraph. Two forms appear:
    #   `CLAIMING-Thoroughbred`
    #   `STAKESOurDearPeggyS.BlackType-Thoroughbred`  (stakes name appended to
    #     STAKES; mixed case after the leading uppercase category).
    # Match against a known-category list (longest first) rather than a greedy
    # uppercase regex — otherwise `STAKESMaidenS` would capture `STAKESM` as
    # the category because `M` is uppercase.
    _CATEGORIES = (
        "MAIDENSPECIALWEIGHT",
        "MAIDENOPTIONALCLAIMING",
        "MAIDENCLAIMING",
        "ALLOWANCEOPTIONALCLAIMING",
        "STARTEROPTIONALCLAIMING",
        "STARTERHANDICAP",
        "STARTERALLOWANCE",
        "OPTIONALCLAIMING",
        "ALLOWANCE",
        "CLAIMING",
        "HANDICAP",
        "STAKES",
        "TRIAL",
        "MATCH",
    )
    race_type = None
    stakes_name = None
    breed = None
    for ln in body.splitlines()[:8]:
        s = ln.strip()
        if not s:
            continue
        m = re.match(
            r"(.+?)\s*-\s*(Thoroughbred|Quarter\s*Horse|Arabian|Mixed)",
            s,
        )
        if not m:
            continue
        category_blob = m.group(1).strip()
        breed = m.group(2).strip()
        # Try each known category prefix from longest to shortest.
        for cat in _CATEGORIES:
            if category_blob.startswith(cat):
                race_type = insert_spaces(cat)
                tail = category_blob[len(cat):].strip()
                if tail:
                    stakes_name = insert_spaces(tail)
                break
        else:
            # Unknown category — keep raw with spaces inserted.
            race_type = insert_spaces(category_blob)
        break

    # Off-turf detection: if Distance says Turf but Track condition is dirt-typical
    # OR conditions paragraph says "if deemed inadvisable to run this race over the
    # turf course, it will be run on the main track".
    is_off_turf = 0
    if surface == "Turf" and condition and condition.lower() in {"sloppy", "muddy", "fast", "wet", "good"}:
        # ambiguous — only flag if we have evidence from conditions
        is_off_turf = 0
    # Most reliable: look for "main track" phrase + turf words in same paragraph
    if surface == "Turf" and condition in {"Sloppy", "Muddy"}:
        is_off_turf = 1

    conditions_text = _extract_conditions(body)
    claiming_price = _parse_claiming_price(conditions_text or body)

    horse_header, entries = _parse_horse_table(body, warnings)
    _dq_pgms = {e["program_num"] for e in entries if e.get("disqualified")}
    wps_top_ok = wps_top_line and bool(wps_payouts) and wps_payouts[0]["pgm"] not in _dq_pgms  # 1.4 fix (e)
    for e in entries:
        if e["disqualified"]:
            warnings.add(f"disqualified:pgm={e['program_num']}")
    # A row with no odds is kept only for a horse the footnotes say ran for
    # purse money only (a non-betting interest). A non-starter has no odds
    # either -- bets refunded -- and is left out, as a scratch is.
    notes = re.sub(r"[^A-Z0-9]", "", (_parse_footnotes(body) or "").upper())
    kept = []
    no_wagering = horse_header is not None and not horse_header.has_odds  # 1.4 fix (f)
    if no_wagering:
        warnings.add("no_odds_column")
    for e in entries:
        if e["odds_missing"] and no_wagering:
            # 1.4 fix (f): a race without wagering prints no Odds column at all;
            # every row is a starter running for purse money only.
            e["non_betting"] = 1
        elif e["odds_missing"]:
            nm = re.sub(r"[^A-Z0-9]", "", e["horse_name"].upper())
            purse_only = any(f"{nm}{v}FORPURSEMONEYONLY" in notes for v in ("RAN", "RACED"))
            if not purse_only or re.search(rf"{nm}.{{0,40}}NONSTARTER", notes):
                warnings.add(f"no_odds_left_out:pgm={e['program_num']}")
                continue
            e["non_betting"] = 1
            warnings.add(f"non_betting:pgm={e['program_num']}")
        kept.append(e)
    entries = kept

    # Second-pass: finish position + beaten lengths, now that we know field_size.
    # The Trainers: line lists every starter. When a horse row could not be
    # parsed, len(entries) is one short and a last-place `11` in an 11-horse
    # field reads as "1st by 1"; the Trainers: count keeps it 11th.
    field_size = len(entries)
    if len(trainers_by_pgm) > field_size:
        warnings.add(f"field_size_from_trainers:{len(trainers_by_pgm)}>{field_size}")
        field_size = len(trainers_by_pgm)
    if horse_header and horse_header.columns:
        final_label = horse_header.columns[-1]
        for e in entries:
            fin_token = e["pace_calls"].get(final_label) if e.get("pace_calls") else None
            if fin_token is None or fin_token == "---":
                e["finish_pos"] = None
                e["winning_margin_text"] = None
                e["beaten_lengths"] = None
                continue
            pos, margin = parse_pace_token(fin_token, field_size=field_size)
            e["finish_pos"] = pos
            e["winning_margin_text"] = margin
            if pos == 1:
                e["beaten_lengths"] = 0.0
            else:
                e["beaten_lengths"] = margin_to_lengths(margin)

    # Attach trainer/owner names + claiming prices + claim flags onto each entry.
    claimed_horse_names = {normalize_name(c["horse_name"]) for c in claimed if c.get("horse_name")}
    claimed_index = {normalize_name(c["horse_name"]): c for c in claimed if c.get("horse_name")}
    for e in entries:
        pgm = e["program_num"]
        e["trainer"] = trainers_by_pgm.get(pgm)
        e["owner"] = owners_by_pgm.get(pgm)
        e["claiming_price"] = claiming_by_pgm.get(pgm)
        e["claimed_in_race"] = int(normalize_name(e["horse_name"]) in claimed_horse_names)
        if e["claimed_in_race"]:
            c = claimed_index.get(normalize_name(e["horse_name"]), {})
            e["new_trainer_after"] = c.get("new_trainer")
            e["new_owner_after"] = c.get("new_owner")
        else:
            e["new_trainer_after"] = None
            e["new_owner_after"] = None

    # Disambiguate fin-call positions for 10+ horse fields using the WPS table
    # as ground truth. A fin token like `12` in a 12-horse field could mean
    # either "position 12" or "position 1 by 2 lengths"; the WPS payouts tell
    # us which. Whoever earned Win is finish_pos=1; Place+Show alone is 2nd;
    # Show alone is 3rd.
    dead_heats = _parse_dead_heats(body, [e["program_num"] for e in entries])
    forced_positions: dict[str, int] = {}
    for p_idx, p in enumerate(wps_payouts):
        amounts = [
            p.get(k) for k in ("win_payout", "place_payout", "show_payout")
            if p.get(k) is not None
        ]
        if not amounts:
            continue
        target_cols = [c.lower() for c in _wps_target_cols(p_idx, amounts, wps_payouts, money_columns, wps_top_ok)]
        if "win" in target_cols:
            forced_positions[p["pgm"]] = 1
        elif target_cols == ["place", "show"]:
            forced_positions[p["pgm"]] = 2
        elif target_cols == ["show"]:
            forced_positions[p["pgm"]] = 3
        elif target_cols == ["place"]:
            forced_positions[p["pgm"]] = 2

    if horse_header and horse_header.columns and forced_positions:
        final_label = horse_header.columns[-1]
        forced_winner_pgm = next(
            (pgm for pgm, pos in forced_positions.items() if pos == 1), None
        )
        # First pass: apply WPS-derived positions.
        for e in entries:
            forced = forced_positions.get(e["program_num"])
            if forced is None:
                continue
            fin_token = e["pace_calls"].get(final_label) if e.get("pace_calls") else None
            if not fin_token or fin_token == "---":
                continue
            if forced == 1 and fin_token[0] == "1":
                margin = fin_token[1:] or None
                e["finish_pos"] = 1
                e["winning_margin_text"] = margin
                e["beaten_lengths"] = 0.0
            elif forced in (2, 3) and fin_token[0] == str(forced):
                margin = fin_token[1:] or None
                e["finish_pos"] = forced
                e["winning_margin_text"] = margin
                e["beaten_lengths"] = margin_to_lengths(margin)
        # Second pass: WPS is ground truth — clear any naturally-parsed pos=1
        # that contradicts the WPS winner. Rare chart-text artifacts (e.g.
        # pdfplumber merging adjacent table cells) can produce Fin tokens
        # starting with `1` for non-winners. Leave finish_pos NULL rather than
        # guess. A horse disqualified from 1st is not an artifact: finish_pos is
        # crossing order, so it keeps 1st; the tote paid the promoted horse.
        if forced_winner_pgm is not None:
            for e in entries:
                if dead_heats.get(e["program_num"]) == 1 or e["disqualified"]:
                    continue
                if e.get("finish_pos") == 1 and e["program_num"] != forced_winner_pgm:
                    e["finish_pos"] = None
                    e["winning_margin_text"] = None
                    e["beaten_lengths"] = None
                    warnings.add(
                        f"contradictory_winner_cleared:pgm={e['program_num']}"
                    )

    # Dead heats: the chart's `Dead Heats:` block names every horse sharing a
    # position. Both co-winners of a dead heat for win carry a win payout, so
    # the WPS rule above cannot tell them apart; the block is authoritative.
    if horse_header and horse_header.columns and dead_heats:
        final_label = horse_header.columns[-1]
        for e in entries:
            pos = dead_heats.get(e["program_num"])
            if pos is None:
                continue
            warnings.add(f"dead_heat:pos={pos}:pgm={e['program_num']}")
            if e.get("finish_pos") == pos:
                continue
            fin_token = e["pace_calls"].get(final_label) if e.get("pace_calls") else None
            if not fin_token or not fin_token.startswith(str(pos)):
                warnings.add(f"dead_heat_token_mismatch:pgm={e['program_num']}")
                continue
            margin = fin_token[len(str(pos)):] or None
            e["finish_pos"] = pos
            e["winning_margin_text"] = margin
            e["beaten_lengths"] = 0.0 if pos == 1 else margin_to_lengths(margin)

    # A DQ'd horse's crossing position is stated on its Disqualification line.
    # In a 10+ field a winner's Fin token like `111/2` (1st by 1 1/2) reads as
    # "11th by 1/2"; the DQ line's "from 1" settles it (7 corpus cases, #15).
    if horse_header and horse_header.columns:
        final_label = horse_header.columns[-1]
        by_pgm = {e["program_num"]: e for e in entries}
        for pgm, frm, _ in _parse_disqualifications(body, entries):
            e = by_pgm.get(pgm)
            if e is None or e.get("finish_pos") == frm:
                continue
            fin_token = e["pace_calls"].get(final_label) if e.get("pace_calls") else None
            if not fin_token or not fin_token.startswith(str(frm)):
                continue
            margin = fin_token[len(str(frm)):] or None
            warnings.add(f"dq_crossing_from_dq_line:pgm={pgm}:{e.get('finish_pos')}->{frm}")
            e["finish_pos"] = frm
            e["winning_margin_text"] = margin
            e["beaten_lengths"] = 0.0 if frm == 1 else margin_to_lengths(margin)

    # Stitch WPS payouts into corresponding entries. The payouts table reserves
    # 1-3 money columns (Win/Place/Show) depending on field size — small fields
    # drop the Show column, very small fields drop Place too. Each horse row
    # has 0-3 dollar amounts. A horse that finished N-th earns the right-most
    # `count(amounts)` of the available columns:
    #   columns=[Win,Place,Show], amounts=3 → W+P+S (winner)
    #   columns=[Win,Place,Show], amounts=2 → P+S (2nd)
    #   columns=[Win,Place,Show], amounts=1 → S (3rd)
    #   columns=[Win,Place],      amounts=2 → W+P (winner in tiny field)
    #   columns=[Win,Place],      amounts=1 → P (2nd in tiny field)
    wps_by_pgm: dict[str, dict[str, Any]] = {}
    for p_idx, p in enumerate(wps_payouts):
        amounts = [
            p.get(k) for k in ("win_payout", "place_payout", "show_payout")
            if p.get(k) is not None
        ]
        assigned = {"win": None, "place": None, "show": None}
        if amounts:
            target_cols = _wps_target_cols(p_idx, amounts, wps_payouts, money_columns, wps_top_ok)
            for col, amt in zip(target_cols, amounts):
                assigned[col.lower()] = amt
        wps_by_pgm[p["pgm"]] = assigned

    for e in entries:
        wp = wps_by_pgm.get(e["program_num"])
        if wp:
            e["win_payout"] = wp["win"]
            e["place_payout"] = wp["place"]
            e["show_payout"] = wp["show"]
        else:
            e["win_payout"] = None
            e["place_payout"] = None
            e["show_payout"] = None

    _official_positions(entries, body, footnotes, forced_positions, money_columns,
                        exotics, warnings)

    return {
        "race_num": race_num,
        "race_type": race_type,
        "stakes_name": stakes_name,
        "breed": breed,
        "conditions_text": conditions_text,
        "claiming_price": claiming_price,
        "distance_text": distance_text,
        "distance_yards": distance_yards,
        "surface": surface,
        "is_off_turf": is_off_turf,
        "track_condition": condition,
        "purse": purse,
        "available_money": available_money,
        "value_of_race": value_of_race,
        "value_breakdown": value_breakdown,
        "track_record_holder": tr_holder,
        "track_record_time": tr_time,
        "track_record_date": tr_date,
        "weather": weather,
        "temperature_f": temp,
        "off_at": off_at,
        "start_note": start_note,
        "timing_method": timing_method,
        "call_labels": horse_header.columns if horse_header else None,
        "fractional_times": fracs,
        "final_time": final_time,
        "time_from_gate": time_from_gate,
        "split_times": splits,
        "run_up_feet": run_up,
        "temporary_rail_feet": temp_rail,
        "winner": winner,
        "breeder": bot.get("breeder"),
        "owner_winner": bot.get("owner_winner"),
        "trainer_winner": bot.get("trainer_winner"),
        "scratched_horses": scratched,
        "claimed_horses": claimed,
        "claiming_prices_by_pgm": claiming_by_pgm,
        "total_wps_pool": total_wps_pool,
        "field_size": len(entries),
        "entries": entries,
        "wps_payouts": wps_payouts,
        "exotic_payouts": exotics,
        "footnotes": footnotes,
        "warnings": warnings.items,
    }


def _extract_conditions(body: str) -> str | None:
    """The conditions paragraph lives between the breed line and the
    `Distance:` line. We grab everything in between."""
    m = re.search(
        r"-\s*(?:Thoroughbred|Quarter\s*Horse|Arabian|Mixed)\s*\n(.*?)Distance:",
        body,
        re.DOTALL,
    )
    if not m:
        return None
    text = m.group(1).strip()
    # Squash repeated whitespace
    text = re.sub(r"\s+", " ", text)
    return text or None


# ---------------------------------------------------------------------------
# PDF entry points
# ---------------------------------------------------------------------------

def _read_pdf_text(pdf_path: Path) -> str:
    parts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            parts.append(t)
            parts.append("\n")
    return "\n".join(parts)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_pdf(pdf_path: Path) -> dict[str, Any]:
    """Top-level entry: returns a dict for one PDF."""
    fn_info = parse_filename(pdf_path)
    text = _read_pdf_text(pdf_path)
    race_blocks = split_into_races(text)

    # Cross-check filename date vs header date
    header_dates: list[str] = []
    track_text: str | None = None
    for block in race_blocks:
        d = parse_date_long(block["date_text"])
        if d:
            header_dates.append(d)
        if not track_text:
            track_text = block["track_text"]

    header_date = header_dates[0] if header_dates else None
    chosen_date = header_date or fn_info.date_iso

    # Track code: prefer the filename (already normalized 2-letter form).
    # Fall back to a small lookup against the header text. Last resort: take
    # the leading uppercase letters from the header.
    track_code = fn_info.track_code
    if not track_code and track_text:
        header_upper = re.sub(r"[^A-Z]", "", track_text)
        header_codes = {
            "GULFSTREAMPARK": "GP",
            "CHARLESTOWN": "CT",
            "EVANGELINEDOWNS": "EVD",
            "MAHONINGVALLEY": "MVR",
            "FAIRGROUNDS": "FG",
            "DELTADOWNS": "DD",
            "FAIRMOUNTPARK": "FP",
        }
        track_code = header_codes.get(header_upper) or header_upper[:2] or None

    parsed_races: list[dict[str, Any]] = []
    for block in race_blocks:
        race = parse_race_block(
            track_text=block["track_text"],
            date_iso=chosen_date,
            race_num=block["race_num"],
            body=block["body"],
        )
        parsed_races.append(race)

    return {
        "parser_version": PARSER_VERSION,
        "source_pdf": str(pdf_path),
        "file_sha256": _sha256(pdf_path),
        "track_code": track_code,
        "track_text": track_text,
        "race_date": chosen_date,
        "filename_date": fn_info.date_iso,
        "header_date": header_date,
        "naming_convention": fn_info.naming_convention,
        "race_count": len(parsed_races),
        "races": parsed_races,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )


def _cmd_parse(args: argparse.Namespace) -> int:
    pdf = Path(args.path)
    if not pdf.exists():
        log.error("not found: %s", pdf)
        return 1
    t0 = time.perf_counter()
    result = parse_pdf(pdf)
    elapsed = time.perf_counter() - t0
    log.info(
        "parsed %s: %d races in %.2fs",
        pdf.name,
        result["race_count"],
        elapsed,
    )
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2), encoding="utf-8")
        log.info("wrote %s", args.json)
    else:
        for r in result["races"]:
            log.info(
                "  Race %s: %s, %s, %s yards, %s starters, %d entries parsed",
                r["race_num"],
                r["surface"],
                r["track_condition"],
                r["distance_yards"],
                r["field_size"],
                len(r["entries"]),
            )
            if r["warnings"]:
                for w in r["warnings"]:
                    log.warning("    %s", w)
    return 0


def _cmd_batch(args: argparse.Namespace) -> int:
    root = Path(args.directory)
    if not root.exists():
        log.error("not found: %s", root)
        return 1
    cache = Path(args.cache) if args.cache else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(root.rglob("*.pdf"))
    if args.limit:
        pdfs = pdfs[: args.limit]
    log.info("scanning %d PDFs under %s", len(pdfs), root)
    n_ok = 0
    n_err = 0
    n_skipped = 0
    t0 = time.perf_counter()
    races_total = 0
    for pdf in pdfs:
        # Resume support: skip if cached JSON already exists with matching sha.
        cache_file = cache / (pdf.stem + ".json") if cache else None
        if cache_file and cache_file.exists() and not args.force:
            try:
                existing = json.loads(cache_file.read_text(encoding="utf-8"))
                if existing.get("file_sha256") == _sha256(pdf):
                    n_skipped += 1
                    races_total += existing.get("race_count", 0)
                    continue
            except Exception:
                pass
        try:
            result = parse_pdf(pdf)
            if cache_file:
                cache_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
            n_ok += 1
            races_total += result["race_count"]
        except Exception as e:
            log.exception("FAILED %s: %s", pdf, e)
            n_err += 1
    elapsed = time.perf_counter() - t0
    rate = (n_ok + n_skipped) / max(elapsed / 60.0, 1e-9)
    log.info(
        "done: %d ok, %d skipped (cached), %d errors, %d races, %.1f PDFs/min",
        n_ok, n_skipped, n_err, races_total, rate,
    )
    return 0 if n_err == 0 else 2


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Equibase result-chart PDF parser")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_parse = sub.add_parser("parse", help="Parse one PDF")
    p_parse.add_argument("path")
    p_parse.add_argument("--json", help="Write full result JSON to this path")
    p_parse.set_defaults(func=_cmd_parse)

    p_batch = sub.add_parser("batch", help="Parse a directory tree")
    p_batch.add_argument("directory")
    p_batch.add_argument("--cache", required=True, help="Directory to write JSON sidecars to")
    p_batch.add_argument("--limit", type=int, default=0)
    p_batch.add_argument("--force", action="store_true", help="Re-parse even if cache is fresh")
    p_batch.set_defaults(func=_cmd_batch)

    args = p.parse_args(argv)
    _setup_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
