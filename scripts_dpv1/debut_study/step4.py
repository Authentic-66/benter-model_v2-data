"""Step 4: trainer debut record bands, explore only."""
import pandas as pd
from common import load, summary, EXPLORE, BAND_ORDER, PKL
from trainer_pit import add_trainer_pit
full = pd.read_pickle(PKL)
df = load(EXPLORE, full)
d = add_trainer_pit(df[df.debut].copy(), full)
d.to_pickle(PKL.parent / "explore_debut_pit.pkl")
TB = ["all", "unknown", "under 10%", "10-19%", "20%+"]
rows = []
for scope, s in [("DED", d[d.track == "DED"]), ("ALL", d)]:
    for tb in TB:
        a = s if tb == "all" else s[s.tband == tb]
        for band in BAND_ORDER:
            b = a if band == "all" else a[a.band == band]
            if len(b):
                rows.append({"scope": scope, "tband": tb, "band": band, **summary(b, ci=True)})
t = pd.DataFrame(rows); t.to_csv("results/step4_trainer_bands.csv", index=False)
pd.set_option("display.width", 250)
cols = ["scope", "tband", "band", "n", "win%", "imp%", "itm%", "win_roi", "win_lo", "place_roi", "place_lo", "show_roi", "show_lo"]
print(t[cols].round(1).to_string(index=False))
print("\nband share by year (ALL):"); print(pd.crosstab(d.race_date.dt.year, d.tband, normalize="index").round(2))
L = d[d.tkey == "landry|allen"]
print(f"\nAllen Landry debut runners, explore: {len(L)}  (info only)")
print(L[["race_date", "track", "race_num", "program_num", "final_odds", "fin", "t_starts", "t_wins", "tband", "win_payout"]].to_string(index=False))
