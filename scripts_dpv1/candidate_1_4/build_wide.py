"""Feeder step 5, step 2 (build wide, test narrow): the WIDE scratch DB.

Same recipe as feeder_cand_022.db (tracking/feeder_tracks_scoping.md, "Parser 0.2.2,
horse identity and the rebuilt scratch DB"), applied to every archive chart plus
the hand-downloaded charts, never the live DB:

  copy      backup-API copy of the live DB (read-only source) -> WIDE; integrity + row counts
  links     hard-link every chart PDF (archive list + hand set) into WIDE_DIR/pdfs/<TRK>/
            under its Equibase name (load_with_candidate.py takes the code/date from the name)
  seedcache copy feeder_cand_022's 0.2.2 cache JSONs (same parser version; the loader
            re-checks each file's sha256) into the new cache
  parse     candidate parser 0.2.2 on every PDF without a cache JSON, in N worker
            processes, written exactly as db_loader writes its cache (json.dumps(indent=2))
  load      load_with_candidate.py pipeline (db_loader + candidate parser + horse identity),
            unchanged, with PRAGMA synchronous=OFF on its connection (durability only: a
            crash mid-load means rebuild the scratch copy; the rows are the same)
  nocontest the 11/23 no-contest rule (every runner "declared no contest"/"nocontest", or
            the footnote says the race was declared a no contest) over every parsed chart;
            writes the candidates to WIDE_DIR/nocontest_scan.csv for excluded_races.csv
The re-key (rekey_horses.py), distance fix (apply_distance_fix.py), exclusions
(apply_exclusions.py) and purge (purge_non_tb.py) are the existing candidate scripts,
run on WIDE between these steps (see the build log).

  python -I build_wide.py <step> [--workers N]
"""
from __future__ import annotations

import csv
import json
import os
import re
import runpy
import shutil
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIVE = (ROOT / "scripts" / "racing_full.db").resolve()
WIDE_DIR = Path("D:/Benter Model_v2 Data/scratch_wide")
WIDE = WIDE_DIR / "wide.db"
PDFS = WIDE_DIR / "pdfs"
CACHE = WIDE_DIR / "cache_wide"
CACHE_022 = Path("D:/Benter Model_v2 Data/scratch_1_4/cache_022")
ARCH_LIST = Path("D:/Benter Model_v2 Data/scratch_archive_impact/archive_list.csv")
HAND = Path("D:/Benter Model_v2 Data/hand_downloads")
NAME_RE = re.compile(r"^(\d{8})-(usa|can)-([a-z]+)-a-d\.standard\.pdf$", re.I)


def _sources():
    """(track, path) for every chart going into WIDE: the archive list + every hand-list row
    ticked 'loaded' (filed in the archive by process_inbox)."""
    out = {}
    for r in csv.DictReader(open(ARCH_LIST, encoding="utf-8")):
        p = ROOT / r["path"]
        out[p.name] = (r["track"], p)
    hand = list(csv.DictReader(open(HAND / "hand_list.csv", encoding="utf-8")))
    tr = {r["track_code"]: r for r in csv.DictReader(open(ROOT / "scripts_dpv1/tracking/chart_archive/tracks.csv", encoding="utf-8"))}
    for r in hand:
        if not r["status"].startswith("loaded"):
            continue
        info = tr.get(r["track"], {})
        ctry = "can" if info.get("country") == "CAN" else "usa"
        d = r["date"]
        p = ROOT / (info.get("folder") or r["track"]) / f"{r['track'].lower()}-results-{d[:4]}" / f"{d.replace('-', '')}-{ctry}-{r['track'].lower()}-a-d.standard.pdf"
        out[p.name] = (r["track"], p)
    return out


def step_copy():
    WIDE_DIR.mkdir(parents=True, exist_ok=True)
    if WIDE.exists():
        sys.exit(f"refused: {WIDE} exists")
    src = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(WIDE)
    src.backup(dst)
    tabs = [t for (t,) in src.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    bad = [(t, a, b) for t in tabs
           if (a := src.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]) != (b := dst.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0])]
    print("integrity:", dst.execute("PRAGMA integrity_check").fetchone()[0], "| tables", len(tabs), "| count mismatches", bad)
    print("entries", dst.execute("SELECT COUNT(*) FROM entries").fetchone()[0],
          "| last DED day", dst.execute("SELECT MAX(race_date) FROM race_days rd JOIN tracks t ON t.id=rd.track_id WHERE t.code='DED'").fetchone()[0])
    json.dump({"source": str(LIVE), "copied_at": time.strftime("%Y-%m-%d %H:%M:%S"),
               "live_size": LIVE.stat().st_size}, open(WIDE_DIR / "copy.json", "w"), indent=1)


