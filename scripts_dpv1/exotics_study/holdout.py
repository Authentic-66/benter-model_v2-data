"""Step 5 (approved by Doug 2026-12-01): grade the 5 shortlisted pairs on HOLDOUT (2025-01-01 onward), exactly as registered.
Grading functions are explore.py's own (exec of its top part), so nothing in the grading changes.
Pass mark per pair: own money in the pool, ROI > 0 AND 5th percentile of the 2,000-resample race-day bootstrap > -5%."""
import sys
from pathlib import Path

sys.argv = ["x"]
HERE = Path(__file__).resolve().parent
src = open(HERE / "explore.py", encoding="utf-8").read().split("band = lambda")[0]
exec(src.replace("Path(__file__).resolve().parent", repr(str(HERE)).join(("Path(", ")"))))
from scipy.stats import norm  # noqa: E402

HOLD = (2025, 2026)
SHORT = [("SA", "P4", "c single fav <2-1, else top 3"), ("FON", "P3", "a top 2"), ("MVR", "P3", "a top 2"),
         ("CNL", "P3", "c single fav <2-1, else top 3"), ("BTP", "P3", "c single fav <2-1, else top 3")]
RULE_ALL = {}   # the rule's overall explore ROI (own money), the 'no edge' level used before the run
X = pd.read_csv(RES / "explore_odds.csv")
for _, w, r in SHORT:
    RULE_ALL[w, r] = float(X[(X.kind == "all") & (X.rule == f"Pick {w[1]} {r}")].adj_roi.iloc[0])

rows = []
for y in HOLD:
    D = pickle.load(open(OUT / f"tickets_{y}.pkl", "rb"))
    prev = {}
    for s in sorted(D["seqs"], key=lambda s: (s["t"], s["w"], s["d"], s["n"])):   # carry-in, as in explore
        s["in"] = prev.get((s["t"], s["w"]), 0)
        prev[s["t"], s["w"]] = s["carry"]
    for s in D["seqs"]:
        for t, w, r in SHORT:
            if s["t"] != t or s["w"] != w:
                continue
            if s["in"] > 1:
                rows.append((t, w, r, y, s["d"], "carry-in", 0, 0.0, np.nan))
                continue
            T = pk_tickets([l[0] for l in s["legs"]], [l[1][0] for l in s["legs"]])[r]
            c = int(np.prod([len(x) for x in T]))
            rows.append((t, w, r, y, s["d"], "ok", c, *pk_ret(T, s["pays"], c, s["pool"])))
    del D
F = pd.DataFrame(rows, columns="track bet rule year date status cost ret adj".split())
F["day"] = F.track + F.date


def bootv(q, col):
    g = q.groupby("day")[["cost", col]].sum()
    c, r = g.cost.to_numpy(float), g[col].to_numpy(float)
    rng = np.random.default_rng(SEED)
    n = len(c)
    v = np.empty(B)
    for i in range(0, B, 100):
        w = rng.integers(0, n, (100, n))
        v[i:i + 100] = r[w].sum(1) / c[w].sum(1)
    return v - 1, c, r


out, luck = [], []
for t, w, r in SHORT:
    q = F[(F.track == t) & (F.bet == w) & (F.rule == r)]
    carry = int((q.status == "carry-in").sum())
    q = q[q.status == "ok"]
    z = q[q.adj.notna()]
    v, c, rr = bootv(z, "adj")
    roi = z.adj.sum() / z.cost.sum() - 1
    p5, p95, p25, p975 = np.percentile(v, [5, 95, 2.5, 97.5])
    ok = roi > 0 and p5 > -.05
    # luck under no edge: true ROI = the rule's overall explore ROI. (a) normal, holdout sd; (b) the holdout bootstrap shifted to that ROI.
    mu, sd = RULE_ALL[w, r], v.std()
    need = max(0.0, 1.645 * sd - .05)
    pa = 1 - norm.cdf((need - mu) / sd)
    vs = (1 + v) * (1 + mu) / (1 + roi) - 1
    pb = float((vs > need).mean())
    p0 = 1 - norm.cdf(need / sd)   # if the true ROI were 0 (break-even)
    yr = "; ".join(f"{y}: n {len(g)} {g.adj.sum() / g.cost.sum() - 1:+.0%}" for y, g in z.groupby("year"))
    top = z.adj.max() / z.adj.sum() if z.adj.sum() else 0
    out.append(dict(pair=f"{w} {r} | {t}", n=len(q), n_own=len(z), days=len(c), cost=z.cost.sum(), ret=round(z.adj.sum(), 2),
                    hit=(z.adj > 0).mean(), roi=roi, p5=p5, p95=p95, lo95=p25, hi95=p975, verdict="PASS" if ok else "FAIL",
                    printed_roi=q.ret.sum() / q.cost.sum() - 1, need=need, top_share=top, by_year=yr, carry_in_left_out=carry))
    luck.append((t, w, r, mu, sd, need, pa, pb, p0))
O = pd.DataFrame(out)
O.to_csv(RES / "holdout.csv", index=False)
pd.set_option("display.width", 250, "display.max_colwidth", 80)
f = O.copy()
for k in ("hit", "roi", "p5", "p95", "lo95", "hi95", "printed_roi", "need", "top_share"):
    f[k] = (f[k] * 100).round(1)
print("HOLDOUT 2025-01-01 to 2026-11-28, own money in the pool (registered column)\n", f.drop(columns="by_year").to_string(index=False))
print()
for o in out:
    print(o["pair"], "|", o["by_year"])
print("\nLUCK UNDER NO EDGE (true ROI = the rule's overall explore ROI)")
P = []
for t, w, r, mu, sd, need, pa, pb, p0 in luck:
    print(f"  {t} {w} {r}: rule ROI {mu:+.1%}, holdout sd {sd:.1%}, ROI needed {need:+.1%} | P(pass) normal {pa:.1%}, "
          f"shifted bootstrap {pb:.1%} | if true ROI were 0%: {p0:.1%}")
    P.append((pa, pb, p0))
P = np.array(P)
print("  at least one of 5 passes: normal {:.1%}, shifted bootstrap {:.1%} | if every true ROI were 0%: {:.1%}".format(
    *(1 - np.prod(1 - P, 0))))
