"""Load filed hand-download charts into a shadow DB, as on 12/14: live-DB tracks through load_chart.py
--no-backup-check (as shadow_card.py chart), other tracks through process_inbox.load_scratch.
    python load_shadow_charts.py <shadow.db> <cache dir> <pdf> ...
Stops at the first failure. Prints totals before/after and integrity_check.
"""
import os, sqlite3, subprocess, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]; REPO = D.parent
sys.path[:0] = [str(D), str(REPO / "scripts"), str(D / "hand_downloads")]
sys.stdout.reconfigure(encoding="utf-8")
import process_inbox as pi
L8 = {"CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"}
db, cache = Path(sys.argv[1]), Path(sys.argv[2])
def tot():
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try: return tuple(c.execute(f"select count(*) from {t}").fetchone()[0] for t in ("race_days", "races", "entries"))
    finally: c.close()
a = tot(); print("before", a, flush=True); n = 0
for p in map(Path, sys.argv[3:]):
    p = p.resolve(); trk = pi.LONG_RE.match(p.name)[3].upper()
    if trk in L8:
        r = subprocess.run([sys.executable, str(D / "load_chart.py"), str(p), "--db", str(db), "--cache", str(cache), "--no-backup-check"], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok, msg = r.returncode == 0, " | ".join((r.stdout + r.stderr).strip().splitlines()[-2:])
    else:
        ok, msg = pi.load_scratch(db, p, cache)
    print("OK " if ok else "FAILED", p.name, msg[:220], flush=True)
    if not ok: raise SystemExit("STOPPED")
    n += 1
b = tot(); c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
print(f"after {b}: {n} charts, +{b[0]-a[0]} days +{b[1]-a[1]} races +{b[2]-a[2]} entries; integrity {c.execute('pragma integrity_check').fetchone()[0]}")