def step_links():
    src = _sources(); n = Counter_ = {}
    made = missing = bad = 0
    for name, (trk, p) in sorted(src.items()):
        if not p.exists():
            missing += 1; print("MISSING", p); continue
        if not NAME_RE.match(name):
            bad += 1; print("NOT AN EQUIBASE NAME", p); continue
        d = PDFS / trk; d.mkdir(parents=True, exist_ok=True)
        q = d / name
        if not q.exists():
            os.link(p, q); made += 1
    print(f"sources {len(src)}; links made {made}; missing {missing}; bad names {bad}; on disk {sum(1 for _ in PDFS.rglob('*.pdf'))}")


def step_seedcache():
    CACHE.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in CACHE_022.glob("*.json"):
        q = CACHE / f.name
        if not q.exists():
            shutil.copy2(f, q); n += 1
    print("seeded", n, "0.2.2 cache JSONs from", CACHE_022)


_M = {}


def _init():
    import importlib.util
    spec = importlib.util.spec_from_file_location("equibase_pdf_parser", HERE / "equibase_pdf_parser_cand.py")
    m = importlib.util.module_from_spec(spec); sys.modules["equibase_pdf_parser"] = m; spec.loader.exec_module(m)
    assert m.PARSER_VERSION == "0.2.2-cand1.4"
    _M["p"] = m


def _parse(p):
    p = Path(p); m = _M["p"]
    out = CACHE / (p.stem + ".json")
    if out.exists():
        return p.name, "cached"
    try:
        parsed = m.parse_pdf(p)
    except Exception as exc:  # noqa: BLE001  (db_loader logs these and records a failure; leave it to the load)
        return p.name, f"error {exc!r}"[:200]
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(parsed, indent=2), encoding="utf-8"); tmp.replace(out)
    return p.name, "parsed"


def step_parse(workers):
    pdfs = sorted(str(p) for p in PDFS.rglob("*.pdf"))
    todo = [p for p in pdfs if not (CACHE / (Path(p).stem + ".json")).exists()]
    print(f"{len(pdfs)} PDFs, {len(todo)} to parse, {workers} workers", flush=True)
    t0 = time.time(); res = {}
    with ProcessPoolExecutor(workers, initializer=_init) as ex:
        for i, (n, s) in enumerate(ex.map(_parse, todo, chunksize=8), 1):
            res[n] = s
            if i % 500 == 0:
                print(f"  {i}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    with open(WIDE_DIR / "parse_log.csv", "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for n, s in sorted(res.items()):
            w.writerow([n, s])
    from collections import Counter
    print("done", Counter(s.split(" ")[0] for s in res.values()), f"{time.time() - t0:.0f}s")


def step_load():
    real = sqlite3.connect

    def fast(*a, **k):
        c = real(*a, **k)
        c.execute("PRAGMA synchronous = OFF")
        return c
    sqlite3.connect = fast
    sys.argv = [str(HERE / "load_with_candidate.py"), "pipeline", "--db", str(WIDE), "--schema",
                str(ROOT / "scripts" / "db_schema.sql"), "--pdf-dir", str(PDFS), "--cache", str(CACHE), "--resume"]
    runpy.run_path(sys.argv[0], run_name="__main__")


def step_nocontest():
    rows = []
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for r in d.get("races", []):
            ents = r.get("entries") or []
            tc = [re.sub(r"[^a-z]", "", (e.get("trip_comment") or "").lower()) for e in ents]
            all_nc = bool(ents) and all("nocontest" in t for t in tc)
            foot = re.sub(r"[^A-Z]", "", (r.get("footnotes") or "").upper())
            foot_nc = bool(re.search(r"DECLARED(A)?NOCONTEST|RACEDECLAREDNOCONTEST", foot))
            if all_nc or foot_nc:
                rows.append(dict(track=d["track_code"], race_date=d["race_date"], race_num=r["race_num"],
                                 runners=len(ents), all_runners_nocontest=all_nc, footnote_nocontest=foot_nc,
                                 footnote=(r.get("footnotes") or "")[:300].replace("\n", " ")))
    with open(WIDE_DIR / "nocontest_scan.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["track"]); w.writeheader(); w.writerows(rows)
    print(len(rows), "no-contest races found ->", WIDE_DIR / "nocontest_scan.csv")
    for r in rows:
        print(" ", r["track"], r["race_date"], "R" + str(r["race_num"]), r["runners"], "runners",
              "all-runners" if r["all_runners_nocontest"] else "", "footnote" if r["footnote_nocontest"] else "")


if __name__ == "__main__":
    step = sys.argv[1]
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    {"copy": step_copy, "links": step_links, "seedcache": step_seedcache, "parse": lambda: step_parse(w),
     "load": step_load, "nocontest": step_nocontest}[step]()
