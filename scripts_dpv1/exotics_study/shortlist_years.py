"""The 7 qualifying explore cells by year, and their payout-row types (explore years only)."""
import sys
from collections import Counter
sys.argv = ["x"]
src = open("exotics_study/explore.py", encoding="utf-8").read().split("band = lambda")[0]
exec(src.replace("Path(__file__).resolve().parent", "Path('exotics_study')"))
CELLS = [("SA","P4","c single fav <2-1, else top 3"),("FON","P3","a top 2"),("MVR","P3","a top 2"),("CNL","P3","c single fav <2-1, else top 3"),("BTP","P3","c single fav <2-1, else top 3"),("KEE","P3","a top 2"),("GP","P3","a top 2")]
D = {y: pickle.load(open(OUT / f"tickets_{y}.pkl", "rb"))["seqs"] for y in YEARS}
for t, w, r in CELLS:
    out, typ, pools, allq = [], Counter(), [], []
    for y in YEARS:
        S = [s for s in D[y] if s["t"] == t and s["w"] == w]
        C = R = 0
        for s in S:
            T = pk_tickets([l[0] for l in s["legs"]], [l[1][0] for l in s["legs"]])[r]
            c = int(np.prod([len(x) for x in T])); z = pk_ret(T, s["pays"], c, s["pool"])
            C += c; R += z[0] if np.isnan(z[1]) else z[1]
            allq.append(z[1])
            typ["plain" if len(s["pays"]) == 1 and s["pays"][0][1] == int(w[1]) and "ALL" not in s["pays"][0][0] else "special"] += 1
            pools.append(s["pool"])
        out.append(f"{y}: {len(S)} seq {R / C - 1 if C else 0:+.0%}")
    a = np.sort(np.nan_to_num(allq))[::-1]
    print(t, w, r, "|", "; ".join(out), "|", dict(typ), "| median pool", int(np.median(pools)), "| top 3 hits", [round(float(v)) for v in a[:3]], "of", round(float(a.sum())))
