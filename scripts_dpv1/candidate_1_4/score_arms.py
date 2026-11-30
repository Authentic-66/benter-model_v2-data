"""1.4 step 4 scoring: the registered pass mark on each arm's out-of-sample fold predictions.

  python score_arms.py arm <ARM>      -> scratch_wide/arms/<ARM>/scores.json (+ results/<ARM>/ copy)
  python score_arms.py compare        -> results/comparison.json + printed report

Everything is computed exactly as registered in PHASE_6D_ROADMAP 1.4 (2026-11-29, "How each
condition is computed"), on the 105,453 registered scored starts and their groups
(registered/scored_starts_2024_26.csv, hash checked), on the blended P(ITM) y_pred:
  1. overall ITM log loss (lower = better, point estimate);
  2. ITM log loss on the shipper list (point estimate);
  3. calibration on the shipper list: |mean predicted P(ITM) - actual ITM rate| (smaller =
     closer); 10-bin ECE alongside;
  4. "no worse on the rest" (data track + first time): B - A log loss NOT significantly > 0,
     race-clustered paired bootstrap, one-sided 95%: met if the 5th percentile of the
     bootstrapped B - A difference is <= 0. Each subgroup reported.
Race-clustered intervals: 2,000 bootstrap resamples of races, seed 20261129.
Overlay (reported only, not deciding): pre-registered rules A ($2 show, model P(ITM) > 25%
and market P(ITM) < 20%) and B ($2 win, model P(win) >= 1.2 x market and >= 10%) from
tracking/overlay_test/analyse.py, on each arm's fundamental P(ITM) normalised per race
(p_fund -> normalise_itm -> invert_harville), final tote odds and chart payouts from the
live DB (read-only), over the same scored races. No reranker (it is fitted to 1.3.2).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
ROOT = DPV1.parent
sys.path.insert(0, str(DPV1))
import logging; logging.disable(logging.WARNING)  # noqa: E401,E702
from dpv1_runtime import harville_itm, normalise_itm, invert_harville  # noqa: E402

LIVE = ROOT / "scripts" / "racing_full.db"
ARMS_DIR = Path("D:/Benter Model_v2 Data/scratch_wide/arms")
REG = HERE / "registered"
RES = HERE / "results"
REG_HASH = "3a6ca6ca738e64059242edbcc56a94fdb77d24dfb2a3bff8ab410633addcb82c"
NB, SEED = 2000, 20261129
NAN_EXPECTED = [99546, 99547, 99548, 99549, 99550, 99551, 99552, 99553, 354854]
EPS = 1e-15


def ll(y, p):
    p = np.clip(p, EPS, 1 - EPS)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def ece(y, p, bins=10):
    idx = np.minimum((p * bins).astype(int), bins - 1)
    tot = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            tot += m.sum() * abs(p[m].mean() - y[m].mean())
    return tot / len(y)


def load_scored():
    p = REG / "scored_starts_2024_26.csv"
    if hashlib.sha256(p.read_bytes()).hexdigest() != REG_HASH:
        raise SystemExit("registered scored-start file hash does not match the roadmap")
    return pd.read_csv(p, usecols=["entry_id", "group"])


def arm_frame(arm, scored):
    fp = pd.read_csv(ARMS_DIR / arm / "fold_preds.csv")
    df = scored.merge(fp, on="entry_id", how="left", validate="one_to_one")
    if df["race_id"].isna().any():
        raise SystemExit(f"{arm}: {int(df.race_id.isna().sum())} scored starts without a fold row")
    # The registered pipeline leaves y_pred undefined where the race's market P(ITM) is undefined
    # (a runner with no tote odds): GP 2025-03-30, race id 12588, 9 starts; live 1.3.2's own fold
    # predictions have the same 9. Dropped identically from every arm (checked in compare).
    nan = df["y_pred"].isna()
    if sorted(df.loc[nan, "entry_id"]) != NAN_EXPECTED:
        raise SystemExit(f"{arm}: undefined y_pred on unexpected starts: {sorted(df.loc[nan, 'entry_id'])[:20]}")
    return df[~nan].reset_index(drop=True)


GROUPS = {"overall": None, "shipper": ["no_data_shipper"], "rest": ["data_track", "first_time"],
          "data_track": ["data_track"], "first_time": ["first_time"]}


def group_metrics(df):
    out = {}
    for g, keep in GROUPS.items():
        d = df if keep is None else df[df["group"].isin(keep)]
        y, p = d["y_true"].to_numpy(float), d["y_pred"].to_numpy(float)
        out[g] = dict(n=len(d), races=int(d.race_id.nunique()), log_loss=float(ll(y, p).mean()),
                      mean_pred=float(p.mean()), actual=float(y.mean()), calib_gap=float(abs(p.mean() - y.mean())),
                      ece10=float(ece(y, p)), log_loss_fund=float(ll(y, d["p_fund"].to_numpy(float)).mean()))
    # #1 ITM (top y_pred per race), reported only
    top = df.loc[df.groupby("race_id")["y_pred"].idxmax()]
    out["top1_itm"] = float(top["y_true"].mean())
    return out


# ---- overlay rules, logic copied from tracking/overlay_test/analyse.py (market, stats, rules A/B) ----
def overlay(df, rng):
    c = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True)
    ids = ",".join(map(str, df.entry_id))
    pay = pd.read_sql_query(f"""SELECT id AS entry_id, official_finish_pos AS off, final_odds AS odds, non_betting,
        win_payout AS win_pay, show_payout AS show_pay FROM entries WHERE id IN ({ids})""", c)
    d = df[["entry_id", "race_id", "track", "group", "p_fund"]].merge(pay, on="entry_id")
    out = []
    for rid, g in d.groupby("race_id", sort=False):
        g = g.copy()
        pn = normalise_itm(g.p_fund.to_numpy(float)); pw, _ = invert_harville(pn)
        g["p_itm"] = pn; g["p_win"] = pw
        ok = (g.non_betting.fillna(0) == 0) & g.odds.notna() & (g.odds > 0)
        raw = np.where(ok, 1.0 / (g.odds.fillna(0) + 1.0), 0.0)
        if ok.sum() == 0:
            continue
        w = raw / raw[ok.to_numpy()].sum()
        g["m_win"] = np.where(ok, w, np.nan)
        mi = np.full(len(g), np.nan); mi[ok.to_numpy()] = harville_itm(w[ok.to_numpy()]); g["m_itm"] = mi
        g["bettable"] = ok
        itm = g[g.off.notna() & (g.off <= 3)]
        g["show_ok"] = bool(len(itm)) and itm.show_pay.notna().all()
        win = g[g.off == 1]
        g["win_ok"] = bool(len(win)) and win.win_pay.notna().all()
        out.append(g)
    d = pd.concat(out)
    S = d[d.bettable & d.show_ok]; W = d[d.bettable & d.win_ok]
    A = S[(S.p_itm > 0.25) & (S.m_itm < 0.20)]
    B = W[(W.p_win >= 1.2 * W.m_win) & (W.p_win >= 0.10)]

    def stats(b, col):
        n = len(b)
        if n == 0:
            return dict(bets=0)
        ret = b[col].fillna(0).to_numpy()
        u, inv = np.unique(b.race_id.to_numpy(), return_inverse=True)
        rs = np.bincount(inv, weights=ret); rn = np.bincount(inv)
        roi = [rs[k].sum() / (2.0 * rn[k].sum()) - 1 for k in (rng.integers(0, len(u), len(u)) for _ in range(NB))]
        lo, hi = np.percentile(roi, [5, 95])
        return dict(bets=n, races=len(u), hits=int((ret > 0).sum()), roi=float(ret.sum() / (2.0 * n) - 1),
                    lo=float(lo), hi=float(hi))
    res = {"show_universe_races": int(S.race_id.nunique()), "win_universe_races": int(W.race_id.nunique())}
    for name, bets, col, base in (("A_show", A, "show_pay", S), ("B_win", B, "win_pay", W)):
        res[name] = stats(bets, col)
        res[name + "_every_horse"] = stats(base, col)
        res[name + "_shipper"] = stats(bets[bets.group == "no_data_shipper"], col)
    return res


def cmd_arm(arm):
    scored = load_scored()
    df = arm_frame(arm, scored)
    res = {"arm": arm, "metrics": group_metrics(df), "overlay": overlay(df, np.random.default_rng(SEED))}
    p = ARMS_DIR / arm / "scores.json"
    p.write_text(json.dumps(res, indent=1))
    d = RES / arm; d.mkdir(parents=True, exist_ok=True)
    for f in ("db.done", "features.done", "train.done", "scores.json"):
        shutil.copy2(ARMS_DIR / arm / f, d / f)
    m = res["metrics"]
    print(f"{arm}: overall ll {m['overall']['log_loss']:.5f} | shipper ll {m['shipper']['log_loss']:.5f} gap "
          f"{m['shipper']['calib_gap']:.4f} | rest ll {m['rest']['log_loss']:.5f} | top1 ITM {m['top1_itm']:.4f}")


def paired(a, b, group, rng):
    """b - a log loss on the group's starts, with race-clustered bootstrap."""
    keep = GROUPS[group]
    m = a.merge(b[["entry_id", "y_pred"]], on="entry_id", suffixes=("_a", "_b"))
    if keep is not None:
        m = m[m["group"].isin(keep)]
    y = m.y_true.to_numpy(float)
    dlt = ll(y, m.y_pred_b.to_numpy(float)) - ll(y, m.y_pred_a.to_numpy(float))
    u, inv = np.unique(m.race_id.to_numpy(), return_inverse=True)
    rs = np.bincount(inv, weights=dlt); rn = np.bincount(inv)
    bs = np.array([rs[k].sum() / rn[k].sum() for k in (rng.integers(0, len(u), len(u)) for _ in range(NB))])
    return dict(n=len(m), races=len(u), diff=float(dlt.mean()), lo95=float(np.percentile(bs, 2.5)),
                hi95=float(np.percentile(bs, 97.5)), lo_one_sided_5=float(np.percentile(bs, 5)),
                share_boot_b_not_worse=float((bs <= 0).mean()))


