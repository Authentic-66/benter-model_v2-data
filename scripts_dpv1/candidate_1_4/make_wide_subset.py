"""Scratch subset of wide.db for the lowmem spot check: every track, races 2022-07-01 to 2023-12-31, item 3's
figure table as computed_speed_figures_dpv1. wide.db is opened read-only.   python make_wide_subset.py OUT.db"""
import sqlite3
import sys
from pathlib import Path

out = Path(sys.argv[1])
if out.exists():
    out.unlink()
src = sqlite3.connect("file:D:/Benter Model_v2 Data/scratch_wide/wide.db?mode=ro", uri=True)
c = sqlite3.connect(out); src.backup(c); src.close()
c.execute("PRAGMA foreign_keys = OFF")
c.execute("CREATE TEMP TABLE del_r AS SELECT r.id AS id FROM races r JOIN race_days rd ON rd.id=r.race_day_id "
          "WHERE rd.race_date < '2022-07-01' OR rd.race_date > '2023-12-31'")
c.execute("CREATE TEMP TABLE del_e AS SELECT id FROM entries WHERE race_id IN (SELECT id FROM del_r)")
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
    cols = {r[1] for r in c.execute(f'PRAGMA table_info("{t}")')}
    if t in ("entries", "races", "race_days"):
        continue
    if "entry_id" in cols:
        c.execute(f'DELETE FROM "{t}" WHERE entry_id IN (SELECT id FROM del_e)')
    elif "race_id" in cols:
        c.execute(f'DELETE FROM "{t}" WHERE race_id IN (SELECT id FROM del_r)')
c.execute("DELETE FROM entries WHERE id IN (SELECT id FROM del_e)")
c.execute("DELETE FROM races WHERE id IN (SELECT id FROM del_r)")
c.execute("DELETE FROM computed_speed_figures_dpv1")
c.execute("INSERT INTO computed_speed_figures_dpv1 SELECT * FROM computed_speed_figures_dpv1_pit_cum")
c.commit()
print("entries", c.execute("SELECT COUNT(*) FROM entries").fetchone()[0], "tracks", c.execute(
    "SELECT COUNT(DISTINCT rd.track_id) FROM races r JOIN race_days rd ON rd.id=r.race_day_id").fetchone()[0])
