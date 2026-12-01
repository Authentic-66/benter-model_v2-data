"""11/28: logged picks vs the rebuilt card. off must equal the log on every field; on = the new inputs. Read-only."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W = Path("D:/Benter Model_v2 Data/scratch_wide/maint1201")
rd = lambda p: [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
log = [r for r in rd(H.parent / "logs/predictions.jsonl") if r["track"] == "DED" and r["race_date"] == "2026-11-28"]
g = max(r["generated_at"] for r in log)
log = [r for r in log if r["generated_at"] == g]
key = lambda r: (r["race_num"], str(r["pgm"]))
SKIP = {"generated_at", "prediction_id", "picks_file"}
Lg = {key(r): r for r in log}
print("logged run", g, "rows", len(Lg))


def diff(tag):
    X = {key(r): r for r in rd(W / f"dry_{tag}" / "predictions.jsonl")}
    cnt, rows = {}, set()
    for k, r in Lg.items():
        for f in set(r) | set(X[k]):
            if f not in SKIP and r.get(f) != X[k].get(f):
                cnt[f] = cnt.get(f, 0) + 1
                rows.add(k)
    print(f"\n{tag}: rows {len(X)}, same keys {set(X) == set(Lg)}, rows with a difference {len(rows)}, fields {cnt}")
    return X, rows


diff("off")
tags = [t for t in ("on", "default") if (W / f"dry_{t}" / "predictions.jsonl").exists()]
for t in tags:
    X, rows = diff(t)
    d = pd.DataFrame([dict(race=k[0], pgm=k[1], horse=r["horse_name"], base_log=r["base_p_itm"], base_new=X[k]["base_p_itm"],
                           itm_log=r["final_p_itm"], itm_new=X[k]["final_p_itm"], rank_log=r["rank"], rank_new=X[k]["rank"]) for k, r in Lg.items()])
    d["move"] = (d.itm_new - d.itm_log).round(4)
    print("starters", len(d), "| P(ITM) moves", int((d.move.abs() > 0).sum()), "mean abs", round(d.move.abs().mean(), 4), "max", d.move.abs().max(),
          "| base P(ITM) moves", int((d.base_log != d.base_new).sum()), "| rank changes", int((d.rank_log != d.rank_new).sum()))
    for rn, q in d.groupby("race"):
        a, b = q[q.rank_log == 1].iloc[0], q[q.rank_new == 1].iloc[0]
        order = lambda c: "-".join(q.sort_values(c).pgm.head(4))
        print(f"R{rn}: logged {order('rank_log')} new {order('rank_new')} | #1 {a.pgm} {a.horse} {a.itm_log:.4f} -> {b.pgm} {b.horse} {b.itm_new:.4f}"
              + ("   #1 CHANGED" if a.pgm != b.pgm else ""))
    print(d[d.move.abs() >= 0.01].sort_values("move").to_string())
