"""Part B item 4 (12/25/2026), read-only: do first-time starters flagged "SHIPPER" carry a wrong model input?

For every saved card snapshot this meet (the exact inputs of the record run), takes the horses with no PP race
lines (pp_career_starts = 0), reads their stored is_shipping_today, and re-scores the race
  same : unchanged (must equal the logged P(ITM): proves the re-score)
  known: is_shipping_today = 0 for first-time starters ("known: not shipping") instead of blank
  wrong: is_shipping_today = 1 for them (what a wrong "shipping in today" input WOULD do; scale only)
and compares P(ITM) and rank. Results come from scored_predictions.jsonl.
    python fts_flag_check.py <snapshot.json.gz> ... --out part.csv
"""
import argparse, csv, json, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(D), str(D.parent / "scripts")]
import card_snapshot as cs  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("snaps", nargs="+"); ap.add_argument("--out", required=True)
a = ap.parse_args()
norm = lambda p: str(p).strip().upper()
log = {}
for l in open(D / "logs/predictions.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["track"] == "DED" and r["race_date"] >= "2026-10-09":
        log[(r["generated_at"], r["race_num"], norm(r["pgm"]))] = r
out = []
for p in a.snaps:
    s = cs.load_snapshot(p); gen = s["meta"]["generated_at"]
    fts = {}
    keep = []
    for rs in s["races"]:
        f = cs.frame_from_json(rs["frame"]); pre = cs.frame_from_json(rs["frame_pre_bridge"])
        for i, g in enumerate(f["program_num"]):
            pr = (rs["pp_rows"] or {}).get(norm(g)) or {}
            st = pr.get("pp_career_starts")
            if st is not None and float(st) == 0:
                v = pre["is_shipping_today"].iloc[i]
                cs0 = pre["career_starts"].iloc[i]
                fts[(rs["race_num"], norm(g))] = dict(i=i, raw="" if v is None or v != v else float(v),
                    db_starts="" if cs0 is None or cs0 != cs0 else float(cs0), flag=bool(rs["shipper"][i]), cov=rs["base_cov"][i])
        if any(k[0] == rs["race_num"] for k in fts):
            keep.append(rs)
    if not keep:
        continue
    res = {}
    for arm in ("same", "known", "wrong"):
        races = []
        for rs in keep:
            q = dict(rs); f = cs.frame_from_json(rs["frame"])
            if arm != "same":
                col = f["is_shipping_today"].astype("float64").copy()
                for (rn, g), d in fts.items():
                    if rn == rs["race_num"]:
                        col.iloc[d["i"]] = 0.0 if arm == "known" else 1.0
                f["is_shipping_today"] = col
            q["frame"] = cs.frame_to_json(f); races.append(q)
        for r in cs.rescore(dict(s, races=races))[1]:
            res[(arm, r["race_num"], norm(r["pgm"]))] = r
    for (arm, rn, g), r in list(res.items()):
        if arm != "same":
            continue
        L = log.get((gen, rn, g)); d = fts.get((rn, g))
        row = dict(date=s["meta"]["race_date"], gen=gen, race=rn, pgm=g, horse=r["horse_name"], fts=int(d is not None),
                   p_log=L and L["p_itm"], p_same=r["p_itm"], rank=r["rank"],
                   p_known=res[("known", rn, g)]["p_itm"], rank_known=res[("known", rn, g)]["rank"],
                   p_wrong=res[("wrong", rn, g)]["p_itm"], rank_wrong=res[("wrong", rn, g)]["rank"],
                   raw_is_shipping="", db_starts="", flag="", cov="")
        if d:
            row.update(raw_is_shipping=d["raw"], db_starts=d["db_starts"], flag=int(d["flag"]), cov=d["cov"])
        out.append(row)
with open(a.out, "w", newline="", encoding="utf-8") as fh:
    if out:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(a.out, len(out), "rows")
