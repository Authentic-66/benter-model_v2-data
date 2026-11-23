"""1.4: drop the races listed in excluded_races.csv from a SCRATCH DB (candidate data only).

Same deletion chain as purge_non_tb.py: entry-grain derived tables, entries, race-grain
tables, races. Refuses the live DB and unknown entry-grain tables. Dry run by default.

  python -I apply_exclusions.py <scratch.db> [--execute]
"""
import csv, sqlite3, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import db_loader  # noqa: E402  (only for PURGE_DERIVED / PURGE_KEEP)

args = [a for a in sys.argv[1:] if not a.startswith("--")]
EXEC = "--execute" in sys.argv
db = Path(args[0]).resolve()
if db == (ROOT / "scripts" / "racing_full.db").resolve() or db.name == "racing_full.db":
    sys.exit(f"refused: {db} is the live DB (or named like it)")
c = sqlite3.connect(db)
c.execute("PRAGMA foreign_keys = ON")
races = []
for x in csv.DictReader(open(HERE / "excluded_races.csv", encoding="utf-8")):
    r = c.execute("""SELECT r.id, (SELECT COUNT(*) FROM entries e WHERE e.race_id=r.id), r.final_time
                     FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
                     WHERE t.code=? AND rd.race_date=? AND r.race_num=?""",
                  (x["track"], x["race_date"], int(x["race_num"]))).fetchone()
    print(x["track"], x["race_date"], "R" + x["race_num"], "->", r if r else "NOT IN DB")
    if r:
        races.append(r[0])
ents = [r[0] for r in c.execute(f"SELECT id FROM entries WHERE race_id IN ({','.join(map(str, races)) or 'NULL'})")]
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
derived, unknown, race_grain = [], [], []
for t in tables:
    cols = {r[1] for r in c.execute(f'PRAGMA table_info("{t}")')}
    if t != "entries" and "entry_id" in cols:
        if t in db_loader.PURGE_DERIVED or t.startswith("entry_features"):
            derived.append(t)
        elif t not in db_loader.PURGE_KEEP:
            unknown.append(t)
    elif t not in ("races", "entries") and "race_id" in cols:
        race_grain.append(t)
if unknown:
    sys.exit(f"refused: unknown entry-grain tables {unknown}")
print(f"to drop: {len(races)} races, {len(ents)} entries")
if not EXEC:
    sys.exit("dry run; --execute to delete")
c.execute("CREATE TEMP TABLE _e (id INTEGER PRIMARY KEY)"); c.executemany("INSERT INTO _e VALUES (?)", [(i,) for i in ents])
c.execute("CREATE TEMP TABLE _r (id INTEGER PRIMARY KEY)"); c.executemany("INSERT INTO _r VALUES (?)", [(i,) for i in races])
n = {}
for t in derived:
    n[t] = c.execute(f'DELETE FROM "{t}" WHERE entry_id IN (SELECT id FROM _e)').rowcount
for t in db_loader.PURGE_KEEP & set(tables):
    n[t + " (links left)"] = c.execute(f'SELECT COUNT(*) FROM "{t}" WHERE entry_id IN (SELECT id FROM _e)').fetchone()[0]
n["entries"] = c.execute("DELETE FROM entries WHERE id IN (SELECT id FROM _e)").rowcount
for t in race_grain:
    n[t] = c.execute(f'DELETE FROM "{t}" WHERE race_id IN (SELECT id FROM _r)').rowcount
n["races"] = c.execute("DELETE FROM races WHERE id IN (SELECT id FROM _r)").rowcount
c.commit()
print("deleted:", {k: v for k, v in n.items() if v})
