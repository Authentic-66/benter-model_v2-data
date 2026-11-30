"""1.4 item 5, information only (Doug 2026-11-30): how many SCORED rows (registered 2024-26 set) carry the
same-day effect in arm A, and arm A's log loss on the scored set with and without those rows.

A row carries it when the live rule (scripts/feature_builder._prior_days_to_event, earlier entry ids on the
same day reset the clock) and the start-of-day rule (bundle_items.prior_days_to_event_sod) give different
days_since_trainer_last_win or days_since_jockey_last_win. Computed on arm A's own DB (its history), read-only.
'Target leak' = trainer had two starters in the race, the one with the lower entry id won, and this row's
value is NULL under the live rule. Not part of any pass mark.
"""
import json, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent.parent / "scripts")); sys.path.insert(0, str(HERE))
from feature_builder import _prior_days_to_event          # live helper, unchanged
import bundle_items as bi
import score_arms as S

ARM_DB = Path("D:/Benter Model_v2 Data/scratch_wide/arms/A/arm.db")
c = sqlite3.connect(f"file:{ARM_DB.as_posix()}?mode=ro", uri=True)
raw = pd.read_sql_query("""SELECT e.id entry_id, e.race_id, e.trainer_id, e.jockey_id, e.finish_pos, rd.race_date
    FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id""", c)
raw["race_date_dt"] = pd.to_datetime(raw.race_date); raw["is_win"] = (raw.finish_pos == 1).astype(float)
diff = pd.DataFrame({"entry_id": raw.entry_id})
for role in ("trainer", "jockey"):
    b = raw[["entry_id", f"{role}_id", "race_date_dt", "is_win"]]
    old = raw[["entry_id"]].merge(_prior_days_to_event(b, f"{role}_id", "is_win", f"{role}_last_win"), on="entry_id")
    new = raw[["entry_id"]].merge(bi.prior_days_to_event_sod(b, f"{role}_id", "is_win", f"{role}_last_win"), on="entry_id")
    o, n = old.iloc[:, 1].to_numpy(), new.iloc[:, 1].to_numpy()
    diff[f"{role}_old"] = o; diff[f"{role}_new"] = n
    diff[f"{role}_diff"] = ~((o == n) | (np.isnan(o) & np.isnan(n)))
# feature table check: arm A's stored column = live rule
ft = pd.read_sql_query("SELECT entry_id, days_since_trainer_last_win t, days_since_jockey_last_win j FROM entry_features_dpv1", c)
chk = ft.merge(diff, on="entry_id")
for role, col in (("trainer", "t"), ("jockey", "j")):
    a, b2 = chk[col].to_numpy(float), chk[f"{role}_old"].to_numpy(float)
    bad = int((~((a == b2) | (np.isnan(a) & np.isnan(b2)))).sum())
    print(f"arm A stored {role} column vs live rule recomputed: {bad} rows differ (of {len(chk)})")
# target leak (trainer stablemate with lower entry id won)
r2 = raw.sort_values(["race_id", "trainer_id", "entry_id"])
r2["earlier_mate_won"] = r2.groupby(["race_id", "trainer_id"])["is_win"].transform(lambda s: s.shift(1).fillna(0).cummax()) > 0
diff = diff.merge(r2[["entry_id", "earlier_mate_won"]], on="entry_id")
diff["target_leak"] = diff.earlier_mate_won & np.isnan(diff.trainer_old) & ~np.isnan(diff.trainer_new)

scored = S.load_scored(); df = S.arm_frame("A", scored)
m = df.merge(diff, on="entry_id", how="left")
m["any"] = m.trainer_diff | m.jockey_diff
ll = S.ll(m.y_true.to_numpy(float), m.y_pred.to_numpy(float))
res = {"scored_rows": len(m),
       "rows_trainer_differs": int(m.trainer_diff.sum()), "rows_jockey_differs": int(m.jockey_diff.sum()),
       "rows_either_differs": int(m["any"].sum()), "rows_target_leak_trainer": int(m.target_leak.sum()),
       "itm_rate_either": float(m.loc[m["any"], "y_true"].mean()), "itm_rate_rest": float(m.loc[~m["any"], "y_true"].mean()),
       "A_logloss_all": float(ll.mean()), "A_logloss_without_either": float(ll[~m["any"].to_numpy()].mean()),
       "A_logloss_on_either_rows": float(ll[m["any"].to_numpy()].mean()),
       "A_logloss_without_target_leak": float(ll[~m.target_leak.to_numpy()].mean()),
       "A_logloss_on_target_leak_rows": float(ll[m.target_leak.to_numpy()].mean()) if m.target_leak.any() else None}
for k, v in res.items():
    print(f"{k}: {v}")
out = HERE / "results" / "bundle"; out.mkdir(parents=True, exist_ok=True)
(out / "item5_leak_info_armA.json").write_text(json.dumps(res, indent=1))
