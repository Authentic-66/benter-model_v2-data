"""Archive impact check, step 3: load the archive charts into the SCRATCH copy (never the live DB).

Per chart, the same path and checks as load_chart.py:
  parse (retrain_pipeline.parse_chart, live parser, scratch cache) -> load_chart.preflight
  (not a chart / header vs file-name date / day already holds a chart / card has more races)
  -> retrain_pipeline.load_charts -> totals check -> day_status check against the chart.
One difference, logged per chart: a track not in the DB is created first (db_loader.get_or_create_track,
the db_loader pipeline's behaviour), where load_chart.py would refuse. A refusal or failure skips that
chart and the run goes on. Oldest date first. Log: <scratch>/load_log.csv
    python scripts_dpv1/archive_impact/load_archive.py <scratch dir>
"""
import csv, io, sqlite3, sys, time, contextlib
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts_dpv1")); sys.path.insert(0, str(REPO / "scripts"))
import db_loader, load_chart as lc, retrain_pipeline as rp
SCR = Path(sys.argv[1]); DB = SCR / "archive.db"; CACHE = SCR / "cache"
assert DB.resolve() != (REPO / "scripts/racing_full.db").resolve()
rows = list(csv.DictReader(open(SCR / "archive_list.csv", encoding="utf-8")))
conn = sqlite3.connect(str(DB)); conn.execute("PRAGMA foreign_keys = ON")
# Scratch copy only: no fsync per commit (1.7 s -> 0.03 s a chart). Each chart is still one transaction;
# a crash could corrupt the scratch copy, which the integrity check at the end would show.
conn.execute("PRAGMA synchronous = OFF")
earlier = {r[0] for r in conn.execute("SELECT source_pdf FROM parsed_files")}
log = open(SCR / "load_log.csv", "w", newline="", encoding="utf-8"); w = csv.writer(log)
w.writerow(["path", "track", "date", "status", "races", "entries", "new_track", "detail"])
t0 = time.time(); stat = {}
for i, r in enumerate(rows, 1):
    pdf = REPO / r["path"]; new = ""
    try:
        if r["path"].replace("/", "\\") in earlier:
            st = "loaded (earlier run)"; stat[st] = stat.get(st, 0) + 1
            w.writerow([r["path"], r["track"], r["date"], st, "", "", "", ""]); continue
        parsed = rp.parse_chart(pdf, CACHE)
        trk = parsed.get("track_code")
        if trk and not conn.execute("SELECT 1 FROM tracks WHERE code=?", (trk,)).fetchone():
            with conn:
                db_loader.get_or_create_track(conn, trk, parsed.get("track_text"))
            new = "created"
        track, date, day, n_ent = lc.preflight(conn, parsed, pdf, False)
        with contextlib.redirect_stdout(io.StringIO()):
            res = rp.load_charts(conn, [pdf], CACHE)
        t = res["totals"]
        if t["errors"] or t["not_charts"] or t["cards"] != 1:
            raise SystemExit("FAILED: the load reported an error; rolled back")
        if t["races"] != parsed["race_count"] or t["entries"] != n_ent:
            raise SystemExit(f"FAILED: loaded {t['races']}r/{t['entries']}e, chart {parsed['race_count']}/{n_ent}")
        after = db_loader.day_status(conn, track, date)
        if after["races"] != parsed["race_count"] or after["entries"] != n_ent:
            raise SystemExit(f"CHECK FAILED: DB {after['races']}/{after['entries']} vs chart {parsed['race_count']}/{n_ent}")
        st, det, nr, ne = "loaded", "", t["races"], t["entries"]
    except SystemExit as e:
        st, det, nr, ne = ("refused" if str(e).startswith("REFUSED") else "failed"), str(e)[:300], "", ""
    except Exception as e:  # noqa
        st, det, nr, ne = "failed", repr(e)[:300], "", ""
    stat[st] = stat.get(st, 0) + 1
    w.writerow([r["path"], r["track"], r["date"], st, nr, ne, new, det])
    if i % 250 == 0:
        log.flush(); print(f"{i}/{len(rows)} {time.time() - t0:.0f}s {stat}", flush=True)
log.close()
print("integrity_check:", conn.execute("PRAGMA integrity_check").fetchone()[0])
conn.close(); print("done", stat, f"{time.time() - t0:.0f}s")
