"""Scan every debut cell from steps 3-4 (scope x trainer band x odds band x bet) against the registered rule:
>= 200 explore bets and 95% lower bound > -10%. Step 5 is NOT used."""
import pandas as pd
from common import summary
t = pd.read_csv("results/step4_trainer_bands.csv")   # tband=all rows == step 3 debut rows
rows = []
for _, r in t.iterrows():
    for bet in ("win", "place", "show"):
        n = r["n"] if bet == "win" else r[f"{bet}_n"]
        rows.append({"scope": r.scope, "tband": r.tband, "band": r.band, "bet": bet, "n": int(n),
                     "roi": r[f"{bet}_roi"], "lo": r[f"{bet}_lo"], "hi": r[f"{bet}_hi"]})
s = pd.DataFrame(rows)
s.to_csv("results/shortlist_scan.csv", index=False)
big = s[s.n >= 200]
print(f"cells looked at: {len(s)}; with >= 200 bets: {len(big)}; ROI > 0: {(big.roi > 0).sum()}; lower bound > -10%: {(big.lo > -10).sum()}")
print("\nTop 10 by lower bound (>= 200 bets):")
print(big.sort_values("lo", ascending=False).head(10).round(1).to_string(index=False))
