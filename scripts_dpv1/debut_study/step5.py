"""Step 5: odds movement (final / morning line), PP-card races, FIRST LOOK, small sample, no pass or fail.
PP rows: live DB pp_entries_raw, opened read-only. Results: wide.db (charts through 2026-11-28)."""
import sqlite3, re, numpy as np, pandas as pd
from pathlib import Path
from common import load, summary, PKL, HOLDOUT
REPO = Path(__file__).resolve().parents[2]
c = sqlite3.connect(f"file:{(REPO / 'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
pp = pd.read_sql("select id, track, race_date, race_num, program_num, horse_name, pp_ml_text from pp_entries_raw", c)
pp = pp.sort_values("id").drop_duplicates(["track", "race_date", "race_num", "program_num"], keep="last")
def ml(s):
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)\s*$", str(s)); return int(m.group(1)) / int(m.group(2)) if m else np.nan
pp["ml"] = pp.pp_ml_text.map(ml)
pp["race_date"] = pd.to_datetime(pp.race_date)
pp["pgm"] = pp.program_num.astype(str).str.strip().str.upper()
full = pd.read_pickle(PKL)
df = load(("2026-01-01", HOLDOUT[1]), full)
df["pgm"] = df.program_num.astype(str).str.strip().str.upper()
m = df.merge(pp[["track", "race_date", "race_num", "pgm", "ml", "horse_name"]], on=["track", "race_date", "race_num", "pgm"], how="inner")
w = sqlite3.connect(f"file:{PKL.parents[1].joinpath('wide.db').as_posix()}?mode=ro", uri=True)
hn = pd.read_sql("select id horse_id, name from horses", w)
m = m.merge(hn, on="horse_id", how="left")
norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower())
m["name_ok"] = [norm(a) == norm(b) for a, b in zip(m.horse_name, m.name)]
out = [f"PP rows {len(pp)}; joined to charted runners {len(m)}; name agrees {m.name_ok.sum()}; no ML {m.ml.isna().sum()}"]
m = m[m.name_ok & m.ml.gt(0)].copy()
m["ratio"] = m.final_odds / m.ml
m["move"] = pd.cut(m.ratio, [0, 0.5, 0.8, 1.25, 1e9], right=False,
                   labels=["shortened a lot (<0.5)", "shortened (0.5-0.8)", "about same (0.8-1.25)", "drifted (>1.25)"]).astype(str)
races_with_debut = set(m.loc[m.debut, "race_id"])
out.append(f"usable runners {len(m)} in {m.race_id.nunique()} races; debut {m.debut.sum()}; races with a debut {len(races_with_debut)}")
out.append("by track: " + m.groupby("track").agg(runners=("debut", "size"), debut=("debut", "sum")).T.to_string())
rows = []
for grp, g in [("debut", m[m.debut]), ("other, same races", m[~m.debut & m.race_id.isin(races_with_debut)]), ("other, all PP races", m[~m.debut])]:
    for mv in ["all", "shortened a lot (<0.5)", "shortened (0.5-0.8)", "about same (0.8-1.25)", "drifted (>1.25)"]:
        b = g if mv == "all" else g[g.move == mv]
        if len(b):
            rows.append({"group": grp, "move": mv, **summary(b)})
t = pd.DataFrame(rows); t.to_csv("results/step5_odds_movement.csv", index=False)
pd.set_option("display.width", 250)
out.append("\nFIRST LOOK, SMALL SAMPLE, NO PASS OR FAIL. Final odds are not known when the bet is made: optimistic.")
out.append(t[["group", "move", "n", "win%", "imp%", "itm%", "win_roi", "place_roi", "show_roi"]].round(1).to_string(index=False))
d = m[m.debut]
out.append("\nDED debut runners: " + str(summary(d[d.track == "DED"])["n"]) + "; by move:\n" +
           d[d.track == "DED"].groupby("move").agg(n=("win", "size"), wins=("win", "sum"), itm=("itm", "sum"), ret=("ret_win", "sum")).to_string())
txt = "\n".join(out); print(txt); open("results/step5_odds_movement.txt", "w").write(txt)
