"""11/28 card build (runbook B) on a scratch copy of the RELOADED live DB, with the 11/28 day (its card, results and PP rows) taken out
of the copy first. Nothing live is written."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sw = "reloaded"  # switch at its default
H = Path(__file__).resolve().parent
D, ROOT = H.parent, H.parents[1]
W = Path("D:/Benter Model_v2 Data/scratch_wide/maint1201/dry_" + sw)
W.mkdir(parents=True, exist_ok=True)
db = W / "card.db"
shutil.copyfile(ROOT / "scripts/racing_full.db", db)
import sqlite3  # noqa: E402
c = sqlite3.connect(db)
E = "select e.id from entries e join races r on r.id=e.race_id where r.race_day_id=5005"
assert c.execute("select t.code, rd.race_date from race_days rd join tracks t on t.id=rd.track_id where rd.id=5005").fetchone() == ("DED", "2026-11-28")
for (t,) in c.execute("select name from sqlite_master where type='table'").fetchall():
    cols = [r[1] for r in c.execute(f'pragma table_info("{t}")')]
    if t == "pp_entries_raw":
        n = c.execute("delete from pp_entries_raw where track='DED' and race_date='2026-11-28'").rowcount
    elif t != "entries" and "entry_id" in cols:
        n = c.execute(f'delete from "{t}" where entry_id in ({E})').rowcount
    elif t == "exotic_payouts":
        n = c.execute("delete from exotic_payouts where race_id in (select id from races where race_day_id=5005)").rowcount
    else:
        continue
    print("taken out of the copy:", t, n)
c.execute(f"delete from entries where id in ({E})")
c.execute("delete from races where race_day_id=5005")
c.execute("delete from race_days where id=5005")
c.commit()
c.close()
pdf = ROOT / "Delta Downs/ded-pps-files/ded1128y.pdf"
env = dict(os.environ, PYTHONIOENCODING="utf-8", BENTER_NAME_MATCH_LOG=str(W / "name_matches.jsonl"), BENTER_PP_SPEED_FIX=sw)
if sw == "reloaded":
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
