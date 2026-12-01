"""Step 3: grade the fixed ticket rules on EXPLORE (2022-2024) only. Refuses any other year.
Usage: explore.py            (odds ranking, all tracks)
       explore.py model      (2024, five model tracks: odds ranking vs arm A walk-forward model ranking on the same races)"""
import pickle
import sys
from collections import defaultdict
from itertools import permutations, product
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path("D:/Benter Model_v2 Data/scratch_wide/exotics")
RES = Path(__file__).resolve().parent / "results"
MODE = sys.argv[1] if len(sys.argv) > 1 else "odds"
YEARS = (2024,) if MODE == "model" else (2022, 2023, 2024)
assert set(YEARS) <= {2022, 2023, 2024}
B, SEED = 2000, 20261201


def ex_tickets(rk):
    """rule -> (set of (a, b) combos)."""
    f, n = rk[0], rk
    box = lambda h: set(permutations(h, 2))
    return {"E1 box top 2": box(n[:2]), "E2 box top 3": box(n[:3]), "E3 fav over 2-4": {(f, x) for x in n[1:4]},
            "E4 2-4 over fav": {(x, f) for x in n[1:4]}, "E5 box 2-3": box(n[1:3]), "E6 fav over ALL": {(f, x) for x in n[1:]},
            "E7 ALL over fav": {(x, f) for x in n[1:]}, "E8 box 2-5": box(n[1:5])}


def paid(h, v, cost, pool):
    """Return on h winning $1 combos at chart payoff v: (as printed, with our own money in the pool at a 20% takeout)."""
    if not h:
        return 0.0, 0.0
    return h * v, (h * (pool + cost) * .8 / (pool * .8 / v + h) if pool else np.nan)


def ex_ret(T, pays, pool):
    r = q = 0.0
    for p, v in pays:
        x = paid(sum((p[0] == "ALL" or a in p[0]) and (p[1] == "ALL" or b in p[1]) for a, b in T), v, len(T), pool)
        r, q = r + x[0], q + x[1]
    return r, q if pool else np.nan


def pk_tickets(legs, fav):
    """rule -> list of per-leg picks. `fav` = favourite's final odds per leg (always the tote's)."""
    R = [l for l in legs]
    op = max(range(len(R)), key=lambda i: fav[i])
    return {"a top 2": [r[:2] for r in R], "b top 3": [r[:3] for r in R],
            "c single fav <2-1, else top 3": [r[:1] if fav[i] < 2 else r[:3] for i, r in enumerate(R)],
            "d choices 2-4": [r[1:4] for r in R],
            "e ALL in most open leg, top 2": [r if i == op else r[:2] for i, r in enumerate(R)]}


def pk_ret(T, pays, cost, pool):
    """A combo is paid by the best row it matches. A row for all n legs, or with ALL in it, needs every named leg (ALL = any horse);
    a row for k < n legs without ALL needs exactly k legs right, or k or more when no row pays n."""
    n = len(T)
    top = max(k for _, k, _ in pays)
    if top == n and len(pays) == 1 and "ALL" not in pays[0][0]:
        x = paid(int(np.prod([sum(h in p for h in t) for t, p in zip(T, pays[0][0])])), pays[0][2], cost, pool)
        return x[0], (x[1] if pool else np.nan)
    H = defaultdict(int)
    for cb in product(*T):
        best = None
        for i, (p, k, v) in enumerate(pays):
            ok = [x == "ALL" or h in x for h, x in zip(cb, p)]
            hit = all(ok) if k == n or "ALL" in p else (sum(ok) == k if k < top or top == n else sum(ok) >= k)
            if hit and (best is None or v > pays[best][2]):
                best = i
        if best is not None:
            H[best] += 1
    r = q = 0.0
    for i, h in H.items():
        x = paid(h, pays[i][2], cost, pool)
        r, q = r + x[0], q + x[1]
    return r, (q if pool else np.nan)


band = lambda x, cuts, labs: labs[sum(x >= c for c in cuts)]
FO = ((1, 2, 3), ("fav under 1-1", "fav 1-1 to <2-1", "fav 2-1 to <3-1", "fav 3-1 and up"))
FS = ((7, 9, 11), ("field 6 or fewer", "field 7-8", "field 9-10", "field 11+"))
FP = ((6.5, 7.5, 8.5), ("mean field <6.5", "mean field 6.5-7.5", "mean field 7.5-8.5", "mean field 8.5+"))
PE = ((10e3, 25e3, 50e3, 1e5), ("pool under 10k", "pool 10-25k", "pool 25-50k", "pool 50-100k", "pool 100k+"))
PP = ((5e3, 10e3, 25e3, 50e3), ("pool under 5k", "pool 5-10k", "pool 10-25k", "pool 25-50k", "pool 50k+"))

mrank = {}
if MODE == "model":
    mrank = pickle.load(open(OUT / f"model_rank_2024_{sys.argv[2]}.pkl", "rb"))   # (track, date, race) -> interests in model order

