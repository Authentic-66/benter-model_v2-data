"""Phase 6B: put an unraced card into ``racing_full.db`` so DPv1 can score it.

The problem this solves
----------------------
DPv1's 95 features are built by ``feature_builder_dpv1.py`` from the *result*
corpus — expanding-window trainer rates, shrunk jockey win rates, track bias,
class ladders, prior-start history. Phase 6A measured what happens without
them: a hand-entered card supplies 26 of 95 features, keeps only rho=0.61 of
the full-feature ranking, and changes the top pick in 56% of races. Sparse
entry is not a degraded prediction, it is a different one.

The fix is not to hand-enter more fields. It is to give the feature builder a
row to build against. A Brisnet PP file names the horses, trainers, jockeys and
conditions of a race that has not run yet; that is exactly the input
``entries`` and ``races`` want, minus the results. So this module writes the
card into the database with ``finish_pos`` NULL, and then the ordinary builder
computes the ordinary features for it.

Why this is safe
----------------
The obvious worry is leakage — a future-dated row contaminating the corpus it
is scored against. It cannot, for two independent reasons:

1. Every historical statistic in the DPv1 pipeline is computed over strictly
   *earlier* race dates (``_prior_by_entity_expanding`` and friends). A card
   dated in the future is later than everything, so no existing row can see it.
2. The card carries no results. ``is_win`` and ``is_itm`` derive from
   ``finish_pos``, which is NULL, so even a same-day sibling contributes
   nothing but a row count.

The card is also marked in ``race_days.source_pdf`` as a PP-sourced scheduled
card, so it is distinguishable from a real chart at any later point.

What is approximate
-------------------
A PP header gives conditions as prose (``Clm 30000n2L 1^ Mile (T) 3&up``),
not as the normalised fields a chart provides. ``parse_conditions`` maps that
onto the corpus vocabulary. Two mappings are worth naming because they are
judgement calls rather than lookups:

* ``1^ Mile`` is Brisnet's mangled ``1 1/16``. Confirmed against ELP history:
  117 turf races at 1,870 yards, and no other one-and-something turf distance
  that fits. Encoded in ``FURLONG_WORDS``.
* Race-type tokens are mapped to the chart vocabulary DPv1's ``class_score``
  ladder expects (``MC`` -> MAIDENCLAIMING, ``Moc`` -> MAIDENOPTIONALCLAIMING,
  a stakes name -> STAKES). An unrecognised token is left NULL rather than
  guessed, because ``class_score`` reads race_type and a wrong tier is worse
  than a missing one.

The parser's own ``conditions`` field is not used. It silently returned empty
for two of the nine races on the test card (``TMElPTurfB175K`` and
``Moc 50000`` both defeated its regex), and a race with no conditions gets no
class, no distance and no surface. The header line is re-extracted here from
the raw text instead, where the format is rigidly consistent:

    Ellis Park <conditions> Sunday, August 23, 2026 Race 8

Usage
-----
    python scripts_dpv1/load_pp_card.py inspect Ellis/elp-pps-files/elp0823y.pdf
    python scripts_dpv1/load_pp_card.py load    Ellis/elp-pps-files/elp0823y.pdf
    python scripts_dpv1/load_pp_card.py remove  --track ELP --date 2026-08-23
"""
from __future__ import annotations

import argparse
import logging
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

DPV1_DIR_ = Path(__file__).resolve().parent
sys.path.insert(0, str(DPV1_DIR_))
sys.path.insert(0, str(DPV1_DIR_.parent / "scripts"))

import db_loader  # noqa: E402
import name_match  # noqa: E402  (per-card switch: name_match_config.json)
from equibase_pdf_parser import normalize_name  # noqa: E402

from brisnet_pp_parser import (  # noqa: E402
    PP_FEATURE_COLUMNS, PPReaderError, extract_text, parse_pp_file,
    track_from_filename,
)

log = logging.getLogger("load_pp_card")

DPV1_DIR = Path(__file__).resolve().parent
REPO = DPV1_DIR.parent
DEFAULT_DB = REPO / "scripts" / "racing_full.db"

# Marks a race_day as a PP-sourced card rather than a parsed result chart.
SCHEDULED_TAG = "PP-SCHEDULED"


