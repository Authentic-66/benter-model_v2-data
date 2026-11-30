"""Read-only: re-read every PP file that has matched rows; compare days off with pp_entries_raw (not only changed rows)."""
import re, sys
from pathlib import Path
import pandas as pd
D = Path(r"D:\Benter Model_v2 Data\benter-model_v2-data")
sys.path.insert(0, str(D / "scripts_dpv1")); sys.stdout.reconfigure(encoding="utf-8")
import brisnet_pp_parser as bp
p = pd.read_csv(D / "scripts_dpv1/candidate_1_4/results/bundle/item1/item1_match_log.csv")
p = p[p.status == "matched"]
where = {x.name.lower(): x for x in D.rglob("*.pdf") if "pps" in str(x.parent).lower()}
n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
got = {}
for pdf in sorted(p.source_pdf.unique()):
    o = bp.parse_pp_file(where[pdf.lower()])
    for r in o["races"]:
        for h in r["horses"]:
            got[(pdf, int(r["race_num"]), n(h["horse_name"]))] = h.get("pp_days_off", h.get("days_off"))
p["reread"] = pd.to_numeric(pd.Series([got.get((a, int(b), n(c))) for a, b, c in zip(p.source_pdf, p.race_num, p.horse_name)], index=p.index))
print("matched rows", len(p), "not found on re-read", int(p.reread.isna().sum()))
b = p[p.reread.notna() & (p.reread != p.pp_days_off)]
print("stored != re-read:", len(b)); print(b[["source_pdf", "track", "race_num", "program_num", "horse_name", "eid", "pp_days_off", "reread"]].to_string())
print(b.groupby("source_pdf").size())
