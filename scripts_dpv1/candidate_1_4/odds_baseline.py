"""1.4 step 5, INFORMATION ONLY (Doug 2026-11-30): how much does the model add beyond the market?

Not part of any pass mark. Scratch only; arm A's DB and frame, read-only.

1. ODDS-ONLY baseline, through 1.3.2's own fold code and settings: train_dpv1.run_fold with the
   market block as the only "fundamental" inputs (prepare_training_dpv1.DPV1_MARKET_FEATURES that
   are in the frame: final_odds, log_final_odds, implied_probability, is_favorite,
   market_probability_normalized, odds_rank_in_field, odds_ratio_to_favorite), half-life 913.125 d,
   l2 0.001, max_iter 400, the same 2023+ training rows (the live DB's own ids), folds validating
   2024, 2025, 2026, and the same Benter blend with the Harville market as 1.3.2 (so y_pred is
   built from the tote odds alone). Scored on the registered set exactly like the arms.
   Two plainer market numbers are reported alongside, from arm A's fold predictions:
   raw Harville P(ITM) from the final odds (p_market), and Harville Platt-calibrated on the TRAIN
   fold only (p_market_cal).
2. Arm A's most heavily weighted features: arm A's fundamental model refitted on its 2026 fold's
   training rows (2023-2025, as in that fold), coefficients on the standardised inputs (the
   Preprocessor standardises numerics; categoricals are one-hot; __missing indicators included),
   sorted by |coefficient|. Also the blend weights (alpha on the model, beta on the market) per fold
   from arm A's train.done.

  PYTHONHASHSEED=0 python odds_baseline.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_arms as R  # noqa: E402  (sets sys.path for train_dpv1 / prepare_training_dpv1)
import score_arms as S  # noqa: E402

OUT = R.ARMS_DIR / "ODDS"
RES = HERE / "results" / "odds_baseline"


def frame_A():
    from prepare_training_dpv1 import load_full_frame, add_interaction_features
    df = add_interaction_features(load_full_frame(R.ARMS_DIR / "A" / "arm.db", date_min=R.TRAIN_FROM,
                                                  tracks=R.MODEL_TRACKS))
    return df[df["entry_id"].isin(R.live_frame_ids())].reset_index(drop=True)


def main():
    import train_dpv1 as T
    from prepare_training_dpv1 import DPV1_MARKET_FEATURES, YearFoldSplitter, make_preprocessor
    sys.path.insert(0, str(R.ROOT / "scripts_v2a"))
    from fundamental_model_v2a import FundamentalModelITM
    OUT.mkdir(parents=True, exist_ok=True); RES.mkdir(parents=True, exist_ok=True)
    df = frame_A()
    mkt = [c for c in DPV1_MARKET_FEATURES if c in df.columns]
    fund_cols = json.loads((R.REG / "fund_cols_1_3_2.json").read_text())
    folds = list(YearFoldSplitter(val_years=R.VAL_YEARS).split(df))

    # 1. odds-only through 1.3.2's fold code
    fp = OUT / "fold_preds.csv"
    if not fp.exists():
        frames, infos = [], []
        for name, tr, vl in folds:
            preds, info = T.run_fold(df.iloc[tr], df.iloc[vl], mkt, R.HALF_LIFE_DAYS, R.L2, max_iter=R.MAX_ITER)
            preds["fold"] = name; frames.append(preds)
            infos.append({"fold": name, **{k: float(v) for k, v in info.items()}})
        p = pd.concat(frames, ignore_index=True)
        if set(p.entry_id) != set(S.load_scored().entry_id):
            raise SystemExit("odds-only validation rows != registered scored starts")
        p.to_csv(fp, index=False)
        (OUT / "folds.json").write_text(json.dumps({"market_cols": mkt, "folds": infos}, indent=1))
    scored = S.load_scored()
    odds = S.arm_frame("ODDS", scored)
    a = S.arm_frame("A", scored)
    res = {"market_cols": mkt, "odds_only_pipeline": S.group_metrics(odds)}
    for col, nm in (("p_market", "raw_harville"), ("p_market_cal", "harville_platt_train")):
        x = a.copy(); x["y_pred"] = x[col]; x = x[x.y_pred.notna()]
        res[nm] = S.group_metrics(x)
    res["arm_A"] = S.group_metrics(a)
    b = R.ARMS_DIR / "B" / "fold_preds.csv"
    if b.exists():
        res["arm_B_full_bundle"] = S.group_metrics(S.arm_frame("B", scored))
    rng = np.random.default_rng(S.SEED)
    res["A_minus_odds_only"] = {g: S.paired(odds, a, g, rng) for g in ("overall", "shipper", "rest")}

    # 2. arm A's weights, 2026 fold's training rows
    name, tr, vl = folds[-1]
    trd = df.iloc[tr]
    pre = make_preprocessor().fit(trd, fund_cols)
    X = pre.transform(trd)
    w = T.time_decay_weights(trd["race_date"], trd["race_date"].max(), R.HALF_LIFE_DAYS)
    m = FundamentalModelITM(l2=R.L2, max_iter=R.MAX_ITER).fit(X, trd["y_true"].to_numpy(), sample_weight=w,
                                                               feature_names=pre.output_names)
    coef = pd.DataFrame({"feature": m.feature_names_, "coef": m.coef_})
    coef["abs"] = coef.coef.abs()
    coef = coef.sort_values("abs", ascending=False).drop(columns="abs")
    coef.to_csv(RES / "armA_coefficients_fold2026.csv", index=False)
    res["armA_weights_fold"] = name
    res["armA_top25"] = coef.head(25).to_dict("records")
    res["armA_blend_per_fold"] = [{k: f[k] for k in ("fold", "alpha", "beta", "gamma")}
                                  for f in json.loads((R.ARMS_DIR / "A" / "train.done").read_text())["folds"]]
    (RES / "odds_baseline.json").write_text(json.dumps(res, indent=1, default=float))
    for k in ("odds_only_pipeline", "raw_harville", "harville_platt_train", "arm_A", "arm_B_full_bundle"):
        if k in res:
            g = res[k]
            print(f"{k:24s} overall {g['overall']['log_loss']:.5f} | shipper {g['shipper']['log_loss']:.5f} "
                  f"| rest {g['rest']['log_loss']:.5f} | n {g['overall']['n']}")
    print("A - odds-only:", {g: round(v["diff"], 5) for g, v in res["A_minus_odds_only"].items()})
    print(coef.head(25).to_string(index=False))
    print("blend per fold (A):", res["armA_blend_per_fold"])


if __name__ == "__main__":
    main()
