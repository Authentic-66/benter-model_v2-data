"""Point-in-time trainer debut record: debut runners at all tracks in the 730 days before the race day."""
import numpy as np, pandas as pd

def add_trainer_pit(target, full):
    """target: rows to label (debut runners). full: all runners (any period) for history."""
    h = full[full.debut_chart & ~full.breed.isin(["QuarterHorse", "Arabian"]) & full.tkey.notna()]
    h = h.assign(w=h.fin.eq(1).astype(int))[["tkey", "race_date", "w"]].sort_values(["tkey", "race_date"])
    st = np.zeros(len(target), int); wn = np.zeros(len(target), int)
    pos = {k: i for i, k in enumerate(target.index)}
    for k, g in h.groupby("tkey", sort=False):
        t = target[target.tkey == k] if False else None
    hist = {k: (g.race_date.to_numpy(), np.concatenate([[0], g.w.cumsum().to_numpy()])) for k, g in h.groupby("tkey")}
    for i, (k, d) in enumerate(zip(target.tkey.to_numpy(), target.race_date.to_numpy())):
        if k not in hist:
            continue
        dates, cw = hist[k]
        hi = np.searchsorted(dates, d, "left")                      # strictly before the day
        lo = np.searchsorted(dates, d - np.timedelta64(730, "D"), "left")
        st[i] = hi - lo; wn[i] = cw[hi] - cw[lo]
    target = target.assign(t_starts=st, t_wins=wn)
    pct = np.where(st > 0, wn / np.maximum(st, 1), np.nan)
    target["t_pct"] = pct * 100
    target["tband"] = np.select([st < 10, pct < 0.10, pct < 0.20], ["unknown", "under 10%", "10-19%"], "20%+")
    return target
