"""Shadow DB (Doug, 2026-12-05): the live DB plus every archive and hand-downloaded chart it lacks.
Information only. Never writes the live DB (every write step refuses it).

    python scripts_dpv1/shadow/build_shadow.py copy  --out D:/.../shadow/shadow.db
    python scripts_dpv1/shadow/build_shadow.py list  --db D:/.../shadow/shadow.db --out D:/.../shadow/shadow_list.csv
    python scripts_dpv1/shadow/build_shadow.py load  --db D:/.../shadow/shadow.db --list ... --cache ... [--dry-run]

copy:  verified copy of the live DB (sha256 equal, integrity_check ok), manifest <out>.json.
list:  read-only. Every chart PDF on disk -- long names (<yyyymmdd>-<ctry>-<trk>-a-d.standard.pdf) and short
       names (<TRK><mmddyy>USA.pdf) under the repo, plus hand_downloads/inbox/hold_for_live/ -- whose
       (track, date) has no race day in --db. Left out: _bad_charts/, chart_archive_recheck/, _inbox_sandbox/,
       known_gaps.csv rows marked permanent. One file per (track, date) (long name preferred).
load:  per chart, the live parser and load_chart.py's checks, as process_inbox.load_scratch (proved
       2026-12-04/05): retrain_pipeline.parse_chart -> load_chart.preflight (not a chart, header vs
       file-name date, day already holds a chart, card has more races) -> retrain_pipeline.load_charts ->
       totals and day_status equal to the chart. A track not in the DB is created inside the chart's own
       transaction (load_chart.py would refuse; allowed here as in the 11/29 archive.db build). Any refusal
       or failure rolls that chart back and the run goes on. One connection, synchronous=OFF (shadow only;
       each chart is still one transaction; integrity_check at the end). Oldest date first.
       A file outside the repo (hold_for_live) is copied to <repo>/_shadow_held/ first (the loader stores
       repo-relative paths); that folder is deleted at the end of the run.
       --dry-run: parse + preflight on a read-only connection; nothing written to the DB.
       Log: <list>.load_log.csv (path, track, date, status, races, entries, new_track, detail).
"""
from __future__ import annotations

import argparse, contextlib, csv, datetime as dt, io, json, re, shutil, sqlite3, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts_dpv1")); sys.path.insert(0, str(REPO / "scripts"))
LIVE = (REPO / "scripts/racing_full.db").resolve()
HOLD = Path("D:/Benter Model_v2 Data/hand_downloads/inbox/hold_for_live")
HELD_TMP = REPO / "_shadow_held"
LONG_RE = re.compile(r"^(\d{4})(\d{2})(\d{2})-(usa|can)-([a-z]+)-a-d\.standard\.pdf$", re.I)
SHORT_RE = re.compile(r"^([A-Za-z]+?)(\d{2})(\d{2})(\d{2})(USA|CAN)\d?\.pdf$", re.I)
SKIP = {"_bad_charts", "chart_archive_recheck", "_inbox_sandbox", "_shadow_held", ".git"}


def refuse_live(db: Path):
    if db.resolve() == LIVE:
        raise SystemExit("REFUSED: that is the live DB")


def sha256(p: Path) -> str:
    from pre_race_backup import sha256 as s
    return s(p)


def cmd_copy(a):
    out = Path(a.out); refuse_live(out)
    if out.exists():
        raise SystemExit(f"{out} exists; refusing to overwrite")
    out.parent.mkdir(parents=True, exist_ok=True)
    live = sha256(LIVE); shutil.copy2(LIVE, out); s = sha256(out)
    ic = sqlite3.connect(f"file:{out.as_posix()}?mode=ro", uri=True).execute("PRAGMA integrity_check").fetchone()[0]
    if s != live or ic != "ok" or sha256(LIVE) != live:
        raise SystemExit(f"COPY CHECK FAILED: {s[:12]} vs live {live[:12]}, integrity {ic}")
    man = {"live": str(LIVE), "live_sha256": live, "copy_sha256": s, "integrity": ic,
           "utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    Path(str(out) + ".json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"copied: sha256 {s[:16]} = live, integrity {ic}")


def key_of(name: str):
    m = LONG_RE.match(name)
    if m:
        return m[5].upper(), f"{m[1]}-{m[2]}-{m[3]}", 0
    m = SHORT_RE.match(name)
    if m:
        return m[1].upper(), f"20{m[4]}-{m[2]}-{m[3]}", 1
    return None


def cmd_list(a):
    db = Path(a.db)
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    days = {(t, d) for t, d in c.execute("SELECT t.code, rd.race_date FROM race_days rd JOIN tracks t ON t.id=rd.track_id")}
    perm = {(r["track"], r["date"]) for r in csv.DictReader(open(REPO / "scripts_dpv1/tracking/chart_archive/known_gaps.csv", encoding="utf-8"))
            if "permanent" in (r.get("status") or "").lower()}
    found = {}
    files = [p for p in REPO.rglob("*.pdf") if not (SKIP & set(p.parts))]
    files += sorted(HOLD.glob("*.pdf")) if HOLD.exists() else []
    for p in files:
        k = key_of(p.name)
        if not k:
            continue
        trk, d, pref = k
        if (trk, d) in days or (trk, d) in perm:
            continue
        cur = found.get((trk, d))
        if cur is None or (pref, str(p)) < (cur[0], str(cur[1])):
            found[(trk, d)] = (pref, p)
    rows = sorted(((d, trk, str(p)) for (trk, d), (_, p) in found.items()))
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["path", "track", "date"])
        for d, trk, p in rows:
            w.writerow([p, trk, d])
    from collections import Counter
    print(f"{len(rows)} charts not in {db.name}; permanent gaps left out: {len(perm)}")
    print("by track:", dict(Counter(r[1] for r in rows).most_common()))


