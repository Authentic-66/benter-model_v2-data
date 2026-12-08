"""Doug feature-set test (registered 2026-12-08, PHASE_6D_ROADMAP): the two new columns and the
point-in-time proofs. SCRATCH ONLY: refuses the live DB and shadow.db.

  python extras.py build  --db FS   -> table doug_extras(entry_id, best_fig_last3, rail_feet)
  python extras.py prove  --db FS   -> proofs (exit 1 on any failure), out/pit_proof.json

best_fig_last3 = highest non-NULL figure (computed_speed_figures_dpv1) among the horse's 3 most
recent starts dated strictly before today's race date (any track); NULL if none of them has one.
rail_feet = races.temporary_rail_feet of today's race.

Proofs:
 1. Class context: an independent recomputation (this file's own code, from the raw tables,
    starts dated strictly before the race date) equals the built feature-table columns
    avg_class_recent, low_finish_variance, class_drop_signed, class_direction,
    class_context_missing on every target row.
 2. Truncation: for 60 sampled race dates D, recompute class context and best_fig_last3 from a
    history with every race on or after D removed (today's rows kept as targets only, their own
    results blanked); values equal the full computation on D's rows.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
sys.path.insert(0, str(DPV1))
from dpv1_common import class_score_vec  # noqa: E402

LIVE = (DPV1.parent / "scripts" / "racing_full.db").resolve()
SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db").resolve()
MODEL_TRACKS = ("CT", "DED", "ELP", "GP", "MNR")
OUT = HERE / "out"


def guard(db):
    p = Path(db).resolve()
    if p in (LIVE, SHADOW):
        raise SystemExit(f"REFUSED: {p} is the live DB or shadow.db")
    return p


def history(conn):
    h = pd.read_sql_query(
        """SELECT e.id entry_id, e.horse_id, e.race_id, e.finish_pos, rd.race_date, t.code track,
                  r.race_type, r.claiming_price, r.purse, r.temporary_rail_feet rail_feet,
                  sf.speed_figure
           FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
           JOIN tracks t ON t.id=rd.track_id
           LEFT JOIN computed_speed_figures_dpv1 sf ON sf.entry_id=e.id""", conn)
    h["class_score"] = class_score_vec(h["race_type"], h["claiming_price"], h["purse"])
    return h


def compute(h: pd.DataFrame, targets: np.ndarray) -> pd.DataFrame:
    """Own implementation. Rows of h whose entry_id is in targets get values."""
    h = h.sort_values(["horse_id", "race_date", "race_id"], kind="mergesort")
    hid = h["horse_id"].to_numpy(); dates = h["race_date"].to_numpy().astype(str)
    fin = h["finish_pos"].to_numpy(float); cls = h["class_score"].to_numpy(float)
    fig = h["speed_figure"].to_numpy(float); eid = h["entry_id"].to_numpy()
    is_t = np.isin(eid, targets)
    n = len(h)
    avg = np.full(n, np.nan); sd = np.full(n, np.nan); best = np.full(n, np.nan)
    bounds = np.flatnonzero(np.r_[True, hid[1:] != hid[:-1], True])
    for s, e in zip(bounds[:-1], bounds[1:]):
        rows = np.arange(s, e)
        if not is_t[rows].any():
            continue
        d = dates[rows]
        fin_rows = rows[~np.isnan(fin[rows])]
        fd = dates[fin_rows]
        for r in rows[is_t[rows]]:
            k = np.searchsorted(d, dates[r], side="left")          # starts strictly before
            last3 = rows[max(0, k - 3):k]
            f3 = fig[last3]; f3 = f3[~np.isnan(f3)]
            if len(f3):
                best[r] = f3.max()
            kf = np.searchsorted(fd, dates[r], side="left")
            if kf >= 3:
                w = fin_rows[kf - (5 if kf >= 5 else 3):kf]
                c = cls[w]; c = c[~np.isnan(c)]
                if len(c):
                    avg[r] = c.mean()
                sd[r] = fin[w].std(ddof=1)
    out = pd.DataFrame({"entry_id": eid, "today": cls, "avg_w": avg, "sd_w": sd, "best_fig_last3": best,
                        "rail_feet": h["rail_feet"].to_numpy(float)})[is_t]
    has = out["avg_w"].notna(); today = out["today"]; known = today.notna()
    a = out["avg_w"].where(has, today); signed = today - a
    dirn = pd.Series(np.select([~has, signed < -0.5, signed > 0.5], ["NO_HISTORY", "DROPPING", "RISING"], "SAME"),
                     index=out.index).where(known)
    out["avg_class_recent"] = a.where(known)
    out["class_drop_signed"] = signed.where(known)
    out["class_direction"] = dirn
    out["class_context_missing"] = (~has).astype(float)
    out["low_finish_variance"] = ((out["sd_w"] <= 1.5) & has).astype(float)
    return out.drop(columns=["today", "avg_w", "sd_w"]).set_index("entry_id")


CC = ["avg_class_recent", "low_finish_variance", "class_drop_signed", "class_direction", "class_context_missing"]


def same(a: pd.Series, b: pd.Series) -> int:
    """number of differing values (NULLs equal; floats to 1e-9)."""
    na, nb = a.isna(), b.isna()
    bad = na != nb
    both = ~na & ~nb
    if not (pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b)):
        bad |= both & (a.astype(str) != b.astype(str))
    else:
        bad |= both & (np.abs(a.astype(float) - b.astype(float)) > 1e-9)
    return int(bad.sum())


def targets_of(conn):
    q = ",".join("?" * len(MODEL_TRACKS))
    return pd.read_sql_query(
        f"""SELECT f.entry_id, {", ".join("f." + c for c in CC)} FROM entry_features_dpv1 f
            JOIN entries e ON e.id=f.entry_id JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
            JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q})""", conn, params=MODEL_TRACKS).set_index("entry_id")


def cmd_build(a):
    db = guard(a.db)
    c = sqlite3.connect(db)
    t = targets_of(c)
    out = compute(history(c), t.index.to_numpy())
    out = out.reindex(t.index)
    c.execute("DROP TABLE IF EXISTS doug_extras")
    c.execute("CREATE TABLE doug_extras (entry_id INTEGER PRIMARY KEY, best_fig_last3 REAL, rail_feet REAL)")
    c.executemany("INSERT INTO doug_extras VALUES (?,?,?)",
                  [(int(i), None if pd.isna(b) else float(b), None if pd.isna(r) else float(r))
                   for i, b, r in zip(out.index, out.best_fig_last3, out.rail_feet)])
    c.commit()
    print(f"doug_extras: {len(out)} rows; best_fig_last3 non-NULL {int(out.best_fig_last3.notna().sum())}; "
          f"rail_feet non-NULL {int(out.rail_feet.notna().sum())}")


def cmd_prove(a):
    db = guard(a.db)
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    t = targets_of(c)
    h = history(c)
    full = compute(h, t.index.to_numpy()).reindex(t.index)
    res = {"target_rows": len(t), "proof1_independent_vs_built": {}, "proof2_truncation": {}}
    for col in CC:
        res["proof1_independent_vs_built"][col] = same(t[col], full[col])
    ext = pd.read_sql_query("SELECT * FROM doug_extras", c).set_index("entry_id").reindex(t.index)
    res["proof1_doug_extras_table_vs_recompute"] = {k: same(ext[k], full[k]) for k in ("best_fig_last3", "rail_feet")}
    # proof 2: truncation on sampled dates
    tgt_dates = h.loc[h.entry_id.isin(t.index), "race_date"].drop_duplicates().sort_values()
    rng = np.random.default_rng(20261208)
    sample = sorted(rng.choice(tgt_dates.to_numpy(), size=min(60, len(tgt_dates)), replace=False))
    diffs, rows = 0, 0
    for d in sample:
        today = h[(h.race_date == d) & h.entry_id.isin(t.index)].copy()
        today["finish_pos"] = np.nan; today["speed_figure"] = np.nan     # its own results hidden
        hh = pd.concat([h[h.race_date < d], today], ignore_index=True)
        tr = compute(hh, today.entry_id.to_numpy())
        f = full.loc[tr.index]
        for col in CC + ["best_fig_last3", "rail_feet"]:
            diffs += same(tr[col], f[col])
        rows += len(tr)
    res["proof2_truncation"] = {"dates": len(sample), "rows": rows, "differences": diffs,
                                "first": str(sample[0]), "last": str(sample[-1])}
    res["coverage"] = {k: int(full[k].notna().sum()) for k in ("best_fig_last3", "rail_feet")}
    ok = (all(v == 0 for v in res["proof1_independent_vs_built"].values())
          and all(v == 0 for v in res["proof1_doug_extras_table_vs_recompute"].values()) and diffs == 0)
    res["RESULT"] = "PASS" if ok else "FAIL"
    OUT.mkdir(exist_ok=True)
    (OUT / "pit_proof.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    for n in ("build", "prove"):
        x = s.add_parser(n); x.add_argument("--db", required=True)
    a = p.parse_args()
    {"build": cmd_build, "prove": cmd_prove}[a.cmd](a)
