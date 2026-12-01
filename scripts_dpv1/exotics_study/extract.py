"""Step 1: extract races, betting interests and payouts from wide.db (read-only), one year at a time, and the leg check.
Grades no ticket. Usage: extract.py"""
import json
import pickle
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
W = Path("D:/Benter Model_v2 Data/scratch_wide")
OUT = W / "exotics"
OUT.mkdir(exist_ok=True)
c = sqlite3.connect(f"file:{(W / 'wide.db').as_posix()}?mode=ro", uri=True)
LIVE = {"GP", "CT", "MNR", "ELP", "DED", "EVD", "LAD", "FP", "FG"}
num = lambda p: (re.match(r"\d+", str(p) or "") or [None])[0]
NAMES = {"Exacta": "EX", "Perfecta": "EX", "Pick3": "P3", "Pick4": "P4"}


def year(y):
    a, b = f"{y}-01-01", f"{y}-12-31"
    R = {}
    for rid, t, d, rn, br in c.execute("select r.id,t.code,d.race_date,r.race_num,r.breed from races r join race_days d on d.id=r.race_day_id "
                                       "join tracks t on t.id=d.track_id where d.race_date between ? and ?", (a, b)):
        R[rid] = dict(t=t, d=d, n=rn, br=br, e={}, win=set(), sec=set(), st=0)
    for rid, p, o, nb, fin, off, hid in c.execute("select e.race_id,e.program_num,e.final_odds,e.non_betting,e.finish_pos,e.official_finish_pos,e.id from entries e "
                                             "join races r on r.id=e.race_id join race_days d on d.id=r.race_day_id where d.race_date between ? and ?", (a, b)):
        k = num(p)
        if k is None or nb:
            continue
        r = R[rid]
        r["st"] += 1
        if o is not None and o > 0:
            r["e"][k] = min(o, r["e"].get(k, 1e9))
        if (off if off is not None else fin) == 1:
            r["win"].add(k)
        if (off if off is not None else fin) == 2:
            r["sec"].add(k)
    X = defaultdict(list)
    for rid, nm, base, nums, q, pay, pool, car, wt in c.execute(
            "select x.race_id,x.wager_name,x.base_amount,x.winning_numbers,x.qualifier,x.payoff,x.pool,x.carryover,x.wager_type from exotic_payouts x "
            "join races r on r.id=x.race_id join race_days d on d.id=r.race_day_id where d.race_date between ? and ? "
            "and x.wager_name in ('Exacta','Perfecta','Pick3','Pick4')", (a, b)):
        w = NAMES[nm]
        if base not in ((1.0, 2.0) if w == "EX" else (0.2, 0.5, 1.0, 2.0, 3.0)):
            dup[w, f"misread or rare base ${base}", y] += 1
            continue
        row = (base, nums, q, pay, pool, car)
        if row in X[rid, w]:
            dup[w, "row printed twice", y, R[rid]["t"]] += 1   # MNR charts print every row twice
            continue
        X[rid, w].append(row)
    return R, X


def legs_of(nums, n):
    """Winning numbers -> list of n sets (or 'ALL'), or None when the text is not n legs."""
    p = nums.split("-")
    if len(p) != n:
        return None
    out = []
    for x in p:
        if x == "ALL":
            out.append("ALL")
        elif re.fullmatch(r"\d+[A-Z]?(/\d+[A-Z]?)*", x):
            out.append({num(v) for v in x.split("/")})
        else:
            return None
    return out


