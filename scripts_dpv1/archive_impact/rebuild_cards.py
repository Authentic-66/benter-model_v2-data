"""Archive impact check, step 5: card_picks for the last 6 DED cards on a SCRATCH DB.
Same call as incremental_side_by_side._picks: --save with a scratch --log-file, --outdir and
name-match log, so nothing is written to the live logs or picks folder.
    python scripts_dpv1/archive_impact/rebuild_cards.py <scratch dir> <control|archive>
"""
import os, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; DPV1 = REPO / "scripts_dpv1"
SCR = Path(sys.argv[1]); tag = sys.argv[2]; db = SCR / f"{tag}.db"
assert db.exists() and db.resolve() != (REPO / "scripts/racing_full.db").resolve()
DATES = ["2026-11-20", "2026-11-21", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-28"]
out = SCR / f"picks_{tag}"; out.mkdir(exist_ok=True)
for d in DATES:
    pp = REPO / "Delta Downs/ded-pps-files" / f"ded{d[5:7]}{d[8:10]}y.pdf"
    log = out / f"DED_{d}.jsonl"
    if log.exists(): log.unlink()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BENTER_NAME_MATCH_LOG=str(out / "name_matches.jsonl"))
    r = subprocess.run([sys.executable, str(DPV1 / "card_picks.py"), "--track", "DED", "--date", d, "--pp-file", str(pp),
                        "--db", str(db), "--save", "--log-file", str(log), "--outdir", str(out / "picks")],
                       cwd=str(DPV1), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (out / f"DED_{d}.stdout.txt").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr, encoding="utf-8")
    n = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0
    print(d, "rc", r.returncode, "rows", n, flush=True)
