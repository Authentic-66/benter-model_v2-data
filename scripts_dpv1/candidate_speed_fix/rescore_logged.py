"""Effect of corrected best speed on the logged DED cards (read-only; nothing live is written).

Record run = the latest logged run per race. 26 cards (10/15-11/28) are re-scored from their card snapshots with
card_snapshot.rescore, the live code path. Arms:
  S  snapshot as is        (must reproduce the logged rows exactly)
  F  reranker input pp_best_speed corrected, nothing else (Doug's question)
  G  F plus the bridged last_race_speed_figure (base model input, from pp_last_speed) corrected -- information only
10/10 and 10/14 have no snapshot: F there is the logged row plus the change in the best-speed term (the reranker is linear).
#1s are taken among horses that ran (nightly re-rank method).
"""
import copy
import glob
import json
import logging
import math
import sqlite3
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

logging.disable(50); warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; DPV1 = H.parent; ROOT = DPV1.parent; R = H / "results"
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(ROOT / "scripts"))
import card_snapshot as cs  # noqa: E402
import card_picks as cp  # noqa: E402
import pp_feature_bridge as br  # noqa: E402
from dpv1_pp_reranker_train import load_reranker  # noqa: E402

rr = load_reranker(); coef = dict(zip(rr.feature_names, rr.coef)); IMP = rr.training_notes["impute"]["pp_best_speed"]
o = pd.read_csv(R / "best_speed_rows.csv"); o = o[o.track == "DED"]
fix = {(x.date, int(x.race), cp._norm_pgm(x.pgm)): x for x in o.itertuples()}
best = {}
for l in open(DPV1 / "logs/predictions.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["track"] != "DED":
        continue
    k = (r["race_date"], r["race_num"]); g = r["generated_at"]
    if k not in best or g > best[k][0]:
        best[k] = (g, {}, r["model_version"])
    if g == best[k][0]:
        best[k][1][cp._norm_pgm(r["pgm"])] = r
c = sqlite3.connect(f"file:{(ROOT / 'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
res = {}
for d, rn, p, off, nb in c.execute("""SELECT rd.race_date, r.race_num, e.program_num, e.official_finish_pos, e.non_betting FROM entries e
        JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE t.code='DED'"""):
    if not nb:
        res.setdefault((d, rn), {})[cp._norm_pgm(p)] = off

L = lambda p: math.log(p / (1 - p)); S = lambda z: 1 / (1 + math.exp(-z))
nz = lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)
term = lambda v: (coef["pp_best_speed__missing"] + coef["pp_best_speed"] * IMP) if nz(v) is None else coef["pp_best_speed"] * nz(v)
rows = []
miss = []


def new_best(d, rn, pgm):
    x = fix.get((d, rn, pgm))
    if x is None or not x.in_reread:
        miss.append((d, rn, pgm)); return "keep"
    return nz(x.fix)


repro, fr = [], dict(bridged=0, changed=0, unexplained=0)
for d in sorted({k[0] for k in best}):
    sn = sorted(glob.glob(str(DPV1 / f"logs/card_snapshots/DED_{d}_*.json.gz")))
    gens = {best[k][0] for k in best if k[0] == d}
    assert len(gens) == 1, (d, gens)
    use = [s for s in sn if cs.load_snapshot(s)["meta"]["generated_at"] in gens]
    if use:
        snap = cs.load_snapshot(use[0])
        _, rS = cs.rescore(copy.deepcopy(snap))
        m = snap["meta"]
        cmp = cs.compare_to_log(rS, DPV1 / "logs/predictions.jsonl", m["generated_at"], "DED", d)
        repro.append((d, cmp["identical"], cmp["rescored_rows"], cmp["first"][:2]))
        sF = copy.deepcopy(snap)
        for rs in sF["races"]:
            for pgm, row in (rs["pp_rows"] or {}).items():
                st = fix.get((d, rs["race_num"], cp._norm_pgm(pgm)))
                if st is not None and nz(st.stored) != nz(row["pp_best_speed"]):
                    miss.append(("snapshot best speed != stored", d, rs["race_num"], pgm, row["pp_best_speed"], st.stored))
                v = new_best(d, rs["race_num"], cp._norm_pgm(pgm))
                if v != "keep":
                    row["pp_best_speed"] = v
        _, rF = cs.rescore(copy.deepcopy(sF))
        sG = sF
        for rs in sG["races"]:
            f = cs.frame_from_json(rs["frame"])
            pre = cs.frame_from_json(rs["frame_pre_bridge"])
            assert list(pre.program_num) == list(f.program_num)
            col = f["last_race_speed_figure"].astype(float).copy()
            for i in range(len(f)):
                a, b = float(pre["last_race_speed_figure"].iloc[i]) if pd.notna(pre["last_race_speed_figure"].iloc[i]) else np.nan, col.iloc[i]
                if (np.isnan(a) and not np.isnan(b)) or (not np.isnan(a) and not np.isnan(b) and abs(a - b) > 1e-9):
                    fr["bridged"] += 1
                    x = fix.get((d, rs["race_num"], cp._norm_pgm(f["program_num"].iloc[i])))
                    if x is None or not x.in_reread or nz(x.live_last) is None or abs(br.SPEED_CAL_A + br.SPEED_CAL_B * x.live_last - b) > 1e-6:
                        fr["unexplained"] += 1; continue
                    nv = np.nan if nz(x.fix_last) is None else br.SPEED_CAL_A + br.SPEED_CAL_B * x.fix_last
                    if np.isnan(nv) or abs(nv - b) > 1e-9:
                        fr["changed"] += 1; col.iloc[i] = nv
            f["last_race_speed_figure"] = col
            rs["frame"] = cs.frame_to_json(f)
        _, rG = cs.rescore(sG)
        arms = {a: {(r["race_num"], cp._norm_pgm(r["pgm"])): r for r in rr_} for a, rr_ in (("S", rS), ("F", rF), ("G", rG))}
    else:
        repro.append((d, "no snapshot: from the logged rows", None, None)); arms = None
    for k in sorted(x for x in best if x[0] == d):
        ran = res.get(k)
        if not ran or not any(v == 1 for v in ran.values()):
            continue
        for pgm, r in best[k][1].items():
            if pgm not in ran:
                continue
            x = fix.get((d, k[1], pgm))
            if arms:
                s, f, g = (arms[a][(k[1], pgm)] for a in "SFG")
                v = dict(base=s["base_p_itm"], S=s["final_p_itm"], F=f["final_p_itm"], G_base=g["base_p_itm"], G=g["final_p_itm"])
            else:
                fin = r["final_p_itm"]; pf = fin
                if x is not None and x.in_reread and r.get("reranker_pp_delta") is not None:
                    pf = S(L(fin) + term(x.fix) - term(x.stored))
                v = dict(base=r["base_p_itm"], S=fin, F=pf, G_base=np.nan, G=np.nan)
            rows.append(dict(date=d, race=k[1], pgm=pgm, horse=r["horse_name"], ver=best[k][2], finish=ran[pgm], snap=bool(arms),
                             stored=getattr(x, "stored", np.nan), fix=getattr(x, "fix", np.nan), rank_logged=r["rank"], **v))
    print(repro[-1], flush=True)
t = pd.DataFrame(rows); t.to_csv(R / "rescored_rows.csv", index=False)
json.dump(dict(repro=repro, bridge=fr, miss=[list(map(str, x)) for x in miss]), open(R / "rescore_meta.json", "w"), indent=1)
print("bridge last speed:", fr, "| not matched / mismatched:", len(miss), miss[:10])
