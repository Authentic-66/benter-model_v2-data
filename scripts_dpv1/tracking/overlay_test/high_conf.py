"""High-confidence place/show check on the overlay-test out-of-sample races (read-only, 2026-11-22).

Rule (as live, no tuning): the model's post-scratch #1 (highest reranked fundamental P(ITM)
among the charted starters) with P(ITM) > 0.60; $2 place and $2 show on it.

Input: rerun_rows.csv from the 11/20 overlay test (rerun.py on the scratch copy, start-of-day
jockey/trainer fix). Cross-check: the logged pre-race DED predictions on 1.3.2.
Usage: python -I high_conf.py <scratch dir holding rerun_rows.csv>
"""
import csv, json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"D:\Benter Model_v2 Data\benter-model_v2-data")
HERE = Path(sys.argv[1])
RNG = np.random.default_rng(20261122); NB = 5000
THR = 0.60
TRACKS = ["DED", "CT", "GP", "MNR", "EVD", "LAD", "FG"]

# ---- Test 1 horses (high_conf_top1.csv) ----
t1 = pd.read_csv(ROOT / "scripts_dpv1/tracking/high_conf_top1.csv", dtype={"pgm": str})
T1_RACE = {(r.track, r.race_date, int(r.race_num)) for r in t1.itertuples()}
T1_RACE_PGM = {(r.track, r.race_date, int(r.race_num), str(r.pgm)) for r in t1.itertuples()}
T1_NAMES = {str(h).strip().lower() for h in t1.horse}


def pick_top1(df, pcol):
    out = []
    for rid, g in df.groupby("race_id", sort=False):
        itm = g[g.off.notna() & (g.off <= 3)]
        plc = g[g.off.notna() & (g.off <= 2)]
        top = g.loc[g[pcol].idxmax()].copy()
        top["n_tied_top"] = int((g[pcol] == g[pcol].max()).sum())
        top["show_ok"] = bool(len(itm)) and itm.show_pay.notna().all()
        top["place_ok"] = bool(len(plc)) and plc.place_pay.notna().all()
        out.append(top)
    t = pd.DataFrame(out)
    t["bettable"] = (t.non_betting == 0) & t.odds.notna() & (t.odds > 0)
    key = list(zip(t.track, t.race_date, t.race_num.astype(int)))
    t["t1_same_race"] = [k in T1_RACE for k in key]
    t["t1_same_horse_race"] = [(k + (str(p),)) in T1_RACE_PGM for k, p in zip(key, t.pgm.astype(str))]
    t["t1_name"] = t.horse.fillna("").str.strip().str.lower().isin(T1_NAMES)
    return t


def stats(b, pay):
    n = len(b)
    if n == 0:
        return dict(bets=0)
    ret = b[pay].fillna(0).to_numpy(); hit = ret > 0
    roi = ret.sum() / (2 * n) - 1
    # one bet per race, so the race bootstrap is a bet bootstrap
    bs = [ret[k].sum() / (2 * n) - 1 for k in (RNG.integers(0, n, n) for _ in range(NB))]
    lo, hi = np.percentile(bs, [5, 95])
    mean_pay = ret[hit].mean() if hit.any() else np.nan
    return dict(bets=n, hits=int(hit.sum()), hit_rate=hit.mean(), staked=2.0 * n, returned=round(ret.sum(), 2),
                roi=roi, lo=lo, hi=hi, mean_pay=mean_pay, breakeven=2.0 / mean_pay if hit.any() else np.nan,
                med_odds=float(b.odds.median()), mean_p=float(b.p_itm.mean()))


def table(q, label):
    res = {}
    for pay, okc in (("place_pay", "place_ok"), ("show_pay", "show_ok")):
        u = q[q.bettable & q[okc]]
        res[pay] = {"all": stats(u, pay)}
        for tr in TRACKS:
            res[pay][tr] = stats(u[u.track == tr], pay)
        res[pay]["excl_t1"] = stats(u[~u.t1_same_race], pay)
        res[pay]["only_t1"] = stats(u[u.t1_same_race], pay)
        res[pay]["excl_t1_names"] = stats(u[~u.t1_same_race & ~u.t1_name], pay)
        res[pay]["post_1017"] = stats(u[u.race_date > "2026-10-17"], pay)
        res[pay]["pre_1017"] = stats(u[u.race_date <= "2026-10-17"], pay)
        res[pay]["refunded"] = int((q.bettable & ~q[okc]).sum())
    res["non_bettable"] = int((~q.bettable).sum())
    return res


