"""Read-only fun check (2026-12-11): how often the final-odds favourite wins each leg of a Pick 6.
Not a model, not a betting rule: the model is on HOLD (scripts_dpv1/HOLD_STATUS.md). Opens the live DB read-only.

Rules
- Pick 6 = exotic_payouts rows whose wager_name starts with 'Pick6' (Pick6, Pick6Jackpot = GP Rainbow 6 and the other
  jackpot Pick 6s). Rows named 'Consolation' are 2-number Daily Double consolations, not Pick 6, and are not used.
- A sequence = all Pick 6 rows on one race (the payout sits on the last leg). Legs = the six races ending there on the
  same card. A sequence is CLEAN only if all six leg races are charted with a winner and final odds, and either
  a row's six-part winning numbers contain each leg's actual winner ('ALL' matches anything; '/' lists several numbers)
  or a 'RACESa-b' qualifier names exactly those six races. Anything else is skipped and counted by reason.
- Betting interest = program number without its letter (1A runs as 1); non_betting entries are skipped.
- Favourite = lowest final odds among interests; ties: a favourite win if any tied favourite won (tie legs counted).
- Winner = official_finish_pos 1 (finish_pos if none); a dead heat counts every winner.
- Baseline = all other charted races at the same tracks (not a leg of any Pick 6 sequence, clean or skipped).
- Expected all-6 = p^6 per sequence with p = that track's observed Pick 6 leg favourite win rate, summed.

    python scripts_dpv1/analysis/pick6_favs.py

CAVEAT (found 2026-12-11 in pick_favs_value.py): the DB holds a Pick 6 payout row on only about 1 race day in 4
(GP 350 of 1,531) and the recorded payouts average ~$227,000 per $1 at GP, so the sequences here are a SELECTED
sample, mostly big-payout (longshot) days. The low leg favourite rate (24.6% vs 41.1%) is a selection artifact,
not evidence that Pick 6 legs are harder for favourites: on the same days, non-leg favourites won 39.9%.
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
    meta, card = {}, {}
    for rid, day, t, d, rn in c.execute(
            "select r.id, d.id, t.code, d.race_date, r.race_num from races r join race_days d on d.id=r.race_day_id "
            "join tracks t on t.id=d.track_id"):
        meta[rid] = (day, t, d, rn)
        card[(day, rn)] = rid

    odds = collections.defaultdict(dict)  # race -> interest -> lowest final odds
    winners = collections.defaultdict(set)
    for rid, pgm, fp, ofp, o, nb in c.execute(
            "select race_id, program_num, finish_pos, official_finish_pos, final_odds, non_betting from entries"):
        if nb:
            continue
        i = interest(pgm)
        if o is not None:
            odds[rid][i] = min(o, odds[rid].get(i, o))
        if (ofp if ofp is not None else fp) == 1:
            winners[rid].add(i)

    def fav(rid):
        """(fav won?, tie?) or None if the race has no usable result/odds."""
        o = odds.get(rid)
        if not o or not winners.get(rid) or not winners[rid] <= set(o):
            return None
        lo = min(o.values())
        favs = {i for i, v in o.items() if v == lo}
        return bool(favs & winners[rid]), len(favs) > 1

    seqs = collections.defaultdict(list)
    for rid, wname, base, nums, qual, pay, pool, carry in c.execute(
            "select race_id, wager_name, base_amount, winning_numbers, qualifier, payoff, pool, carryover "
            "from exotic_payouts where wager_name like 'Pick6%'"):
        if rid in meta:
            seqs[rid].append((wname, base, nums or "", qual or "", pay, pool, carry))

    skips = collections.Counter()
    clean = []  # (last rid, legs, rows)
    p6_legs = set()
    for last, rows in seqs.items():
        day, t, d, rn = meta[last]
        legs = [card.get((day, n)) for n in range(rn - 5, rn + 1)]
        p6_legs.update(x for x in legs if x)
        if rn < 6 or None in legs:
            skips["leg race missing from the card"] += 1
            continue
        if any(fav(x) is None for x in legs):
            skips["leg without a winner or final odds"] += 1
            continue
        ok = False
        for wname, base, nums, qual, *_ in rows:
            m = re.fullmatch(r"RACES(\d+)-(\d+)", qual)
            if m and (int(m.group(1)), int(m.group(2))) == (rn - 5, rn):
                ok = True
            parts = re.sub(r"\(.*$", "", nums).split("-")
            if len(parts) == 6 and all(
                    p.strip().upper() == "ALL" or winners[leg] & {interest(x) for x in p.split("/")}
                    for p, leg in zip(parts, legs)):
                ok = True
        if not ok:
            skips["winning numbers do not match the six races"] += 1
            continue
        clean.append((last, legs, rows))

    # 3a: leg position rates; 3c: distribution; 3d/e
    def new():
        return dict(n=0, w=0)
    leg_rate = collections.defaultdict(lambda: collections.defaultdict(new))  # track -> leg -> counts
    dist = collections.defaultdict(collections.Counter)
    ties = collections.Counter()
    all6, five = [], collections.Counter()
    per_seq = []
    for last, legs, rows in clean:
        t = meta[last][1]
        won = 0
        for k, leg in enumerate(legs, 1):
            w, tie = fav(leg)
            ties[t] += tie
            won += w
            for tt in (t, "All tracks"):
                for kk in (k, "All legs"):
                    leg_rate[tt][kk]["n"] += 1
                    leg_rate[tt][kk]["w"] += w
        for tt in (t, "All tracks"):
            dist[tt][won] += 1
        per_seq.append(t)
        if won == 6:
            all6.append((meta[last][2], t, meta[last][3], rows))

    base = collections.defaultdict(new)
    tracks = sorted({meta[x][1] for x, _, _ in clean})
    for rid in meta:
        t = meta[rid][1]
        if t in tracks and rid not in p6_legs:
            f = fav(rid)
            if f:
                for tt in (t, "All tracks"):
                    base[tt]["n"] += 1
                    base[tt]["w"] += f[0]

    pct = lambda a: f"{a['w'] / a['n'] * 100:.1f}%" if a["n"] else "-"
    order = tracks + ["All tracks"]
    print(f"Pick 6 sequences found: {len(seqs)}; clean: {len(clean)}; skipped: {sum(skips.values())} "
          f"({', '.join(f'{k} {v}' for k, v in skips.items()) or 'none'})\n")
    print("3a/3b. Favourite win rate by leg (Pick 6 legs) vs all other races at the track")
    print("| Track | Sequences | Leg 1 | Leg 2 | Leg 3 | Leg 4 | Leg 5 | Leg 6 | All legs | Other races (n) | Tie legs |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for t in order:
        lr = leg_rate[t]
        print(f"| {t} | {lr[1]['n']:,} | " + " | ".join(pct(lr[k]) for k in range(1, 7))
              + f" | {pct(lr['All legs'])} | {pct(base[t])} ({base[t]['n']:,}) | "
              f"{sum(ties.values()) if t == 'All tracks' else ties[t]} |")
    print("\n3c. Favourites winning per sequence")
    print("| Track | " + " | ".join(f"{k} of 6" for k in range(7)) + " |")
    print("|---|" + "---|" * 7)
    for t in order:
        n = sum(dist[t].values())
        print(f"| {t} | " + " | ".join(f"{dist[t][k]:,} ({dist[t][k] / n * 100:.1f}%)" for k in range(7)) + " |")
    print("\n3d. All six favourites won")
    print("| Date | Track | Last leg | Pool | Base | Qualifier | Payout | Pool total | Carryover |")
    print("|---|---|---|---|---|---|---|---|---|")
    for d, t, rn, rows in sorted(all6):
        for wname, base_amt, nums, qual, pay, pool, carry in rows:
            print(f"| {d} | {t} | R{rn} | {wname} | ${base_amt:.2f} | {qual or '-'} | "
                  f"${pay:,.2f} | {pool if pool is not None else '-'} | {carry if carry is not None else '-'} |")
    n_all = len(clean)
    p_t = {t: leg_rate[t]["All legs"]["w"] / leg_rate[t]["All legs"]["n"] for t in tracks}
    exp = sum(p_t[t] ** 6 for t in per_seq)
    p = leg_rate["All tracks"]["All legs"]["w"] / leg_rate["All tracks"]["All legs"]["n"]
    print(f"\n3e. Five of six: {dist['All tracks'][5]:,} of {n_all:,} sequences "
          f"({dist['All tracks'][5] / n_all * 100:.1f}%)")
    print(f"4. All six: actual {len(all6)} of {n_all:,} ({len(all6) / n_all * 100:.2f}%); independent legs at each "
          f"track's leg rate -> expected {exp:.1f} ({exp / n_all * 100:.2f}%); at the pooled rate {p:.3f}^6 = "
          f"{p ** 6 * 100:.2f}% -> {p ** 6 * n_all:.1f}")


if __name__ == "__main__":
    main()
