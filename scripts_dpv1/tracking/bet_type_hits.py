"""Bet-type hit rates by pick source over the DED meet (read-only).

Usage: python scripts_dpv1/tracking/bet_type_hits.py [out.md]

Sources: the model (latest logged run per race, re-ranked by P(ITM) among the
horses that ran), Doug (doug_picks.csv) and Don (don_picks.csv; his alt fills a
scratched slot, as in ticket_replay.py). Scratched horses drop out and the rest
move up. Every DED card with a loaded chart and a logged model run counts.

Excluded (not pre-post picks): the model's 10/14 R1-R4 (logged after post,
PHASE_6E_LOGGING), Don's 11/04 R1 (arrived after R1 ran), Doug's MISSING,
PASS and reference-only rows (blank pick columns). Don's 11/13 picks count
(Doug's confirmation, as logged).

Grading uses the chart: win/place/show payouts from entries (a dead heat pays
both horses), exotic and Pick payout rows from exotic_payouts (a dead heat has
two rows, either order pays). A DNF horse stays in the list and cannot hit.
Pick 3/4/5 sequences are the pools the chart lists (payout rows on the last
leg). A Pick ticket counts as a hit only when it pays at full value (all legs);
a consolation payout (e.g. 4 of 5) is added to the return and listed apart.
"""
import csv, json, sqlite3, sys
from collections import defaultdict
from itertools import permutations, product
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scripts_dpv1/tracking/DED_bet_type_hits.md"
db = sqlite3.connect(f"file:{ROOT}/scripts/racing_full.db?mode=ro", uri=True)
J = """from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id
       join tracks t on t.id=rd.track_id"""

PRED = [json.loads(l) for l in open(ROOT / "scripts_dpv1/logs/predictions.jsonl", encoding="utf-8")]
PRED = [r for r in PRED if r["track"] == "DED"]
CARDS = sorted(d for d in {r["race_date"] for r in PRED} if db.execute(
    f"select count(*) {J} where t.code='DED' and rd.race_date=? and e.official_finish_pos=1", (d,)).fetchone()[0])
EXCLUDE = {"Model": {("2026-10-14", n) for n in (1, 2, 3, 4)}, "Don": {("2026-11-04", 1)}, "Doug": set()}

runners = defaultdict(list); pay = {}
q = ",".join("?" * len(CARDS))
for d, rn, pgm, wp, pp, sp, nb in db.execute(f"""select rd.race_date, r.race_num, e.program_num, e.win_payout,
        e.place_payout, e.show_payout, e.non_betting {J} where t.code='DED' and rd.race_date in ({q})""", CARDS):
    if nb:
        continue
    runners[(d, rn)].append(str(pgm)); pay[(d, rn, str(pgm))] = (wp or 0.0, pp or 0.0, sp or 0.0)
pools = defaultdict(list)
for d, rn, w, nums, qual, po in db.execute(f"""select rd.race_date, r.race_num, x.wager_name, x.winning_numbers,
        x.qualifier, x.payoff from exotic_payouts x join races r on r.id=x.race_id join race_days rd on rd.id=r.race_day_id
        join tracks t on t.id=rd.track_id where t.code='DED' and rd.race_date in ({q})
        and x.wager_name in ('Exacta','Trifecta','Superfecta','Pick3','Pick4','Pick5')""", CARDS):
    slots = [set(s.split("/")) for s in nums.split("-")]
    pools[(d, rn, w)].append((slots, int(qual.replace("correct", "")) if qual else len(slots), po))

# ---- picks
def model():
    best = {}
    for r in PRED:
        if r["race_date"] not in CARDS:
            continue
        k = (r["race_date"], r["race_num"])
        if k not in best or r["generated_at"] > best[k][0]:
            best[k] = (r["generated_at"], {})
        if r["generated_at"] == best[k][0]:
            best[k][1][r["pgm"]] = r["p_itm"]
    return {k: sorted([p for p in runners[k] if p in ps], key=lambda p: -ps[p])
            for k, (_, ps) in best.items() if runners.get(k)}

