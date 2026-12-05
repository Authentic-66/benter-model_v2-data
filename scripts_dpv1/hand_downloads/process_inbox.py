"""Hand-downloaded charts: inbox -> archive -> DB. Run only when Doug says so.

    python scripts_dpv1/hand_downloads/process_inbox.py            # dry run: what it would do, no changes
    python scripts_dpv1/hand_downloads/process_inbox.py --execute  # do it
    python scripts_dpv1/hand_downloads/process_inbox.py --scratch-only [--execute]  # scratch route only

Inbox: D:/Benter Model_v2 Data/hand_downloads/inbox/  (Doug saves the PDFs there from his browser;
no download is ever made by this script or any other).

Per PDF:
  1. Valid PDF: starts with %PDF and pdfplumber reads a first page with text.
  2. Track and date from the chart HEADER ("REMINGTONPARK-November14,2026-Race1"), never from the
     file name: header name -> code through tracks.csv names (and FAN/FP by year: Fairmount Park is FAN to
     2024, FP from 2025). Unknown or ambiguous header -> stays in the inbox, with a note in inbox/_notes.txt.
  3. Duplicate (that track and date already on disk under the repo in any naming, or already in the
     target DB) -> moved to inbox/duplicates/, noted, not loaded.
  4. Renamed to the archive format <yyyymmdd>-<ctry>-<trk>-a-d.standard.pdf and moved to
     <repo>/<folder>/<trk>-results-<year>/ (folder from tracks.csv; same layout as the archive).
  5. Loaded by track (Doug, 2026-12-04; PLAN.md section 20):
       * a track ALREADY in the live DB (it has race days there) -> the LIVE DB, through
         scripts_dpv1/load_chart.py unchanged (its checked backup, its refusals), as normal maintenance;
       * any other track -> the SCRATCH DB (config.json "scratch_db"), the same path in-process
         (load_chart.preflight + retrain_pipeline.load_charts + the same count checks), a new track
         created first (as archive_impact/load_archive.py). Those charts stay in scratch until a model
         trained to use them passes its own test.
     The dry run prints, for every file, which DB it would go to. Duplicates are checked against the
     DB that file would go to.
  6. Ticked off in hand_list.csv / hand_list.html (status "loaded <date> (live|scratch)" or the refusal).
  7. Coverage of DED starters' previous races, before and after, on each DB that received a file
     (--no-coverage skips it).
config.json lives next to the inbox and names the scratch DB, the parse cache and the PP-lines file.

--scratch-only (Doug, 2026-12-05): load only the scratch-route files. Live-route files are not loaded
and not filed into the repo: they move to inbox/hold_for_live/ (noted in _notes.txt, hand-list status
"held for live load"), for a planned live batch through load_chart.py. Nothing is written to the live DB.

--sandbox DIR (proofs only): DIR/live.db stands in for the live DB, DIR/scratch.db for the scratch DB,
DIR/inbox for the inbox and DIR for the hand list; DIR/cache is the parse cache. Files move under
<repo>/_inbox_sandbox/ (the loader stores chart paths relative to the repo); delete that folder after a
proof. Nothing else outside DIR is written.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts_dpv1")); sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coverage as cov  # noqa: E402

HAND = cov.HAND_DIR
INBOX = HAND / "inbox"
LIVE_DB = (REPO / "scripts/racing_full.db").resolve()
HEAD_RE = re.compile(r"^([A-Z&'.]+(?:[A-Z&'.]+)*)-([A-Za-z]+)(\d{1,2}),(\d{4})-Race\s*\d+")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]
LONG_RE = re.compile(r"^(\d{8})-(usa|can)-([a-z]+)-a-d\.standard\.pdf$", re.I)
SHORT_RE = re.compile(r"^([A-Za-z]+?)(\d{2})(\d{2})(\d{2})(USA|CAN)\d?\.pdf$", re.I)


def header_map():
    """Header name (letters only, upper) -> {codes}. From tracks.csv names; Fairmount by year."""
    m = {}
    for code, r in cov.track_info().items():
        key = re.sub(r"[^A-Z]", "", (r.get("track_name") or "").upper())
        if key:
            m.setdefault(key, set()).add(code)
    extra = HAND / "header_names.json"   # optional hand-kept additions: {"HEADERNAME": "CODE"}
    if extra.exists():
        for k, v in json.loads(extra.read_text(encoding="utf-8")).items():
            m.setdefault(re.sub(r"[^A-Z]", "", k.upper()), set()).add(v)
    return m


def read_header(pdf: Path):
    """(valid, header name, iso date, note)."""
    with open(pdf, "rb") as fh:
        if fh.read(4) != b"%PDF":
            return False, None, None, "not a PDF (first bytes are not %PDF)"
    try:
        import pdfplumber
        with pdfplumber.open(pdf) as p:
            if not p.pages:
                return False, None, None, "PDF has no pages"
            lines = (p.pages[0].extract_text() or "").splitlines()
    except Exception as exc:  # noqa: BLE001
        return False, None, None, f"PDF does not open: {exc!r}"[:200]
    for ln in lines[:6]:
        m = HEAD_RE.match(ln.replace(" ", ""))
        if m and m[2].lower() in MONTHS:
            try:
                d = date(int(m[4]), MONTHS.index(m[2].lower()) + 1, int(m[3])).isoformat()
            except ValueError:
                continue
            return True, m[1], d, ""
    return True, None, None, "no chart header found on page 1 (first line: %r)" % (lines[0][:60] if lines else "")


def on_disk_index(root: Path = REPO):
    idx = set()
    for p in root.rglob("*.pdf"):
        if "_bad_charts" in p.parts or ".git" in p.parts:
            continue
        m = LONG_RE.match(p.name)
        if m:
            idx.add((m[3].upper(), f"{m[1][:4]}-{m[1][4:6]}-{m[1][6:]}"))
            continue
        m = SHORT_RE.match(p.name)
        if m:
            idx.add((m[1].upper(), f"20{m[4]}-{m[2]}-{m[3]}"))
    return idx


def load_scratch(db: Path, pdf: Path, cache: Path):
    import db_loader
    import load_chart as lc
    import retrain_pipeline as rp
    conn = sqlite3.connect(str(db)); conn.execute("PRAGMA foreign_keys = ON")
    try:
        parsed = rp.parse_chart(pdf, cache)
        trk = parsed.get("track_code")
        new = ""
        if trk and not conn.execute("SELECT 1 FROM tracks WHERE code=?", (trk,)).fetchone():
            # Not committed on its own: the insert stays in the open transaction, so it commits with the
            # chart (load_charts' `with conn`) or is discarded with it. A failed load leaves the DB as it was.
            db_loader.get_or_create_track(conn, trk, parsed.get("track_text"))
            new = " (new track created)"
        track, d, day, n_ent = lc.preflight(conn, parsed, pdf, False)
        with contextlib.redirect_stdout(io.StringIO()):
            res = rp.load_charts(conn, [pdf], cache)
        t = res["totals"]
        if t["errors"] or t["not_charts"] or t["cards"] != 1:
            conn.rollback()
            return False, "FAILED: the load reported an error; rolled back"
        after = db_loader.day_status(conn, track, d)
        if after["races"] != parsed["race_count"] or after["entries"] != n_ent:
            return False, f"CHECK FAILED: DB {after['races']}/{after['entries']} vs chart {parsed['race_count']}/{n_ent}"
        return True, f"loaded {t['races']} races, {t['entries']} entries{new}"
    except SystemExit as exc:
        return False, str(exc)[:300]
    except Exception as exc:  # noqa: BLE001  a damaged PDF must not stop the run; nothing was committed
        conn.rollback()
        return False, f"FAILED: {exc!r}"[:300]
    finally:
        conn.close()


def load_live(pdf: Path, db: Path = LIVE_DB, cache: Path | None = None):
    """load_chart.py unchanged. On the real live DB it runs exactly as on card night (default DB, its
    own backup check); on a stand-in copy (--sandbox) it is pointed there with --require-backup."""
    cmd = [sys.executable, str(REPO / "scripts_dpv1/load_chart.py"), str(pdf)]
    if db.resolve() != LIVE_DB:
        cmd += ["--db", str(db), "--require-backup"] + (["--cache", str(cache)] if cache else [])
    r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    return r.returncode == 0, " | ".join(tail)[:300]


def coverage_line(target: Path, pp_lines):
    ch, st = cov.build(target, None, pp_lines)
    n, a1, a3 = cov.coverage_table(st, lambda k: k in ch.in_db)["all"]
    return f"{n} starters with a previous race elsewhere: last race {a1 / n:.1%} ({a1}), last 3 {a3 / n:.1%} ({a3})"


def db_days(db: Path):
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        return {(t, d) for t, d in c.execute(
            "SELECT t.code, rd.race_date FROM race_days rd JOIN tracks t ON t.id=rd.track_id")}
    finally:
        c.close()


def main():
    # load_chart.py's messages can carry characters the Windows console code page cannot print
    # (e.g. a damaged PDF's bytes); a print must never stop a run halfway.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--no-coverage", action="store_true", help="skip the coverage lines (slow)")
    ap.add_argument("--scratch-only", action="store_true",
                    help="load scratch-route files only; live-route files move to inbox/hold_for_live/")
    ap.add_argument("--sandbox", help="proofs only: a folder with live.db, scratch.db, inbox/ (see the docstring)")
    a = ap.parse_args()
    cfg = json.loads((HAND / "config.json").read_text(encoding="utf-8"))
    pp_lines = cfg.get("pp_lines")
    if a.sandbox:
        sb = Path(a.sandbox).resolve()
        live, scratch, inbox, root, hand, cache = (sb / "live.db", sb / "scratch.db", sb / "inbox",
                                                   REPO / "_inbox_sandbox", sb, sb / "cache")
    else:
        live, scratch = LIVE_DB, Path(cfg.get("scratch_db") or cfg["target_db"]).resolve()
        inbox, root, hand, cache = INBOX, REPO, HAND, Path(cfg["cache"])
    if scratch == live:
        raise SystemExit("config.json scratch_db is the live DB: refused")
    live_days, scratch_days = db_days(live), db_days(scratch)
    live_tracks = {t for t, _ in live_days}
    print(f"live DB:    {live}" + ("  (STAND-IN, --sandbox)" if a.sandbox else "  (LIVE)"))
    print(f"            <- tracks already in it: {', '.join(sorted(live_tracks))} (load_chart.py, its backup and refusals)")
    print(f"scratch DB: {scratch}")
    print(f"            <- every other track (stays in scratch until a model trained on it passes its own test)")
    pdfs = sorted(p for p in inbox.glob("*") if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdfs:
        print("inbox is empty"); return 0
    tr = cov.track_info(); hm = header_map(); disk = on_disk_index(root)
    plan, notes = [], []
    for p in pdfs:
        ok, hname, d, note = read_header(p)
        if not ok or not hname:
            notes.append((p.name, note)); continue
        codes = set(hm.get(re.sub(r"[^A-Z]", "", hname.upper()), set()))   # a copy: pop() below must not empty the shared map
        if codes >= {"FAN", "FP"} or codes == {"FAN"} or codes == {"FP"}:
            codes = {"FAN" if d < "2025-01-01" else "FP"}
        if len(codes) != 1:
            notes.append((p.name, f"header '{hname}' {d}: track code {'unknown' if not codes else 'ambiguous ' + str(sorted(codes))}"
                                  " (add it to header_names.json)")); continue
        trk = codes.pop()
        where = "live" if trk in live_tracks else "scratch"
        if (trk, d) in disk or (trk, d) in (live_days if where == "live" else scratch_days):
            plan.append((p, trk, d, "duplicate", None, where)); continue
        info = tr.get(trk, {})
        ctry = "can" if info.get("country") == "CAN" else "usa"
        folder = info.get("folder") or trk
        dest = root / folder / f"{trk.lower()}-results-{d[:4]}" / f"{d.replace('-', '')}-{ctry}-{trk.lower()}-a-d.standard.pdf"
        if where == "live" and a.scratch_only:
            plan.append((p, trk, d, "hold", inbox / "hold_for_live" / p.name, where)); continue
        plan.append((p, trk, d, "new", dest, where)); disk.add((trk, d))
    for p, trk, d, kind, dest, where in plan:
        if kind == "duplicate":
            print(f"  {p.name}: {trk} {d} -> duplicate (already on disk or in the {where} DB), to inbox/duplicates/")
        elif kind == "hold":
            print(f"  {p.name}: {trk} {d} -> LIVE route, NOT LOADED (--scratch-only): to inbox/hold_for_live/")
        else:
            print(f"  {p.name}: {trk} {d} -> {'LIVE DB (load_chart.py)' if where == 'live' else 'scratch DB'}; "
                  f"file to {dest.relative_to(root)}")
    for n, why in notes:
        print(f"  {n}: STAYS in the inbox: {why}")
    if not a.execute:
        print("dry run: nothing moved or loaded (pass --execute)"); return 0
    used = {w: db for w, db in (("live", live), ("scratch", scratch))
            if any(k == "new" and wh == w for _, _, _, k, _, wh in plan)}
    if not a.no_coverage:
        for w, db in used.items():
            print(f"coverage before ({w}):", coverage_line(db, pp_lines))
    rows = cov.read_hand_list(hand) if (hand / "hand_list.csv").exists() else []
    pos = {(r["track"], r["date"]): r for r in rows}
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(inbox / "_notes.txt", "a", encoding="utf-8") as fh:
        for n, why in notes:
            fh.write(f"{stamp}  {n}: {why}\n")
        for p, trk, d, kind, dest, where in plan:
            if kind == "duplicate":
                (inbox / "duplicates").mkdir(exist_ok=True)
                shutil.move(str(p), str(inbox / "duplicates" / p.name))
                fh.write(f"{stamp}  {p.name}: duplicate of {trk} {d}, moved to duplicates/\n")
                continue
            if kind == "hold":
                dest.parent.mkdir(exist_ok=True)
                if dest.exists():
                    print(f"  {trk} {d} (live): NOT MOVED, hold_for_live/{p.name} already exists")
                    continue
                shutil.move(str(p), str(dest))
                fh.write(f"{stamp}  {p.name}: {trk} {d} live route, held (--scratch-only), moved to hold_for_live/\n")
                print(f"  {trk} {d} (live): HELD in inbox/hold_for_live/ (not loaded)")
                if (trk, d) in pos:
                    pos[(trk, d)]["status"] = f"held for live load {stamp[:10]} (inbox/hold_for_live)"
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(dest))
            okl, msg = load_live(dest, live, cache) if where == "live" else load_scratch(scratch, dest, cache)
            print(f"  {trk} {d} ({where}): {'OK ' if okl else 'NOT LOADED '}{msg}")
            if (trk, d) in pos:
                pos[(trk, d)]["status"] = (f"loaded {stamp[:10]} ({where})" if okl else f"on disk, not loaded: {msg[:80]}")
    if rows:
        sf = hand / "hand_list_summary.json"
        summ = json.loads(sf.read_text(encoding="utf-8")) if sf.exists() else []
        summ = [x for x in summ if not x.startswith("Last ticked off")] + [f"Last ticked off {stamp}."]
        cov.write_hand_list(rows, summ, hand)
    if not a.no_coverage:
        for w, db in used.items():
            print(f"coverage after ({w}): ", coverage_line(db, pp_lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
