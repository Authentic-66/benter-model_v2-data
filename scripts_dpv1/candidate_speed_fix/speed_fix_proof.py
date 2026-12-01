"""Proof for the speed reader candidate, from results/cards (reread_all.py). Live DB read-only.

 1 switch off == live parser, every card
 2 switch on changes only the speed columns
 3 best speed (on) never above the lifetime best PRINTED in the PP's Life box, every stored row
 4 how many rows change, against the stored values and against a re-read with the live parser
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; R = H / "results"
c = sqlite3.connect(f"file:{(ROOT / 'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
pp = pd.read_sql_query("SELECT id, source_pdf, track, race_date, race_num, program_num, horse_name, pp_career_starts, pp_best_speed, pp_last_speed, "
                       "pp_text_reader FROM pp_entries_raw", c)
n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
SPEED = {"pp_best_speed", "pp_best_speed_turf", "pp_best_speed_aw", "pp_last_speed", "pp_avg_speed_last3",
         "pp_speed_improving", "pp_speed_fig_slope", "pp_figure_high_recent"}
life_rx = re.compile(r"Life:\s*(\d+)\s+\d+\s*-\s*\d+\s*-\s*\d+\s+\$\d{1,3}(?:,\d{3})*\s*(\d{1,3})?(?!\S)")
bad_off, other_cols, out, stats = [], {}, [], {}
for f in sorted((R / "cards").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if not d["off_equals_live"]:
        bad_off.append(d["pdf"])
    for k, v in d["stats"].items():
        stats[k] = stats.get(k, 0) + v
    key = lambda o: {(r["race_num"], n(h["horse_name"])): h for r in o["races"] for h in r["horses"]}
    L, N = key(d["live"]), key(d["on"])
    assert set(L) == set(N), d["pdf"]
    for r1, r2 in zip(d["live"]["races"], d["on"]["races"]):
        assert {k: v for k, v in r1.items() if k != "horses"} == {k: v for k, v in r2.items() if k != "horses"}
    for k in L:
        for col in L[k]:
            if L[k][col] != N[k][col] and col not in SPEED:
                other_cols[col] = other_cols.get(col, 0) + 1
    life = {}
    for x in d["life"]:
        m = life_rx.search(x["right"])
        if m:
            life.setdefault(n(x["left"]), set()).add((int(m.group(1)), int(m.group(2)) if m.group(2) else None))
    for x in pp[(pp.source_pdf == d["pdf"]) & (pp.track == d["track"]) & (pp.race_date == d["date"])].itertuples():
        k = (int(x.race_num), n(x.horse_name))
        pg = re.sub(r"\.0$", "", str(x.program_num)).lower()
        hit = [v for s, vs in life.items() if s.startswith(pg + k[1]) or re.match(r"^\d{1,2}[a-z]?" + re.escape(k[1]), s) for v in vs]
        hit = list(set(hit))
        out.append(dict(id=x.id, pdf=d["pdf"], track=d["track"], date=d["date"], race=k[0], pgm=x.program_num, horse=x.horse_name,
                        postfix=pd.notna(x.pp_text_reader), in_reread=k in N, starts=x.pp_career_starts,
                        stored=x.pp_best_speed, live_reread=L[k]["pp_best_speed"] if k in L else None,
                        fix=N[k]["pp_best_speed"] if k in N else None,
                        stored_last=x.pp_last_speed, live_last=L[k]["pp_last_speed"] if k in L else None, fix_last=N[k]["pp_last_speed"] if k in N else None,
                        box_found=len(hit) == 1, box_starts=hit[0][0] if len(hit) == 1 else None, printed=hit[0][1] if len(hit) == 1 else None))
o = pd.DataFrame(out)
for col in ("stored", "live_reread", "fix", "printed", "stored_last", "live_last", "fix_last", "box_starts"):
    o[col] = pd.to_numeric(o[col])
o.to_csv(R / "best_speed_rows.csv", index=False)
ok = lambda b: "PASS" if b else "FAIL"
ne = lambda a, b: ~((a == b) | (a.isna() & b.isna()))
print("cards", o.groupby(["pdf", "track", "date"]).ngroups, "stored rows", len(o), "of", len(pp), "| race-line reads:", stats)
print("stored rows not in the re-read:", o[~o.in_reread][["pdf", "race", "horse"]].values.tolist())
print(ok(not bad_off), "1 switch off == live parser on every card", bad_off)
print(ok(not other_cols), "2 switch on changes only the speed columns", other_cols)
for nm, g in [("ALL", o), ("pre-fix cards", o[~o.postfix]), ("post-fix DED", o[o.postfix])]:
    q = g[g.printed.notna()]
    print(f"\n{nm}: rows {len(g)}, box found {int(g.box_found.sum())}, printed best found {len(q)} (no figure printed: {int((g.box_found & g.printed.isna()).sum())})")
    for s in ("stored", "live_reread", "fix"):
        print(f"   {s:<12} above printed {int((q[s] > q.printed).sum()):>5}   equal {int((q[s] == q.printed).sum()):>5}   below {int((q[s] < q.printed).sum()):>5}   blank {int(q[s].isna().sum()):>4}")
    print("   rows changed by the fix: vs stored", int(ne(g.stored, g.fix).sum()), "| vs live re-read", int(ne(g.live_reread, g.fix).sum()),
          "| last speed vs stored", int(ne(g.stored_last, g.fix_last).sum()), "vs live re-read", int(ne(g.live_last, g.fix_last).sum()))
b = o[(o.fix > o.printed)]
print("\n", ok(b.empty), "3 best speed (fix) never above the printed lifetime best:", len(b)); print(b.head(30).to_string())
z = o[o.printed.notna() & (o.box_starts <= 8) & (o.fix != o.printed)]
print("\ninformation: 8 or fewer lifetime starts (every race should be on the page) and fix != printed:", len(z), "of", int((o.printed.notna() & (o.box_starts <= 8)).sum()))
print(z.head(25).to_string())
nob = o[o.printed.isna()]
print("\nno printed figure:", len(nob), "| of which the fix reads a figure:", int(nob.fix.notna().sum()), "| box not matched:", int((~nob.box_found).sum()))
print(nob[nob.fix.notna()].head(30)[["pdf", "race", "pgm", "horse", "stored", "live_reread", "fix", "box_found", "box_starts"]].to_string())
sys.exit(0 if not bad_off and not other_cols and b.empty else 1)
