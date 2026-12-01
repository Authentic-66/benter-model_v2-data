"""$1 normalisation of Pick payoffs by base-track (explore years only): payoff per $1 x product of normalised win probabilities of the winning legs."""
import pickle, numpy as np, sqlite3
from collections import defaultdict
c = sqlite3.connect("file:D:/Benter Model_v2 Data/scratch_wide/wide.db?mode=ro", uri=True)
base = {}
for w, t, d, n, b in c.execute("select x.wager_name,t.code,d.race_date,r.race_num,x.base_amount from exotic_payouts x join races r on r.id=x.race_id join race_days d on d.id=r.race_day_id join tracks t on t.id=d.track_id where d.race_date between '2022-01-01' and '2024-12-31' and x.wager_name in('Pick3','Pick4')"):
    base["P" + w[-1], t, d, n] = b
Z = defaultdict(list)
for y in (2022, 2023, 2024):
    for s in pickle.load(open(f"D:/Benter Model_v2 Data/scratch_wide/exotics/tickets_{y}.pkl", "rb"))["seqs"]:
        n = int(s["w"][1])
        if len(s["pays"]) != 1 or s["pays"][0][1] != n: continue
        p, k, v = s["pays"][0]; pr = 1
        for leg, (rk, od) in zip(p, s["legs"]):
            q = {i: 1 / (1 + o) for i, o in zip(rk, od)}; t = sum(q.values())
            pr *= 1 if leg == "ALL" else sum(q.get(i, 0) for i in leg) / t
        if pr: Z[s["w"], base[s["w"], s["t"], s["d"], s["n"]], s["t"]].append(v * pr)
A = defaultdict(list)
for (w, b, t), v in Z.items(): A[w, b] += v
print("median payoff x prob by bet and base:", {k: (round(float(np.median(v)), 3), len(v)) for k, v in sorted(A.items())})
m = sorted((round(float(np.median(v)), 3), *k, len(v)) for k, v in Z.items() if len(v) >= 30)
print("extremes:", m[:12], m[-14:])
