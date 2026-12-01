"""Model rankings for 2024 (arm A = the 1.3.2 config trained on 2023 only, walk-forward fold 2024). Reads 2024 rows only.
Writes model_rank_2024_{blend,fund}.pkl: (track, date, race) -> betting interests in model order."""
import pickle
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

import pandas as pd

W = Path("D:/Benter Model_v2 Data/scratch_wide")
p = pd.concat(c[c.race_date.str.startswith("2024")] for c in pd.read_csv(W / "arms/A/fold_preds.csv", chunksize=20000))
con = sqlite3.connect("file:D:/Benter Model_v2 Data/benter-model_v2-data/scripts/racing_full.db?mode=ro", uri=True)
e = pd.read_sql("select e.id entry_id,t.code tr,d.race_date dt,r.race_num n,e.program_num pgm,e.final_odds fo,e.non_betting nb from entries e join races r on r.id=e.race_id "
                "join race_days d on d.id=r.race_day_id join tracks t on t.id=d.track_id where d.race_date between '2024-01-01' and '2024-12-31'", con)
m = p.merge(e, on="entry_id", how="left")
ok = (m.tr == m.track) & (m.dt == m.race_date) & ((m.fo == m.final_odds) | (m.fo.isna() & m.final_odds.isna()))
print("2024 rows", len(p), "matched to the live DB on id, track, date and odds:", int(ok.sum()), "| race-date range", p.race_date.min(), p.race_date.max())
m = m[ok & (m.nb != 1)]
for nm, col in (("blend", "y_pred"), ("fund", "p_fund")):
    R = defaultdict(dict)
    for t, d, n, pg, v in m[["track", "race_date", "n", "pgm", col]].itertuples(index=False):
        k = re.match(r"\d+", str(pg)).group()
        R[t, d, n][k] = max(v, R[t, d, n].get(k, -1))
    pickle.dump({k: sorted(v, key=lambda x: (-v[x], int(x))) for k, v in R.items()}, open(W / f"exotics/model_rank_2024_{nm}.pkl", "wb"))
    print(nm, "races", len(R))