tab, mism, ex_issue, sub, samples = Counter(), Counter(), Counter(), Counter(), []
dup = Counter()
carry = []
bases = Counter()
for y in range(2022, 2027):
    R, X = year(y)
    byk = {(r["t"], r["d"], r["n"]): rid for rid, r in R.items()}
    ex, seqs = [], []
    for rid, r in R.items():
        tab[y, r["t"], "races"] += 1
        tb = r["br"] not in ("QuarterHorse", "Arabian")
        odds_ok = len(r["e"]) >= 2
        r["rank"] = sorted(r["e"], key=lambda k: (r["e"][k], int(k)))
        r["tb"] = tb
    for (rid, w), rows in X.items():
        r = R[rid]
        if not rows:
            continue
        best = {}
        for row in rows:
            k = (row[1], row[2])
            if k in best:
                dup[w, "same numbers, other base or payoff (larger pool kept)", y, r["t"]] += 1
            if k not in best or (row[4] or 0) > (best[k][4] or 0):
                best[k] = row
        rows = list(best.values())
        for b, *_ in rows:
            bases[w, b] += 1
        if w == "EX":
            tab[y, r["t"], "EX"] += 1
            good = []
            for b, nums, q, pay, pool, car in rows:
                if car is not None:
                    carry.append(("EX", r["t"], r["d"], r["n"], car))
                p = legs_of(nums, 2)
                if p is None or not b or pay is None or q:
                    ex_issue[y, "unreadable numbers"] += 1
                    continue
                good.append((p, pay / b, pool))
            if not good:
                continue
            if not r["tb"]:
                ex_issue[y, "QH/Arabian race"] += 1
                continue
            if len(r["rank"]) < 2:
                ex_issue[y, "no odds"] += 1
                continue
            bad = [g for g in good if g[0][0] != "ALL" and not (g[0][0] & r["win"])]
            place = r["win"] | r["sec"] if len(r["win"]) > 1 else r["sec"]
            if not bad and not r["sec"] <= r["win"] and any(g[0][1] != "ALL" and not (g[0][1] & place) for g in good):
                ex_issue[y, "second differs from official second"] += 1
                if len(samples) < 40:
                    samples.append(("EX2", r["t"], r["d"], r["n"], [x[1] for x in rows], sorted(r["win"]), sorted(r["sec"])))
                continue
            if bad:
                ex_issue[y, "winner differs from official winner"] += 1
                if len(samples) < 25:
                    samples.append(("EX", r["t"], r["d"], r["n"], str(rows[0][1]), sorted(r["win"])))
                continue
            unk = [g for g in good if any(s != "ALL" and not (s & set(r["e"])) for s in g[0])]
            if unk:
                ex_issue[y, "number not among starters with odds"] += 1
                continue
            tab[y, r["t"], "EX ok"] += 1
            ex.append(dict(t=r["t"], d=r["d"], n=r["n"], rank=r["rank"], odds=[r["e"][k] for k in r["rank"]], pays=[(a, b) for a, b, _ in good], pool=max((g[2] or 0) for g in good)))
        else:
            n = int(w[1])
            byb = defaultdict(list)
            tab[y, r["t"], w] += 1
            for row in rows:
                if row[5] is not None:
                    carry.append((w, r["t"], r["d"], r["n"], row[5]))
            # rows of one race: normally one top row; several = dead heat, consolation, or a second sequence with other legs
            good, why = [], None
            legr = [R.get(byk.get((r["t"], r["d"], r["n"] - n + 1 + i))) for i in range(n)]
            if any(x is None for x in legr):
                mism[w, y, "leg race not in the DB"] += 1
                continue
            if any(not x["tb"] for x in legr):
                mism[w, y, "QH/Arabian leg"] += 1
                continue
            if any(len(x["rank"]) < 2 for x in legr):
                mism[w, y, "leg without odds"] += 1
                continue
            st = set()
            for b, nums, q, pay, pool, car in rows:
                p = legs_of(nums, n)
                k = int(q[0]) if q and re.fullmatch(r"\dcorrect", q) else n
                if p is None or not b or pay is None or k > n:
                    st.add("unreadable numbers")
                    continue
                miss = [i for i in range(n) if p[i] != "ALL" and not (p[i] & legr[i]["win"])]
                if miss:
                    st.add("leg winner differs")
                    if len(samples) < 60 and y <= 2024:
                        samples.append((w, r["t"], r["d"], r["n"], nums, q, [sorted(x["win"]) for x in legr]))
                    continue
                for i in range(n):
                    if p[i] == "ALL":
                        sub[w, "ALL leg"] += 1
                    elif p[i] - legr[i]["win"]:
                        sub[w, "extra number is a starter" if (p[i] - legr[i]["win"]) & set(legr[i]["e"]) else "extra number not a starter (scratch substitute)"] += 1
                good.append((p, k, pay / b, pool))
            if not good:
                mism[w, y, sorted(st)[0]] += 1
                continue
            if st:
                mism[w, y, "kept, but one of several rows dropped: " + sorted(st)[0]] += 1
            tab[y, r["t"], w + " ok"] += 1
            seqs.append(dict(w=w, t=r["t"], d=r["d"], n=r["n"], legs=[(x["rank"], [x["e"][k] for k in x["rank"]]) for x in legr],
                             pays=[(p, k, v) for p, k, v, _ in good], pool=max((g[3] or 0) for g in good), carry=max((x[5] or 0) for x in rows)))
    pickle.dump(dict(ex=ex, seqs=seqs), open(OUT / f"tickets_{y}.pkl", "wb"))
    print(y, "races", len(R), "exactas usable", len(ex), "P3", sum(s["w"] == "P3" for s in seqs), "P4", sum(s["w"] == "P4" for s in seqs), flush=True)
    del R, X, ex, seqs

print("\nBASE AMOUNTS", {f"{w} ${b}": n for (w, b), n in sorted(bases.items(), key=str) if n})
print("\nBY YEAR: races | exacta rows / usable | Pick 3 / usable | Pick 4 / usable")
for y in range(2022, 2027):
    s = lambda k: sum(v for (yy, t, kk), v in tab.items() if yy == y and kk == k)
    print(y, s("races"), "|", s("EX"), s("EX ok"), "|", s("P3"), s("P3 ok"), "|", s("P4"), s("P4 ok"))
print("\nDUPLICATE / DROPPED ROWS", {" ".join(map(str, k)): v for k, v in sorted(dup.items(), key=str)})
print("\nEXACTA ISSUES", dict(ex_issue))
print("\nPICK ISSUES")
for k, v in sorted(mism.items(), key=str):
    print(k, v)
print("\nEXTRA NUMBERS IN A LEG", dict(sub))
print("\nCARRYOVERS PARSED", carry)
print("\nSAMPLES")
for s in samples:
    print(s)
with open(OUT / "by_track_year.csv", "w") as f:
    f.write("track,year,races,exacta,exacta_ok,pick3,pick3_ok,pick4,pick4_ok\n")
    for y, t in sorted({(y, t) for y, t, _ in tab}, key=lambda x: (x[1], x[0])):
        f.write(",".join(map(str, [t, y] + [tab[y, t, k] for k in ("races", "EX", "EX ok", "P3", "P3 ok", "P4", "P4 ok")])) + "\n")
