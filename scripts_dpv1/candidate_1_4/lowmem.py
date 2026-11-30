"""1.4 memory fix (Doug 2026-11-30): HOW two steps use memory, never WHAT they compute. CANDIDATE ONLY.

  career counts  feature_builder_dpv1's call of _prior_by_entity_expanding (3 columns): the same sums
                 from sorted cumulative sums, without the sorted frame and per-column copies.
                 Inputs must be finite whole numbers (sums are then exact); otherwise the live
                 helper is used.
  per-track      cross_track_features._per_track_prior_counts (used for trainer, jockey and, through
                 aggregate_features, horse) builds 2 columns PER TRACK over every entry, several
                 times over. Its callers need only the count at the row's OWN track and, for
                 trainer/jockey, WHICH track has the most prior starts. Those are computed directly.

The live modules are not edited: patched() swaps the functions on the module objects the candidate
builder calls, and restores them. Switch: feature_builder_targets.py build --lowmem (default off).
Proof: feature_builder_targets.py prove (old table vs new table, every column and stored type).
Rules kept: prior = strictly earlier date; a NULL entity has no history (0, as NaN != NaN in the live
loop); home-track ties go to the lowest track id.
"""
from __future__ import annotations

from contextlib import contextmanager

import numpy as np
import pandas as pd


def _blocks(entity, dates, entry_id):
    """Order (entity, date, entry_id); for each sorted row, the first row of its entity and of its day."""
    codes = pd.factorize(entity, use_na_sentinel=True)[0]
    order = np.lexsort((entry_id, dates, codes))
    c, d = codes[order], dates[order]
    n = len(c)
    idx = np.arange(n)
    new_e = np.ones(n, bool); new_e[1:] = c[1:] != c[:-1]
    new_d = new_e.copy(); new_d[1:] |= d[1:] != d[:-1]
    e0 = np.maximum.accumulate(np.where(new_e, idx, 0))
    d0 = np.maximum.accumulate(np.where(new_d, idx, 0))
    return codes, order, e0, d0


def _prior_sums(entity, dates, entry_id, cols):
    codes, order, e0, d0 = _blocks(entity, dates, entry_id)
    out = []
    for v in cols:
        cs = np.concatenate(([0.0], np.cumsum(v[order])))
        r = np.empty(len(v)); r[order] = cs[d0] - cs[e0]
        r[codes < 0] = 0.0
        out.append(r)
    return out


def make_expanding(live):
    def _prior_by_entity_expanding(df, entity_col, value_cols, prefix):
        cols = [df[c].to_numpy(dtype=float, na_value=0.0) for c in value_cols]
        if not all(np.isfinite(v).all() and (v == np.floor(v)).all() for v in cols):
            return live(df, entity_col=entity_col, value_cols=value_cols, prefix=prefix)
        res = _prior_sums(df[entity_col].to_numpy(), df["race_date_dt"].to_numpy(),
                          df["entry_id"].to_numpy(), cols)
        return pd.DataFrame({"entry_id": df["entry_id"].to_numpy(),
                             **{f"{prefix}_{c}": r for c, r in zip(value_cols, res)}})
    return _prior_by_entity_expanding


def per_track_prior_counts(raw, entity_col, prefix):
    ent, dates = raw[entity_col].to_numpy(), raw["race_date_dt"].to_numpy()
    eid, trk = raw["entry_id"].to_numpy(), raw["track_id"].to_numpy()
    if pd.isna(trk).any():
        raise RuntimeError("lowmem: NULL track_id")
    win = raw["is_win"].to_numpy(float)
    one = np.ones(len(raw))
    out = pd.DataFrame({"entry_id": eid})
    out[f"{prefix}_starts_all"], out[f"{prefix}_wins_all"] = _prior_sums(ent, dates, eid, [one, win])
    tids = np.array(sorted(int(t) for t in pd.unique(trk)))
    t_ix = np.searchsorted(tids, trk)
    codes, order, e0, d0 = _blocks(ent, dates, eid)
    key = codes.astype(float) * len(tids) + t_ix      # (entity, track) as one key
    key[codes < 0] = np.nan
    out["_here_starts"], out["_here_wins"] = _prior_sums(key, dates, eid, [one, win])
    if prefix in ("trainer", "jockey"):               # only these roles have a home track
        best = np.zeros(len(raw), dtype=np.int16)
        cnt = np.zeros(len(tids))
        st, cs = t_ix[order], codes[order]
        cur = 0
        for i in range(len(order)):
            if i == e0[i]:
                cnt[:] = 0.0; cur = 0
            if cs[i] < 0:
                continue
            if i == d0[i] and i != e0[i]:             # new day: add the previous day's rows
                for j in range(d0[i - 1], i):
                    cnt[st[j]] += 1.0
                cur = int(cnt.argmax())
            best[order[i]] = cur
        out["_home_ix"] = best
    return out


def pick_by_track(counts, track_id, pattern):
    return counts["_here_wins" if "_wins_t" in pattern else "_here_starts"].to_numpy().astype(float)


def home_track(counts, prefix, track_codes):
    codes = np.array([track_codes[t] for t in sorted(track_codes)], dtype=object)
    home = codes[counts["_home_ix"].to_numpy()]
    return pd.Series(np.where(counts[f"{prefix}_starts_all"].to_numpy() > 0, home, None),
                     index=counts.index, dtype="object")


@contextmanager
def patched():
    import feature_builder_dpv1 as fb
    ct, ag = fb.cross_track_features, fb.aggregate_features
    swaps = [(fb, "_prior_by_entity_expanding", make_expanding(fb._prior_by_entity_expanding)),
             (ct, "_per_track_prior_counts", per_track_prior_counts),
             (ct, "_pick_by_track", pick_by_track), (ct, "_home_track", home_track),
             (ag, "_per_track_prior_counts", per_track_prior_counts), (ag, "_pick_by_track", pick_by_track)]
    old = [(m, k, getattr(m, k)) for m, k, _ in swaps]
    for m, k, f in swaps:
        setattr(m, k, f)
    try:
        yield
    finally:
        for m, k, f in old:
            setattr(m, k, f)
