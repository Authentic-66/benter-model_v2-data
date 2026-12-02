"""Step 5 morning-line check (registered: 'where PP cards exist'). None of the 5 shortlisted tracks (SA, FON, MVR, CNL, BTP) has a
PP card, so the check is run on the holdout sequences whose legs are all on PP cards in the live DB (read-only), with the three
shortlisted rules: the same sequences ranked by final odds and by morning line. It measures the final-odds look-ahead; it is not a
pass-mark test. Ranking by ML: lowest ML first, ties lower program number; coupled = lowest ML of the entry; ML decimal - 1 = odds-to-1."""
import re
import sqlite3
import sys
from pathlib import Path

sys.argv = ["x"]
HERE = Path(__file__).resolve().parent
src = open(HERE / "explore.py", encoding="utf-8").read().split("band = lambda")[0]
exec(src.replace("Path(__file__).resolve().parent", repr(str(HERE)).join(("Path(", ")"))))

con = sqlite3.connect("file:D:/Benter Model_v2 Data/benter-model_v2-data/scripts/racing_full.db?mode=ro", uri=True)
ML = defaultdict(dict)
for t, d, n, pg, ml in con.execute("select track, race_date, race_num, program_num, pp_ml_decimal from pp_entries_raw where race_date >= '2025-01-01'"):
    m = re.match(r"\d+", str(pg))
    if m and ml:
        k = m.group()
        ML[t, d, int(n)][k] = min(ml - 1, ML[t, d, int(n)].get(k, 1e9))
RULES = {"P3": ("a top 2", "c single fav <2-1, else top 3"), "P4": ("c single fav <2-1, else top 3",)}
rows, skip = [], defaultdict(int)
for y in (2025, 2026):
    D = pickle.load(open(OUT / f"tickets_{y}.pkl", "rb"))
    for s in D["seqs"]:
        if s["w"] not in RULES:
            continue
        n = int(s["w"][1])
        keys = [(s["t"], s["d"], s["n"] - n + 1 + i) for i in range(n)]
        if not any(k in ML for k in keys):
            continue
        if not all(k in ML for k in keys):
            skip["a leg without a PP card"] += 1
            continue
        legs = [l[0] for l in s["legs"]]
        mls = []
        for k, l in zip(keys, legs):
            m = ML[k]
            if not set(l) <= set(m):
                break
            mls.append(sorted(l, key=lambda x: (m[x], int(x))))
        else:
            fav_f = [l[1][0] for l in s["legs"]]
            fav_m = [ML[k][r[0]] for k, r in zip(keys, mls)]
            for r in RULES[s["w"]]:
                Tf = pk_tickets(legs, fav_f)[r]
                Tm = pk_tickets(mls, fav_m)[r]
                for how, T in (("final odds", Tf), ("morning line", Tm)):
                    c = int(np.prod([len(x) for x in T]))
                    rows.append((s["w"] + " " + r, how, s["t"], s["t"] + s["d"], c, *pk_ret(T, s["pays"], c, s["pool"]),
                                 [set(a) for a in Tf] != [set(b) for b in Tm]))
            continue
        skip["a starter without a morning line"] += 1
F = pd.DataFrame(rows, columns="rule how track day cost ret adj differs".split())
F = F[F.adj.notna()]
print("sequences skipped:", dict(skip))
out = []
for (r, how), q in F.groupby(["rule", "how"]):
    g = q.groupby("day")[["cost", "adj"]].sum()
    c, a = g.cost.to_numpy(float), g.adj.to_numpy(float)
    rng = np.random.default_rng(SEED)
    v = np.array([a[w].sum() / c[w].sum() for w in rng.integers(0, len(c), (B, len(c)))]) - 1
    out.append(dict(rule=r, ranking=how, seqs=len(q), days=len(c), tracks=" ".join(sorted(q.track.unique())), cost=q.cost.sum(),
                    ret=round(q.adj.sum(), 2), hit=round((q.adj > 0).mean() * 100, 1), roi=round((q.adj.sum() / q.cost.sum() - 1) * 100, 1),
                    p5=round(np.percentile(v, 5) * 100, 1), p95=round(np.percentile(v, 95) * 100, 1),
                    ticket_differs=round(q.differs.mean() * 100, 1)))
O = pd.DataFrame(out)
O.to_csv(RES / "holdout_ml_check.csv", index=False)
pd.set_option("display.width", 250)
print(O.to_string(index=False))
print("\nby track (own money ROI %, final odds vs morning line):")
for (r, t), q in F.groupby(["rule", "track"]):
    a = q[q.how == "final odds"]
    b = q[q.how == "morning line"]
    print(f"  {r} {t}: n {len(a)} | {(a.adj.sum() / a.cost.sum() - 1) * 100:+.0f} vs {(b.adj.sum() / b.cost.sum() - 1) * 100:+.0f}")
