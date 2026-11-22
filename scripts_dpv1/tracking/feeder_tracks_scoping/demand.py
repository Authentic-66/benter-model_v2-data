"""Feeder scoping 2a (read-only): last-race tracks of DED starters that are not in the live DB.

Sources:
  * charts in the live DB (opened read-only): every DED Thoroughbred starter 2022-2026,
    last-race track from entries.last_raced_raw (Equibase codes);
  * model top-4: this meet (10/09 on) = the record logged pre-race run per race
    (logs/predictions.jsonl, p_itm, ranked among the horses that ran);
    2023 - 10/17/2026 = 1.3.2's out-of-sample fold predictions (dpv1_fold_predictions.csv,
    p_fund, ranked within race); 2022 has no fold predictions;
  * DED PP files this meet (Brisnet codes, every horse incl. scratches): lastrace JSONs.
Usage: python -I demand.py <out dir> <lastrace.json> [<lastrace_new.json> ...]
"""
import json, re, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"D:\Benter Model_v2 Data\benter-model_v2-data")
OUT = Path(sys.argv[1])
MEET = "2026-10-09"
c = sqlite3.connect(f"file:{ROOT / 'scripts/racing_full.db'}?mode=ro", uri=True)
DB = {r[0] for r in c.execute("SELECT code FROM tracks")}
e = pd.read_sql_query("""SELECT e.id entry_id, e.race_id, rd.race_date, r.race_num, e.program_num pgm, h.name horse,
       e.last_raced_raw lr, e.official_finish_pos off
    FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
    JOIN tracks t ON t.id=rd.track_id LEFT JOIN horses h ON h.id=e.horse_id
    WHERE t.code='DED' AND r.breed='Thoroughbred' AND rd.race_date>='2022-01-01'""", c)
LR = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})(\d{1,2})([A-Z]+)")


def lr_track(s):
    s = (s or "").strip()
    m = LR.match(s)
    if m:
        return m.group(5)
    return "FTS" if s.startswith("---") or s == "" else "UNK"


e["lr_trk"] = e.lr.map(lr_track)
e["year"] = e.race_date.str[:4]
e["meet"] = e.race_date >= MEET

# ---- top-4 ----
fold = pd.read_csv(ROOT / "scripts_dpv1/dpv1_fold_predictions.csv", usecols=["entry_id", "race_id", "track", "race_date", "p_fund"])
fold = fold[fold.track == "DED"].copy()
fold["rk"] = fold.groupby("race_id").p_fund.rank(ascending=False, method="first")
TOP = dict(zip(fold.entry_id, fold.rk))
best = {}
for l in open(ROOT / "scripts_dpv1/logs/predictions.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["track"] != "DED" or r["race_date"] < MEET:
        continue
    k = (r["race_date"], int(r["race_num"]))
    if k not in best or r["generated_at"] > best[k][0]:
        best[k] = (r["generated_at"], {})
    if r["generated_at"] == best[k][0]:
        best[k][1][str(r["pgm"])] = r["p_itm"]
m = e[e.meet].copy()
m["p"] = [best.get((d, int(n)), (None, {}))[1].get(str(p)) for d, n, p in zip(m.race_date, m.race_num, m.pgm)]
m = m[m.p.notna()]
m["rk"] = m.groupby("race_id").p.rank(ascending=False, method="first")
TOP.update(dict(zip(m.entry_id, m.rk)))  # meet rows: the logged pre-race ranking
e["rank"] = e.entry_id.map(TOP)
e["top4"] = e["rank"] <= 4
e["has_rank"] = e["rank"].notna()
e["itm"] = e.off <= 3

nd = e[~e.lr_trk.isin(DB | {"FTS", "UNK"})]
g = nd.groupby("lr_trk")
tab = pd.DataFrame({
    "starters_2022_26": g.size(),
    **{f"y{y}": nd[nd.year == y].groupby("lr_trk").size() for y in ["2022", "2023", "2024", "2025", "2026"]},
    "meet_starters": nd[nd.meet].groupby("lr_trk").size(),
    "ranked_starters": nd[nd.has_rank].groupby("lr_trk").size(),
    "top4": nd[nd.top4].groupby("lr_trk").size(),
    "meet_top4": nd[nd.top4 & nd.meet].groupby("lr_trk").size(),
    "itm": nd[nd.itm].groupby("lr_trk").size(),
}).fillna(0).astype(int).sort_values("starters_2022_26", ascending=False)
tab.to_csv(OUT / "demand_charts.csv")

# ---- PP side (Brisnet codes, this meet, every horse in the PP incl. scratches) ----
pp = []
for f in sys.argv[2:]:
    pp += json.load(open(f))["rows"]
pp = pd.DataFrame(pp)
pp["in_db"] = pp.last_trk.isin(DB)
ppt = pp[pp.last_trk.notna() & ~pp.in_db].groupby("last_trk").size().sort_values(ascending=False)
ppt.to_csv(OUT / "demand_pp_meet.csv", header=["pp_horses_last_race"])
summary = dict(
    ded_tb_starters=len(e), by_year=e.groupby("year").size().to_dict(),
    first_time=int((e.lr_trk == "FTS").sum()), unparsed=int((e.lr_trk == "UNK").sum()),
    last_race_in_db=int(e.lr_trk.isin(DB).sum()), last_race_not_in_db=len(nd),
    not_in_db_tracks=int(nd.lr_trk.nunique()),
    meet=dict(starters=int(e.meet.sum()), not_in_db=int(nd.meet.sum()), ranked=int(e[e.meet].has_rank.sum())),
    ranked_rows=int(e.has_rank.sum()), ranked_not_in_db=int(nd.has_rank.sum()), top4_not_in_db=int(nd.top4.sum()),
    pp_cards=int(pp.card.nunique()), pp_horses=len(pp), pp_not_in_db=int((pp.last_trk.notna() & ~pp.in_db).sum()),
    nd_by_year=nd.groupby("year").size().to_dict(),
    share_nd_by_year=(e.assign(nd=~e.lr_trk.isin(DB | {"FTS", "UNK"})).groupby("year").nd.mean().round(4).to_dict()),
    top4_rate_nd=float(nd[nd.has_rank].top4.mean()),
    top4_rate_db=float(e[e.has_rank & e.lr_trk.isin(DB)].top4.mean()),
    itm_rate_nd=float(nd.itm.mean()), itm_rate_db=float(e[e.lr_trk.isin(DB)].itm.mean()))
json.dump(summary, open(OUT / "demand_summary.json", "w"), indent=1, default=int)
print(json.dumps(summary, indent=1, default=int))
print(tab.head(30).to_string())
print(ppt.to_string())
