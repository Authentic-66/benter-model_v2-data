"""Read-only follow-up to pick6_favs.py (2026-12-11): are favourites in multi-race legs weaker but fairly priced,
or worse than their odds say?
  Part 1: Pick 6 legs (all tracks) vs other races at the same tracks.
  Part 2: DED Pick 4 and Pick 5 legs vs DED races that are not a leg of any Pick 4 / Pick 5.
Not a model, not a betting rule: the model is on HOLD (scripts_dpv1/HOLD_STATUS.md). Opens the live DB read-only.

Rules (sequence finding, betting interests, winners, favourites as in pick6_favs.py)
- A sequence = all rows of one pool on one race (the payout sits on the last leg); legs = the k races ending there.
  Clean only if every leg is charted with a winner and final odds, and a row's k-part winning numbers contain each
  leg's winner ('ALL' matches; '/' lists several) or a 'RACESa-b' qualifier names exactly those races.
- Favourite bets: every interest at the lowest final odds is a $2 win bet (a tie = two bets). Win rate by leg in the
  "favourite won" tables uses pick6_favs.py's rule (a leg counts if any tied favourite won).
- Implied win % = the favourite's share of the race's 1/(odds+1) total (takeout and breakage removed), so
  actual minus implied near 0 = the tote priced favourites fairly; below 0 = they win less than their price says.
  90% interval = mean(won - implied) +/- 1.645 * sd / sqrt(n).
- $2 win ROI from entries.win_payout ($2 base; dead heats as paid).

    python scripts_dpv1/analysis/pick_favs_value.py
"""
import collections
import math
import re
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "scripts" / "racing_full.db"


def interest(p):
    return re.sub(r"[A-Za-z]+$", "", str(p).strip())


class Data:
    def __init__(self, c):
        self.c = c
        self.meta, self.card = {}, {}
        for rid, day, t, d, rn in c.execute(
                "select r.id, d.id, t.code, d.race_date, r.race_num from races r "
                "join race_days d on d.id=r.race_day_id join tracks t on t.id=d.track_id"):
            self.meta[rid] = (day, t, d, rn)
            self.card[(day, rn)] = rid
        self.odds = collections.defaultdict(dict)
        self.winners = collections.defaultdict(set)
        self.pay = collections.defaultdict(dict)
        for rid, pgm, fp, ofp, o, wp, nb in c.execute(
                "select race_id, program_num, finish_pos, official_finish_pos, final_odds, win_payout, non_betting "
                "from entries"):
            if nb:
                continue
            i = interest(pgm)
            if o is not None:
                self.odds[rid][i] = min(o, self.odds[rid].get(i, o))
            if (ofp if ofp is not None else fp) == 1:
                self.winners[rid].add(i)
                if wp:
                    self.pay[rid][i] = max(wp, self.pay[rid].get(i, 0))

    def usable(self, rid):
        o, w = self.odds.get(rid), self.winners.get(rid)
        return bool(o and w and w <= set(o) and all(self.pay[rid].get(i) for i in w))

    def fav_bets(self, rid):
        """[(odds, implied share, won, $ returned)] for each favourite interest."""
        o = self.odds[rid]
        lo = min(o.values())
        tot = sum(1 / (v + 1) for v in o.values())
        return [(lo, (1 / (lo + 1)) / tot, i in self.winners[rid], self.pay[rid].get(i, 0.0))
                for i, v in o.items() if v == lo]

    def sequences(self, like, k, track=None):
        seqs = collections.defaultdict(list)
        for rid, nums, qual, base, pay, wname in self.c.execute(
                "select race_id, winning_numbers, qualifier, base_amount, payoff, wager_name from exotic_payouts "
                "where wager_name like ?", (like,)):
            if rid in self.meta and (track is None or self.meta[rid][1] == track):
                seqs[rid].append((nums or "", qual or "", base, pay, wname))
        skips, clean, all_legs = collections.Counter(), [], set()
        for last, rows in seqs.items():
            day, t, d, rn = self.meta[last]
            legs = [self.card.get((day, n)) for n in range(rn - k + 1, rn + 1)]
            all_legs.update(x for x in legs if x)
            if rn < k or None in legs:
                skips["leg race missing"] += 1
                continue
            if not all(self.usable(x) for x in legs):
                skips["leg without winner/odds/payout"] += 1
                continue
            ok = False
            for nums, qual, *_ in rows:
                m = re.fullmatch(r"RACES(\d+)-(\d+)", qual)
                if m and (int(m.group(1)), int(m.group(2))) == (rn - k + 1, rn):
                    ok = True
                parts = re.sub(r"\(.*$", "", nums).split("-")
                if len(parts) == k and all(
                        p.strip().upper() == "ALL" or self.winners[leg] & {interest(x) for x in p.split("/")}
                        for p, leg in zip(parts, legs)):
                    ok = True
            if not ok:
                skips["numbers do not match the races"] += 1
                continue
            clean.append((last, legs, rows))
        return len(seqs), clean, skips, all_legs


def value_row(name, bets, races):
    n = len(bets)
    if not n:
        return f"| {name} | 0 | | | | | | |"
    d = [w - imp for _, imp, w, _ in bets]
    m = sum(d) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) if n > 1 else 0
    h = 1.645 * sd / math.sqrt(n)
    imp = sum(b[1] for b in bets) / n
    act = sum(b[2] for b in bets) / n
    ret = sum(b[3] for b in bets)
    return (f"| {name} | {races:,} | {sum(b[0] for b in bets) / n:.2f} | {imp * 100:.1f}% | {act * 100:.1f}% | "
            f"{m * 100:+.1f} pts ({(m - h) * 100:+.1f} to {(m + h) * 100:+.1f}) | {(ret - 2 * n) / (2 * n) * 100:+.1f}% |")