def from_csv(name, use_alt):
    out = {}
    for r in csv.DictReader(open(ROOT / f"scripts_dpv1/tracking/{name}.csv", encoding="utf-8")):
        if r["track"] != "DED" or r["race_date"] not in CARDS or (r.get("pass_flag") or "").strip() == "1":
            continue
        k = (r["race_date"], int(r["race_num"]))
        picks = [r[f"pick{i}"].strip() for i in range(1, 5) if r[f"pick{i}"].strip()]
        if not picks or not runners.get(k):
            continue
        ran = set(runners[k]); keep = [p for p in picks if p in ran]
        alt = (r.get("alt") or "").strip()
        if use_alt and alt in ran and alt not in keep and len(keep) < len(picks):
            keep.append(alt)
        out[k] = keep
    return out

SRC = {"Model": model(), "Doug": from_csv("doug_picks", False), "Don": from_csv("don_picks", True)}
for s, ex in EXCLUDE.items():
    for k in ex:
        SRC[s].pop(k, None)

# ---- grading
def ordered(k, w, combos):
    rows = pools.get((k[0], k[1], w))
    if not rows:
        return None
    return sum(po for c in combos for slots, _, po in rows
               if len(slots) == len(c) and all(h in s or "ALL" in s for h, s in zip(c, slots)))

def pick_grade(d, last, n, legs):
    rows = pools[(d, last, f"Pick{n}")]
    ret = full = cons = 0
    for combo in product(*legs):
        best = None
        for slots, qn, po in rows:
            ok = sum(1 for h, s in zip(combo, slots) if h in s or "ALL" in s)
            if ok >= qn and (best is None or qn > best[0]):
                best = (qn, po)
        if best:
            ret += best[1]
            if best[0] == max(qn for _, qn, _ in rows): full += 1
            else: cons += 1
    return ret, full, cons

BETS = [("Win ($2)", "s", 0), ("Place ($2)", "s", 1), ("Show ($2)", "s", 2),
        ("Exacta box top 2 ($1, 2 combos)", "x", ("Exacta", 2, 1.0, 2)),
        ("Trifecta box top 3 ($0.50, 6 combos)", "x", ("Trifecta", 3, 0.5, 3)),
        ("Superfecta box top 4 ($0.10, 24 combos)", "x", ("Superfecta", 4, 0.1, 4)),
        ("Pick 3 top 1 ($0.50, 1 combo)", "p", (3, 1)), ("Pick 3 top 2 ($0.50, 8 combos)", "p", (3, 2)),
        ("Pick 4 top 1 ($0.50, 1 combo)", "p", (4, 1)), ("Pick 4 top 2 ($0.50, 16 combos)", "p", (4, 2)),
        ("Pick 5 top 1 ($0.50, 1 combo)", "p", (5, 1)), ("Pick 5 top 2 ($0.50, 32 combos)", "p", (5, 2)),
        ("Extra: exacta box top 3 ($1, 6 combos)", "x", ("Exacta", 3, 1.0, 2)),
        ("Extra: trifecta box top 4 ($0.50, 24 combos)", "x", ("Trifecta", 4, 0.5, 3))]

def tally(P, races, seqs):
    """races: race keys to grade; seqs: (date, last, n) Pick sequences to grade."""
    acc = {b[0]: [0, 0, 0.0, 0.0, 0] for b in BETS}   # opps, hits, cost, return, consolations
    for name, kind, arg in BETS:
        a = acc[name]
        if kind == "s":
            for k in races:
                v = pay[(k[0], k[1], P[k][0])][arg]
                a[0] += 1; a[1] += v > 0; a[2] += 2.0; a[3] += v
        elif kind == "x":
            w, n, base, k_ = arg   # box the top n, k_ = finishing slots in the pool
            for k in races:
                if len(P[k]) < n:
                    continue
                combos = list(permutations(P[k][:n], k_))
                r = ordered(k, w, combos)
                if r is None:
                    continue
                a[0] += 1; a[1] += r > 0; a[2] += len(combos) * base; a[3] += r
        else:
            n, width = arg
            for d, last, nn in seqs:
                if nn != n:
                    continue
                legs = [P[(d, r)][:width] for r in range(last - n + 1, last + 1)]
                ret, full, cons = pick_grade(d, last, n, legs)
                nc = 1
                for l in legs: nc *= len(l)
                a[0] += 1; a[1] += full > 0; a[2] += nc * 0.5; a[3] += ret; a[4] += cons
    return acc

ALLSEQ = sorted({(d, rn, int(w[4])) for (d, rn, w) in pools if w.startswith("Pick")})
def seqs_for(keysets):
    return [(d, last, n) for d, last, n in ALLSEQ
            if all(all((d, r) in ks and ks[(d, r)] for r in range(last - n + 1, last + 1)) for ks in keysets)]

