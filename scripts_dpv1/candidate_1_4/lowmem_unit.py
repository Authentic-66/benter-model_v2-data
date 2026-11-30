"""Old vs new code for the two lowmem steps on synthetic data (NULL entities, same-day runs, ties)."""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
for p in (H, H.parent / "new_features", H.parent):
    sys.path.insert(0, str(p))
import numpy as np
import pandas as pd
import feature_builder_dpv1 as fb
import lowmem as L

ct = fb.cross_track_features
bad = 0
for seed in range(30):
    r = np.random.default_rng(seed); n, T = 3000, 12
    raw = pd.DataFrame({
        "entry_id": r.permutation(n) + 1, "trainer_id": r.integers(0, 40, n).astype(float),
        "track_id": r.integers(1, T + 1, n) * 3, "is_win": (r.random(n) < .15).astype(float),
        "race_date_dt": pd.Timestamp("2022-01-01") + pd.to_timedelta(r.integers(0, 60, n), "D")})
    raw.loc[r.random(n) < .02, "trainer_id"] = np.nan
    raw["one"] = 1.0; raw["track_code"] = "T" + raw.track_id.astype(str)
    tc = dict(zip(raw.track_id, raw.track_code))
    a = ct._per_track_prior_counts(raw, "trainer_id", "trainer")
    b = L.per_track_prior_counts(raw, "trainer_id", "trainer")
    for pat in ("trainer_starts_t{t}", "trainer_wins_t{t}"):
        bad += not np.array_equal(ct._pick_by_track(a, raw.track_id, pat), L.pick_by_track(b, raw.track_id, pat))
    for c in ("trainer_starts_all", "trainer_wins_all"):
        bad += not np.array_equal(a[c], b[c])
    bad += not ct._home_track(a, "trainer", tc).equals(L.home_track(b, "trainer", tc))
    kw = dict(entity_col="trainer_id", value_cols=["is_win", "one"], prefix="c")
    bad += not fb._prior_by_entity_expanding(raw, **kw).equals(
        L.make_expanding(fb._prior_by_entity_expanding)(raw, **kw))
print("mismatches:", bad)
sys.exit(bad > 0)
