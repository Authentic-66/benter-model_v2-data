"""1.4: purge non-Thoroughbred races from the FEEDER tracks of a scratch DB.

Rule (breed filter lesson: name every non-TB breed explicitly; SELECT before DELETE;
delete the whole dependency chain):
  * breed IN ('QuarterHorse', 'Arabian', 'Mixed')  -> purge, with its entries;
  * breed IS NULL and the race has 0 entries        -> purge (header-only rows);
  * breed IS NULL with entries                       -> KEPT and listed for review.
    In the live DB the only such races are TB stakes whose breed word wrapped
    onto the next line (GP 2025-01-25 R10, 2026-01-24 R10).
Only the track codes given are touched, so the live tracks' rows in the scratch
copy stay as they are. Dry run by default; --execute deletes.
Entry-grain tables are discovered as in db_loader.purge_day (PURGE_DERIVED /
PURGE_KEEP); an unknown entry-grain table refuses the purge.

  python -I purge_non_tb.py <scratch.db> TRK [TRK ...] [--execute]
"""
import sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import db_loader  # noqa: E402  (only for PURGE_DERIVED / PURGE_KEEP)

NON_TB = ("QuarterHorse", "Arabian", "Mixed")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
EXEC = "--execute" in sys.argv
db = Path(args[0]).resolve()
if db == (ROOT / "scripts" / "racing_full.db").resolve() or db.name == "racing_full.db":
    sys.exit(f"refused: {db} is the live DB (or named like it)")
tracks = args[1:]
if not tracks:
    sys.exit("give the feeder track codes")
c = sqlite3.connect(db)
c.execute("PRAGMA foreign_keys = ON")
q = ",".join("?" * len(tracks))
base = f"""FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
           WHERE t.code IN ({q})"""
nent = "(SELECT COUNT(*) FROM entries e WHERE e.race_id=r.id)"
print("before:", c.execute(f"SELECT COALESCE(r.breed,'NULL'), COUNT(*), SUM({nent}) {base} GROUP BY 1", tracks).fetchall())
purge = [r[0] for r in c.execute(
    f"SELECT r.id {base} AND (r.breed IN ({','.join('?' * len(NON_TB))}) OR (r.breed IS NULL AND {nent}=0))",
    tracks + list(NON_TB))]
review = c.execute(f"SELECT t.code, rd.race_date, r.race_num, {nent} {base} AND r.breed IS NULL AND {nent}>0",
                   tracks).fetchall()
ents = [r[0] for r in c.execute(f"SELECT id FROM entries WHERE race_id IN ({','.join(map(str, purge)) or 'NULL'})")]
print(f"to purge: {len(purge)} races, {len(ents)} entries; NULL-breed races with entries kept for review: {len(review)}")
for r in review:
    print("   review:", r)

tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
derived, unknown, race_grain = [], [], []
for t in tables:
    cols = {r[1] for r in c.execute(f'PRAGMA table_info("{t}")')}
    if t not in ("entries",) and "entry_id" in cols:
        if t in db_loader.PURGE_DERIVED or t.startswith("entry_features"):
            derived.append(t)
        elif t not in db_loader.PURGE_KEEP:
            unknown.append(t)
    elif t not in ("races", "entries") and "race_id" in cols:
        race_grain.append(t)
if unknown:
    sys.exit(f"refused: unknown entry-grain tables {unknown}")
if not EXEC:
    print("dry run; derived tables that would be cleared:", derived, "race-grain:", race_grain)
    sys.exit(0)
c.execute("CREATE TEMP TABLE _e (id INTEGER PRIMARY KEY)"); c.executemany("INSERT INTO _e VALUES (?)", [(i,) for i in ents])
c.execute("CREATE TEMP TABLE _r (id INTEGER PRIMARY KEY)"); c.executemany("INSERT INTO _r VALUES (?)", [(i,) for i in purge])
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
print("deleted:", n)
print("after:", c.execute(f"SELECT COALESCE(r.breed,'NULL'), COUNT(*), SUM({nent}) {base} GROUP BY 1", tracks).fetchall())
left = c.execute(f"SELECT COUNT(*) FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id "
                 f"JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q}) AND (r.breed IS NULL OR r.breed<>'Thoroughbred')",
                 tracks).fetchone()[0]
print("non-TB / NULL-breed entries left at these tracks:", left)
