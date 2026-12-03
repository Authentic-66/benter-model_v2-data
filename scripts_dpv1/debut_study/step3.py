"""Step 3: explore baseline, debut vs other runners in the same races."""
import pandas as pd
from common import load, summary, EXPLORE, BAND_ORDER
df = load(EXPLORE)
df = df[df.race_has_debut]
rows = []
for scope, s in [("DED", df[df.track == "DED"]), ("ALL", df)]:
    for grp, g in [("debut", s[s.debut]), ("other", s[~s.debut])]:
        for band in BAND_ORDER:
            b = g if band == "all" else g[g.band == band]
            rows.append({"scope": scope, "group": grp, "band": band, **summary(b, ci=(grp == "debut"))})
t = pd.DataFrame(rows)
t.to_csv("results/step3_baseline.csv", index=False)
pd.set_option("display.width", 250)
cols = ["scope", "group", "band", "n", "win%", "imp%", "itm%", "win_roi", "win_lo", "win_hi", "place_roi", "show_roi"]
print(t[cols].round(1).to_string(index=False))
print("\nraces with a debut runner:", df.race_id.nunique(), " DED:", df[df.track=='DED'].race_id.nunique())
print("winners w/o win payout:", (df.win & df.win_payout.isna()).sum(),
      " runners in races w/o place pool:", (~df.place_pool).sum(), " w/o show pool:", (~df.show_pool).sum())