rows = []
for y in YEARS:
    D = pickle.load(open(OUT / f"tickets_{y}.pkl", "rb"))
    prev = {}
    for s in sorted(D["seqs"], key=lambda s: (s["t"], s["w"], s["d"], s["n"])):   # carry-in: the track's last sequence of that bet carried over
        s["in"] = prev.get((s["t"], s["w"]), 0)
        prev[s["t"], s["w"]] = s["carry"]
    rankings = ("odds", "model") if MODE == "model" else ("odds",)
    for how in rankings:
        for e in D["ex"]:
            k = (e["t"], e["d"], e["n"])
            if MODE == "model":
                m = mrank.get(k)
                if not m or set(m) != set(e["rank"]):
                    continue
            rk = e["rank"] if how == "odds" else m
            seg = (e["t"], band(len(rk), *FS), band(e["odds"][0], *FO), band(e["pool"], *PE) if e["pool"] else "pool n/a", "")
            for r, T in ex_tickets(rk).items():
                if T:
                    rows.append((how, "Exacta " + r, e["t"] + e["d"], len(T), *ex_ret(T, e["pays"], e["pool"])) + seg)
        for s in D["seqs"]:
            n = int(s["w"][1])
            legs = [l[0] for l in s["legs"]]
            if MODE == "model":
                ms = [mrank.get((s["t"], s["d"], s["n"] - n + 1 + i)) for i in range(n)]
                if any(not m or set(m) != set(l) for m, l in zip(ms, legs)):
                    continue
                if how == "model":
                    legs = ms
            fav = [l[1][0] for l in s["legs"]]
            seg = (s["t"], band(float(np.mean([len(l) for l in legs])), *FP), f"{sum(f < 2 for f in fav)} legs fav <2-1",
                   band(s["pool"], *PP) if s["pool"] else "pool n/a", "carryover in" if s["in"] > 1 else "")
            for r, T in pk_tickets(legs, fav).items():
                c = int(np.prod([len(t) for t in T]))
                if c:
                    rows.append((how, f"Pick {n} {r}", s["t"] + s["d"], c, *pk_ret(T, s["pays"], c, s["pool"])) + seg)
    del D
    print(y, "graded", len(rows), flush=True)
F = pd.DataFrame(rows, columns="how rule day cost ret adj track field fav pool carry".split())
del rows
for k in ("how", "rule", "track", "field", "fav", "pool", "carry", "day"):
    F[k] = F[k].astype("category")


def stat(q):
    z = q[q.adj.notna()]
    d = boot(z, "adj") if len(z) else dict(roi=np.nan, lo=np.nan, hi=np.nan, lo90=np.nan)
    return {**boot(q, "ret"), "adj_races": len(z), **{"adj_" + k: d[k] for k in ("roi", "lo", "hi", "lo90")}}


def boot(q, col):
    q = q.assign(ret=q[col])
    g = q.groupby("day", observed=True)[["cost", "ret"]].sum()
    c, r = g.cost.to_numpy(float), g.ret.to_numpy(float)
    rng = np.random.default_rng(SEED)
    n = len(c)
    v = np.empty(B)
    for i in range(0, B, 100):
        w = rng.integers(0, n, (100, n))
        v[i:i + 100] = r[w].sum(1) / c[w].sum(1)
    lo, hi, lo90 = np.percentile(v, [2.5, 97.5, 5]) - 1
    top = q.ret.max() / q.ret.sum() if q.ret.sum() else 0
    return dict(races=len(q), days=n, cost=q.cost.sum(), ret=round(q.ret.sum(), 2), roi=q.ret.sum() / q.cost.sum() - 1, hit=(q.ret > 0).mean(), lo=lo, hi=hi, lo90=lo90,
                top_share=top)


T = []
carry_rows = F[F.carry == "carryover in"]
F0 = F[F.carry != "carryover in"]
for (how, rule), q in F0.groupby(["how", "rule"], observed=True):
    T.append(dict(how=how, rule=rule, kind="all", seg="all", **stat(q)))
    if MODE == "odds":
        for kind in ("track", "field", "fav", "pool"):
            for sg, qq in q.groupby(kind, observed=True):
                if len(qq) >= 30:
                    T.append(dict(how=how, rule=rule, kind=kind, seg=sg, **stat(qq)))
for (how, rule), q in carry_rows.groupby(["how", "rule"], observed=True):
    if len(q):
        T.append(dict(how=how, rule=rule, kind="carryover in", seg="carryover in", races=len(q), days=q.day.nunique(), cost=q.cost.sum(), ret=q.ret.sum(),
                      roi=q.ret.sum() / q.cost.sum() - 1, hit=(q.ret > 0).mean()))
T = pd.DataFrame(T)
T.to_csv(RES / f"explore_{MODE}{sys.argv[2] if MODE == chr(109)+chr(111)+chr(100)+chr(101)+chr(108) else str()}.csv", index=False)
pd.set_option("display.width", 220, "display.max_rows", 500, "display.max_colwidth", 60)
fmt = T.copy()
for k in ("roi", "lo", "hi", "lo90", "hit", "top_share", "adj_roi", "adj_lo", "adj_hi", "adj_lo90"):
    fmt[k] = (fmt[k] * 100).round(1)
print(fmt[fmt.kind.isin(["all", "carryover in"])].to_string(index=False))
if MODE == "odds":
    cells = T[(T.kind != "carryover in") & (T.races >= 300)]
    print("\ncells (kind all or one segment) with >=300:", len(cells), "| ROI > 0:", int((cells.roi > 0).sum()), "| lower bound > -10%:", int((cells.lo > -.10).sum()),
          "| lower bound > 0:", int((cells.lo > 0).sum()),
          "|| with own money in the pool: ROI > 0:", int((cells.adj_roi > 0).sum()), "| lower bound > -10%:", int((cells.adj_lo > -.10).sum()), "| > 0:", int((cells.adj_lo > 0).sum()))
    f2 = fmt[(fmt.kind != "carryover in") & (fmt.races >= 300)]
    print("\nTOP 25 BY ROI (own money in the pool)\n", f2.sort_values("adj_roi", ascending=False).head(25).to_string(index=False))
    print("\nTOP 25 BY LOWER BOUND (own money in the pool)\n", f2.sort_values("adj_lo", ascending=False).head(25).to_string(index=False))
