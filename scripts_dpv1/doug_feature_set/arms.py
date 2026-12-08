"""Doug feature-set test (registered 2026-12-08, PHASE_6D_ROADMAP "Doug feature-set test"):
train arms A, B, C, D and score them. SCRATCH ONLY (refuses the live DB and shadow.db; the live
model, runbook and pipeline are not touched; train_dpv1 / prepare_training_dpv1 imported unchanged).

  PYTHONHASHSEED=0 python arms.py train <ARM> --db FS
  python arms.py score --db FS               -> out/scores.json + printed table

Train (per arm): frame = fs.db entry_features_dpv1 (5 model tracks, 2022+) + doug_extras,
restricted to the live DB's own rows (entry ids from the live copy, not charts added to the
shadow). Fundamental model = train_dpv1's FundamentalModelITM + make_preprocessor + time-decay
weights, 1.3.2's fixed settings (half-life 913.125 d, l2 0.001, max_iter 400).
  blend-only fold: train 2022, predict 2023 (used only to fit 2024's blend)
  fold 2024: train 2023;      fold 2025: train 2023-24;      fold 2026: train 2023-25
Blend (BenterBlendITM, 3 parameters) for year Y is fitted on year Y-1's out-of-sample predictions
(the 1.5 rule), never on Y. Checkpoint per arm: out/<ARM>/fold_preds.csv + train.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
ROOT = DPV1.parent
for p in (DPV1, ROOT / "scripts", ROOT / "scripts_v2a"):
    sys.path.insert(0, str(p))
import logging; logging.disable(logging.WARNING)  # noqa: E401,E702

LIVE = (ROOT / "scripts" / "racing_full.db").resolve()
SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db").resolve()
LOAD_LOG = Path("D:/Benter Model_v2 Data/shadow/shadow_list.load_log.csv")
REG = DPV1 / "candidate_1_4" / "registered"
REG_HASH = "3a6ca6ca738e64059242edbcc56a94fdb77d24dfb2a3bff8ab410633addcb82c"
OUT = HERE / "out"
MODEL_TRACKS = ("CT", "DED", "ELP", "GP", "MNR")
HL, L2, MAX_ITER = 913.125, 0.001, 400
NB, SEED = 2000, 20261129
EPS = 1e-15

B_COLS = [
    "last_race_finish_pos", "last_race_won", "last_race_was_maiden", "career_starts", "race_type",
    "claiming_price", "class_change_from_last", "class_score_change_from_last", "speed_trajectory_3_races",
    "track_distance_par_time_sec", "gate_break_avg_last_3", "days_since_last_race", "second_race_back_pattern",
    "distance_furlongs", "distance_change_from_last_race", "distance_change_bucket", "track_condition",
    "condition_change_from_last_race", "track_code", "starts_at_track", "wins_at_track", "is_shipping_today",
    "blinkers_change_flag", "is_first_time_blinkers", "is_first_time_lasix", "lasix_off",
    "last_race_speed_figure", "best_fig_last3",
    "avg_class_recent", "low_finish_variance", "class_drop_signed", "class_direction", "class_context_missing",
    "rail_feet",
]
D_EXTRA = ["jockey_365d_winrate_shrunk", "trainer_365d_winrate_shrunk"]


def guard(db):
    p = Path(db).resolve()
    if p in (LIVE, SHADOW):
        raise SystemExit(f"REFUSED: {p} is the live DB or shadow.db")
    return p


def arm_cols(arm):
    from prepare_training_dpv1 import DPV1_MARKET_FEATURES
    if arm == "A":
        return json.loads((REG / "fund_cols_1_3_2.json").read_text())
    if arm == "B":
        return list(B_COLS)
    if arm == "C":
        return list(DPV1_MARKET_FEATURES)
    if arm == "D":
        return B_COLS + D_EXTRA
    raise SystemExit(arm)


def live_max_id(conn):
    """Highest entry id that came from the live copy: every entry above it belongs to a race day
    the shadow build loaded (checked)."""
    days = set()
    with open(LOAD_LOG, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["status"] == "loaded":
                days.add((r["track"], r["date"]))
    e = pd.read_sql_query("""SELECT e.id, t.code track, rd.race_date FROM entries e JOIN races r ON r.id=e.race_id
                             JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id""", conn)
    added = e[[(a, b) in days for a, b in zip(e.track, e.race_date)]]
    m = int(added.id.min()) - 1
    # Nightly shadow_card.py chart loads after the shadow build (DED 12/04 and 12/05): also not
    # live-copy rows; 2026 race days, so never training rows, and not in the registered scored set.
    nightly = e[(e.track == "DED") & e.race_date.isin(["2026-12-04", "2026-12-05"])]
    if not set(e.id[e.id > m]) <= set(added.id) | set(nightly.id):
        raise SystemExit("entries above the live-copy boundary that the shadow build did not load")
    return m


def load_frame(db):
    from prepare_training_dpv1 import load_full_frame, add_interaction_features
    df = add_interaction_features(load_full_frame(db, date_min="2022-01-01", tracks=MODEL_TRACKS))
    c = sqlite3.connect(f"file:{Path(db).as_posix()}?mode=ro", uri=True)
    ext = pd.read_sql_query("SELECT * FROM doug_extras", c)
    lm = live_max_id(c)
    win = pd.read_sql_query("SELECT id entry_id, win_payout FROM entries", c)
    c.close()
    df = df.merge(ext, on="entry_id", how="left", validate="one_to_one")
    df = df[df.entry_id <= lm].reset_index(drop=True)
    return df, lm, win


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def scored_set():
    p = REG / "scored_starts_2024_26.csv"
    if sha(p) != REG_HASH:
        raise SystemExit("registered scored-start file hash does not match the roadmap")
    return pd.read_csv(p, usecols=["entry_id", "group"])


def fit_fund(tr, cols):
    import train_dpv1 as T
    from prepare_training_dpv1 import make_preprocessor
    from fundamental_model_v2a import FundamentalModelITM
    pre = make_preprocessor().fit(tr, cols)
    w = T.time_decay_weights(tr["race_date"], tr["race_date"].max(), HL)
    m = FundamentalModelITM(l2=L2, max_iter=MAX_ITER).fit(pre.transform(tr), tr["y_true"].to_numpy(),
                                                         sample_weight=w, feature_names=pre.output_names)
    return pre, m


def cmd_train(a):
    import train_dpv1 as T
    from blend_model_v2a import BenterBlendITM
    arm = a.arm.upper(); db = guard(a.db)
    d = OUT / arm; d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    df, lm, _ = load_frame(db)
    cols = arm_cols(arm)
    if arm == "C":   # market block columns present in the frame, as odds_baseline.py (1.4)
        cols = [c for c in cols if c in df.columns]
    from prepare_training_dpv1 import split_feature_columns
    avail = set(split_feature_columns(df.columns)[0]) | set(split_feature_columns(df.columns)[1]) | {"best_fig_last3", "rail_feet"}
    miss = [c for c in cols if c not in avail]
    if miss:
        raise SystemExit(f"[{arm}] features absent from the frame: {miss}")
    yr = df["race_date"].dt.year
    sc = scored_set()
    preds, info = {}, []
    for y, train_years in ((2023, (2022,)), (2024, (2023,)), (2025, (2023, 2024)), (2026, (2023, 2024, 2025))):
        tr = df[yr.isin(train_years)]; vl = df[yr == y].copy()
        pre, m = fit_fund(tr, cols)
        vl["p_fund"] = m.predict_probabilities(pre.transform(vl))
        vl["p_market"] = T.market_p_itm(vl)
        preds[y] = vl
        rec = {"year": y, "train_years": list(train_years), "n_train": len(tr), "n_val": len(vl),
               "n_inputs": len(pre.output_names), "fund_loss": float(m.final_loss_)}
        if y >= 2024:
            prev = preds[y - 1]
            bl = BenterBlendITM().fit(prev["p_fund"].to_numpy(), prev["p_market"].to_numpy(), prev["y_true"].to_numpy())
            vl["y_pred"] = bl.predict(vl["p_fund"].to_numpy(), vl["p_market"].to_numpy())
            rec.update(blend_fitted_on=y - 1, alpha=bl.alpha_, beta=bl.beta_, gamma=bl.gamma_)
        if y == 2026:
            coef = pd.DataFrame({"input": m.feature_names_, "coef": m.coef_})
            coef["abs"] = coef.coef.abs()
            coef.sort_values("abs", ascending=False).drop(columns="abs").to_csv(d / "coef_fold2026.csv", index=False)
        info.append(rec)
        print(f"[{arm}] {y}: train {len(tr)} val {len(vl)} " + (f"alpha {rec.get('alpha', float('nan')):.3f} beta {rec.get('beta', float('nan')):.3f}" if y >= 2024 else "(blend-only fold)"), flush=True)
    fp = pd.concat([preds[y] for y in (2024, 2025, 2026)])
    fp = fp[["entry_id", "race_id", "track", "race_date", "y_true", "finish_pos", "final_odds", "p_fund", "p_market", "y_pred"]]
    missing = set(sc.entry_id) - set(fp.entry_id)
    if missing:
        raise SystemExit(f"[{arm}] {len(missing)} registered scored starts not predicted")
    fp = fp[fp.entry_id.isin(set(sc.entry_id))]
    fp.to_csv(d / "fold_preds.csv", index=False)
    (d / "train.json").write_text(json.dumps({"arm": arm, "n_cols": len(cols), "cols": cols, "live_max_entry_id": lm,
                                              "folds": info, "n_scored": len(fp), "fold_preds_sha256": sha(d / "fold_preds.csv"),
                                              "seconds": round(time.time() - t0)}, indent=1))
    print(f"[{arm}] done: {len(fp)} scored rows, {round(time.time() - t0)} s")


def ll(y, p):
    p = np.clip(p, EPS, 1 - EPS)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def boot_mean(x, race, rng):
    u, inv = np.unique(race, return_inverse=True)
    rs = np.bincount(inv, weights=x); rn = np.bincount(inv)
    return np.array([rs[k].sum() / rn[k].sum() for k in (rng.integers(0, len(u), len(u)) for _ in range(NB))])


GROUPS = {"overall": None, "shipper": ["no_data_shipper"], "non_shipper": ["data_track", "first_time"]}


def cmd_score(a):
    db = guard(a.db)
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    win = pd.read_sql_query("SELECT id entry_id, win_payout FROM entries", c).set_index("entry_id")["win_payout"]
    sc = scored_set()
    arms = {}
    for arm in "ABCD":
        f = OUT / arm / "fold_preds.csv"
        if f.exists():
            x = sc.merge(pd.read_csv(f), on="entry_id", how="left", validate="one_to_one")
            arms[arm] = x
    nan_sets = {k: tuple(sorted(v.entry_id[v.y_pred.isna() | v.p_fund.isna()])) for k, v in arms.items()}
    drop = set().union(*nan_sets.values())
    res = {"dropped_undefined": {k: list(v) for k, v in nan_sets.items()}}
    for k in arms:
        arms[k] = arms[k][~arms[k].entry_id.isin(drop)].sort_values("entry_id").reset_index(drop=True)
        arms[k]["win_pay"] = arms[k].entry_id.map(win).fillna(0.0)
    for k, x in arms.items():
        m = {}
        for g, keep in GROUPS.items():
            s = x if keep is None else x[x.group.isin(keep)]
            y = s.y_true.to_numpy(float)
            m[g] = {"n": len(s), "ll_own": float(ll(y, s.p_fund.to_numpy()).mean()),
                    "ll_blend": float(ll(y, s.y_pred.to_numpy()).mean())}
        for col, nm in (("y_pred", "blend"), ("p_fund", "own")):
            top = x.loc[x.groupby("race_id")[col].idxmax()]
            m[f"top_{nm}"] = {"races": len(top), "win_pct": float((top.win_pay > 0).mean()),
                              "itm_pct": float(top.y_true.mean()),
                              "roi_win_2": float(top.win_pay.sum() / (2.0 * len(top)) - 1)}
        res[k] = m
    rng = np.random.default_rng(SEED)
    A = arms["A"]
    a_own = boot_mean(ll(A.y_true.to_numpy(float), A.p_fund.to_numpy()), A.race_id.to_numpy(), rng)
    res["A_own_ll_95"] = [float(np.percentile(a_own, 2.5)), float(np.percentile(a_own, 97.5))]
    pairs = {}
    for x, yv in (("B", "A"), ("D", "A"), ("D", "B"), ("A", "C"), ("B", "C"), ("D", "C")):
        if x not in arms or yv not in arms:
            continue
        for col in ("p_fund", "y_pred"):
            for g, keep in GROUPS.items():
                X, Y = arms[x], arms[yv]
                sel = np.ones(len(X), bool) if keep is None else X.group.isin(keep).to_numpy()
                yt = X.y_true.to_numpy(float)[sel]
                dl = ll(yt, X[col].to_numpy()[sel]) - ll(yt, Y[col].to_numpy()[sel])
                bs = boot_mean(dl, X.race_id.to_numpy()[sel], rng)
                pairs[f"{x}-{yv} {col} {g}"] = {"diff": float(dl.mean()), "lo95": float(np.percentile(bs, 2.5)),
                                                "hi95": float(np.percentile(bs, 97.5))}
    res["paired"] = pairs
    if "B" in arms and "C" in arms:
        c1 = res["B"]["overall"]["ll_own"] <= res["A_own_ll_95"][1]
        gain_b = res["C"]["overall"]["ll_blend"] - res["B"]["overall"]["ll_blend"]
        gain_a = res["C"]["overall"]["ll_blend"] - res["A"]["overall"]["ll_blend"]
        c2 = gain_b >= gain_a
        res["PASS_MARK_B"] = {"1_B_own_within_or_better_than_A_95": bool(c1), "B_own": res["B"]["overall"]["ll_own"],
                              "A_own_95_upper": res["A_own_ll_95"][1],
                              "2_gain_over_C_B_ge_A": bool(c2), "gain_B": gain_b, "gain_A": gain_a,
                              "RESULT": "PASS" if c1 and c2 else "FAIL"}
    OUT.mkdir(exist_ok=True)
    (OUT / "scores.json").write_text(json.dumps(res, indent=1))
    for k in arms:
        m = res[k]
        print(f"{k}: own {m['overall']['ll_own']:.5f} (ship {m['shipper']['ll_own']:.5f}, non {m['non_shipper']['ll_own']:.5f}) | "
              f"blend {m['overall']['ll_blend']:.5f} (ship {m['shipper']['ll_blend']:.5f}, non {m['non_shipper']['ll_blend']:.5f}) | "
              f"top(blend) W {m['top_blend']['win_pct']:.3f} ITM {m['top_blend']['itm_pct']:.3f} ROI {m['top_blend']['roi_win_2']:+.3f} | "
              f"top(own) W {m['top_own']['win_pct']:.3f} ITM {m['top_own']['itm_pct']:.3f} ROI {m['top_own']['roi_win_2']:+.3f}")
    print("A own 95%:", res["A_own_ll_95"]); print(json.dumps(res.get("PASS_MARK_B"), indent=1))
    for k, v in pairs.items():
        print(f"  {k:28s} {v['diff']:+.6f} [{v['lo95']:+.6f}, {v['hi95']:+.6f}]")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    t = s.add_parser("train"); t.add_argument("arm"); t.add_argument("--db", required=True)
    q = s.add_parser("score"); q.add_argument("--db", required=True)
    a = p.parse_args()
    {"train": cmd_train, "score": cmd_score}[a.cmd](a)