# ---------------------------------------------------------------------------
# Conditions parsing
# ---------------------------------------------------------------------------

# Brisnet writes fractions as a caret or a unicode vulgar fraction.
FURLONG_WORDS: dict[str, float] = {
    "1^": 8.5,      # 1 1/16 miles -> 8.5f -> 1870y (see module docstring)
    "1¹": 8.5,
    "1": 8.0,
    "1½": 12.0,
    "1¼": 10.0,
    "1⅛": 9.0,
    "1⅜": 11.0,
}

_FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅜": 0.375, "⅝": 0.625,
              "⅛": 0.125, "^": 0.0625}

# PP class token -> chart race_type. Ordered longest-first at match time so
# "MC" never swallows "Moc" and "Mdn" never swallows "MdnClm".
RACE_TYPE_TOKENS: list[tuple[str, str]] = [
    ("MOC", "MAIDENOPTIONALCLAIMING"),
    ("MSW", "MAIDENSPECIALWEIGHT"),
    ("MDN", "MAIDENSPECIALWEIGHT"),
    ("MCL", "MAIDENCLAIMING"),
    ("MC", "MAIDENCLAIMING"),
    ("AOC", "ALLOWANCEOPTIONALCLAIMING"),
    ("ALW", "ALLOWANCE"),
    ("STK", "STAKES"),
    ("HCP", "HANDICAP"),
    # Ratings handicap ("RHP 65-85"). The charts spell it "Ratings Handicap",
    # which the class ladder already places at the HANDICAP tier.
    ("RHP", "Ratings Handicap"),
    ("SOC", "STARTEROPTIONALCLAIMING"),
    ("STR", "STARTERALLOWANCE"),
    ("WCL", "WAIVERCLAIMING"),
    ("CLM", "CLAIMING"),
    ("OC", "ALLOWANCEOPTIONALCLAIMING"),
]


def parse_distance(conditions: str) -> tuple[float | None, int | None]:
    """``(furlongs, yards)`` from a PP conditions string."""
    if not conditions:
        return None, None
    c = conditions.replace("Miles", "Mile")

    # "1m70yds" = 1 mile 70 yards. Exact form only; anything garbled stays blank.
    m = re.search(r"(?<!\S)(\d)m(\d{2})yds(?!\S)", c)
    if m:
        yards = int(m.group(1)) * 1760 + int(m.group(2))
        return yards / 220, yards

    # The PDF prints 1/16 as U+02C6 and 1/8 as U+201E, not "^" and the fraction.
    m = re.search(r"(?<!\S)(\d)([\u02c6\u201e]) Mile(?!\S)", c)
    if m:
        furlongs = (int(m.group(1)) + {"\u02c6": 0.0625, "\u201e": 0.125}[m.group(2)]) * 8.0
        return furlongs, int(round(furlongs * 220))

    m = re.search(r"(\d+)?\s*([½¼¾⅜⅝⅛^])?\s*Mile", c)
    if m and "Furlong" not in c:
        whole = float(m.group(1)) if m.group(1) else 1.0
        frac = _FRACTIONS.get(m.group(2) or "", 0.0)
        furlongs = (whole + frac) * 8.0
        return furlongs, int(round(furlongs * 220))

    m = re.search(r"(\d+)\s*([½¼¾⅜⅝⅛^])?\s*Furlong", c)
    if m:
        whole = float(m.group(1))
        frac = _FRACTIONS.get(m.group(2) or "", 0.0)
        furlongs = whole + frac
        return furlongs, int(round(furlongs * 220))
    return None, None


# Rendering artifacts Brisnet drops on the front of headers.
# ™ ® curly-quotes ' ' " " prime marks — all common in y-format PPs.
_HEAD_ARTIFACTS = "™®`´'\"\u2018\u2019\u201C\u201D\u201E\u2032\u2033\u00B4"


