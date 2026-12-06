"""Key race study backtest (PHASE_6D_ROADMAP "Key race study", registered 2026-12-06 before any result).

Read-only on the shadow DB. EXPLORE ONLY: every starter dated after 2024-12-31 is dropped before any outcome
is read. holdout = Rule 1 only (Doug's go 2026-12-06, roadmap 5b678a8): fit on explore, score 2025-01-01..2026-12-05.

    python scripts_dpv1/key_race/key_race_backtest.py explore [--out <json>]

Point in time: a starter's measure uses its key race (last start, dated before the race and matching the
chart's last-raced date) and the next starts of the horses ahead dated strictly before the starter's race.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import key_race_core as kc  # noqa: E402

EXPLORE = ("2022-01-01", "2024-12-31")
HOLDOUT = ("2025-01-01", "2026-12-05")
B_FROZEN = 0.354579  # explore value, frozen in the roadmap proposal
BANDS = [(0, 2, "<2-1"), (2, 5, "2-1 to <5-1"), (5, 10, "5-1 to <10-1"), (10, 1e9, "10-1 up")]


def measures(starts: pd.DataFrame, t_lo: str, t_hi: str) -> pd.DataFrame:
    """One row per start T with date in [t_lo, t_hi]: key race counts (registered definitions)."""
    lo, hi = (int(np.datetime64(x, "D").astype(np.int64)) for x in (t_lo, t_hi))
    K = starts[starts.nx_dn.notna() & (starts.nx_dn >= lo) & (starts.nx_dn <= hi) & (starts.nx_dn > starts.dn)]
    K = K[["rid", "eid", "fin_k", "nx_eid", "nx_dn", "tc", "cp", "purse", "d"]].rename(
        columns={"eid": "k_eid", "fin_k": "k_fin", "nx_eid": "t_eid", "nx_dn": "t_dn", "d": "k_d"})
    H = starts[["rid", "eid", "fin_k", "nx_dn", "nx_fin", "nx_tc", "nx_cp", "nx_purse", "nx_eid"]].rename(
        columns={"eid": "h_eid", "fin_k": "h_fin"})
    H = H[H.rid.isin(K.rid.unique())]
    lr_of = dict(zip(starts.eid, starts.lr))
    parts = []
    rids = np.sort(K.rid.unique())
    for chunk in np.array_split(rids, 12):
        k = K[K.rid.isin(chunk)]
        p = k.merge(H[H.rid.isin(chunk)], on="rid")
        p = p[p.h_fin < p.k_fin]
        ran = p.nx_dn.notna() & (p.nx_dn < p.t_dn)
        cmpv = kc.class_cmp(p.tc, p.cp, p.purse, p.nx_tc, p.nx_cp, p.nx_purse)
        sh = (cmpv >= 0) & ran.to_numpy()
        w = (p.nx_fin == 1).to_numpy() & ran.to_numpy()
        itm = (p.nx_fin <= 3).to_numpy() & ran.to_numpy()
        # diagnostic only (not in the registered measure): is the shadow's next start the horse's true next start?
        nx_ok = np.array([kc.last_raced_date(lr_of.get(e)) == kd if r else False
                          for e, kd, r in zip(p.nx_eid, p.k_d, ran)])
        q = pd.DataFrame({"t_eid": p.t_eid.to_numpy(), "ahead": 1, "ran": ran.to_numpy().astype(int),
                          "nw": w.astype(int), "nitm": itm.astype(int), "nw_sh": (w & sh).astype(int),
                          "nitm_sh": (itm & sh).astype(int), "cls_unknown": (ran.to_numpy() & np.isnan(cmpv)).astype(int),
                          "nx_true": nx_ok.astype(int)})
        parts.append(q.groupby("t_eid").sum())
    agg = pd.concat(parts)
    T = starts[(starts.d >= t_lo) & (starts.d <= t_hi) & (starts.breed == "Thoroughbred")].copy()
    kk = K.set_index("t_eid")[["k_d", "k_eid"]]
    T = T.join(kk, on="eid").join(agg, on="eid")
    T["lr_d"] = T.lr.map(kc.last_raced_date)
    T["on_file"] = T.k_d.notna() & (T.k_d == T.lr_d)
    for c in ("ahead", "ran", "nw", "nitm", "nw_sh", "nitm_sh", "cls_unknown", "nx_true"):
        T[c] = T[c].fillna(0).astype(int)
        T.loc[~T.on_file, c] = 0
    return T


def add_odds(T: pd.DataFrame) -> pd.DataFrame:
    T["field"] = T.groupby("rid").eid.transform("size")
    bet = (T.nb == 0) & (T.odds > 0)
    T["q"] = np.where(bet, 1 / (T.odds + 1), np.nan)
    T["p"] = T.q / T.groupby("rid").q.transform("sum")
    T["y_itm"] = (T.fin <= 3).astype(int)
    T["y_win"] = (T.fin == 1).astype(int)
    return T


def logit_fit(X, y, g, iters=50):
    """Logistic regression by Newton/IRLS; race-clustered sandwich covariance."""
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        eta = X @ beta
        mu = 1 / (1 + np.exp(-eta))
        W = mu * (1 - mu)
        H = X.T @ (X * W[:, None])
        step = np.linalg.solve(H, X.T @ (y - mu))
        beta += step
        if np.max(np.abs(step)) < 1e-9:
            break
    mu = np.clip(1 / (1 + np.exp(-(X @ beta))), 1e-12, 1 - 1e-12)
    Hinv = np.linalg.inv(X.T @ (X * (mu * (1 - mu))[:, None]))
    S = pd.DataFrame(X * (y - mu)[:, None]).groupby(g).sum().to_numpy()
    cov = Hinv @ (S.T @ S) @ Hinv
    return beta, np.sqrt(np.diag(cov))


def ll(X, y, beta):
    mu = np.clip(1 / (1 + np.exp(-(X @ beta))), 1e-12, 1 - 1e-12)
    return -(y * np.log(mu) + (1 - y) * np.log(1 - mu))


def design(D, quad=False, kr=True):
    lp = np.log(D.p / (1 - D.p))
    cols = [np.ones(len(D)), lp, np.log(D.field)]
    if quad:
        cols.append(lp ** 2)
    if kr:
        cols += [D.KRS.to_numpy(), D.KR_MISS.to_numpy()]
    return np.column_stack(cols)


def model_block(D, ycol):
    y = D[ycol].to_numpy().astype(float)
    g = D.rid.to_numpy()
    out = {}
    for quad in (False, True):
        tag = "odds+odds^2" if quad else "odds"
        Xb, Xt = design(D, quad, kr=False), design(D, quad, kr=True)
        bb, _ = logit_fit(Xb, y, g)
        bt, se = logit_fit(Xt, y, g)
        i = Xt.shape[1] - 2
        lb, lt = ll(Xb, y, bb), ll(Xt, y, bt)
        d = pd.Series(lb - lt).groupby(g).sum()  # per-race improvement (positive = KR model better)
        r = {"n": int(len(y)), "races": int(len(d)), "KRS_coef": round(float(bt[i]), 4),
             "KRS_ci95": [round(float(bt[i] - 1.96 * se[i]), 4), round(float(bt[i] + 1.96 * se[i]), 4)],
             "KR_MISS_coef": round(float(bt[i + 1]), 4),
             "KR_MISS_ci95": [round(float(bt[i + 1] - 1.96 * se[i + 1]), 4), round(float(bt[i + 1] + 1.96 * se[i + 1]), 4)],
             "ll_base": round(float(lb.mean()), 6), "ll_kr": round(float(lt.mean()), 6),
             "ll_gain_per_starter": round(float((lb - lt).mean()), 7)}
        # out-of-time inside explore: fit 2022-2023, score 2024
        tr, te = (D.d < "2024-01-01").to_numpy(), (D.d >= "2024-01-01").to_numpy()
        bb2, _ = logit_fit(Xb[tr], y[tr], g[tr])
        bt2, _ = logit_fit(Xt[tr], y[tr], g[tr])
        dd = pd.Series(ll(Xb[te], y[te], bb2) - ll(Xt[te], y[te], bt2)).groupby(g[te]).sum()
        n_te = int(te.sum())
        r["oot_2024"] = {"n": n_te, "ll_gain_per_starter": round(float(dd.sum() / n_te), 7),
                         "ci95": [round(float((dd.sum() - 1.96 * dd.std() * np.sqrt(len(dd))) / n_te), 7),
                                  round(float((dd.sum() + 1.96 * dd.std() * np.sqrt(len(dd))) / n_te), 7)],
                         "KRS_coef_2022_23": round(float(bt2[i]), 4)}
        out[tag] = r
    return out


def roi_table(D):
    rows = []
    M = D[(D.KR_MISS == 0)]
    for lo, hi, lab in BANDS:
        for grp, sel in (("strong", M.strong), ("measured, not strong", ~M.strong)):
            x = M[sel & (M.odds >= lo) & (M.odds < hi)]
            n = len(x)
            if n == 0:
                continue
            wr = x.wp.fillna(0).to_numpy() / 2
            pr = x.plp.fillna(0).to_numpy() / 2
            rows.append({"band": lab, "group": grp, "n": n, "wins": int((x.fin == 1).sum()),
                         "win_roi": round(float(wr.mean() - 1), 4), "win_roi_se": round(float(wr.std() / np.sqrt(n)), 4),
                         "place_hits": int((x.plp.fillna(0) > 0).sum()),
                         "place_roi": round(float(pr.mean() - 1), 4), "place_roi_se": round(float(pr.std() / np.sqrt(n)), 4)})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["explore", "holdout"])
    ap.add_argument("--shadow", default=str(kc.DEFAULT_SHADOW))
    ap.add_argument("--out", default=str(HERE / "explore_results.json"))
    a = ap.parse_args()
    if a.mode == "holdout":
        return holdout(a)
    db = kc.connect_ro(a.shadow)
    starts = kc.load_starts(db)
    print("starts loaded", len(starts), flush=True)
    T = measures(starts, *EXPLORE)
    del starts
    assert T.d.max() <= EXPLORE[1]
    T = add_odds(T)
    print("explore starters", len(T), flush=True)
    rate = (T.nitm_sh / T.ran)[T.ran >= 1]
    b = float(rate.mean())
    T["KR_MISS"] = ((~T.on_file) | (T.ahead == 0) | (T.ran == 0)).astype(int)
    T["KRS"] = np.where(T.KR_MISS == 1, 0.0, (T.nitm_sh + 2 * b) / (T.ran + 2) - b)
    T["strong"] = kc.is_strong(T.nw, T.ran, T.nitm_sh) & (T.KR_MISS == 0)
    res = {"split": EXPLORE, "b_frozen": round(b, 6)}
    first = T.lr.fillna("").str.strip().isin(["---", ""])
    res["coverage"] = {
        "starters": int(len(T)), "first_time": int(first.sum()),
        "key_race_on_file": int(T.on_file.sum()), "not_on_file_non_first": int((~T.on_file & ~first).sum()),
        "won_last": int((T.on_file & (T.ahead == 0)).sum()),
        "measured": int((T.KR_MISS == 0).sum()), "strong": int(T.strong.sum()),
        "horses_ahead": int(T.ahead.sum()), "ran_back": int(T.ran.sum()),
        "ran_back_true_next_start": int(T.nx_true.sum()), "ran_back_class_unknown": int(T.cls_unknown.sum())}
    for scope, D in (("DED", T[T.trk == "DED"]), ("all_tracks", T)):
        D = D[D.p.notna() & (D.p > 0) & (D.p < 1) & (D.field >= 2)]
        res[scope] = {"itm": model_block(D, "y_itm"), "win": model_block(D, "y_win"), "roi": roi_table(D),
                      "measured": int((D.KR_MISS == 0).sum()), "strong": int(D.strong.sum())}
        print(scope, "done", flush=True)
    Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


def prep(starts, win):
    T = add_odds(measures(starts, *win))
    T["KR_MISS"] = ((~T.on_file) | (T.ahead == 0) | (T.ran == 0)).astype(int)
    T["KRS"] = np.where(T.KR_MISS == 1, 0.0, (T.nitm_sh + 2 * B_FROZEN) / (T.ran + 2) - B_FROZEN)
    return T[T.p.notna() & (T.p > 0) & (T.p < 1) & (T.field >= 2)]


def holdout(a):
    """Rule 1 only (Doug's go 2026-12-06, roadmap 5b678a8). Rule 2 dropped."""
    db = kc.connect_ro(a.shadow)
    starts = kc.load_starts(db)
    E, Hd = prep(starts, EXPLORE), prep(starts, HOLDOUT)
    del starts
    print("explore", len(E), "holdout", len(Hd), flush=True)
    ye, yh = E.y_itm.to_numpy().astype(float), Hd.y_itm.to_numpy().astype(float)
    ge, gh = E.rid.to_numpy(), Hd.rid.to_numpy()
    bb, _ = logit_fit(design(E, kr=False), ye, ge)
    bt, se_e = logit_fit(design(E, kr=True), ye, ge)
    lb, lt = ll(design(Hd, kr=False), yh, bb), ll(design(Hd, kr=True), yh, bt)
    d = pd.Series(lb - lt).groupby(gh).sum()
    n = len(yh)
    gain = float(d.sum() / n)
    half = float(1.96 * d.std() * np.sqrt(len(d)) / n)
    br, ser = logit_fit(design(Hd, kr=True), yh, gh)
    i = 3
    res = {"rule": "Rule 1 only", "holdout": HOLDOUT, "b_frozen": B_FROZEN, "n_holdout": n, "races_holdout": int(len(d)),
           "measured_holdout": int((Hd.KR_MISS == 0).sum()),
           "explore_coefs_frozen": {"const_logitp_lnfield_KRS_KRMISS": [round(float(x), 5) for x in bt]},
           "explore_KRS_ci95": [round(float(bt[i] - 1.96 * se_e[i]), 4), round(float(bt[i] + 1.96 * se_e[i]), 4)],
           "a_ll_base": round(float(lb.mean()), 6), "a_ll_kr": round(float(lt.mean()), 6),
           "a_gain_per_starter": round(gain, 7), "a_ci95": [round(gain - half, 7), round(gain + half, 7)],
           "b_KRS_refit": round(float(br[i]), 4),
           "b_ci95": [round(float(br[i] - 1.96 * ser[i]), 4), round(float(br[i] + 1.96 * ser[i]), 4)]}
    res["a_pass"] = res["a_ci95"][0] > 0
    res["b_pass"] = res["b_ci95"][0] > 0
    res["verdict"] = "PASS" if res["a_pass"] and res["b_pass"] else "FAIL"
    out = HERE / "holdout_results.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