rr = pd.read_csv(HERE / "rerun_rows.csv", dtype={"pgm": str})
top = pick_top1(rr, "p_itm")
Q = top[top.p_itm > THR].copy()
R = {"rerun": table(Q, "rerun"), "rerun_races": int(top.race_id.nunique()), "rerun_qualifiers": len(Q),
     "rerun_ties_at_top": int((Q.n_tied_top > 1).sum()),
     "t1_overlap": dict(same_race=int(Q.t1_same_race.sum()), same_horse_same_race=int(Q.t1_same_horse_race.sum()),
                        name_only_other_race=int((Q.t1_name & ~Q.t1_same_race).sum()))}
Q.to_csv(HERE / "high_conf_rerun_qualifiers.csv", index=False)

# ---- Test 1 races: was the rerun #1 the same horse, did it qualify? ----
ded_top = top[top.track == "DED"]
t1rows = []
for r in t1.itertuples():
    m = ded_top[(ded_top.race_date == r.race_date) & (ded_top.race_num == int(r.race_num))]
    if len(m):
        m = m.iloc[0]
        t1rows.append(dict(date=r.race_date, race=int(r.race_num), t1_horse=r.horse, t1_p=r.p_itm,
                           rerun_top=m.horse, rerun_p=round(float(m.p_itm), 4), same=str(m.pgm) == str(r.pgm)))
    else:
        t1rows.append(dict(date=r.race_date, race=int(r.race_num), t1_horse=r.horse, t1_p=r.p_itm, rerun_top=None))
R["t1_vs_rerun"] = t1rows

# ---- cross-check: logged pre-race DED predictions on 1.3.2 (record run = latest per race) ----
best = {}
for l in open(ROOT / "scripts_dpv1/logs/predictions.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["track"] != "DED" or not r["model_version"].startswith("dpv1.3.2"):
        continue
    k = (r["race_date"], r["race_num"])
    if k not in best or r["generated_at"] > best[k][0]:
        best[k] = (r["generated_at"], {})
    if r["generated_at"] == best[k][0]:
        best[k][1][str(r["pgm"])] = r["p_itm"]
ded = rr[rr.track == "DED"].copy()
ded["key"] = list(zip(ded.race_date, ded.race_num))
ded = ded[ded.key.isin(best)].copy()
ded["p_itm"] = [best[k][1].get(p, np.nan) for k, p in zip(ded.key, ded.pgm.astype(str))]
ded = ded[ded.p_itm.notna()]  # post-scratch = charted starters with a logged value
ltop = pick_top1(ded.drop(columns="key"), "p_itm")
LQ = ltop[ltop.p_itm > THR].copy()
R["logged_ded"] = table(LQ, "logged"); R["logged_ded_races"] = int(ltop.race_id.nunique()); R["logged_qualifiers"] = len(LQ)
LQ.to_csv(HERE / "high_conf_logged_qualifiers.csv", index=False)
json.dump(R, open(HERE / "high_conf_results.json", "w"), indent=1, default=float)


def pr(res, name):
    print("=====", name)
    for pay in ("place_pay", "show_pay"):
        print("--", pay, "refunded", res[pay]["refunded"])
        for k, v in res[pay].items():
            if k == "refunded":
                continue
            if v.get("bets"):
                print(f"  {k:14s} n {v['bets']:4d} hits {v['hits']:4d} ({v['hit_rate']:.1%}) BE {v['breakeven']:.1%} "
                      f"${v['staked']:.0f}->${v['returned']:.2f} ROI {v['roi']:+.1%} [{v['lo']:+.1%},{v['hi']:+.1%}] "
                      f"medodds {v['med_odds']:.1f} meanP {v['mean_p']:.3f}")
            else:
                print(f"  {k:14s} none")
    print("  non-bettable #1s:", res["non_bettable"])


pr(R["rerun"], f"rerun: {R['rerun_qualifiers']} qualifiers of {R['rerun_races']} races")
print("overlap", R["t1_overlap"], "ties", R["rerun_ties_at_top"])
pr(R["logged_ded"], f"logged DED: {R['logged_qualifiers']} of {R['logged_ded_races']}")
for r in t1rows:
    print(r)
