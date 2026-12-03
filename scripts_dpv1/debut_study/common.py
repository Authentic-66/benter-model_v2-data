"""Shared loading and grading for the first-time starter study (read-only)."""
import numpy as np, pandas as pd
from pathlib import Path
PKL = Path(__file__).resolve().parents[3] / "scratch_wide/debut/runners.pkl"
EXPLORE = ("2022-01-01", "2024-12-31")
HOLDOUT = ("2025-01-01", "2026-11-28")
BANDS = [(-1, 2.0, "under 2-1"), (2.0, 4.5, "2-1 to 4-1"), (4.5, 10.0, "9-2 to 9-1"), (10.0, 1e9, "10-1+")]
BAND_ORDER = ["all"] + [b[2] for b in BANDS]

def odds_band(o):
    return pd.cut(o, [-1, 2.0, 4.5, 10.0, 1e9], right=False, labels=[b[2] for b in BANDS]).astype(str)

def load(period, df=None):
    if df is None:
        df = pd.read_pickle(PKL)
    lo, hi = period
    df = df[df.race_date.between(lo, hi) & ~df.breed.isin(["QuarterHorse", "Arabian"])]
    df = df[(df.non_betting == 0) & df.final_odds.notna()].copy()
    df["day"] = df.track + df.race_date.dt.strftime("%Y%m%d")
    raw = 1 / (df.final_odds + 1)
    df["imp_raw"] = raw
    df["imp"] = raw / raw.groupby(df.race_id).transform("sum")
    df["win"] = df.fin.eq(1)
    df["itm"] = df.fin.le(3)
    # a pool is offered in a race if any runner in the race has that payout
    for k in ("win", "place", "show"):
        df[f"{k}_pool"] = df[f"{k}_payout"].notna().groupby(df.race_id).transform("any")
    df["ret_win"] = np.where(df.fin.eq(1), df.win_payout.fillna(0), 0.0)
    df["ret_place"] = np.where(df.fin.le(2), df.place_payout.fillna(0), 0.0)
    df["ret_show"] = np.where(df.fin.le(3), df.show_payout.fillna(0), 0.0)
    df["band"] = odds_band(df.final_odds)
    df["debut"] = df.debut_chart
    df["race_has_debut"] = df.debut.groupby(df.race_id).transform("any")
    return df

def boot_ci(sub, bet, q=(2.5, 97.5), n=2000, seed=1203):
    """ROI bootstrap by race day: resample days, ROI = sum(ret)/sum(stake) - 1."""
    s = sub[sub[f"{bet}_pool"]]
    if len(s) == 0:
        return (np.nan, np.nan)
    g = s.groupby("day")[f"ret_{bet}"].agg(["sum", "size"])
    r, k = g["sum"].to_numpy(), (2.0 * g["size"]).to_numpy()
    rng = np.random.default_rng(seed); out = []
    for _ in range(n // 200):
        idx = rng.integers(0, len(g), (200, len(g)))
        out.append(r[idx].sum(1) / k[idx].sum(1) - 1)
    out = np.concatenate(out) * 100
    return tuple(np.percentile(out, q))

def roi(sub, bet):
    s = sub[sub[f"{bet}_pool"]]
    return (s[f"ret_{bet}"].sum() / (2.0 * len(s)) - 1) * 100 if len(s) else np.nan, len(s)

def summary(sub, ci=False):
    d = {"n": len(sub), "win%": sub.win.mean() * 100, "itm%": sub.itm.mean() * 100,
         "imp%": sub.imp.mean() * 100, "imp_raw%": sub.imp_raw.mean() * 100}
    for bet in ("win", "place", "show"):
        v, nb = roi(sub, bet)
        d[f"{bet}_roi"] = v
        if bet != "win":
            d[f"{bet}_n"] = nb
        if ci:
            lo, hi = boot_ci(sub, bet)
            d[f"{bet}_lo"], d[f"{bet}_hi"] = lo, hi
    return d
