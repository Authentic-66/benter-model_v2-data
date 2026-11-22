"""Feeder scoping 2b (read-only): charts on disk by track and year for the top feeder tracks, and gaps.

Inputs: an inventory JSON made with chart_archive/build/inventory.py D:/ <out> --include-downloads,
the chart_download_log_*.csv files in the repo root, the batch files, estimate_by_track_year.csv,
and demand_charts.csv / the DED last-race dates (from the live DB, read-only).
Usage: python -I supply.py <out dir> <inventory.json> TRK [TRK ...]
"""
import csv, glob, json, re, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"D:\Benter Model_v2 Data\benter-model_v2-data")
CA = ROOT / "scripts_dpv1/tracking/chart_archive"
OUT = Path(sys.argv[1]); INV = json.load(open(sys.argv[2])); TRK = sys.argv[3:]
ALIAS = {"FAN": "FP", "FP": "FP"}  # Fairmount: FAN 2022-24, FP 2025+ (one track)
YEARS = ["2022", "2023", "2024", "2025", "2026"]


def norm(t):
    return ALIAS.get(t, t)


have = defaultdict(set); mb = Counter()
for r in INV:
    if r["bad"] or not r["pdf"] or r["date"][:4] not in YEARS:
        continue
    have[norm(r["track"])].add(r["date"]); mb[norm(r["track"])] += r["bytes"] / 1e6
logs = {}
for f in sorted(glob.glob(str(ROOT / "chart_download_log_*.csv"))):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        logs[(norm(r["track"]), r["date"])] = r["status"]
jobs = set()
for f in glob.glob(str(CA / "batches/*.csv")):
    if "index" in f or "dropped" in f:
        continue
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if "track" in r and "date" in r:
            jobs.add((norm(r["track"]), r["date"]))
est = pd.read_csv(CA / "estimate_by_track_year.csv")
est["track"] = est.track.map(norm)
est = est.groupby(["track", "year"]).expected_race_days.sum()

# demanded last-race dates (DED TB starters 2022-26)
c = sqlite3.connect(f"file:{ROOT / 'scripts/racing_full.db'}?mode=ro", uri=True)
LR = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})(\d{1,2})([A-Z]+)")
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
need = defaultdict(Counter)
for (s,) in c.execute("""SELECT e.last_raced_raw FROM entries e JOIN races r ON r.id=e.race_id
        JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
        WHERE t.code='DED' AND r.breed='Thoroughbred' AND rd.race_date>='2022-01-01'"""):
    m = LR.match((s or "").strip())
    if m:
        need[norm(m.group(5))][f"20{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}"] += 1

rows = []
for t in TRK:
    t = norm(t)
    r = dict(track=t)
    for y in YEARS:
        h = sum(1 for d in have[t] if d[:4] == y)
        r[f"disk_{y}"] = h
        r[f"exp_{y}"] = int(est.get((t, int(y)), 0))
        r[f"pending_{y}"] = sum(1 for (tt, d) in jobs if tt == t and d[:4] == y and (tt, d) not in logs and d not in have[t])
        r[f"404_{y}"] = sum(1 for (tt, d), s in logs.items() if tt == t and d[:4] == y and s == "404")
        r[f"err_{y}"] = sum(1 for (tt, d), s in logs.items() if tt == t and d[:4] == y and s == "error" and d not in have[t])
    r["disk_total"] = len([d for d in have[t] if d[:4] in YEARS]); r["mb"] = round(mb[t], 1)
    n = need[t]
    r["demand_dates"] = len(n); r["demand_starters"] = sum(n.values())
    r["demand_dates_on_disk"] = sum(1 for d in n if d in have[t])
    r["demand_starters_on_disk"] = sum(v for d, v in n.items() if d in have[t])
    miss = sorted(d for d in n if d not in have[t])
    r["missing_demand_dates"] = " ".join(miss)
    rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(OUT / "supply.csv", index=False)
pd.set_option("display.width", 250)
print(df.drop(columns=["missing_demand_dates"]).to_string())
for r in rows:
    print(r["track"], "missing demanded dates:", r["missing_demand_dates"][:400])
