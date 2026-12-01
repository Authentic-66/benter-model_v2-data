"""11/28 card build (runbook section B) on a scratch copy of ded1128-run.bak, with the speed switch given. Nothing live is written.
The pre-race backup is the DB just before the 11/28 card was loaded. Usage: dry_run_1128.py off|on"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sw = sys.argv[1]
H = Path(__file__).resolve().parent
D, ROOT = H.parent, H.parents[1]
W = Path("D:/Benter Model_v2 Data/scratch_wide/maint1201/dry_" + sw)
W.mkdir(parents=True, exist_ok=True)
db = W / "card.db"
shutil.copyfile(ROOT / "scripts/racing_full.db.ded1128-run.bak", db)
pdf = ROOT / "Delta Downs/ded-pps-files/ded1128y.pdf"
env = dict(os.environ, PYTHONIOENCODING="utf-8", BENTER_NAME_MATCH_LOG=str(W / "name_matches.jsonl"), BENTER_PP_SPEED_FIX=sw)
if sw == "default":
    del env["BENTER_PP_SPEED_FIX"]
for cmd in (["load_pp_card.py", "load", str(pdf), "--db", str(db)],
            ["speed_figures_dpv1.py", "compute", "--db", str(db)],
            ["feature_builder_dpv1.py", "build", "--db", str(db)],
            ["card_picks.py", "--track", "DED", "--date", "2026-11-28", "--pp-file", str(pdf), "--db", str(db), "--save",
             "--log-file", str(W / "predictions.jsonl"), "--outdir", str(W / "picks")]):
    t = time.time()
    r = subprocess.run([sys.executable, str(D / cmd[0])] + cmd[1:], cwd=str(D), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    (W / (cmd[0] + ".log")).write_text(r.stdout + "\n--- stderr\n" + r.stderr, encoding="utf-8")
    print(cmd[0], "rc", r.returncode, f"{time.time() - t:.0f}s", flush=True)
    if r.returncode:
        print((r.stdout + r.stderr)[-2500:])
        sys.exit(1)
db.unlink()
print("DONE")
