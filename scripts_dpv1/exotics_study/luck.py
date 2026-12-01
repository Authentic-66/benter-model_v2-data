"""How many of the 838 explore cells would meet 'lower bound > -10%' if every segment had its rule's overall ROI. Also the qualifying cells,
year by year (explore years only)."""
import numpy as np
import pandas as pd
from scipy.stats import norm

T = pd.read_csv("exotics_study/results/explore_odds.csv")
T = T[(T.kind != "carryover in")]
base = T[T.kind == "all"].set_index("rule").adj_roi
C = T[(T.races >= 300) & T.adj_lo.notna()].copy()
sd = (C.adj_hi - C.adj_lo) / 3.92
pr = 1 - norm.cdf((-.10 + 1.96 * sd - C.rule.map(base)) / sd)
print("cells", len(C), "expected to qualify by luck:", round(pr.sum(), 1), "| actual:", int((C.adj_lo > -.10).sum()))
for k in ("track", "field", "fav", "pool", "all"):
    print("  ", k, "cells", int((C.kind == k).sum()), "expected", round(pr[C.kind == k].sum(), 1), "actual", int(((C.kind == k) & (C.adj_lo > -.10)).sum()))
print("ROI>0 expected:", round((1 - norm.cdf(-C.rule.map(base) / sd)).sum(), 1), "actual", int((C.adj_roi > 0).sum()))
q = C[C.adj_lo > -.10].sort_values("adj_lo", ascending=False)
q["rule_overall"] = q.rule.map(base)
q["days_per_yr"] = q.days / 3
print(q[["rule", "kind", "seg", "races", "days", "adj_roi", "adj_lo", "adj_hi", "adj_lo90", "hit", "top_share", "rule_overall"]].round(3).to_string(index=False))
# exacta: best and worst segment values
E = C[C.rule.str.startswith("Exacta")]
print("exacta cells", len(E), "ROI>0:", int((E.adj_roi > 0).sum()), "best:", E.sort_values("adj_roi").tail(3)[["rule", "seg", "races", "adj_roi", "adj_lo"]].round(3).values.tolist())