def parse_race_type(conditions: str) -> str | None:
    """Map the PP class token onto the chart ``races.race_type`` vocabulary."""
    if not conditions:
        return None
    head = conditions.split()[0] if conditions.split() else ""
    # Strip Unicode prefix artifacts (™ ' etc.) before any matching.
    head = head.lstrip(_HEAD_ARTIFACTS)
    up = head.upper()
    # ASCII "TM" prefix artifact (page rendering, "TMMC" -> "MC")
    # The Unicode artifacts can also sit *behind* the TM ("TM`Alw" -> "Alw"),
    # so strip them again once it is gone.
    if up.startswith("TM") and len(up) > 2:
        up = up[2:].lstrip(_HEAD_ARTIFACTS)
    # Starter allowance. Brisnet prints it as an allowance whose starter tag
    # ends in "s" ("Alw 5000s", "Alw5000s"); the charts call it
    # STARTERALLOWANCE. Without this it fell through to ALLOWANCE
    # (DED 10/21 R1, 10/22 R5, 11/04 R7, 11/06 R4).
    tag = " ".join([up] + [t.upper() for t in conditions.split()[1:2]])
    if re.match(r"ALW\s*\d+S\b", tag):
        return "STARTERALLOWANCE"
    # "OClm" is starter optional claiming (52 of 52 charted); "OC" is allowance.
    if up == "OCLM":
        return "STARTEROPTIONALCLAIMING"
    for token, race_type in RACE_TYPE_TOKENS:
        if up.startswith(token):
            return race_type
    # A named stakes ("ElPTurfB175K", "LadyBird175k") — no class token at all.
    if re.search(r"\d+K$", up) or "STAKES" in up or up.endswith("S."):
        return "STAKES"
    # Graded stakes without a purse suffix ("CTOaks-G2", "CTClssic-G2").
    if re.search(r"-G[123]\b", up):
        return "STAKES"
    return None

def parse_claiming_price(conditions: str, race_type: str | None) -> int | None:
    """The claiming tag, for the claiming tiers of the class ladder."""
    if not conditions or not race_type or "CLAIMING" not in race_type:
        return None
    m = re.search(r"(\d{4,6})", conditions.split("n")[0])
    return int(m.group(1)) if m else None


def parse_purse(conditions: str, pp_purse: str | None,
                fallback: float | None) -> int | None:
    """Today's purse, matching the chart ``races.purse``.

    First choice is the race header's own "Purse $14,000" (the parser keeps
    it as ``purse``). Before 2026-10-21 this went straight to the
    conditions token and then ``class_money``, which in claiming and starter
    races is the claim price ("Clm 5000n2L" -> $5,000), not the purse.
    """
    m = re.search(r"\$?([\d,]+)", pp_purse or "")
    if m and m.group(1).replace(",", "").isdigit():
        return int(m.group(1).replace(",", ""))
    if conditions:
        m = re.search(r"(\d+(?:\.\d+)?)\s*[kK]\b", conditions)
        if m:
            return int(float(m.group(1)) * 1000)
    return int(fallback) if fallback else None


# ---------------------------------------------------------------------------
# Header re-extraction
# ---------------------------------------------------------------------------

_HEADER_RE = re.compile(
    r"QuickPlay\s+Comments\s+(?P<rest>\S.*?)\s+"
    r"(?:Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday),\s+"
    r"[A-Z][a-z]+\s+\d{1,2},\s+\d{4}\s+Race\s+(?P<num>\d+)"
)


def _strip_track_name(segments: list[str]) -> list[str]:
    """Drop the track name that prefixes every header's conditions segment.

    The header runs ``... Comments <Track Name> <conditions> Sunday, ...``, and
    there is no reliable way to tell where a track name ends and a class token
    begins by shape alone — ``Ellis Park Clm 30000`` and ``Fair Grounds Alw``
    have the same form. But the track name is identical on every page of the
    file and the conditions are not, so the shared leading words *are* the
    track name. Taking the common word-prefix across all headers recovers it
    without hardcoding a track list.
    """
    if not segments:
        return segments
    splits = [s.split() for s in segments]
    common = 0
    for i in range(min(len(w) for w in splits)):
        tok = splits[0][i]
        if all(w[i] == tok for w in splits) and i < 4:
            common += 1
        else:
            break
    # Guard: if every header is identical the "common prefix" is the whole
    # line, which would leave nothing. Only strip what looks like a name.
    if common and common < min(len(w) for w in splits):
        return [" ".join(w[common:]) for w in splits]
    return segments


