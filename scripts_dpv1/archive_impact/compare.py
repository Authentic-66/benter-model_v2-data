"""Archive impact check, step 6: compare picks. L = live picks of record (scored_predictions.jsonl,
latest run per card), C = control rebuild (live DB copy), A = archive rebuild (copy + archive charts).
The archive effect is A vs C (same build, same post-scratch fields); A vs L is shown as asked.
Ranks are post-scratch (starters only). Shipper = a horse whose history in archive.db has a race
from an archive chart (before the card date).
    python scripts_dpv1/archive_impact/compare.py <scratch dir>
"""
import json, math, sqlite3, sys
from collections import defaultdict
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; SCR = Path(sys.argv[1])
DATES = ["2026-11-20", "2026-11-21", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-28"]

def load_L():
    rows = [json.loads(l) for l in open(REPO / "scripts_dpv1/logs/scored_predictions.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["track"] == "DED" and r["race_date"] in DATES]
    last = {}
    for r in rows: last[r["race_date"]] = max(last.get(r["race_date"], ""), r["generated_at"])
    return {(r["race_date"], r["race_num"], str(r["pgm"]).upper()): r for r in rows if r["generated_at"] == last[r["race_date"]]}

def load_run(tag):
    out = {}
    for d in DATES:
        f = SCR / f"picks_{tag}" / f"DED_{d}.jsonl"
        if not f.exists(): return None
        for l in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(l); out[(d, r["race_num"], str(r["pgm"]).upper())] = r
    return out

def results():
    c = sqlite3.connect(f"file:{(SCR / 'control.db').as_posix()}?mode=ro", uri=True)
    res = {}
    for d, rn, pg, fp, h in c.execute("""select rd.race_date, r.race_num, e.program_num, e.official_finish_pos, e.horse_id
        from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id
        where t.code='DED' and rd.race_date in (%s)""" % ",".join("?" * len(DATES)), DATES):
        res[(d, rn, str(pg).strip().upper())] = fp
    return res

def shippers():
    a = SCR / "archive.db"
    if not a.exists() or not (SCR / "load_log.csv").exists(): return set()
    c = sqlite3.connect(f"file:{a.as_posix()}?mode=ro", uri=True)
    arch = set()
    import csv
    for r in csv.DictReader(open(SCR / "load_log.csv", encoding="utf-8")):
        if r["status"] == "loaded": arch.add((r["track"], r["date"]))
    out = set()
    q = """select rd.race_date, r.race_num, e.program_num, e.horse_id from entries e join races r on r.id=e.race_id
           join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id where t.code='DED' and rd.race_date in (%s)""" % ",".join("?" * len(DATES))
    hist = defaultdict(list)
    for t, d, h in c.execute("select t.code, rd.race_date, e.horse_id from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id"):
        if (t, d) in arch: hist[h].append(d)
    for d, rn, pg, h in c.execute(q, DATES):
        if any(x < d for x in hist.get(h, [])): out.add((d, rn, str(pg).strip().upper()))
    return out

def by_race(run, res):
    races = defaultdict(list)
    for k, r in run.items():
        if res.get(k) is not None: races[k[:2]].append((k, r["p_itm"]))
    return {rk: sorted(v, key=lambda x: -x[1]) for rk, v in races.items()}

def score(run, res, label):
    races = by_race(run, res); n = w1 = i1 = 0; ll = []; t4 = 0
    for rk, v in races.items():
        n += 1; top = v[0][0]; fp = res[top]; w1 += fp == 1; i1 += fp <= 3
        t4 += sum(res[k] <= 3 for k, _ in v[:4])
        for k, p in v:
            y = res[k] <= 3; p = min(max(p, 1e-6), 1 - 1e-6); ll.append(-(y * math.log(p) + (1 - y) * math.log(1 - p)))
    return dict(label=label, races=n, top1_win=w1, top1_itm=i1, top4_itm_hits=t4, itm_logloss=round(sum(ll) / len(ll), 4), horses=len(ll))

def diff(X, Y, res, ship, lx, ly):
    rx, ry = by_race(X, res), by_race(Y, res)
    ch1 = []; ch4 = 0; moves = []
    for rk in sorted(rx):
        if rk not in ry: continue
        a, b = rx[rk], ry[rk]
        if a[0][0] != b[0][0]: ch1.append((rk, a[0][0][2], b[0][0][2]))
        if {k for k, _ in a[:4]} != {k for k, _ in b[:4]}: ch4 += 1
        pa = dict(a); pb = dict(b)
        for k in pa:
            if k in pb: moves.append((pb[k] - pa[k], k, pa[k], pb[k], k in ship))
    moves.sort(key=lambda m: -abs(m[0]))
    sh = [abs(m[0]) for m in moves if m[4]]; ns = [abs(m[0]) for m in moves if not m[4]]
    print(f"\n== {ly} vs {lx}: races {len(rx)}, #1 changed {len(ch1)}, top-4 set changed {ch4}")
    for rk, p1, p2 in ch1: print(f"   {rk[0]} R{rk[1]}: #{p1} -> #{p2}")
    print(f"   horses {len(moves)}; |P(ITM) move| mean {sum(abs(m[0]) for m in moves)/len(moves):.4f}; "
          f"moved >0.005: {sum(abs(m[0])>0.005 for m in moves)}; max {abs(moves[0][0]):.3f}")
    if sh: print(f"   shippers {len(sh)}: mean |move| {sum(sh)/len(sh):.4f}, >0.005 {sum(x>0.005 for x in sh)}")
    if ns: print(f"   others   {len(ns)}: mean |move| {sum(ns)/len(ns):.4f}, >0.005 {sum(x>0.005 for x in ns)}")
    print("   biggest moves:")
    for dlt, k, pa, pb, s in moves[:12]:
        nm = (Y.get(k) or X.get(k) or {}).get("horse_name", "")
        print(f"     {k[0]} R{k[1]} #{k[2]:<3} {nm[:22]:<22} {pa:.3f} -> {pb:.3f} ({dlt:+.3f}){' shipper' if s else ''}  fin {res[k]}")
    return dict(top1_changed=len(ch1), top4_changed=ch4, n_moves=len(moves))

res = results(); L = load_L(); C = load_run("control"); A = load_run("archive"); ship = shippers()
print("results", sum(v is not None for v in res.values()), "starters; shippers (archive history) on these cards:", len(ship))
for run, lab in ((L, "L live of record"), (C, "C control rebuild"), (A, "A archive rebuild")):
    if run: print(score(run, res, lab))
out = {}
if C: out["C_vs_L"] = diff(L, C, res, ship, "L", "C")
if A and C: out["A_vs_C"] = diff(C, A, res, ship, "C", "A")
if A: out["A_vs_L"] = diff(L, A, res, ship, "L", "A")
json.dump(out, open(SCR / "compare_summary.json", "w"), indent=1)
