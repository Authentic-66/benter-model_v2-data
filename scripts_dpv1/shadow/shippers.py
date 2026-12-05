"""Shipper flag for the shadow forward test (registered 2026-12-05): a starter whose last race in the card's
PP file was at a track other than the live DB's 8. Same reading of the PP file as bet_type_hits.py.
Read-only."""
from __future__ import annotations

import contextlib, io, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts_dpv1")); sys.path.insert(0, str(REPO / "scripts"))
LIVE8 = frozenset({"CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"})


def last_tracks(pp_file: Path) -> dict:
    """{(race_num, pgm): last-race track code or None (no dated PP line = first time)}."""
    import brisnet_pp_parser as bp
    cap = []; orig = bp.last_finish_and_margin
    def _cap(b, p=None):
        cap.append(b); return orig(b, p)
    bp.last_finish_and_margin = _cap
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            out = bp.parse_pp_file(str(pp_file))
    finally:
        bp.last_finish_and_margin = orig
    res = {}
    for race in out["races"]:
        rn = int(race.get("race_num"))
        for h in race.get("horses", []):
            pgm = str(h.get("program_num") or h.get("pgm")); name = h.get("horse_name") or h.get("name")
            blk = next((b for b in cap if b and re.match(r"^\s*" + re.escape(pgm) + r"\s+" + re.escape(name) + r"(?![A-Za-z])", b[0])), None)
            dated = [(bp._pp_line_date(l), l) for l in (blk or []) if bp._pp_line_date(l)]
            trk = None
            if dated:
                trk = re.match(r"^\s*\d{1,2}[A-Za-z]{3}\d{2}([A-Za-z]+)", max(dated, key=lambda x: x[0])[1]).group(1).upper()
            res[(rn, pgm.strip().upper())] = trk
    return res


def shipper_map(pp_file: Path) -> dict:
    """{(race_num, pgm): True if shipper}. First-time starters and data-track last races are False."""
    return {k: (t is not None and t not in LIVE8) for k, t in last_tracks(pp_file).items()}
