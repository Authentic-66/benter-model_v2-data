"""Read-only follow-up to box14.py (2026-12-11): $1 exacta box of program #1 and #4 at DED, split by race type
and field size, plus a $1 exacta box of the top two betting favourites (final odds) on the same DED maiden races.

Not a model, not a betting rule: the model is on HOLD (scripts_dpv1/HOLD_STATUS.md). Opens the live DB read-only.

Rules
- Results = the official Exacta/Perfecta payouts in exotic_payouts, so DQs and dead heats count as they paid.
  A race counts once; the payout is normalised to a $1 base.
- Betting interest = program number without its letter (1A runs as 1), on both the entries and the payout side.
- Field size = races.field_size (starters in the chart; equals the entries count on every DED race).
- Random-chance rate = 2 / (n(n-1)) with n = betting interests in the race: the hit rate if the order were random.
- $1 box = $2 a race (both orders), bought only in races where both horses (interests) ran.
- Favourites = the two betting interests with the lowest final odds (ties broken by program number;
  races with a tie across 2nd/3rd are counted and reported).

    python scripts_dpv1/analysis/box14_ded_split.py
"""
import collections
import re
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "scripts" / "racing_full.db"
TRACK = "DED"


def interest(p):
    return re.sub(r"[A-Za-z]+$", "", str(p).strip())