def table(acc):
    L = ["| Bet | Hits / opps | Hit rate | Cost | Return | ROI |", "|---|---:|---:|---:|---:|---:|"]
    for name, _, _ in BETS:
        o, h, c, r, cons = acc[name]
        if not o:
            L.append(f"| {name} | 0 / 0 | – | – | – | – |"); continue
        note = f" (incl. {cons} consolation{'s' if cons > 1 else ''})" if cons else ""
        L.append(f"| {name} | {h} / {o} | {h / o:.0%} | ${c:,.2f} | ${r:,.2f}{note} | {(r - c) / c:+.0%} |")
    return "\n".join(L)

res = {s: tally(P, sorted(P), seqs_for([P])) for s, P in SRC.items()}
common = sorted(set.intersection(*[set(P) for P in SRC.values()]))
cseq = seqs_for(list(SRC.values()))
cres = {s: tally(P, common, cseq) for s, P in SRC.items()}

# ---- report
days = {s: sorted({k[0] for k in P}) for s, P in SRC.items()}
o = [f"# DED meet: bet-type hit rates by pick source", "",
     f"Read-only analysis, generated by `scripts_dpv1/tracking/bet_type_hits.py`. Cards with a loaded chart: "
     f"{len(CARDS)} ({CARDS[0]} to {CARDS[-1]}). No change to the live model or DB.", "",
     ]
# Keep a hand-written "## Summary" section from the previous file (update it by hand after a rerun).
if OUT.exists():
    prev = OUT.read_text(encoding="utf-8")
    if "## Summary" in prev:
        o += [prev[prev.index("## Summary"):prev.index("## Rules")].rstrip(), ""]
o += ["## Rules", "",
     "- **Picks:** model = post-scratch top four by P(ITM) from the latest logged run per race; Doug = `doug_picks.csv`; "
     "Don = `don_picks.csv` (his alt fills a scratched slot, as in `ticket_replay.py`). Scratched horses drop out and the rest move up.",
     "- **Excluded:** the model's 10/14 R1-R4 (logged after post), Don's 11/04 R1 (arrived after R1 ran), "
     "Doug's MISSING nights, PASS races (10/23 R3, R5) and the reference-only 11/19 R1. Don's 11/13 picks count, as logged.",
     "- **Payouts:** chart figures. Win/place/show at $2; exacta $1, trifecta $0.50, superfecta $0.10, Picks $0.50. "
     "A dead heat pays both horses (and either finish order in the exotics). A DNF stays in the list and cannot hit.",
     "- **Pick 3/4/5:** only the sequences the chart lists. A sequence counts for a source only when it has picks in every leg. "
     "A hit means all legs right; consolation payouts (e.g. 4 of 5) are added to the return and shown in brackets. "
     "The 11/18 Pick pools that included the cancelled R6 drop out (no picks for that leg).",
     "- **Win/place/show** use the top pick. Boxes use the top 2/3/4; a source with fewer horses left after scratches skips that box.",
     ""]
for s in SRC:
    o += [f"## {s}", "", f"{len(SRC[s])} races on {len(days[s])} cards; {len(seqs_for([SRC[s]]))} Pick sequences.", "", table(res[s]), ""]
o += ["## Head to head: races all three picked", "",
      f"{len(common)} races on {len(sorted({k[0] for k in common}))} cards, and {len(cseq)} Pick sequences where all three had every leg.", ""]
H = ["| Bet | " + " | ".join(f"{s} hits/opps" for s in SRC) + " | " + " | ".join(f"{s} ROI" for s in SRC) + " |",
     "|---|" + "---:|" * (2 * len(SRC))]
for name, _, _ in BETS:
    hs = [f"{cres[s][name][1]} / {cres[s][name][0]}" for s in SRC]
    rs = [f"{(cres[s][name][3] - cres[s][name][2]) / cres[s][name][2]:+.0%}" if cres[s][name][2] else "–" for s in SRC]
    H.append(f"| {name} | " + " | ".join(hs) + " | " + " | ".join(rs) + " |")
o += H + [""]
OUT.write_text("\n".join(o) + "\n", encoding="utf-8")
print(OUT.read_text(encoding="utf-8"))
