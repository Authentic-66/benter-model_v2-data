"""Key race / next-out: shared, read-only core (PHASE_6D_ROADMAP "Key race study", registered 2026-12-06).

Opens the shadow DB read-only (sqlite URI mode=ro + query_only). Never writes any DB.
Definitions (class codes, class comparison, the "strong" flag, KRS) are the registered ones; change them
only with a new roadmap entry.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db")
LIVE_DB = (Path(__file__).resolve().parents[2] / "scripts/racing_full.db").resolve()
MAIDEN = {"MCL", "MSW", "MOC"}
CLAIM = {"CLM", "MCL"}
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def connect_ro(path=DEFAULT_SHADOW) -> sqlite3.Connection:
    p = Path(path).resolve()
    if p == LIVE_DB:
        raise SystemExit("REFUSED: this tool reads the shadow DB, not the live DB")
    db = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    db.execute("PRAGMA query_only=1")
    return db


def type_code(rt) -> str:
    if not isinstance(rt, str) or not rt:
        return "OTH"
    exact = {"CLAIMING": "CLM", "WAIVERCLAIMING": "CLM", "MAIDENCLAIMING": "MCL", "WAIVERMAIDENCLAIMING": "MCL",
             "MAIDENSPECIALWEIGHT": "MSW", "MAIDEN": "MSW", "MAIDENSTARTERALLOWANCE": "MSW",
             "MAIDENOPTIONALCLAIMING": "MOC", "ALLOWANCE": "ALW", "ALLOWANCEOPTIONALCLAIMING": "AOC",
             "OPTIONALCLAIMING": "AOC", "Ratings Optional Claiming": "AOC", "STARTERALLOWANCE": "STR",
             "STARTERHANDICAP": "STR", "STARTEROPTIONALCLAIMING": "SOC", "STAKES": "STK", "HANDICAP": "STK",
             "Ratings Handicap": "STK", "TRIAL": "STK"}
    if rt in exact:
        return exact[rt]
    if rt.startswith(("STAKES", "STARTERSTAKES", "FUTURITY", "DERBY", "HANDICAP")):
        return "STK"
    return "OTH"


def class_cmp(kt, kcp, kpu, nt, ncp, npu):
    """Registered next-out class vs key race. Arrays in, float array out: 1 higher, 0 same, -1 lower, nan unknown."""
    kt, nt = np.asarray(kt, dtype=object), np.asarray(nt, dtype=object)
    kcp, ncp, kpu, npu = (np.asarray(x, dtype=float) for x in (kcp, ncp, kpu, npu))
    out = np.full(len(kt), np.nan)
    claim = np.isin(kt, list(CLAIM)) & np.isin(nt, list(CLAIM)) & (kcp > 0) & (ncp > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(claim, ncp / kcp, npu / kpu)
    hi = np.where(claim, 1.10, 1.15)
    lo = np.where(claim, 0.90, 1 / 1.15)
    ok = np.isfinite(r) & (r > 0) & np.where(claim, True, (kpu > 0) & (npu > 0))
    out[ok] = np.where(r[ok] > hi[ok], 1, np.where(r[ok] < lo[ok], -1, 0))
    kmd, nmd = np.isin(kt, list(MAIDEN)), np.isin(nt, list(MAIDEN))
    out[ok & kmd & ~nmd & (out == 0)] = 1
    out[ok & ~kmd & nmd] = -1
    return out


def last_raced_date(raw):
    """'3Feb244GP3' -> '2024-02-03'; '---' / blank -> None."""
    if not isinstance(raw, str):
        return None
    m = re.match(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})", raw.strip())
    if not m or m.group(2) not in MON:
        return None
    return f"20{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}"


def load_starts(db) -> pd.DataFrame:
    """Every start in the shadow DB except Quarter Horse / Arabian / Mixed races and cancelled races."""
    df = pd.read_sql_query("""
        select e.id eid, e.horse_id hid, e.race_id rid, rd.race_date d, t.code trk, r.race_num rn,
               coalesce(e.official_finish_pos, e.finish_pos) fin, e.finish_status fs, e.final_odds odds,
               e.non_betting nb, e.win_payout wp, e.place_payout plp, r.race_type rt, r.claiming_price cp,
               r.purse purse, r.breed breed, e.last_raced_raw lr, e.program_num pgm
        from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id
        join tracks t on t.id=rd.track_id
        where (r.breed is null or r.breed='Thoroughbred') and coalesce(r.race_type,'') not like 'CANCELLED%'""", db)
    df["tc"] = df["rt"].map(type_code)
    df["dn"] = pd.to_datetime(df["d"]).values.astype("datetime64[D]").astype(np.int64)
    df["fin_k"] = df["fin"].fillna(999)          # DNF / no finish = behind every finisher
    df = df.sort_values(["hid", "dn", "rid"], kind="mergesort").reset_index(drop=True)
    g = df.groupby("hid", sort=False)
    for c in ("eid", "dn", "fin", "tc", "cp", "purse", "trk", "d"):
        df["nx_" + c] = g[c].shift(-1)
    return df


def is_strong(nw, n_ran, nitm_sh):
    nw, n_ran, nitm_sh = (np.asarray(x, dtype=float) for x in (nw, n_ran, nitm_sh))
    with np.errstate(divide="ignore", invalid="ignore"):
        rate = np.where(n_ran > 0, nitm_sh / n_ran, 0)
    return (nw >= 2) | ((n_ran >= 2) & (rate >= 0.50))


def class_label(tc, cp, purse, cond=None) -> str:
    s = tc
    if tc in ("CLM", "MCL", "AOC", "SOC", "MOC") and cp and cp == cp and cp > 0:
        s += f" {cp/1000:g}k"
    if cond:
        m = re.findall(r"\(((?:S|R)?M?NW[^()]{0,10})\)", cond)
        if m:
            s += " " + m[-1]
    if purse and purse == purse:
        s += f" ${purse/1000:g}k"
    return s