VHDR = ("| {} | Races | Fav avg final odds | Implied win % | Actual win % | Actual - implied (90% interval) | $2 win ROI |\n"
        "|---|---|---|---|---|---|---|")


def analyse(D, like, k, label, track=None):
    found, clean, skips, all_legs = D.sequences(like, k, track)
    tracks = sorted({D.meta[x][1] for x, _, _ in clean})
    print(f"\n## {label}: {found} sequences found, {len(clean)} clean, {sum(skips.values())} skipped "
          f"({', '.join(f'{a} {b}' for a, b in skips.items()) or 'none'})")
    by_leg = collections.defaultdict(list)
    races_leg = collections.Counter()
    favwin = collections.defaultdict(lambda: [0, 0])
    dist = collections.Counter()
    allfav = []
    for last, legs, rows in clean:
        won = 0
        for j, leg in enumerate(legs, 1):
            b = D.fav_bets(leg)
            w = any(x[2] for x in b)
            won += w
            for key in (j, "All legs"):
                by_leg[key] += b
                races_leg[key] += 1
                favwin[key][0] += w
                favwin[key][1] += 1
        dist[won] += 1
        if won == k:
            allfav.append((D.meta[last][2], D.meta[last][1], D.meta[last][3], rows))
    other, n_other = [], 0
    ow = [0, 0]
    for rid, (day, t, d, rn) in D.meta.items():
        if t in tracks and rid not in all_legs and D.usable(rid):
            b = D.fav_bets(rid)
            other += b
            n_other += 1
            ow[0] += any(x[2] for x in b)
            ow[1] += 1
    scope = track or "same tracks"
    # Coverage: a sequence exists only where the chart has a payout row for the pool. If most race days have none,
    # the sequences we hold are a selected sample (2026-12-11: Pick 6 rows on ~1 day in 4, avg payouts huge).
    days = collections.defaultdict(set)
    for rid, (day, t, d, rn) in D.meta.items():
        if t in tracks and D.usable(rid):
            days[t].add(day)
    seqdays = collections.defaultdict(set)
    for last, _, _ in clean:
        seqdays[D.meta[last][1]].add(D.meta[last][0])
    print("\nCoverage (race days with a clean sequence / charted race days): "
          + ", ".join(f"{t} {len(seqdays[t])}/{len(days[t])}" for t in tracks))
    on_days = {D.meta[x][0] for x, _, _ in clean}
    sd = [r for r, (day, t, d, rn) in D.meta.items() if day in on_days and r not in all_legs and D.usable(r)]
    sw = sum(any(b[2] for b in D.fav_bets(r)) for r in sd)
    print(f"Non-leg races on the SAME days as a sequence: favourite won {sw}/{len(sd)} = "
          f"{sw / len(sd) * 100:.1f}%" if sd else "Non-leg races on the same days: none")
    print(f"\nFavourite won the leg (tied favourites: any won) vs non-leg races ({scope})")
    print("| " + " | ".join([f"Leg {j}" for j in range(1, k + 1)] + ["All legs", "Non-leg races"]) + " |")
    print("|" + "---|" * (k + 2))
    cells = [f"{favwin[j][0] / favwin[j][1] * 100:.1f}%" for j in range(1, k + 1)]
    cells += [f"{favwin['All legs'][0] / favwin['All legs'][1] * 100:.1f}%", f"{ow[0] / ow[1] * 100:.1f}% ({ow[1]:,})"]
    print("| " + " | ".join(cells) + " |")
    print("\nFavourite price vs result (each tied favourite = one $2 bet)")
    print(VHDR.format("Group"))
    for j in range(1, k + 1):
        print(value_row(f"Leg {j}", by_leg[j], races_leg[j]))
    print(value_row("**All legs**", by_leg["All legs"], races_leg["All legs"]))
    print(value_row(f"**Non-leg races ({scope})**", other, n_other))
    n = len(clean)
    print("\nFavourites winning per sequence")
    print("| " + " | ".join(f"{j} of {k}" for j in range(k + 1)) + " |")
    print("|" + "---|" * (k + 1))
    print("| " + " | ".join(f"{dist[j]:,} ({dist[j] / n * 100:.1f}%)" for j in range(k + 1)) + " |")
    p = favwin["All legs"][0] / favwin["All legs"][1]
    print(f"\nAll {k} favourites: {len(allfav)} of {n:,} ({len(allfav) / n * 100:.2f}%); "
          f"independent legs at {p:.3f} -> expected {p ** k * n:.1f}")
    if allfav:
        print("| Date | Track | Last leg | Pool | Base | Qualifier | Payout |\n|---|---|---|---|---|---|---|")
        for d, t, rn, rows in sorted(allfav):
            for nums, qual, base, pay, wname in rows:
                print(f"| {d} | {t} | R{rn} | {wname} | ${base:.2f} | {qual or '-'} | ${pay:,.2f} |")
    return clean


def main():
    D = Data(sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True))
    print("# Part 1 - Pick 6 (all tracks)")
    analyse(D, "Pick6%", 6, "Pick 6, all tracks")
    print("\n# Part 2 - DED Pick 4 and Pick 5")
    analyse(D, "Pick4%", 4, "DED Pick 4", "DED")
    analyse(D, "Pick5%", 5, "DED Pick 5", "DED")


if __name__ == "__main__":
    main()
