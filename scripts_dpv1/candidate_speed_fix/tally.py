"""Tally of rescored_rows.csv: #1 changes with corrected best speed, and the reranker review both ways."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; R = H / "results"
t = pd.read_csv(R / "rescored_rows.csv", dtype={"pgm": str})
t["itm"] = (t.finish <= 3).astype(int)          # official finish; DNF blank = not in the money
W = lambda f: int(f == 1)
I = lambda f: int(f <= 3)
top = lambda g, col: g.sort_values([col, "rank_logged"], ascending=[False, True]).iloc[0]
ll = lambda p, y: -(y * np.log(p) + (1 - y) * np.log(1 - p)).sum()
out = []
for (d, rn), g in t.groupby(["date", "race"]):
    b, s, f = top(g, "base"), top(g, "S"), top(g, "F")
    o = dict(date=d, race=rn, ver=g.ver.iloc[0], snap=bool(g.snap.iloc[0]), n=len(g))
    for nm, x in (("base", b), ("rr", s), ("fix", f)):
        o.update({f"{nm}1": x.pgm, f"{nm}1_horse": x.horse, f"{nm}1_fin": x.finish})
    o.update(ll_base=ll(g.base, g.itm), ll_rr=ll(g.S, g.itm), ll_fix=ll(g.F, g.itm), n_best_changed=int((~((g.stored == g.fix) | (g.stored.isna() & g.fix.isna()))).sum()))
    if g.snap.iloc[0]:
        gb, gg = top(g, "G_base"), top(g, "G")
        o.update(gbase1=gb.pgm, gbase1_fin=gb.finish, g1=gg.pgm, g1_fin=gg.finish, ll_g=ll(g.G, g.itm))
    out.append(o)
q = pd.DataFrame(out); q.to_csv(R / "race_tally.csv", index=False)
print("scored races", len(q), "cards", q.date.nunique(), "| starters", len(t), "with a changed best speed", int(q.n_best_changed.sum()), "in", int((q.n_best_changed > 0).sum()), "races")
ch = t[(t.F - t.S).abs() > 5e-5]
print("starters whose final P(ITM) moves:", len(ch), "| mean abs move", round((ch.F - ch.S).abs().mean(), 4), "max", round((ch.F - ch.S).abs().max(), 4))
c = q[q.rr1 != q.fix1]
print("\nRERANKED #1 CHANGES with corrected best speed:", len(c), "of", len(q), "races")
print(c[["date", "race", "base1", "rr1", "rr1_horse", "rr1_fin", "fix1", "fix1_horse", "fix1_fin"]].to_string())


def line(lab, x):
    n = len(x)
    if not n:
        print(lab, 0); return
    r = lambda nm: f"{int((x[nm + '1_fin'] == 1).sum())} W / {int((x[nm + '1_fin'] <= 3).sum())} ITM"
    print(f"{lab:<58} n={n:>3} | base #1 {r('base')} | reranked #1 (as logged) {r('rr')} | reranked #1 (corrected) {r('fix')}"
          f" | P(ITM) LL base {x.ll_base.sum():.2f} logged {x.ll_rr.sum():.2f} corrected {x.ll_fix.sum():.2f}")


print()
line("all scored races", q)
line("1.3.2 cards (10/22-11/28)", q[q.ver == "dpv1.3.2-5track-stretch"])
rev = q[q.date > "2026-10-30"]
line("review window, all races (11/04-11/28)", rev)
A = rev[rev.rr1 != rev.base1]; B = rev[rev.fix1 != rev.base1]
line("review races as logged (reranked #1 != base #1)", A)
line("review races with corrected speed (corrected #1 != base #1)", B)
line("  in both", rev[(rev.rr1 != rev.base1) & (rev.fix1 != rev.base1)])
line("  only as logged (correction goes back to the base #1)", rev[(rev.rr1 != rev.base1) & (rev.fix1 == rev.base1)])
line("  only with corrected speed (new changes)", rev[(rev.rr1 == rev.base1) & (rev.fix1 != rev.base1)])
line("  in both, different corrected #1", rev[(rev.rr1 != rev.base1) & (rev.fix1 != rev.base1) & (rev.rr1 != rev.fix1)])
csv = pd.read_csv(H.parent / "tracking/reranker_changes.csv", dtype=str); csv = csv[csv.both_ran == "1"]
print("\nlogged review rows (both ran):", len(csv), "| same races and horses as rebuilt:",
      set(zip(csv.race_date, csv.race_num.astype(int), csv.base1_pgm, csv.rr1_pgm)) == set(zip(A.date, A.race, A.base1, A.rr1)))
print(set(zip(csv.race_date, csv.race_num.astype(int), csv.base1_pgm, csv.rr1_pgm)) ^ set(zip(A.date, A.race, A.base1, A.rr1)))
s = q[q.snap]
print("\nINFORMATION, last speed (bridged last_race_speed_figure) also corrected: base #1 changes", int((s.gbase1 != s.base1).sum()),
      "| reranked #1 changes vs logged", int((s.g1 != s.rr1).sum()), "vs corrected-best-speed only", int((s.g1 != s.fix1).sum()), "of", len(s),
      f"| LL {s.ll_g.sum():.2f} vs logged {s.ll_rr.sum():.2f}, corrected best only {s.ll_fix.sum():.2f}",
      f"| #1 W/ITM: {int((s.g1_fin == 1).sum())}/{int((s.g1_fin <= 3).sum())}, corrected best only {int((s.fix1_fin == 1).sum())}/{int((s.fix1_fin <= 3).sum())}, logged {int((s.rr1_fin == 1).sum())}/{int((s.rr1_fin <= 3).sum())}")
