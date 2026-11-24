"""1.4: bring a SCRATCH DB's distances up to candidate parser 0.2.1 (fix (d)), without a re-load.

The 0.2.1 identity reruns (11/23) showed the only change from 0.2.0 / the live parser,
apart from the known final times, is distance_yards going from NULL to a value, computed
from the race's distance_text. So this sets distance_yards = normalize_distance(distance_text)
for races where it is NULL and the candidate now converts the text. Refuses the live DB.
Dry run by default.

  python -I apply_distance_fix.py <scratch.db> [--execute]
"""
import importlib.util, sqlite3, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
db = Path(args[0]).resolve()
if db == (ROOT / "scripts" / "racing_full.db").resolve() or db.name == "racing_full.db":
    sys.exit(f"refused: {db} is the live DB (or named like it)")
spec = importlib.util.spec_from_file_location("pcand", HERE / "equibase_pdf_parser_cand.py")
m = importlib.util.module_from_spec(spec); sys.modules["pcand"] = m; spec.loader.exec_module(m)
assert m.PARSER_VERSION.startswith("0.2.") and m.PARSER_VERSION >= "0.2.1"
c = sqlite3.connect(db)
rows = c.execute("""SELECT r.id, t.code, COALESCE(r.breed,'NULL'), r.distance_text,
                    (SELECT COUNT(*) FROM entries e WHERE e.race_id=r.id)
                    FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
                    WHERE r.distance_yards IS NULL AND r.distance_text IS NOT NULL""").fetchall()
upd, n = [], Counter()
for rid, trk, breed, txt, ne in rows:
    y = m.normalize_distance(txt)[0]
    if y is not None:
        upd.append((y, rid)); n[(trk, breed, ne > 0)] += 1
print(f"NULL distance with text: {len(rows)}; candidate converts: {len(upd)}; still NULL: {len(rows) - len(upd)}")
for k, v in sorted(n.items()):
    print(f"   {k[0]:4s} {k[1]:13s} {'with entries' if k[2] else 'no entries  '} {v}")
if "--execute" not in sys.argv:
    sys.exit("dry run; --execute to update")
c.executemany("UPDATE races SET distance_yards=? WHERE id=? AND distance_yards IS NULL", upd)
c.commit()
print("updated", len(upd))