def cmd_compare():
    scored = load_scored()
    arms = {a: arm_frame(a, scored) for a in "ABCD" if (ARMS_DIR / a / "fold_preds.csv").exists()}
    S = {a: json.loads((ARMS_DIR / a / "scores.json").read_text()) for a in arms}
    out = {}
    for x, y in (("B", "A"), ("C", "B"), ("D", "A"), ("B", "D"), ("C", "A")):
        if x not in arms or y not in arms:
            continue
        rng = np.random.default_rng(SEED)
        out[f"{x}_vs_{y}"] = {g: paired(arms[y], arms[x], g, rng) for g in GROUPS}
        out[f"{x}_vs_{y}"]["calib_gap_shipper"] = {y: S[y]["metrics"]["shipper"]["calib_gap"],
                                                   x: S[x]["metrics"]["shipper"]["calib_gap"]}
    if "B_vs_A" in out:
        c = out["B_vs_A"]
        cond = {"1_overall_ll_lower": c["overall"]["diff"] < 0,
                "2_shipper_ll_lower": c["shipper"]["diff"] < 0,
                "3_shipper_calibration_closer": S["B"]["metrics"]["shipper"]["calib_gap"] < S["A"]["metrics"]["shipper"]["calib_gap"],
                "4_rest_not_significantly_worse": c["rest"]["lo_one_sided_5"] <= 0}
        out["PASS_MARK_B_vs_A"] = {**cond, "RESULT": "PASS" if all(cond.values()) else "FAIL"}
    RES.mkdir(exist_ok=True)
    (RES / "comparison.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print("==", k)
        for g, r in v.items():
            print("  ", g, r)


if __name__ == "__main__":
    if sys.argv[1] == "arm":
        cmd_arm(sys.argv[2].upper())
    else:
        cmd_compare()
