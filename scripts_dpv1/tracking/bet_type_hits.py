"""Bet-type hit rates by pick source over the DED meet (read-only).

Usage: python scripts_dpv1/tracking/bet_type_hits.py [out.md]

Sources: the model (latest logged run per race, re-ranked by P(ITM) among the
horses that ran), Doug (doug_picks.csv), Don (don_picks.csv; his alt fills a
scratched slot, as in ticket_replay.py) and, from 12/09, Random (random_picks.csv,
a control group; the next horse in its random order fills a scratch). For win/place/show and the boxes,
scratched horses drop out and the rest move up. Pick 3/4/5 follow the track's
scratch rule instead (Doug, 2026-11-21): each leg uses the list as made, before
scratches (no alt, no move-up), and a scratched pick runs as the post-time
favourite (the chart's *); two picks on the same horse are two combinations.
Every DED card with a loaded chart and a logged model run counts.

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
EXCLUDE = {"Model": {("2026-10-14", n) for n in (1, 2, 3, 4)}, "Don": {("2026-11-04", 1)}, "Doug": set(), "Random": set()}
# Record run = latest logged run not in excluded_runs.csv. A card whose record run was
# built after the races has no model picks before post (Don's and Doug's still count).
from excluded_runs import built_after_post, is_excluded
AFTER_POST = {}   # card -> record run time, for cards whose model run was built after post

runners = defaultdict(list); pay = {}; favs = defaultdict(list)
q = ",".join("?" * len(CARDS))
for d, rn, pgm, wp, pp, sp, nb, isf in db.execute(f"""select rd.race_date, r.race_num, e.program_num, e.win_payout,
        e.place_payout, e.show_payout, e.non_betting, e.is_favorite {J} where t.code='DED' and rd.race_date in ({q})""", CARDS):
    if nb:
        continue
    runners[(d, rn)].append(str(pgm)); pay[(d, rn, str(pgm))] = (wp or 0.0, pp or 0.0, sp or 0.0)
    if isf:
        favs[(d, rn)].append(str(pgm))
FAV = {k: (v[0] if len(v) == 1 else None) for k, v in favs.items()}
BADFAV = sorted(k for k in runners if FAV.get(k) is None)   # reported; a Pick leg there is not substituted

def pick_leg(k, picks):
    """Track rule for multi-race bets: a scratched pick runs as the post-time favourite."""
    ran = set(runners.get(k, [])); f = FAV.get(k)
    return [p if p in ran else f for p in picks if p in ran or f]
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
        if r["race_date"] not in CARDS or is_excluded(r):
            continue
        k = (r["race_date"], r["race_num"])
        if k not in best or r["generated_at"] > best[k][0]:
            best[k] = (r["generated_at"], {})
        if r["generated_at"] == best[k][0]:
            best[k][1][r["pgm"]] = r["p_itm"]
    for k, (g, _) in list(best.items()):
        if built_after_post(k[0], g):
            AFTER_POST[k[0]] = g; del best[k]
    for k, (_, ps) in best.items():
        if runners.get(k):
            RAW["Model"][k] = sorted(ps, key=lambda p: -ps[p])   # full field as logged (Pick tickets)
    return {k: sorted([p for p in runners[k] if p in ps], key=lambda p: -ps[p])
            for k, (_, ps) in best.items() if runners.get(k)}

RAW = {"Model": {}, "Doug": {}, "Don": {}, "Random": {}}   # lists as made, before scratches (Pick tickets)

def from_csv(name, use_alt, src):
    out = {}
    for r in csv.DictReader(open(ROOT / f"scripts_dpv1/tracking/{name}.csv", encoding="utf-8")):
        if r["track"] != "DED" or r["race_date"] not in CARDS or (r.get("pass_flag") or "").strip() == "1":
            continue
        k = (r["race_date"], int(r["race_num"]))
        picks = [r[f"pick{i}"].strip() for i in range(1, 5) if r[f"pick{i}"].strip()]
        if not picks or not runners.get(k):
            continue
        RAW[src][k] = picks
        ran = set(runners[k]); keep = [p for p in picks if p in ran]
        alt = (r.get("alt") or "").strip()
        if use_alt and alt in ran and alt not in keep and len(keep) < len(picks):
            keep.append(alt)
        out[k] = keep
    return out

def random_src():
    """Random control (from 12/09, random_picks.py): full random order made before post; post-scratch
    promotion = the next horse in that order. Pick tickets use its top 1/2 as made, like the others."""
    out = {}
    f = ROOT / "scripts_dpv1/tracking/random_picks.csv"
    if not f.exists():
        return out
    for r in csv.DictReader(open(f, encoding="utf-8")):
        k = (r["race_date"], int(r["race_num"]))
        if r["track"] != "DED" or r["race_date"] not in CARDS or not runners.get(k):
            continue
        order = r["order"].split("-")
        RAW["Random"][k] = order[:4]
        out[k] = [p for p in order if p in set(runners[k])]
    return out

SRC = {"Model": model(), "Doug": from_csv("doug_picks", False, "Doug"), "Don": from_csv("don_picks", True, "Don"),
       "Random": random_src()}
H2H = ["Model", "Doug", "Don"]   # head to head and the "any list" pool: Random is a control, not in them
for s, ex in EXCLUDE.items():
    for k in ex:
        SRC[s].pop(k, None); RAW[s].pop(k, None)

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

def tally(P, races, seqs, R):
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
                legs = [pick_leg((d, r), R[(d, r)][:width]) for r in range(last - n + 1, last + 1)]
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

res = {s: tally(P, sorted(P), seqs_for([RAW[s]]), RAW[s]) for s, P in SRC.items()}
common = sorted(set.intersection(*[set(SRC[s]) for s in H2H]))
cseq = seqs_for([RAW[s] for s in H2H])
cres = {s: tally(SRC[s], common, cseq, RAW[s]) for s in H2H}
if BADFAV:
    print("races without exactly one chart favourite (Pick legs not substituted):", BADFAV)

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
     "Don = `don_picks.csv` (his alt fills a scratched slot, as in `ticket_replay.py`); Random = `random_picks.csv` (control group from 12/09: "
     "a full random order per race made before post, seed recorded; a scratched horse's place goes to the next in its random order; "
     "not in the head to head, consensus or any registered test). For win/place/show and the boxes, scratched horses drop out and the rest move up.",
     "- **Excluded:** the model's 10/14 R1-R4 (logged after post), " + "".join(
         f"the model's {d[5:7]}/{d[8:10]} card (built after post, {g[5:7]}/{g[8:10]} {g[11:16]}), " for d, g in sorted(AFTER_POST.items())) + "Don's 11/04 R1 (arrived after R1 ran), "
     "Doug's MISSING nights, PASS races (10/23 R3, R5) and the reference-only 11/19 R1. Don's 11/13 picks count, as logged.",
     "- **Payouts:** chart figures. Win/place/show at $2; exacta $1, trifecta $0.50, superfecta $0.10, Picks $0.50. "
     "A dead heat pays both horses (and either finish order in the exotics). A DNF stays in the list and cannot hit.",
     "- **Pick 3/4/5:** only the sequences the chart lists. A sequence counts for a source only when it has picks in every leg. "
     "**Scratches follow the track's rule** (Doug, 2026-11-21): each leg uses the top one or two as made, before scratches "
     "(no alt, no move-up), and a scratched pick runs as the post-time favourite (the chart's `*`). "
     "Two picks on the same horse are two combinations, and both pay. "
     "A hit means all legs right; consolation payouts (e.g. 4 of 5) are added to the return and shown in brackets. "
     "The 11/18 Pick pools that included the cancelled R6 drop out (no picks for that leg).",
     "- **Win/place/show** use the top pick. Boxes use the top 2/3/4; a source with fewer horses left after scratches skips that box.",
     ""]
for s in SRC:
    o += [f"## {s}", "", f"{len(SRC[s])} races on {len(days[s])} cards; {len(seqs_for([RAW[s]]))} Pick sequences.", "", table(res[s]), ""]
o += ["## Head to head: races all three picked", "",
      f"{len(common)} races on {len(sorted({k[0] for k in common}))} cards, and {len(cseq)} Pick sequences where all three had every leg.", ""]
H = ["| Bet | " + " | ".join(f"{s} hits/opps" for s in H2H) + " | " + " | ".join(f"{s} ROI" for s in H2H) + " |",
     "|---|" + "---:|" * (2 * len(H2H))]
for name, _, _ in BETS:
    hs = [f"{cres[s][name][1]} / {cres[s][name][0]}" for s in H2H]
    rs = [f"{(cres[s][name][3] - cres[s][name][2]) / cres[s][name][2]:+.0%}" if cres[s][name][2] else "–" for s in H2H]
    H.append(f"| {name} | " + " | ".join(hs) + " | " + " | ".join(rs) + " |")
o += H + [""]

# ---- breakdowns (place, show, top-2 exacta box) -----------------------------
odds, rtype = {}, {}
for d, rn, pgm, fo, rt in db.execute(f"""select rd.race_date, r.race_num, e.program_num, e.final_odds, r.race_type
        {J} where t.code='DED' and rd.race_date in ({q}) and coalesce(e.non_betting,0)=0""", CARDS):
    odds[(d, rn, str(pgm))] = fo; rtype[(d, rn)] = rt or ""

def oband(o_):
    return ("under 2/1" if o_ < 2 else "2/1 to under 4/1" if o_ < 4 else "4/1 to under 8/1" if o_ < 8 else "8/1 and up")
def fband(n):
    return "7 or fewer" if n <= 7 else "8-9" if n <= 9 else "10 or more"
OB = ["under 2/1", "2/1 to under 4/1", "4/1 to under 8/1", "8/1 and up"]
FB = ["7 or fewer", "8-9", "10 or more"]
RB = ["maiden", "non-maiden"]

def outcomes(P, k):
    """(place return, show return, exacta-box-2 return or None) for $2 / $2 / 2 x $1."""
    top = P[k][0]; v = pay[(k[0], k[1], top)]
    ex = ordered(k, "Exacta", list(permutations(P[k][:2]))) if len(P[k]) >= 2 else None
    return v[1], v[2], ex

def brow(label, rets):
    """rets: list of returns on a $2 stake. Hits, rate, avg payout, break-even rate, ROI."""
    n = len(rets); h = sum(1 for r in rets if r > 0)
    if not n:
        return f"| {label} | 0 | – | – | – | – | – |"
    avg = sum(rets) / h if h else 0.0
    be = f"{2.0 / avg:.0%}" if h else "–"
    return (f"| {label} | {h} / {n} | {h / n:.0%} | {be} | " + (f"${avg:.2f}" if h else "–")
            + f" | {(sum(rets) - 2.0 * n) / (2.0 * n):+.0%} |")

BH = ["| Band | Hits / opps | Hit rate | Break-even rate | Avg payout on a hit | ROI |", "|---|---:|---:|---:|---:|---:|"]
o += ["## Breakdowns: place, show and the top-2 exacta box", "",
      "Same picks and rules as above. Odds bands use the top pick's **final** odds (2/1 means 2.0-1; the lower edge is in "
      "the band, so a 4.0-1 horse is in 4/1 to under 8/1). Maidens = maiden special weight and maiden claiming. Field size = "
      "horses that ran. Every bet here costs $2 (place, show, or the 2-combo $1 exacta box), so the **break-even rate** is "
      "$2 / the band's average payout on a hit: the hit rate needed to get the stake back at that band's prices. "
      "The exacta box is banded by its top pick's odds, too.", ""]
for s, P in SRC.items():
    o += [f"### {s}", ""]
    for bi, bet in enumerate(("Place ($2)", "Show ($2)", "Exacta box top 2 ($1 x 2)")):
        groups = defaultdict(list)
        for k in sorted(P):
            r = outcomes(P, k)[bi]
            if r is None:
                continue
            groups[("odds", oband(odds[(k[0], k[1], P[k][0])]))].append(r)
            groups[("type", "maiden" if rtype[k].upper().startswith("MAIDEN") else "non-maiden")].append(r)
            groups[("field", fband(len(runners[k])))].append(r)
            groups[("all", "all")].append(r)
        o += [f"**{bet}**", ""] + BH
        o += [brow(f"odds {b}", groups[("odds", b)]) for b in OB]
        o += [brow(b, groups[("type", b)]) for b in RB]
        o += [brow(f"field {b}", groups[("field", b)]) for b in FB]
        o += [brow("**all**", groups[("all", "all")]), ""]

# ---- subsets: high-confidence model picks, no-data shippers -----------------
def ps_rows(label, keys):
    """keys: (date, race, pgm) horses bet $2 place and $2 show each."""
    keys = sorted(set(keys))
    pl = [pay[k][1] for k in keys]; sh = [pay[k][2] for k in keys]
    return [brow(f"{label}: place", pl), brow(f"{label}: show", sh)]

# High-confidence: (a) the pre-registered forward test rows (high_conf_top1.csv, from 11/06), graded when the
# horse ran; (b) every included race where the model's post-scratch #1 had a logged P(ITM) over 0.60.
hc_csv = [(r["race_date"], int(r["race_num"]), r["pgm"]) for r in csv.DictReader(
    open(ROOT / "scripts_dpv1/tracking/high_conf_top1.csv", encoding="utf-8"))
    if r["track"] == "DED" and r["race_date"] in CARDS and (r["race_date"], int(r["race_num"]), r["pgm"]) in pay]
pitm = {}
for r in PRED:
    k = (r["race_date"], r["race_num"], r["pgm"])
    if k not in pitm or r["generated_at"] > pitm[k][0]:
        pitm[k] = (r["generated_at"], r["p_itm"])
hc_all = [(k[0], k[1], P0[0]) for k, P0 in SRC["Model"].items() if P0 and pitm[(k[0], k[1], P0[0])][1] > 0.60]

# No-data shippers: the horse's last PP race line is at a track with no data in the DB. The DB's track list has
# not changed this meet (8 codes in every -run.bak), so the current list is the run-time list.
sys.path.insert(0, str(ROOT / "scripts_dpv1")); sys.path.insert(0, str(ROOT / "scripts"))
import io, contextlib, logging, re
logging.disable(logging.WARNING)
import brisnet_pp_parser as bp
CAP = []; _orig = bp.last_finish_and_margin
def _cap(b, p=None):
    CAP.append(b); return _orig(b, p)
bp.last_finish_and_margin = _cap
corpus = {r[0] for r in db.execute("select code from tracks")}
nodata = {}
for d in CARDS:
    CAP.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        out = bp.parse_pp_file(str(ROOT / "Delta Downs/ded-pps-files" / f"ded{d[5:7]}{d[8:10]}y.pdf"))
    for race in out["races"]:
        rn = race.get("race_num")
        for h in race.get("horses", []):
            pgm = str(h.get("program_num") or h.get("pgm")); name = h.get("horse_name") or h.get("name")
            blk = next((b for b in CAP if b and re.match(r"^\s*" + re.escape(pgm) + r"\s+" + re.escape(name) + r"(?![A-Za-z])", b[0])), None)
            dated = [(bp._pp_line_date(l), l) for l in (blk or []) if bp._pp_line_date(l)]
            if dated:
                trk = re.match(r"^\s*\d{1,2}[A-Za-z]{3}\d{2}([A-Za-z]+)", max(dated, key=lambda x: x[0])[1]).group(1).upper()
                if trk not in corpus:
                    nodata[(d, rn, pgm)] = trk
nd_top = {s: [(k[0], k[1], P[k][0]) for k in P if (k[0], k[1], P[k][0]) in nodata] for s, P in SRC.items()}
nd_any = {s: [(k[0], k[1], p) for k in P for p in P[k][:4] if (k[0], k[1], p) in nodata] for s, P in SRC.items()}
nd_pool = sorted(set().union(*[nd_any[s] for s in H2H]))
nd_ran = [k for k in nodata if k in pay]

o += ["## Subsets: place and show", "",
      "$2 place and $2 show on each horse in the subset; break-even rate as above.", "",
      "**High-confidence model picks**", "",
      f"- *Forward test*: the pre-registered rows in `high_conf_top1.csv` (from 11/06; the full-field pre-race #1 over 0.60), "
      f"graded when the horse ran ({len(hc_csv)} horses).",
      f"- *Meet-wide*: every included race where the model's post-scratch #1 had a logged P(ITM) over 0.60 ({len(hc_all)} horses, "
      "includes cards before the forward test).", ""] + BH
o += ps_rows("forward test", hc_csv) + ps_rows("meet-wide", hc_all) + [""]
o += ["**No-data shippers**: horses whose last PP race was at a track with no data in the DB "
      f"({len(nd_ran)} such starters on the {len(CARDS)} cards; tracks: "
      + ", ".join(f"{t} {n}" for t, n in sorted(defaultdict(int, {t: sum(1 for k in nd_ran if nodata[k] == t) for t in set(nodata.values())}).items(), key=lambda x: (-x[1], x[0])) if n)
      + "). *Top pick* = the source's #1 was one; *on the list* = every one in the source's top four, "
      "each bet on its own; *any list* = every distinct one on at least one of the three lists.", ""] + BH
for s in SRC:
    o += ps_rows(f"{s} top pick", nd_top[s]) + ps_rows(f"{s} on the list", nd_any[s])
o += ps_rows("any list (distinct horses)", nd_pool) + ps_rows("every no-data starter (reference)", nd_ran) + [""]

OUT.write_text("\n".join(o) + "\n", encoding="utf-8")
print(OUT.read_text(encoding="utf-8"))
