"""Duplicate payout rows and $1 normalisation (explore years only for payoffs). Read-only."""
import sqlite3, sys, pickle, math
from collections import Counter, defaultdict
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
c = sqlite3.connect("file:D:/Benter Model_v2 Data/scratch_wide/wide.db?mode=ro", uri=True)
J = "from exotic_payouts x join races r on r.id=x.race_id join race_days d on d.id=r.race_day_id join tracks t on t.id=d.track_id where d.race_date between '2022-01-01' and '2024-12-31' and x.wager_name in ('Exacta','Perfecta','Pick3','Pick4')"
D = Counter(); ex = []
for q in c.execute(f"select t.code,d.race_date,r.race_num,x.winning_numbers,group_concat(x.wager_type||' '||coalesce(x.qualifier,'')||' '||x.payoff||' pool '||x.pool,' | '),count(*),case when x.wager_name='Perfecta' then 'Exacta' else x.wager_name end w {J} group by x.race_id,w,x.winning_numbers having count(*)>1"):
    D[q[6], q[0]] += 1
    if len(ex) < 12: ex.append(q)
print("same race, bet and numbers more than once:", dict(D)); print(*ex, sep="\n")
multi = Counter()
for w, n in c.execute(f"select x.wager_name,count(*) {J} group by x.race_id,x.wager_name"):
    multi[w, min(n, 4)] += 1
print("rows per race:", dict(multi))
print("pool missing/zero:", c.execute(f"select x.wager_name,sum(coalesce(pool,0)=0),count(*) {J} group by 1").fetchall())
print("carryover rows:", c.execute(f"select t.code,d.race_date,r.race_num,x.wager_type,x.winning_numbers,x.qualifier,x.payoff,x.pool,x.carryover {J} and carryover>1").fetchall())
# normalisation: payoff per $1 / Harville fair exacta payoff
res = defaultdict(list)
for rid, t, base, nums, pay in c.execute(f"select r.id,t.code,x.base_amount,x.winning_numbers,x.payoff {J} and x.wager_name in ('Exacta','Perfecta')"):
    res[rid].append((t, base, nums, pay))
od = defaultdict(dict)
for rid, p, o in c.execute("select e.race_id,e.program_num,e.final_odds from entries e join races r on r.id=e.race_id join race_days d on d.id=r.race_day_id where d.race_date between '2022-01-01' and '2024-12-31' and e.final_odds>0"):
    if rid in res: od[rid][str(p)] = o
Z = defaultdict(list)
for rid, rows in res.items():
    if len(rows) != 1: continue
    t, b, nums, pay = rows[0]; k = nums.split("-")
    if len(k) != 2 or k[0] not in od[rid] or k[1] not in od[rid] or not pay: continue
    w = {i: 1 / (1 + o) for i, o in od[rid].items()}; s = sum(w.values()); p = {i: v / s for i, v in w.items()}
    Z[t, b].append(pay / b * p[k[0]] * p[k[1]] / (1 - p[k[0]]))
print("median (payoff per $1 x Harville prob) by base:", {b: (round(float(np.median(sum([v for (t, bb), v in Z.items() if bb == b], []))), 3), sum(len(v) for (t, bb), v in Z.items() if bb == b)) for b in {k[1] for k in Z}})
m = sorted((round(float(np.median(v)), 3), t, b, len(v)) for (t, b), v in Z.items() if len(v) >= 30)
print("lowest/highest track-base cells:", m[:8], m[-8:])
