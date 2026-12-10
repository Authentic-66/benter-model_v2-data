"""Random control, meet simulation (information only; Doug 2026-12-09). Read-only.

    python scripts_dpv1/tracking/random_meet_sim.py [--to 2026-12-05] [--n 10000]

For each pick source (Doug, Don, Model) take exactly the DED races it has logged and graded (same rules as
bet_type_hits.py: record run, excluded runs, built-after-post cards, Don 11/04 R1, the model's 10/14 R1-R4,
Doug's PASS / MISSING rows), and simulate 10,000 random pick sets on those races: each race's random order
over the horses that ran (a random order of the whole card with post-scratch promotion is the same thing).
Per set: top-pick win %, ITM % (official finish 1-3), $2 win ROI (chart payouts; a dead heat pays as
charted), and the $1 top-2 exacta box ROI (2 combos, chart exacta payouts; races with no exacta payout
row are left out for random and the source alike). Reports the median and 5th / 95th percentiles, and each
source's own value with its percentile against random (share of random sets below it, ties half).
"""
import argparse, csv, json, sqlite3, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts_dpv1/tracking"))
from excluded_runs import built_after_post, is_excluded  # noqa: E402

J = """from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id"""


def main():
    a = argparse.ArgumentParser(); a.add_argument("--to", default="2026-12-05"); a.add_argument("--n", type=int, default=10000)
    g = a.parse_args()
    db = sqlite3.connect(f"file:{ROOT}/scripts/racing_full.db?mode=ro", uri=True)
    PRED = [json.loads(l) for l in open(ROOT / "scripts_dpv1/logs/predictions.jsonl", encoding="utf-8")]
    PRED = [r for r in PRED if r["track"] == "DED" and r["race_date"] <= g.to]
    CARDS = sorted(d for d in {r["race_date"] for r in PRED} if db.execute(
        f"select count(*) {J} where t.code='DED' and rd.race_date=? and e.official_finish_pos=1", (d,)).fetchone()[0])
    q = ",".join("?" * len(CARDS))
    run = defaultdict(dict)       # race -> pgm -> (win payout, itm)
    for d, rn, pgm, off, wp, nb in db.execute(f"""select rd.race_date, r.race_num, e.program_num, e.official_finish_pos,
            e.win_payout, e.non_betting {J} where t.code='DED' and rd.race_date in ({q})""", CARDS):
        if not nb:
            run[(d, rn)][str(pgm)] = (wp or 0.0, int(off is not None and off <= 3))
    ex = defaultdict(list)        # race -> [(set of 1st, set of 2nd, payoff per $1)]
    for d, rn, nums, po in db.execute(f"""select rd.race_date, r.race_num, x.winning_numbers, x.payoff from exotic_payouts x
            join races r on r.id=x.race_id join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id
            where t.code='DED' and rd.race_date in ({q}) and x.wager_name='Exacta'""", CARDS):
        s = [set(v.split("/")) for v in nums.split("-")]
        if len(s) == 2:
            ex[(d, rn)].append((s[0], s[1], po))

    def box2(k, a_, b_):
        return sum(po for f, s_, po in ex[k] for x, y in ((a_, b_), (b_, a_)) if x in f and y in s_)

    # ---- the sources' post-scratch lists (bet_type_hits.py rules)
    best = {}
    for r in PRED:
        if r["race_date"] not in CARDS or is_excluded(r):
            continue
        k = (r["race_date"], r["race_num"])
        if k not in best or r["generated_at"] > best[k][0]:
            best[k] = (r["generated_at"], {})
        if r["generated_at"] == best[k][0]:
            best[k][1][r["pgm"]] = r["p_itm"]
    SRC = {"Model": {}, "Doug": {}, "Don": {}}
    for k, (gen, ps) in best.items():
        if not built_after_post(k[0], gen) and run.get(k):
            SRC["Model"][k] = sorted([p for p in run[k] if p in ps], key=lambda p: -ps[p])
    for name, src, use_alt in (("doug_picks", "Doug", False), ("don_picks", "Don", True)):
        for r in csv.DictReader(open(ROOT / f"scripts_dpv1/tracking/{name}.csv", encoding="utf-8")):
            if r["track"] != "DED" or r["race_date"] not in CARDS or (r.get("pass_flag") or "").strip() == "1":
                continue
            k = (r["race_date"], int(r["race_num"]))
            picks = [r[f"pick{i}"].strip() for i in range(1, 5) if r[f"pick{i}"].strip()]
            if not picks or not run.get(k):
                continue
            keep = [p for p in picks if p in run[k]]
            alt = (r.get("alt") or "").strip()
            if use_alt and alt in run[k] and alt not in keep and len(keep) < len(picks):
                keep.append(alt)
            SRC[src][k] = keep
    for s, ks in {"Model": [("2026-10-14", n) for n in (1, 2, 3, 4)], "Don": [("2026-11-04", 1)]}.items():
        for k in ks:
            SRC[s].pop(k, None)

    rng = np.random.default_rng(20261209)
    out = {}
    for s, P in SRC.items():
        races = sorted(k for k in P if P[k])
        N = g.n
        wins = np.zeros(N); itm = np.zeros(N); wpay = np.zeros(N)
        exr = np.zeros(N); exn = 0
        act = {"wins": 0, "itm": 0, "wpay": 0.0, "exr": 0.0, "exn": 0}
        for k in races:
            pg = list(run[k]); n = len(pg)
            wp = np.array([run[k][p][0] for p in pg]); it = np.array([run[k][p][1] for p in pg])
            i = rng.integers(0, n, N)
            wins += wp[i] > 0; itm += it[i]; wpay += wp[i]
            top = P[k][0]
            act["wins"] += run[k][top][0] > 0; act["itm"] += run[k][top][1]; act["wpay"] += run[k][top][0]
            if ex[k] and n >= 2:
                M = np.array([[box2(k, pg[x], pg[y]) if x != y else 0.0 for y in range(n)] for x in range(n)])
                i2 = rng.integers(0, n, N); j2 = rng.integers(0, n - 1, N); j2 = j2 + (j2 >= i2)
                exr += M[i2, j2]; exn += 1
                if len(P[k]) >= 2:
                    act["exr"] += box2(k, P[k][0], P[k][1]); act["exn"] += 1
        R = len(races)
        sims = {"win %": wins / R, "ITM %": itm / R, "$2 win ROI": wpay / (2.0 * R) - 1,
                "top-2 exacta box ROI": exr / (2.0 * exn) - 1 if exn else np.full(N, np.nan)}
        own = {"win %": act["wins"] / R, "ITM %": act["itm"] / R, "$2 win ROI": act["wpay"] / (2.0 * R) - 1,
               "top-2 exacta box ROI": act["exr"] / (2.0 * act["exn"]) - 1 if act["exn"] else np.nan}
        out[s] = {"races": R, "cards": len({k[0] for k in races}), "exacta_races_random": exn, "exacta_races_source": act["exn"]}
        for m, v in sims.items():
            o = own[m]
            pct = float(((v < o).sum() + 0.5 * (v == o).sum()) / N)
            out[s][m] = {"random_median": float(np.median(v)), "random_p5": float(np.percentile(v, 5)),
                         "random_p95": float(np.percentile(v, 95)), "source": float(o), "percentile_vs_random": pct}
    print(json.dumps({"cards": [CARDS[0], CARDS[-1], len(CARDS)], "sims": g.n, "results": out}, indent=1))


if __name__ == "__main__":
    main()