def headers_from_text(text: str) -> dict[int, str]:
    """Race number -> conditions string, taken from the running page header.

    Every page of a Brisnet PP repeats the same header for its race, so the
    first occurrence per race number is taken and the rest ignored.
    """
    found: dict[int, str] = {}
    for line in text.splitlines():
        m = _HEADER_RE.search(line)
        if not m:
            continue
        num = int(m.group("num"))
        if num in found:
            continue
        found[num] = m.group("rest").strip()
    if not found:
        return {}
    nums = sorted(found)
    cleaned = _strip_track_name([found[n] for n in nums])
    # Strip the page artefact prefix ("TMMC 30000" -> "MC 30000").
    return {n: re.sub(r"^TM(?=[A-Z])", "", c).strip()
            for n, c in zip(nums, cleaned)}


def surface_from_conditions(conditions: str, parser_surface: str | None) -> str:
    """``Dirt`` / ``Turf``, matching the chart vocabulary."""
    if conditions and re.search(r"\(\s*T\s*\)|Turf", conditions, re.I):
        return "Turf"
    if parser_surface in ("Turf", "Dirt"):
        return parser_surface
    return "Dirt"


# ---------------------------------------------------------------------------
# Card assembly
# ---------------------------------------------------------------------------

def build_card(pdf: str | Path, track_code: str | None = None) -> dict:
    """Parse a PP file into a DB-ready card."""
    path = Path(pdf)
    parsed = parse_pp_file(path, track_code)
    if parsed["error"]:
        raise SystemExit(f"{path.name}: {parsed['error']}")

    # Same reader as the parse above; extract_text never swaps it.
    text = extract_text(path, parsed["text_reader"]
                        if parsed["text_reader"] != "text" else None)
    headers = headers_from_text(text)

    races = []
    for rc in parsed["races"]:
        num = int(rc["race_num"])
        cond = headers.get(num) or rc.get("conditions") or ""
        race_type = parse_race_type(cond)
        furlongs, yards = parse_distance(cond)
        races.append({
            "race_num": num,
            "conditions": cond,
            "race_type": race_type,
            "surface": surface_from_conditions(cond, rc.get("surface")),
            "distance_yards": yards,
            "distance_furlongs": furlongs,
            "purse": parse_purse(cond, rc.get("purse"), rc.get("class_money")),
            "claiming_price": parse_claiming_price(cond, race_type),
            "horses": rc.get("horses", []),
        })

    return {
        "track": parsed["track"],
        "race_date": parsed["race_date"],
        "source_pdf": str(path),
        "text_reader": parsed["text_reader"],
        "races": races,
        "n_horses": sum(len(r["horses"]) for r in races),
    }


# ---------------------------------------------------------------------------
# PP staging (Phase 6D, Gap #1 Option A prerequisite)
#
# Loading a card used to write only races + resultless entries, so the ~57
# Brisnet-derived columns the parser produces were used once for prediction
# and then thrown away. ``pp_entries_raw`` was populated solely by
# ``parse_pp_files.py parse``, a manual batch job last run 2026-08-21, which is
# why cards loaded since then had no PP history to query.
#
# Staging now happens as part of the load, in the same transaction, so a card
# that is loaded is a card whose PP data is queryable.
#
# Two compatibility rules with parse_pp_files.py, both load-bearing:
#
#   * The schema comes from that module's own ``_feature_ddl()`` rather than a
#     copy, so the two writers cannot drift apart.
#   * ``horse_norm`` uses that module's ``normalize_name``. The ``match`` step
#     joins on it, and a second normalisation would silently fail to match.
#
# Note ``parse_pp_files.py parse`` is DROP-and-replace: running it rebuilds the
# whole table from its directory walk. Rows staged here survive that only if
# the PP file lives under one of its ``PP_DIRS``, which in practice it does.
# ---------------------------------------------------------------------------

from parse_pp_files import (  # noqa: E402
    RAW_TABLE as PP_RAW_TABLE, _feature_ddl as _pp_feature_ddl,
    normalize_name as pp_normalize_name,
)
from brisnet_pp_parser import PP_FEATURE_COLUMNS  # noqa: E402

PP_STAGE_COLS = (["source_pdf", "track", "race_date", "race_num",
                  "program_num", "horse_name", "horse_norm", "pp_trainer",
                  "pp_jockey", "pp_sire", "pp_ml_text", "pp_surface",
                  "pp_conditions"] + list(PP_FEATURE_COLUMNS))

