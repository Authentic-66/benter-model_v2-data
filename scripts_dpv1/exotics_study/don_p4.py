"""Don's logged EP4/LP4 lines graded against the live chart rows (2026; already reported card by card). Information only."""
import sqlite3, pandas as pd
c = sqlite3.connect("file:../scripts/racing_full.db?mode=ro", uri=True)
d = pd.read_csv("tracking/don_bets.csv"); d = d[d.bet.isin(["EP4", "LP4"])]
out = []
for r in d.itertuples():
    X = set(c.execute("select x.winning_numbers,x.payoff,x.base_amount,x.qualifier from exotic_payouts x join races r on r.id=x.race_id join race_days q on q.id=r.race_day_id join tracks t on t.id=q.track_id "
                  "where t.code='DED' and q.race_date=? and r.race_num=? and x.wager_name='Pick4'", (r.race_date, int(r.last_race))).fetchall())
    ret = 0
    for nums, pay, base, q in X:
        if q and q[0] != "4": print("consolation", r.race_date, r.bet, nums, q, pay); continue
        n = 1
        for a, b in zip(r.legs.split("/"), nums.split("-")): n *= len(set(a.split("-")) & set(b.split("/"))) if b != "ALL" else len(a.split("-"))
        ret += n * pay / base * .5
    out.append((r.race_date, r.bet, r.cost, round(ret, 2), len(X)))
o = pd.DataFrame(out, columns="date bet cost ret rows".split()); print("no payout row:", o[o.rows == 0].values.tolist()); print(o[o.ret > 0].to_string())
o = o[o.rows > 0]; print("tickets", len(o), "cost", o.cost.sum(), "ret", o.ret.sum(), "ROI", round(o.ret.sum() / o.cost.sum() - 1, 3)); print(o.groupby("bet")[["cost", "ret"]].sum())
