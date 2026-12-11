"""Read-only: how often do program #1 and #4 run 1-2 (either order) = a 1-4 exacta box hit."""
import sqlite3, collections, re
DB = "D:/Benter Model_v2 Data/benter-model_v2-data/scripts/racing_full.db"
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

# official exacta results per race (normalised to $1 payout); a race counts once
ex = collections.defaultdict(list)
for rid, nums, base, pay in c.execute(
        "select race_id, winning_numbers, base_amount, payoff from exotic_payouts where wager_name in ('Exacta','Perfecta')"):
    if nums and pay and base:
        ex[rid].append((nums.strip(), pay / base))

# starters per race (program numbers, finish known)
starters = collections.defaultdict(set)
field = collections.Counter()
for rid, pgm in c.execute("select race_id, program_num from entries where finish_pos is not null"):
    starters[rid].add(re.sub(r"[A-Z]$", "", str(pgm).strip()))
    field[rid] += 1

meta = {rid: (t, d[:4]) for rid, t, d in c.execute(
    "select r.id, t.code, d.race_date from races r join race_days d on d.id=r.race_day_id join tracks t on t.id=d.track_id")}

def agg():
    return dict(races=0, both=0, hits=0, ret=0.0, exp=0.0)
by_track, by_year, tot = collections.defaultdict(agg), collections.defaultdict(agg), agg()
for rid, combos in ex.items():
    if rid not in meta:
        continue
    t, y = meta[rid]
    s = starters.get(rid, set())
    both = "1" in s and "4" in s
    hit = [p for n, p in combos if n in ("1-4", "4-1")]
    n = field[rid]
    for a in (by_track[t], by_year[y], tot):
        a["races"] += 1
        if both:
            a["both"] += 1
            a["exp"] += 2 / (n * (n - 1)) if n > 1 else 0
            a["ret"] += max(hit) if hit else 0.0
        if hit:
            a["hits"] += 1

def row(name, a):
    rate = a["hits"] / a["both"] * 100 if a["both"] else 0
    chance = a["exp"] / a["both"] * 100 if a["both"] else 0
    cost = 2 * a["both"]
    roi = (a["ret"] - cost) / cost * 100 if cost else 0
    avg = a["ret"] / a["hits"] if a["hits"] else 0
    return f"| {name} | {a['races']:,} | {a['both']:,} | {a['hits']:,} | {rate:.2f}% | {chance:.2f}% | ${avg:,.2f} | {roi:+.1f}% |"

hdr = "| {} | Races w/ exacta result | #1 & #4 both ran | 1-4 / 4-1 hits | Hit rate | Random-chance rate | Avg $1 payout | $1 box ROI |\n|---|---|---|---|---|---|---|---|"
print(hdr.format("Track"))
for t in sorted(by_track): print(row(t, by_track[t]))
print(row("**ALL**", tot))
print()
print(hdr.format("Year"))
for y in sorted(by_year): print(row(y, by_year[y]))
print(row("**ALL**", tot))
