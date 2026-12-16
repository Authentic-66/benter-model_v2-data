"""Final-fraction study (Doug, 2026-12-16). READ-ONLY: opens the DB with mode=ro.

Question: does the starter whose LAST race had the fastest final fraction win or
hit the board more often, and is that already in the odds?

REGISTERED 2026-12-16, before any result was looked at
------------------------------------------------------
Data: shadow.db (the most complete chart DB: live tracks + archive), races with
breed Thoroughbred or blank (QuarterHorse, Arabian, Mixed excluded).

Final-fraction figure of a horse in a race (its "last race" when used below):
* Fractions are the leader's times (races.fractional_times); the final time is
  the winner's. Leader's final split S = final_time - last fraction.
* Length of that last segment L (furlongs) is taken from S: L in
  {0.5, 1, 1.5, ..., 4} closest to S / L = 12.5 s per furlong; the point of the
  last fraction is P = distance - L. If S / L is outside 10.0-16.0 s/f, or
  P <= 0, there is no figure for the race.
* Lengths behind the leader at a call come from the whole field's chart call
  tokens (stretch_run.call_beaten_lengths: margin = lengths ahead of the next
  horse; a call that cannot be read for the whole field gives no figures).
* The call used for P is the call nearest P (calls: 1/4, 3/8, 1/2, ..., 1m,
  1 1/4 ..., Str = distance - 220 yd; not Start or Fin). "Exact" when it is at
  P; otherwise "nearest" (its offset is reported). No figure if the nearest
  call is more than 220 yd from P.
* Horse's time over the segment = S + 0.2 * (BL_fin - BL_call), and the figure
  = that time / L in seconds per furlong (lower = faster).
  Figures below 10.0 s/f are dropped as call-parse errors (0.1% of figures;
  rule added after the data check, before any result).
  A horse with no Fin call (DNF) has no figure.

Last race = the horse's previous start in the DB (same definition as the
model's last_race_* features).

Race set: races dated 2019-01-01 .. 2026-12-31 with a winner, a $2 win payout,
final odds for every betting starter, and at least 2 starters with a figure.
Fastest closer = lowest figure (ties: lower program number).
Implied win % = 1/(odds+1), normalised to sum to 1 in the race (takeout removed).

Periods: discovery 2019-2023, holdout 2024-2026.
Report per period: races, win %, ITM %, random-chance win/ITM (1/n, min(3,n)/n),
implied win %, actual - implied with 90% interval (normal, race-level),
$2 win ROI, and the bet-every-starter ROI on the same races.
Splits: last race sprint (< 1 mile) vs route; last race same surface as today
vs not; DED races only.

PASS (holdout only): actual - implied > 0 AND its 90% lower bound > -1 point
AND the fastest closer's $2 win ROI > the bet-every-starter ROI.

Usage:
  python scripts_dpv1/analysis/final_fraction.py check     # data check only
  python scripts_dpv1/analysis/final_fraction.py run       # results
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stretch_run import call_beaten_lengths, _seconds  # noqa: E402

SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db")
OUT = Path("D:/Benter Model_v2 Data/final_fraction")
SEC_PER_LEN = 0.2
L_CHOICES = np.arange(0.5, 4.01, 0.5)
PACE_LO, PACE_HI = 10.0, 16.0
MAX_CALL_OFF = 220
FIG_MIN = 10.0        # below this a figure is a call-parse error (registered before results)
LIVE = ["CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"]


def label_yards(lab: str, dist: float) -> float | None:
    if lab in ("Start", "Fin"):
        return None
    if lab == "Str":
        return dist - 220
    m = re.fullmatch(r"(\d+)m", lab)
    if m:
        return int(m.group(1)) * 1760
    m = re.fullmatch(r"(\d)/(\d+)", lab)
    if m:
        return int(m.group(1)) / int(m.group(2)) * 1760
    m = re.fullmatch(r"(\d)(\d)/(\d+)", lab)       # '11/4' = 1 1/4 miles
    if m:
        return (int(m.group(1)) + int(m.group(2)) / int(m.group(3))) * 1760
    return None


def load(con):
    races = pd.read_sql("""
        SELECT r.id race_id, t.code trk, rd.race_date rdate, r.race_num, r.distance_yards dist,
               r.surface, r.call_labels, r.fractional_times, r.final_time
        FROM races r JOIN race_days rd ON rd.id = r.race_day_id JOIN tracks t ON t.id = rd.track_id
        WHERE r.breed IS NULL OR r.breed = 'Thoroughbred'""", con)
    ents = pd.read_sql("""
        SELECT e.id entry_id, e.race_id, e.horse_id, e.program_num pgm, e.pace_calls_json pj,
               COALESCE(e.official_finish_pos, e.finish_pos) fin, e.final_odds odds,
               e.win_payout, e.non_betting, e.finish_status fs
        FROM entries e""", con)
    ents = ents[ents.race_id.isin(races.race_id)]
    return races, ents


def race_figures(r, grp):
    """-> (status, {entry_id: figure}, call_offset_yd)."""
    if not r.dist or not r.fractional_times or not r.final_time:
        return "no_times", {}, None
    try:
        fr = [_seconds(x) for x in json.loads(r.fractional_times)]
        labels = json.loads(r.call_labels or "[]")
    except (ValueError, TypeError):
        return "no_times", {}, None
    T = _seconds(r.final_time)
    if not fr or fr[-1] is None or T is None:
        return "no_times", {}, None
    S = T - fr[-1]
    if S <= 0:
        return "bad_split", {}, None
    L = float(L_CHOICES[np.argmin(np.abs(S / L_CHOICES - 12.5))])
    pace = S / L
    P = r.dist - L * 220
    if not (PACE_LO <= pace <= PACE_HI) or P <= 0:
        return "bad_split", {}, None
    calls = [(lab, label_yards(lab, r.dist)) for lab in labels]
    calls = [(lab, y) for lab, y in calls if y is not None and 0 < y < r.dist]
    if not calls:
        return "no_call", {}, None
    lab, y = min(calls, key=lambda c: (abs(c[1] - P), -c[1]))
    off = abs(y - P)
    if off > MAX_CALL_OFF:
        return "call_far", {}, off
    toks_c, toks_f = {}, {}
    for e in grp.itertuples():
        try:
            pj = json.loads(e.pj) if e.pj else {}
        except ValueError:
            pj = {}
        if pj.get(lab):
            toks_c[e.entry_id] = str(pj[lab])
        if pj.get("Fin"):
            toks_f[e.entry_id] = str(pj["Fin"])
    if len(toks_c) < 2 or len(toks_f) < 2:
        return "no_calls", {}, off
    blc = call_beaten_lengths(toks_c, len(toks_c))
    blf = call_beaten_lengths(toks_f, len(toks_f))
    if blc is None or blf is None:
        return "unparsed", {}, off
    figs = {k: (S + SEC_PER_LEN * (blf[k] - blc[k])) / L for k in blf if k in blc}
    figs = {k: v for k, v in figs.items() if v >= FIG_MIN}
    return ("exact" if off == 0 else "nearest"), figs, off


def build(con):
    races, ents = load(con)
    eg = dict(tuple(ents.groupby("race_id")))
    rows, figs = [], {}
    for r in races.itertuples():
        g = eg.get(r.race_id)
        if g is None:
            rows.append((r.race_id, "no_entries", None, 0))
            continue
        st, f, off = race_figures(r, g)
        figs.update(f)
        rows.append((r.race_id, st, off, len(f)))
    rs = pd.DataFrame(rows, columns=["race_id", "status", "call_off", "n_fig"])
    races = races.merge(rs, on="race_id")
    ents = ents.merge(races[["race_id", "rdate", "trk", "dist", "surface", "status"]], on="race_id")
    ents["fig"] = ents.entry_id.map(figs)
    ents = ents.sort_values(["horse_id", "rdate", "race_id"])
    prev = ents.groupby("horse_id")
    ents["last_fig"] = prev.fig.shift()
    ents["last_dt"] = prev.rdate.shift()
    ents["last_dist"] = prev.dist.shift()
    ents["last_surface"] = prev.surface.shift()
    ents["last_status"] = prev.status.shift()
    ents.loc[ents.last_dt == ents.rdate, ["last_fig", "last_dt", "last_status"]] = np.nan
    return races, ents


def check(races, ents):
    races = races.assign(yr=races.rdate.str[:4], grp=np.where(races.trk.isin(LIVE), races.trk, "other"))
    races["has_frac"] = races.fractional_times.fillna("[]").ne("[]") & races.final_time.notna()
    races["has_fig"] = races.n_fig > 0
    t = races.groupby(["grp", "yr"]).agg(races=("race_id", "size"), frac_pct=("has_frac", "mean"),
                                         fig_pct=("has_fig", "mean")).reset_index()
    st = ents[ents.fin.notna() | (ents.fs == "DNF")].assign(yr=lambda d: d.rdate.str[:4],
                                       grp=lambda d: np.where(d.trk.isin(LIVE), d.trk, "other"))
    st["has_last"] = st.last_dt.notna()
    st["has_last_fig"] = st.last_fig.notna()
    s = st.groupby(["grp", "yr"]).agg(starters=("entry_id", "size"), last_in_db=("has_last", "mean"),
                                      last_fig=("has_last_fig", "mean")).reset_index()
    t = t.merge(s, on=["grp", "yr"], how="outer")
    stat = races.status.value_counts()
    fig_r = races[races.status.isin(["exact", "nearest"])]
    off = fig_r.call_off.value_counts().sort_index()
    return t, stat, off


def summarise(df):
    n = len(df)
    if n == 0:
        return None
    d = df.won - df.imp
    m, se = d.mean(), d.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    return dict(races=n, win=df.won.mean() * 100, itm=df.itm.mean() * 100,
                rand_win=df.rand_win.mean() * 100, rand_itm=df.rand_itm.mean() * 100,
                implied=df.imp.mean() * 100, diff=m * 100, lo=(m - 1.645 * se) * 100,
                hi=(m + 1.645 * se) * 100, roi=(df.pay.sum() / (2 * n) - 1) * 100,
                base_roi=(df.all_pay.sum() / (2 * df.n.sum()) - 1) * 100)


def results(ents):
    e = ents[(ents.rdate >= "2019-01-01") & (ents.non_betting.fillna(0) != 1)
             & (ents.fin.notna() | (ents.fs == "DNF"))].copy()
    out = []
    for rid, g in e.groupby("race_id"):
        if g.odds.isna().any() or (g.odds < 0).any():
            continue
        w = g[g.fin == 1]
        if w.empty or w.win_payout.isna().all():
            continue
        f = g[g.last_fig.notna()]
        if len(f) < 2:
            continue
        f = f.assign(pn=pd.to_numeric(f.pgm.str.extract(r"(\d+)")[0], errors="coerce"),
                     pa=f.pgm.fillna(""))
        top = f.sort_values(["last_fig", "pn", "pa"]).iloc[0]
        q = 1 / (g.odds + 1)
        n = len(g)
        out.append(dict(race_id=rid, rdate=top.rdate, trk=top.trk, n=n, n_nofig=n - len(f),
                        won=int(top.fin == 1), itm=int(pd.notna(top.fin) and top.fin <= 3),
                        imp=float(q[g.entry_id == top.entry_id].iloc[0] / q.sum()),
                        pay=float(top.win_payout) if top.fin == 1 and pd.notna(top.win_payout) else 0.0,
                        all_pay=float(w.win_payout.fillna(0).sum()),
                        rand_win=1 / n, rand_itm=min(3, n) / n,
                        route=top.last_dist >= 1760 if pd.notna(top.last_dist) else np.nan,
                        same_surf=(top.last_surface == top.surface)
                        if pd.notna(top.last_surface) and pd.notna(top.surface) else np.nan,
                        exact=top.last_status == "exact"))
    return pd.DataFrame(out)


def fmt(name, s):
    if s is None:
        return f"{name:<28} (no races)"
    return (f"{name:<28} {s['races']:>6} {s['win']:5.1f} {s['itm']:5.1f} {s['rand_win']:5.1f} "
            f"{s['rand_itm']:5.1f} {s['implied']:5.1f} {s['diff']:+5.1f} [{s['lo']:+5.1f},{s['hi']:+5.1f}] "
            f"{s['roi']:+6.1f} {s['base_roi']:+6.1f}")


HEAD = (f"{'':<28} {'races':>6} {'win%':>5} {'ITM%':>5} {'rWin':>5} {'rITM':>5} {'impl':>5} "
        f"{'a-i':>5} {'90% interval':>13} {'ROI%':>6} {'base%':>6}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--db", default=str(SHADOW))
    a = ap.parse_args()
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    races, ents = build(con)
    OUT.mkdir(exist_ok=True)
    t, stat, off = check(races, ents)
    t.to_csv(OUT / "data_check_by_track_year.csv", index=False, float_format="%.3f")
    print("race status:", stat.to_dict())
    print("call offset (yd) among races with figures:", off.to_dict())
    pd.set_option("display.width", 200)
    print(t.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    if a.cmd == "check":
        return
    r = results(ents)
    r.to_csv(OUT / "fastest_closer_races.csv", index=False)
    lines = []
    for per, lo, hi in [("DISCOVERY 2019-2023", "2019", "2023-12-31"), ("HOLDOUT 2024-2026", "2024", "2026-12-31")]:
        p = r[(r.rdate >= lo) & (r.rdate <= hi)]
        lines += ["", per, HEAD, fmt("all", summarise(p)),
                  fmt("last race sprint", summarise(p[p.route == False])),  # noqa: E712
                  fmt("last race route", summarise(p[p.route == True])),  # noqa: E712
                  fmt("same surface", summarise(p[p.same_surf == True])),  # noqa: E712
                  fmt("different surface", summarise(p[p.same_surf == False])),  # noqa: E712
                  fmt("DED only", summarise(p[p.trk == "DED"])),
                  fmt("exact call only (check)", summarise(p[p.exact == True])),  # noqa: E712
                  f"no-figure starters per race: mean {p.n_nofig.mean():.2f}, "
                  f"races with any {(p.n_nofig > 0).mean() * 100:.0f}%"]
        if per.startswith("HOLDOUT"):
            s = summarise(p)
            ok = s["diff"] > 0 and s["lo"] > -1 and s["roi"] > s["base_roi"]
            lines.append(f"PASS RULE (holdout, all): {'PASS' if ok else 'FAIL'} "
                         f"(a-i {s['diff']:+.2f}, lower {s['lo']:+.2f}, ROI {s['roi']:+.1f} vs base {s['base_roi']:+.1f})")
    txt = "\n".join(lines)
    print(txt)
    (OUT / "final_fraction_report.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