# This module and parse_pp_files.py share pp_entries_raw, but they are
# different workflows: parse_pp_files ingests *result* cards for the corpus
# and owns pp_parsed_files; this module stages an *unraced* card so DPv1 can
# score it. Rows written here have never been through parse_pp_files' match
# pass, and before 2026-09-22 they landed with match_status NULL — which is
# also what "cmd_match has not run since these rows were inserted" looks like,
# so the two states were indistinguishable. 437 rows across five files sat in
# that ambiguity. Stamping a distinct status keeps prediction-card staging
# visible, and lets any join filter it explicitly.
#
# cmd_match resets every row to NULL and reclassifies, so this status does NOT
# survive a match pass — by design. It marks "staged for prediction, not yet
# matched", not a permanent category. Rows whose card later runs and loads
# results are matched normally by the next cmd_match.
#
# Deliberately NOT registered in pp_parsed_files: that table's columns
# (parser_version, races_found, success, ...) describe the corpus parse path
# these rows never took, and cmd_match does not read it anyway.
PREDICTION_CARD_STATUS = "pending_prediction_card"

# Which PDF text reader produced a staged row (see brisnet_pp_parser.pp_reader).
# Nullable and outside parse_pp_files' DDL: that module's DROP-and-replace
# rebuild leaves it out, and ensure_pp_raw_table adds it back on the next
# load. NULL means "staged before the reader was recorded" (or by
# parse_pp_files), not a third reader.
PP_READER_COL = "pp_text_reader"


def ensure_pp_raw_table(conn: sqlite3.Connection) -> None:
    """Create ``pp_entries_raw`` if absent, matching parse_pp_files' schema."""
    conn.executescript(f"""
        CREATE TABLE IF NOT EXISTS {PP_RAW_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            source_pdf    TEXT NOT NULL,
            track         TEXT NOT NULL,
            race_date     TEXT NOT NULL,
            race_num      INTEGER NOT NULL,
            program_num   TEXT,
            horse_name    TEXT,
            horse_norm    TEXT,
            pp_trainer    TEXT,
            pp_jockey     TEXT,
            pp_sire       TEXT,
            pp_ml_text    TEXT,
            pp_surface    TEXT,
            pp_conditions TEXT,
            entry_id      INTEGER,
            match_status  TEXT,
            match_method  TEXT,
            {_pp_feature_ddl()}
        );
        CREATE INDEX IF NOT EXISTS idx_{PP_RAW_TABLE}_key
            ON {PP_RAW_TABLE}(track, race_date, race_num, horse_norm);
        CREATE INDEX IF NOT EXISTS idx_{PP_RAW_TABLE}_entry
            ON {PP_RAW_TABLE}(entry_id);
    """)
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({PP_RAW_TABLE})")}
    if PP_READER_COL not in cols:
        conn.execute(f"ALTER TABLE {PP_RAW_TABLE} ADD COLUMN {PP_READER_COL} TEXT")


def stage_pp_entries(conn: sqlite3.Connection, card: dict) -> int:
    """Persist every parsed starter of ``card`` to ``pp_entries_raw``.

    Idempotent at card grain: every existing row for this
    ``(track, race_date)`` is deleted first, then the card is written fresh.
    Card-level rather than row-level replacement because a re-parse can legally
    produce a *different* set of horses — a late scratch removed, a program
    number corrected — and upserting row by row would strand the originals.

    Scratched horses are staged like any other. The PP file is a pre-race
    document and lists everyone entered; which of them went to post is a
    question for ``entries``, and keeping the rest is the point of a staging
    table.
    """
    ensure_pp_raw_table(conn)
    track, race_date = card["track"], card["race_date"]
    conn.execute(f"DELETE FROM {PP_RAW_TABLE} WHERE track = ? AND race_date = ?",
                 (track, race_date))

    source = Path(card["source_pdf"]).name
    rows = []
    for race in card["races"]:
        for h in race.get("horses", []):
            # The parser returns the pp_* columns directly on the horse dict.
            # (brisnet_pp_parser.horse_to_pp_features expects an older dict
            # shape and returns almost all NULL against this one -- do not use
            # it here.)
            rows.append(
                [source, track, race_date, int(race["race_num"]),
                 str(h.get("program_num")), h.get("horse_name"),
                 pp_normalize_name(h.get("horse_name")), h.get("trainer"),
                 h.get("jockey"), h.get("sire"), h.get("ml"),
                 race.get("surface"), race.get("conditions")]
                + [h.get(c) for c in PP_FEATURE_COLUMNS]
            )
    if rows:
        # Stamp match_status so these rows are visibly a prediction-card
        # staging load rather than NULL-in-limbo. See PREDICTION_CARD_STATUS.
        conn.executemany(
            f"INSERT INTO {PP_RAW_TABLE} ({','.join(PP_STAGE_COLS)}, "
            f"match_status, {PP_READER_COL}) "
            f"VALUES ({','.join('?' * len(PP_STAGE_COLS))}, ?, ?)",
            [r + [PREDICTION_CARD_STATUS, card.get("text_reader")]
             for r in rows])
    return len(rows)