def cmd_load(a):
    import db_loader
    import load_chart as lc
    import retrain_pipeline as rp
    db = Path(a.db); refuse_live(db); cache = Path(a.cache)
    rows = list(csv.DictReader(open(a.list, encoding="utf-8")))
    if a.limit:
        rows = rows[: a.limit]
    if a.dry_run:
        conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(str(db)); conn.execute("PRAGMA foreign_keys = ON"); conn.execute("PRAGMA synchronous = OFF")
    logp = Path(a.list).with_suffix(".dryrun_log.csv" if a.dry_run else ".load_log.csv")
    out = open(logp, "w", newline="", encoding="utf-8"); w = csv.writer(out, lineterminator="\n")
    w.writerow(["path", "track", "date", "status", "races", "entries", "new_track", "detail"])
    t0 = time.time(); stat = {}
    try:
        for i, r in enumerate(rows, 1):
            src = Path(r["path"]); pdf = src; new = ""
            try:
                if REPO not in src.resolve().parents:
                    HELD_TMP.mkdir(exist_ok=True); pdf = HELD_TMP / src.name; shutil.copy2(src, pdf)
                parsed = rp.parse_chart(pdf, cache)
                trk = parsed.get("track_code")
                if trk and not conn.execute("SELECT 1 FROM tracks WHERE code=?", (trk,)).fetchone():
                    new = "new"
                    if not a.dry_run:   # stays in the open transaction: commits with the chart or rolls back with it
                        db_loader.get_or_create_track(conn, trk, parsed.get("track_text"))
                if a.dry_run and new:
                    if not parsed.get("track_code") or not parsed.get("race_date") or not parsed.get("race_count"):
                        raise SystemExit(f"REFUSED: {pdf.name} is not a result chart")
                    if parsed.get("header_date") and parsed.get("filename_date") and parsed["header_date"] != parsed["filename_date"]:
                        raise SystemExit("REFUSED: header date and file-name date disagree")
                    n_ent = sum(len(x.get("entries") or []) for x in parsed.get("races") or [])
                else:
                    track, d, day, n_ent = lc.preflight(conn, parsed, pdf, False)
                if a.dry_run:
                    st, det, nr, ne = "would load", "", parsed.get("race_count"), n_ent
                else:
                    with contextlib.redirect_stdout(io.StringIO()):
                        res = rp.load_charts(conn, [pdf], cache)
                    t = res["totals"]
                    if t["errors"] or t["not_charts"] or t["cards"] != 1:
                        raise SystemExit("FAILED: the load reported an error")
                    if t["races"] != parsed["race_count"] or t["entries"] != n_ent:
                        raise SystemExit(f"FAILED: loaded {t['races']}r/{t['entries']}e, chart {parsed['race_count']}/{n_ent}")
                    after = db_loader.day_status(conn, track, d)
                    if after["races"] != parsed["race_count"] or after["entries"] != n_ent:
                        raise SystemExit(f"CHECK FAILED: DB {after['races']}/{after['entries']} vs chart {parsed['race_count']}/{n_ent}")
                    st, det, nr, ne = "loaded", "", t["races"], t["entries"]
            except SystemExit as e:
                if not a.dry_run:
                    conn.rollback()
                st, det, nr, ne = ("refused" if str(e).startswith("REFUSED") else "failed"), str(e)[:300], "", ""
            except Exception as e:  # noqa: BLE001
                if not a.dry_run:
                    conn.rollback()
                st, det, nr, ne = "failed", repr(e)[:300], "", ""
            stat[st] = stat.get(st, 0) + 1
            w.writerow([r["path"], r["track"], r["date"], st, nr, ne, new, det])
            if i % 250 == 0:
                out.flush(); print(f"{i}/{len(rows)} {time.time() - t0:.0f}s {stat}", flush=True)
        if not a.dry_run:
            print("integrity_check:", conn.execute("PRAGMA integrity_check").fetchone()[0])
    finally:
        out.close(); conn.close()
        if HELD_TMP.exists():
            shutil.rmtree(HELD_TMP)
    print("done", stat, f"{time.time() - t0:.0f}s", "log", logp)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("copy"); s.add_argument("--out", required=True)
    s = sub.add_parser("list"); s.add_argument("--db", required=True); s.add_argument("--out", required=True)
    s = sub.add_parser("load"); s.add_argument("--db", required=True); s.add_argument("--list", required=True)
    s.add_argument("--cache", required=True); s.add_argument("--dry-run", action="store_true")
    s.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"copy": cmd_copy, "list": cmd_list, "load": cmd_load}[a.cmd](a)


if __name__ == "__main__":
    main()
