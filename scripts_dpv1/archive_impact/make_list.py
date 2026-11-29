"""Archive impact check, step 0 (read-only): the list of archive chart PDFs not in the live DB.

Archive chart = a chart_download_log `ok` row whose (track, date) is a job in a chart-archive
batch file, and the PDF is on disk (long-name file). Known-gap damaged charts are left out.
Writes <scratch>/archive_list.csv (path, track, date).
"""
import csv, glob, os, re, sqlite3, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
CA = REPO / "scripts_dpv1/tracking/chart_archive"
OUT = Path(sys.argv[1])
jobs = set()
for f in [CA / "batch_00_test.csv"] + sorted((CA / "batches").glob("*.csv")):
    if f.name == "batch_index.csv" or f.name.startswith("dropped_"): continue
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if str(r.get("recheck", "")).strip() == "1": continue
        jobs.add((r["track"].strip().upper(), r["date"].strip()))
ok = set()
for lp in glob.glob(str(REPO / "chart_download_log_*.csv")):
    for r in csv.DictReader(open(lp, encoding="ascii", errors="replace")):
        if r["status"] == "ok": ok.add((r["track"], r["date"]))
arch = ok & jobs
gaps = {(r["track"], r["date"]) for r in csv.DictReader(open(CA / "known_gaps.csv", encoding="utf-8"))}
RE = re.compile(r"^(\d{4})(\d{2})(\d{2})-(usa|can)-([a-z]+)-a-d\.standard\.pdf$")
found = {}
for p in REPO.rglob("*-a-d.standard.pdf"):
    if "_bad_charts" in p.parts or "chart_archive_recheck" in p.parts: continue
    m = RE.match(p.name)
    if not m: continue
    k = (m[5].upper(), f"{m[1]}-{m[2]}-{m[3]}")
    if k in arch: found.setdefault(k, []).append(p)
c = sqlite3.connect(f"file:{(REPO / 'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
indb = {(t, d) for t, d in c.execute("select t.code, rd.race_date from race_days rd join tracks t on t.id=rd.track_id")}
rows, dup, skip_db, skip_gap = [], 0, 0, 0
for k in sorted(found, key=lambda k: (k[1], k[0])):
    if k in gaps: skip_gap += 1; continue
    if k in indb: skip_db += 1; continue
    ps = found[k]; dup += len(ps) > 1
    rows.append((str(ps[0].relative_to(REPO)), k[0], k[1]))
missing = arch - set(found)
with open(OUT / "archive_list.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["path", "track", "date"]); w.writerows(rows)
print(f"archive (ok + job) {len(arch)}; on disk {len(found)}; not on disk {len(missing)} {sorted(missing)[:5]}")
print(f"left out: known gap {skip_gap}, already in live DB {skip_db}; more than one copy {dup}")
print(f"to load: {len(rows)}; tracks {len({r[1] for r in rows})}; live tracks among them:",
      sorted({(r[1]) for r in rows if r[1] in {'CT','DED','ELP','EVD','FG','GP','LAD','MNR'}}))
