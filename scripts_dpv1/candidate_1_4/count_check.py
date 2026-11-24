"""1.4 step 2: counts in the scratch DB against supply.csv (charts on disk per track/year).

  python -I count_check.py <scratch.db> <manifest.csv> <out.csv>
Read-only on the scratch DB. Prints per track: charts on disk (supply.csv), charts in the
manifest, race days loaded, parsed_files ok/skip/fail, races and entries by breed, TB races
missing final time / distance / surface, and the race days of the manifest that did not load.
"""
import csv, sqlite3, sys
from collections import Counter
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
db, man, out = sys.argv[1], sys.argv[2], sys.argv[3]
T = "RP PRM LS OP CBY HOU ARP CD GIL IND".split()
YEARS = ["2022", "2023", "2024", "2025", "2026"]
sup = pd.read_csv(ROOT / "scripts_dpv1/tracking/feeder_tracks_scoping/supply.csv").set_index("track")
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
m = list(csv.DictReader(open(man, encoding="utf-8")))
# keyed by file name: a chart may have been loaded from more than one copy folder
pf = {}
for src, ok, err in c.execute("SELECT source_pdf, success, error_message FROM parsed_files ORDER BY id"):
    pf[Path(src.replace("\\", "/")).name] = (ok, err)
days = Counter(); dset = set()
for t, d in c.execute("""SELECT t.code, rd.race_date FROM race_days rd JOIN tracks t ON t.id=rd.track_id
                         WHERE t.code IN (%s)""" % ",".join("?" * len(T)), T):
    days[(t, d[:4])] += 1; dset.add((t, d))
rows, notloaded = [], []
for t in T:
    mine = [x for x in m if x["track"] == t]
    st = Counter()
    for x in mine:
        s = pf.get(Path(x["src"].replace("\\", "/")).name)
        st["ok" if s and s[0] else ("skip" if s and (s[1] or "").startswith("skipped") else ("fail" if s else "no_record"))] += 1
        if (t, x["date"]) not in dset:
            notloaded.append((t, x["date"], s[1] if s else "no parsed_files row", x["src"]))
    r = dict(track=t)
    for y in YEARS:
        r[f"supply_{y}"] = int(sup.loc[t, f"disk_{y}"]); r[f"loaded_{y}"] = days[(t, y)]
    r["supply_total"] = int(sup.loc[t, "disk_total"]); r["manifest"] = len(mine)
    r["days_loaded"] = sum(days[(t, y)] for y in YEARS)
    r.update(pf_ok=st["ok"], pf_skip=st["skip"], pf_fail=st["fail"], pf_none=st["no_record"])
    q = """FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE t.code=?"""
    for b, n, e in c.execute(f"SELECT COALESCE(r.breed,'NULL'), COUNT(*), SUM((SELECT COUNT(*) FROM entries e WHERE e.race_id=r.id)) {q} GROUP BY 1", (t,)):
        r[f"races_{b}"] = n; r[f"entries_{b}"] = e
    r["tb_no_time"], r["tb_no_dist"], r["tb_no_surface"] = c.execute(
        f"SELECT SUM(r.final_time IS NULL), SUM(r.distance_yards IS NULL), SUM(r.surface IS NULL) {q} AND r.breed='Thoroughbred'", (t,)).fetchone()
    rows.append(r)
df = pd.DataFrame(rows).fillna(0)
for col in df.columns[1:]:
    df[col] = df[col].astype(int)
df.loc["total"] = df.sum(numeric_only=True); df.loc["total", "track"] = "total"
df.to_csv(out, index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60)
print(df.to_string(index=False))
print(f"\nmanifest charts whose day is not in the DB: {len(notloaded)}")
for x in notloaded:
    print("  ", x)