# ---------------------------------------------------------------------------
# Database write
# ---------------------------------------------------------------------------

def _get_or_create(conn: sqlite3.Connection, table: str, name: str | None):
    """Delegate to the loader's own upsert so keys match the corpus exactly.

    ``trainers`` / ``jockeys`` / ``horses`` all key on ``normalized_name``,
    which is produced by ``equibase_pdf_parser.normalize_name``. Reimplementing
    that normalisation here would silently create duplicate rows for
    connections that already exist — and a duplicate trainer has no history,
    which is precisely the thing this module exists to avoid.
    """
    return db_loader._get_or_create(conn, table, name)


def _horse_id(conn: sqlite3.Connection, name: str) -> int | None:
    """Match a PP horse name to an existing horse, else create one.

    A hit is what gives the new entry a real prior-start history to build
    features from. A miss creates a bare row, which is correct for a genuine
    first-time starter and is the honest outcome for a shipper whose past races
    are at tracks outside this corpus.
    """
    if not name or not str(name).strip():
        return None
    return db_loader._get_or_create(conn, "horses", str(name).strip())


def remove_card(conn: sqlite3.Connection, track: str, race_date: str) -> int:
    """Delete a previously loaded scheduled card. Refuses to touch real charts."""
    row = conn.execute(
        """
        SELECT rd.id, rd.source_pdf FROM race_days rd
        JOIN tracks t ON t.id = rd.track_id
        WHERE t.code = ? AND rd.race_date = ?
        """, (track.upper(), race_date)).fetchone()
    if not row:
        return 0
    rd_id, source = int(row[0]), row[1] or ""
    if SCHEDULED_TAG not in source:
        raise SystemExit(
            f"{track} {race_date} is a real result chart (source_pdf={source!r}), "
            "not a scheduled PP card. Refusing to delete it.")
    race_ids = [int(r[0]) for r in conn.execute(
        "SELECT id FROM races WHERE race_day_id = ?", (rd_id,))]
    n = 0
    for rid in race_ids:
        n += conn.execute("DELETE FROM entries WHERE race_id = ?", (rid,)).rowcount
    conn.execute("DELETE FROM races WHERE race_day_id = ?", (rd_id,))
    conn.execute("DELETE FROM race_days WHERE id = ?", (rd_id,))
    return n


