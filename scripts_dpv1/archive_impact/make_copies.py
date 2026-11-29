"""Archive impact check, step 1: two verified copies of the live DB (live untouched, read only).
control.db stays as the live DB is; archive.db gets the archive charts. Manifest in copies.json."""
import json, shutil, sqlite3, sys, datetime as dt
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts_dpv1"))
from pre_race_backup import sha256
LIVE = REPO / "scripts/racing_full.db"
OUT = Path(sys.argv[1])
live = sha256(LIVE); man = {"live": str(LIVE), "live_sha256": live, "utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
for name in ("control.db", "archive.db"):
    dst = OUT / name
    if dst.exists(): sys.exit(f"{dst} exists; refusing to overwrite")
    shutil.copy2(LIVE, dst)
    s = sha256(dst)
    ic = sqlite3.connect(f"file:{dst.as_posix()}?mode=ro", uri=True).execute("PRAGMA integrity_check").fetchone()[0]
    assert s == live and ic == "ok", (name, s[:12], live[:12], ic)
    man[name] = {"sha256": s, "integrity": ic}
    print(name, "sha256 equal to live:", s == live, "integrity:", ic)
assert sha256(LIVE) == live, "live DB changed during the copy"
(OUT / "copies.json").write_text(json.dumps(man, indent=1))
