"""Read-only fun check (2026-12-11): program numbers 7 and 8 as bets ("8 is the money number" vs "when in doubt,
bet the 7"). Not a model, not a betting rule: the model is on HOLD (scripts_dpv1/HOLD_STATUS.md).
Opens the live DB read-only.

Rules
- Unit = betting interest: program number without its letter (1A runs as 1). A coupled entry is one bet.
- Races = charted races with a win payout on record (pre-race PP cards and races without a win payout are left out).
  Entries are chart starters, so a scratched number is simply absent. non_betting entries are skipped.
- Win = official_finish_pos 1 (finish_pos if no official one); dead heats count as wins at the payout they paid.
  Payout = entries.win_payout ($2 base). ITM = official finish 1-3.
- Random-chance win % = average of 1/n over the races, n = betting interests in the race.
- Field size (DED split) = betting interests that started (DED cards top out at 10; 6-or-fewer shown so 7-8 is exact).
- Exacta 7-8 box: official Exacta/Perfecta payouts (normalised to $1), $2 a race where both 7 and 8 ran.

    python scripts_dpv1/analysis/lucky_numbers.py
"""
import collections
import re
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "scripts" / "racing_full.db"


def interest(p):
    return re.sub(r"[A-Za-z]+$", "", str(p).strip())


def main():
    c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    meta = {rid: (t, d[:4]) for rid, t, d in c.execute(
        "select r.id, t.code, d.race_date from races r join race_days d on d.id=r.race_day_id "
        "join tracks t on t.id=d.track_id")}

    # race -> interest -> [won, itm, payout]
    races = collections.defaultdict(lambda: collections.defaultdict(lambda: [False, False, 0.0]))
    paid = set()
    for rid, pgm, fp, ofp, wp, nb in c.execute(
            "select race_id, program_num, finish_pos, official_finish_pos, win_payout, non_betting from entries"):
        if nb:
            continue
        pos = ofp if ofp is not None else fp
        s = races[rid][interest(pgm)]
        if pos == 1:
            s[0] = True
        if pos is not None and pos <= 3:
            s[1] = True
        if wp:
            s[2] = max(s[2], wp)
            paid.add(rid)
    races = {rid: v for rid, v in races.items() if rid in paid and rid in meta}

    def new():
        return dict(starts=0, wins=0, itm=0, ret=0.0, exp=0.0)

    def add(a, n, s):
        a["starts"] += 1
        a["exp"] += 1 / n
        a["itm"] += s[1]
        if s[0]:
            a["wins"] += 1
            a["ret"] += s[2]

    def fs_group(n):
        if n <= 6:
            return "6 or fewer starters"
        return "7-8 starters" if n <= 8 else ("9-10 starters" if n <= 10 else "11 or more")

    stats = {k: collections.defaultdict(new) for k in ("7", "8", "all")}
    for rid, ints in races.items():
        t, y = meta[rid]
        n = len(ints)
        for num, s in ints.items():
            keys = ["all"] + ([num] if num in ("7", "8") else [])
            for k in keys:
                for g in ("Overall", f"track {t}", f"year {y}") + ((f"DED {fs_group(n)}",) if t == "DED" else ()):
                    add(stats[k][g], n, s)

    hdr = ("| {} | Starts | Wins | Win % | Random-chance win % | ITM % | Avg $2 win payout | $2 win ROI |\n"
           "|---|---|---|---|---|---|---|---|")

    def row(name, a):
        n = a["starts"]
        if not n:
            return f"| {name} | 0 | | | | | | |"
        cost = 2 * n
        return (f"| {name} | {n:,} | {a['wins']:,} | {a['wins'] / n * 100:.1f}% | {a['exp'] / n * 100:.1f}% | "
                f"{a['itm'] / n * 100:.1f}% | ${(a['ret'] / a['wins'] if a['wins'] else 0):,.2f} | "
                f"{(a['ret'] - cost) / cost * 100:+.1f}% |")

    groups = (["Overall"] + sorted(g for g in stats["all"] if g.startswith("track"))
              + sorted(g for g in stats["all"] if g.startswith("year"))
              + [f"DED {g}" for g in ("6 or fewer starters", "7-8 starters", "9-10 starters", "11 or more")])
    print(f"{len(races):,} charted races with a win payout\n")
    for k, title in (("7", "#7 win bets"), ("8", "#8 win bets")):
        print(title); print(hdr.format("Group"))
        for g in groups:
            print(row(g, stats[k][g]))
        print()
    print("Bet-every-starter baseline"); print(hdr.format("Group"))
    for g in ["Overall", "track DED"] + [f"DED {g}" for g in ("6 or fewer starters", "7-8 starters", "9-10 starters", "11 or more")]:
        print(row(g, stats["all"][g]))
    print()

    ex = collections.defaultdict(list)
    for rid, nums, base, pay in c.execute(
            "select race_id, winning_numbers, base_amount, payoff from exotic_payouts "
            "where wager_name in ('Exacta','Perfecta')"):
        if nums and pay and base:
            parts = [interest(x) for x in nums.strip().split("-")]
            if len(parts) == 2:
                ex[rid].append((frozenset(parts), parts[0] != parts[1], pay / base))
    box = collections.defaultdict(lambda: dict(races=0, hits=0, ret=0.0, exp=0.0))
    for rid, ints in races.items():
        if rid not in ex or "7" not in ints or "8" not in ints:
            continue
        n = len(ints)
        pays = [p for s, ok, p in ex[rid] if ok and s == {"7", "8"}]
        for g in ("Overall", "DED") if meta[rid][0] == "DED" else ("Overall",):
            a = box[g]
            a["races"] += 1
            a["exp"] += 2 / (n * (n - 1))
            if pays:
                a["hits"] += 1
                a["ret"] += max(pays)
    print("7-8 exacta box ($1 box = $2 a race)")
    print("| Group | Races (both ran) | Hits | Hit rate | Random-chance rate | Avg $1 payout | $1 box ROI |\n"
          "|---|---|---|---|---|---|---|")
    for g in ("Overall", "DED"):
        a = box[g]; r = a["races"]; cost = 2 * r
        print(f"| {g} | {r:,} | {a['hits']:,} | {a['hits'] / r * 100:.2f}% | {a['exp'] / r * 100:.2f}% | "
              f"${(a['ret'] / a['hits'] if a['hits'] else 0):,.2f} | {(a['ret'] - cost) / cost * 100:+.1f}% |")


if __name__ == "__main__":
    main()