def load_card(db: str | Path, card: dict, replace: bool = True) -> dict:
    """Write the card as races + resultless entries. Returns a summary."""
    conn = sqlite3.connect(str(db))
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        track = card["track"]
        race_date = card["race_date"]
        trow = conn.execute("SELECT id FROM tracks WHERE code = ?",
                            (track,)).fetchone()
        if not trow:
            raise SystemExit(
                f"track {track} is not in the database. Load its result "
                f"corpus first — a card with no history behind it scores at "
                f"near-zero feature coverage.")
        track_id = int(trow[0])

        if replace:
            removed = remove_card(conn, track, race_date)
            if removed:
                log.info("replaced existing scheduled card (%d entries)", removed)

        cur = conn.execute(
            "INSERT INTO race_days (track_id, race_date, source_pdf) "
            "VALUES (?, ?, ?)",
            (track_id, race_date, f"{SCHEDULED_TAG}:{card['source_pdf']}"))
        race_day_id = int(cur.lastrowid)

        n_races = n_entries = 0
        # Match PP jockey/trainer spellings to charted people when the switch
        # is on for this card (name_match_config.json, or the
        # BENTER_NAME_MATCH override); see name_match.py.
        name_match.set_card(track, race_date)
        nm_on, nm_why = name_match.state()
        counts: dict = {}
        nm_log: list[dict] = []
        if nm_on:
            name_match.reset_cache()

        def person(table, name, h, rn):
            if nm_on:
                pid, rec = name_match.resolve_person(
                    conn, table, name,
                    {"track": track, "race_date": race_date, "race_num": rn,
                     "program_num": str(h.get("program_num")),
                     "horse_name": h.get("horse_name")})
                nm_log.append(rec)
                if pid is not None:
                    return pid
            return _get_or_create(conn, table, name)

        for r in card["races"]:
            if not r["horses"]:
                continue
            cur = conn.execute(
                """
                INSERT INTO races (race_day_id, race_num, race_type,
                                   distance_yards, surface, track_condition,
                                   purse, claiming_price, field_size,
                                   conditions_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (race_day_id, r["race_num"], r["race_type"],
                 r["distance_yards"], r["surface"], "Fast",
                 r["purse"], r["claiming_price"], len(r["horses"]),
                 r["conditions"]))
            race_id = int(cur.lastrowid)
            n_races += 1

            for h in r["horses"]:
                # Today's Lasix / blinkers from the PP (PHASE_6E #12), NULL
                # where unreadable. Without them the feature builder read a
                # pre-race NULL as "no equipment": lasix_off = 1 for every
                # horse that raced on Lasix last time, and a blinkers change
                # for every horse that wore them. entries.equipment stays
                # NULL: a PP cannot give the full chart string (#11).
                conn.execute(
                    """
                    INSERT INTO entries (race_id, horse_id, trainer_id,
                                         jockey_id, program_num, post_pos,
                                         finish_pos, final_odds,
                                         has_lasix, has_blinkers)
                    VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
                    """,
                    (race_id,
                     _horse_id(conn, h.get("horse_name")),
                     person("trainers", h.get("trainer"), h, r["race_num"]),
                     person("jockeys", h.get("jockey"), h, r["race_num"]),
                     str(h.get("program_num")),
                     _to_int(h.get("program_num")),
                     _flag(h.get("pp_today_lasix")),
                     _flag(h.get("pp_today_blinkers"))))
                n_entries += 1

        # Same transaction as the entries insert: a card is either loaded and
        # queryable, or neither.
        n_staged = stage_pp_entries(conn, card)
        conn.commit()
        if nm_on:
            p = name_match.write_log(nm_log)
            for rec in nm_log:
                counts[rec["method"]] = counts.get(rec["method"], 0) + 1
            log.info("name matching ON: %s (log %s)", counts, p)
    finally:
        conn.close()

    return {"track": card["track"], "race_date": card["race_date"],
            "races": n_races, "entries": n_entries, "pp_staged": n_staged,
            "name_matching": "ON" if nm_on else "OFF",
            "name_matching_why": nm_why, "name_match_counts": counts}


def _to_int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def _flag(v):
    """True/False -> 1/0 for an entries flag column; None stays NULL."""
    return None if v is None else int(bool(v))


def known_horse_rate(db: str | Path, card: dict) -> dict:
    """How many of the card's horses already have starts in the corpus.

    This is the number that decides whether the whole exercise was worth it. A
    horse the corpus has never seen gets a bare row and NULL history, so its
    features come out no better than hand entry no matter how good the PP file
    is.
    """
    conn = sqlite3.connect(str(db))
    try:
        total = known = with_starts = 0
        for r in card["races"]:
            for h in r["horses"]:
                total += 1
                name = (h.get("horse_name") or "").strip()
                if not name:
                    continue
                row = conn.execute(
                    "SELECT id FROM horses WHERE normalized_name = ?",
                    (normalize_name(name),)).fetchone()
                if not row:
                    continue
                known += 1
                n = conn.execute(
                    "SELECT COUNT(*) FROM entries WHERE horse_id = ? "
                    "AND finish_pos IS NOT NULL", (int(row[0]),)).fetchone()[0]
                if n:
                    with_starts += 1
    finally:
        conn.close()
    return {"horses": total, "name_in_corpus": known,
            "with_prior_starts": with_starts,
            "pct_with_history": round(100 * with_starts / total, 1) if total else 0.0}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_card(card: dict) -> None:
    print(f"\n{card['track']} {card['race_date']}   "
          f"{len(card['races'])} races, {card['n_horses']} horses")
    print(f"source: {card['source_pdf']}")
    print(f"text reader: {card.get('text_reader')}\n")
    rows = [{
        "R": r["race_num"], "horses": len(r["horses"]),
        "surface": r["surface"], "yards": r["distance_yards"],
        "race_type": r["race_type"], "purse": r["purse"],
        "claim": r["claiming_price"],
        "conditions": (r["conditions"] or "")[:46],
    } for r in card["races"]]
    print(pd.DataFrame(rows).to_string(index=False))
    missing = [r["race_num"] for r in card["races"]
               if not r["race_type"] or not r["distance_yards"]]
    if missing:
        print(f"\nWARNING: race_type or distance unresolved for races "
              f"{missing}. class_score and the distance features will be NULL "
              f"for them.")


def _cli() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    for name in ("inspect", "load", "stage"):
        s = sub.add_parser(name)
        s.add_argument("pdf")
        s.add_argument("--track", default=None)
        s.add_argument("--db", default=str(DEFAULT_DB))
        if name == "load":
            # Pre-race backup guard (pre_race_backup.py). On by default for
            # the live DB; --require-backup turns it on for any DB.
            s.add_argument("--require-backup", action="store_true")
            s.add_argument("--no-backup-check", action="store_true")

    s = sub.add_parser("remove")
    s.add_argument("--track", required=True)
    s.add_argument("--date", required=True)
    s.add_argument("--db", default=str(DEFAULT_DB))

    args = p.parse_args()
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    if args.cmd == "remove":
        conn = sqlite3.connect(args.db)
        try:
            n = remove_card(conn, args.track, args.date)
            conn.commit()
        finally:
            conn.close()
        print(f"removed {n} entries")
        return 0

    card = build_card(args.pdf, args.track)

    if args.cmd == "stage":
        # PP staging only -- races and entries are left alone. This is the
        # backfill path for a card whose results are already loaded: running
        # `load` on one of those would (correctly) be refused by remove_card,
        # and there is no reason to touch entries just to capture PP history.
        conn = sqlite3.connect(args.db)
        try:
            n = stage_pp_entries(conn, card)
            conn.commit()
        finally:
            conn.close()
        print(f"staged {n} PP starters for {card['track']} "
              f"{card['race_date']} into {PP_RAW_TABLE} "
              f"(text reader: {card.get('text_reader')})")
        return 0

    _print_card(card)

    hist = known_horse_rate(args.db, card)
    print(f"\ncorpus history: {hist['with_prior_starts']}/{hist['horses']} "
          f"horses ({hist['pct_with_history']}%) have prior starts in "
          f"racing_full.db")
    if hist["pct_with_history"] < 50:
        print("  Under half the field has history here. Features for the rest "
              "will be NULL,")
        print("  and their predictions carry the same caveat as hand entry.")

    if args.cmd == "load":
        if not args.no_backup_check and (
                args.require_backup
                or Path(args.db).resolve() == DEFAULT_DB.resolve()):
            from pre_race_backup import verify_for_load
            bak = verify_for_load(Path(args.db), card["track"],
                                  card["race_date"])
            print(f"pre-race backup verified: {bak}")
        summary = load_card(args.db, card)
        print(f"\nloaded: {summary['races']} races, {summary['entries']} "
              f"entries into {args.db}")
        nmc = summary["name_match_counts"]
        print(f"name matching: {summary['name_matching']} "
              f"({summary['name_matching_why']})"
              + (f"; alias matches {nmc.get('alias', 0)}, new-person rows "
                 f"{nmc.get('new', 0)}, ambiguous {nmc.get('ambiguous', 0)}"
                 if summary["name_matching"] == "ON" else ""))
        print("\nNext: rebuild features so the card gets scored on the full "
              "feature set:")
        print("  python scripts_dpv1/speed_figures_dpv1.py compute")
        print("  python scripts_dpv1/feature_builder_dpv1.py build")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(_cli())
    except PPReaderError as exc:
        # The configured PDF text reader is missing or failed. Nothing
        # has been written; there is no fallback to the other reader.
        raise SystemExit(f"PP text reader error: {exc}")
