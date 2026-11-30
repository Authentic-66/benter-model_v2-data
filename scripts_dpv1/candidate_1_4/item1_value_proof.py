"""1.4 item 1: VALUE-level proof (Doug 2026-11-30). Reads the live-size control.db read-only.

  python item1_value_proof.py <table built with --bundle 1> [<OFF table, default entry_features_dpv1>]

1. counts of matched / unmatched / ambiguous PP rows by track (full log: item1_match_log.csv);
2. ON vs OFF feature rows: which columns change, and every changed value checked against
   (a) the PP file itself, re-read now with the PP parser: race date minus the block's most recent race
       line date (the dates are taken from the file, not from pp_entries_raw), and
   (b) the chart's own Last Raced field (an independent source);
   plus: > 0, newer than the DB's last race (DB days larger, or none), PP row matched, both columns equal;
   every row that should change did; nothing else did; PP debuts (no PP lines) unchanged.
"""
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

H = Path(__file__).resolve().parent
ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent))
sys.stdout.reconfigure(encoding="utf-8")
import brisnet_pp_parser as bp  # noqa: E402  (live parser, imported, unchanged)
import bundle_items as bi  # noqa: E402
from make_scored_starts import last_race  # noqa: E402

DB = "D:/Benter Model_v2 Data/scratch_archive_impact/control.db"
ON, OFF = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "entry_features_dpv1")
R = H / "results" / "bundle" / "item1"; R.mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
fails = []


def check(name, bad):
    print(f"{'PASS' if not bad else 'FAIL'}  {name}" + (f": {bad} bad" if bad else ""))
    if bad:
        fails.append(name)


pp = bi.match_item1(c)
pp.to_csv(R / "item1_match_log.csv", index=False)
g = pp.assign(track=np.where(pp.track.isin(["DED", "CT", "GP", "MNR"]), pp.track, "other (" + pp.track + ")"))
print(pd.crosstab(g.track, g.status, margins=True).to_string())
print("corrections applied:", pp[pp.pp_days_off != pp.stored_days_off][["track", "race_date", "race_num", "program_num", "horse_name", "stored_days_off", "pp_days_off"]].values.tolist())
print("resolve methods:", pp.method.value_counts().to_dict(),
      "| entry_id already filled:", int(pp.old_eid.notna().sum()), "reproduced:", int((pp.old_eid == pp.eid).sum()))

off = pd.read_sql_query(f"SELECT * FROM {OFF}", c); on = pd.read_sql_query(f"SELECT * FROM {ON}", c)
tr = pd.read_sql_query("""SELECT e.id entry_id, t.code track, rd.race_date, r.race_num, e.program_num, h.name,
    e.last_raced_raw FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
    JOIN tracks t ON t.id=rd.track_id LEFT JOIN horses h ON h.id=e.horse_id WHERE rd.race_date>='2026-01-01'""", c)
off = off[off.entry_id.isin(set(on.entry_id))].sort_values("entry_id").reset_index(drop=True)
on = on.sort_values("entry_id").reset_index(drop=True)
check("same rows", int(list(off.entry_id) != list(on.entry_id)))
cols = [k for k in off.columns if not ((off[k] == on[k]) | (off[k].isna() & on[k].isna())).all()]
print("columns that change:", cols)
check("only the two columns change", int(set(cols) != set(bi.ITEM1_COLS)))
a, b = bi.ITEM1_COLS
check("the two columns agree after", int((~((on[a] == on[b]) | (on[a].isna() & on[b].isna()))).sum()))
d = pd.DataFrame({"entry_id": off.entry_id, "old": off[a], "new": on[a]})
d = d.merge(pp[pp.status == "matched"][["eid", "ppid", "source_pdf", "horse_name", "pp_days_off"]].astype({"eid": "int64"}),
            left_on="entry_id", right_on="eid", how="left")
d["changed"] = ~((d.old == d.new) | (d.old.isna() & d.new.isna()))
ch = d[d.changed].merge(tr, on="entry_id", how="left")
print("rows changed:", len(ch), ch.track.value_counts().to_dict(), "| DB had no last race:", int(ch.old.isna().sum()))
check("every changed row is a matched PP row", int(ch.ppid.isna().sum()))
check("changed value = stored pp_days_off (registered corrections applied)", int((ch.new != ch.pp_days_off).sum()))
check("changed value > 0", int((ch.new <= 0).sum()))
check("PP newer than the DB's last race", int((ch.old.notna() & (ch.new >= ch.old)).sum()))
must = d[d.pp_days_off.notna() & (d.pp_days_off > 0) & (d.old.isna() | (d.pp_days_off < d.old))]
check("every row that should change did, and no other", len(set(must.entry_id) ^ set(ch.entry_id)))
deb = d[d.ppid.notna() & (d.pp_days_off == 0)]
print("PP debuts (no PP race line) matched:", len(deb)); check("PP debuts unchanged", int(deb.changed.sum()))

# (a) the PP files, re-read now. Race lines are read from each horse's block by the parser's own date rule.
where = {p.name.lower(): p for p in ROOT.rglob("*.pdf") if "pps" in str(p.parent).lower()}
reread = {}
orig = bp.last_race_date_from_block
for pdf in sorted(ch.source_pdf.unique()):
    p = where.get(pdf.lower())
    if p is None:
        print("  PP file not found:", pdf); continue
    seen = []
    bp.last_race_date_from_block = lambda block: (seen.append(orig(block)) or seen[-1])
    out = bp.parse_pp_file(p)
    bp.last_race_date_from_block = orig
    for race in out["races"]:
        for h in race["horses"]:
            key = (pdf, int(race["race_num"]), re.sub(r"[^a-z0-9]", "", h["horse_name"].lower()))
            reread[key] = h.get("pp_days_off", h.get("days_off"))
key = [(x.source_pdf, int(x.race_num), re.sub(r"[^a-z0-9]", "", x.horse_name.lower())) for x in ch.itertuples()]
ch["reread_days"] = [reread.get(k, np.nan) for k in key]
ch["reread_days"] = pd.to_numeric(ch.reread_days)
ch["pp_last_date"] = (pd.to_datetime(ch.race_date) - pd.to_timedelta(ch.reread_days, "D")).dt.strftime("%Y-%m-%d")
ch["db_last_date"] = (pd.to_datetime(ch.race_date) - pd.to_timedelta(ch.old, "D")).dt.strftime("%Y-%m-%d")
lr = ch.last_raced_raw.map(last_race)
ch["chart_last_track"] = [x[0] for x in lr]; ch["chart_last_date"] = [x[1] for x in lr]
check("re-read of the PP file found for every changed row", int(ch.reread_days.isna().sum()))
check("changed value = race date - PP's most recent race date (file re-read)",
      int((ch.reread_days.notna() & (ch.reread_days != ch.new)).sum()))
dif = ch[ch.chart_last_date != ch.pp_last_date]
print("chart Last Raced date differs from the PP date (incl. none on the chart):", len(dif))
check("PP date = the chart's own Last Raced date", len(dif))
cc = ["entry_id", "track", "race_date", "race_num", "program_num", "name", "source_pdf", "old", "new", "pp_days_off",
      "reread_days", "pp_last_date", "db_last_date", "chart_last_track", "chart_last_date", "last_raced_raw"]
ch[cc].to_csv(R / "item1_changed_rows.csv", index=False)
if len(dif):
    print(dif[cc].to_string())
print("PROOF", "PASS" if not fails else f"FAIL: {fails}")
sys.exit(bool(fails))