def main():
    c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    races = {}
    for rid, rtype, fs in c.execute(
            "select r.id, r.race_type, r.field_size from races r join race_days d on d.id=r.race_day_id "
            "join tracks t on t.id=d.track_id where t.code=?", (TRACK,)):
        races[rid] = (rtype or "", fs)

    ex = collections.defaultdict(list)
    for rid, nums, base, pay in c.execute(
            "select race_id, winning_numbers, base_amount, payoff from exotic_payouts "
            "where wager_name in ('Exacta','Perfecta')"):
        if rid in races and nums and pay and base:
            parts = [interest(x) for x in nums.strip().split("-")]
            if len(parts) == 2:
                ex[rid].append((tuple(parts), pay / base))

    odds = collections.defaultdict(dict)  # race -> interest -> lowest final odds
    for rid, pgm, o in c.execute("select race_id, program_num, final_odds from entries"):
        if rid in ex and o is not None:
            i = interest(pgm)
            odds[rid][i] = min(o, odds[rid].get(i, o))

    def new():
        return dict(races=0, hits=0, ret=0.0, exp=0.0)

    def add(a, n, combos, pair):
        a["races"] += 1
        a["exp"] += 2 / (n * (n - 1))
        pays = [p for (w1, w2), p in combos if {w1, w2} == set(pair) and w1 != w2]
        if pays:
            a["hits"] += 1
            a["ret"] += max(pays)

    def rtype_group(t):
        if t == "MAIDENSPECIALWEIGHT":
            return "Maiden special weight"
        if t == "MAIDENCLAIMING":
            return "Maiden claiming"
        return "All other races"

    def fs_group(fs):
        return "7 or fewer" if fs <= 7 else ("8-9" if fs <= 9 else "10 or more")

    box_type, box_fs, box_tot = collections.defaultdict(new), collections.defaultdict(new), new()
    fav, box_maiden = collections.defaultdict(new), collections.defaultdict(new)
    fav_ties = collections.Counter()
    no_type = 0
    for rid, combos in ex.items():
        rtype, fs = races[rid]
        ints = odds[rid]
        n = len(ints)
        if n < 2:
            continue
        no_type += rtype == ""
        tg, fg = rtype_group(rtype), fs_group(fs)
        maiden = tg != "All other races"
        if "1" in ints and "4" in ints:
            for a in (box_type[tg], box_fs[fg], box_tot):
                add(a, n, combos, ("1", "4"))
            if maiden:
                add(box_maiden[tg], n, combos, ("1", "4"))
                add(box_maiden["All maiden races"], n, combos, ("1", "4"))
        if maiden:
            ranked = sorted(ints.items(), key=lambda kv: (kv[1], int(kv[0]) if kv[0].isdigit() else 99))
            top2 = (ranked[0][0], ranked[1][0])
            if n > 2 and ranked[1][1] == ranked[2][1]:
                fav_ties[tg] += 1
            add(fav[tg], n, combos, top2)
            add(fav["All maiden races"], n, combos, top2)

    hdr = ("| {} | Races (both ran) | Hits | Hit rate | Random-chance rate | Avg $1 payout | $1 box ROI |\n"
           "|---|---|---|---|---|---|---|")

    def row(name, a):
        r = a["races"]
        cost = 2 * r
        return (f"| {name} | {r:,} | {a['hits']:,} | {a['hits'] / r * 100:.2f}% | {a['exp'] / r * 100:.2f}% | "
                f"${(a['ret'] / a['hits'] if a['hits'] else 0):,.2f} | {(a['ret'] - cost) / cost * 100:+.1f}% |")

    print(f"DED, all charted races with an exacta result ({len(ex):,}; {no_type} with no race type -> 'All other')\n")
    print("1-4 box by race type"); print(hdr.format("Race type"))
    for g in ("Maiden special weight", "Maiden claiming", "All other races"):
        print(row(g, box_type[g]))
    print(row("**All DED**", box_tot))
    print("\n1-4 box by field size (starters)"); print(hdr.format("Field size"))
    for g in ("7 or fewer", "8-9", "10 or more"):
        print(row(g, box_fs[g]))
    print(row("**All DED**", box_tot))
    print("\nMaiden races: top-two-favourite box vs 1-4 box")
    print("| Group | Box | Races | Hits | Hit rate | Random-chance rate | Avg $1 payout | $1 box ROI |\n"
          "|---|---|---|---|---|---|---|---|")
    for g in ("Maiden special weight", "Maiden claiming", "All maiden races"):
        for label, a in (("Top 2 favourites", fav[g]), ("#1 & #4", box_maiden[g])):
            print(row(f"{g} | {label}", a))
    print(f"\nFavourite ties across 2nd/3rd (broken by program number): "
          f"MSW {fav_ties['Maiden special weight']}, MCL {fav_ties['Maiden claiming']}")

    # --- Morning-line favourites (added 2026-12-11) -------------------------------------------------------------
    # Charts carry no morning line; the only DED ML on record is pp_entries_raw (PP files, DED cards from
    # 2026-10-10). So this section covers only charted DED maiden races in that window, and shows the final-odds
    # favourite box on the SAME races for a like-for-like comparison. Favourites are picked among the horses that
    # started (a scratched ML favourite is not a bet); a race is used only if every starter has an ML.
    key = {}
    for rid, d, rn in c.execute(
            "select r.id, d.race_date, r.race_num from races r join race_days d on d.id=r.race_day_id "
            "join tracks t on t.id=d.track_id where t.code=?", (TRACK,)):
        key[(d, rn)] = rid
    ml = collections.defaultdict(dict)  # race -> interest -> lowest ML (decimal)
    for d, rn, pgm, m in c.execute(
            "select race_date, race_num, program_num, pp_ml_decimal from pp_entries_raw where track=?", (TRACK,)):
        rid = key.get((d, rn))
        if rid in ex and m is not None:
            i = interest(pgm)
            ml[rid][i] = min(m, ml[rid].get(i, m))
    mlfav, mlfin = collections.defaultdict(new), collections.defaultdict(new)
    ml_ties, ml_missing, ml_dates = collections.Counter(), 0, set()
    for rid in ml:
        tg = rtype_group(races[rid][0])
        ints = odds[rid]
        n = len(ints)
        if tg == "All other races" or n < 2:
            continue
        if any(i not in ml[rid] for i in ints):
            ml_missing += 1
            continue
        pnum = lambda i: int(i) if i.isdigit() else 99
        ranked = sorted(ints, key=lambda i: (ml[rid][i], pnum(i)))
        if n > 2 and ml[rid][ranked[1]] == ml[rid][ranked[2]]:
            ml_ties[tg] += 1
        fin = sorted(ints.items(), key=lambda kv: (kv[1], pnum(kv[0])))
        for g in (tg, "All maiden races"):
            add(mlfav[g], n, ex[rid], (ranked[0], ranked[1]))
            add(mlfin[g], n, ex[rid], (fin[0][0], fin[1][0]))
        ml_dates.add(next(d for (d, rn), r in key.items() if r == rid))
    span = f"{min(ml_dates)} to {max(ml_dates)}" if ml_dates else "none"
    print(f"\nMaiden races with a morning line on record (PP files; {len(ml_dates)} cards, {span}): "
          f"top-two MORNING-LINE favourite box vs top-two final-odds favourite box on the same races")
    print("| Group | Box | Races | Hits | Hit rate | Random-chance rate | Avg $1 payout | $1 box ROI |\n"
          "|---|---|---|---|---|---|---|---|")
    for g in ("Maiden special weight", "Maiden claiming", "All maiden races"):
        for label, a in (("Top 2 ML favourites", mlfav[g]), ("Top 2 final-odds favourites", mlfin[g])):
            print(row(f"{g} | {label}", a) if a["races"] else f"| {g} | {label} | 0 | | | | | |")
    print(f"\nML ties across 2nd/3rd (broken by lower program number): MSW {ml_ties['Maiden special weight']}, "
          f"MCL {ml_ties['Maiden claiming']}; maiden races skipped for a starter with no ML: {ml_missing}")


if __name__ == "__main__":
    main()
