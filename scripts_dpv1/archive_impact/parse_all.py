"""Archive impact check, step 2: parse every archive chart with the LIVE parser
(retrain_pipeline.parse_chart, the function load_chart.py uses) into a scratch cache.
No DB access. Parallel; the load step then reads the cache (sha256-checked)."""
import csv, sys, time
from multiprocessing import Pool
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
SCR = Path(sys.argv[1]); CACHE = SCR / "cache"

def work(rel):
    sys.path.insert(0, str(REPO / "scripts_dpv1")); sys.path.insert(0, str(REPO / "scripts"))
    import retrain_pipeline as rp
    t = time.time()
    try:
        p = rp.parse_chart(REPO / rel, CACHE)
        return rel, "ok", p.get("track_code"), p.get("race_date"), p.get("race_count"), round(time.time() - t, 2), ""
    except Exception as e:  # noqa
        return rel, "error", "", "", "", round(time.time() - t, 2), repr(e)[:300]

if __name__ == "__main__":
    rows = [r["path"] for r in csv.DictReader(open(SCR / "archive_list.csv", encoding="utf-8"))]
    t0 = time.time(); out = open(SCR / "parse_log.csv", "w", newline="", encoding="utf-8")
    w = csv.writer(out); w.writerow(["path", "status", "track", "date", "races", "sec", "error"])
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 5) as pool:
        for i, r in enumerate(pool.imap_unordered(work, rows, chunksize=4), 1):
            w.writerow(r)
            if i % 250 == 0:
                out.flush(); print(f"{i}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    out.close(); print("done", len(rows), f"{time.time() - t0:.0f}s")
