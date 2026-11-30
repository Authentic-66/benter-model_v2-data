"""1.4: re-key horses with the country-of-foaling suffix (horse_identity.py).

  python -I rekey_horses.py <db> <entries.csv> [<entries.csv> ...] [--out DIR] [--execute]

<entries.csv> = reparse_identity.py --export-entries output (track, date, race, pgm,
horse_name, country) from the candidate parser. Each DB entry is matched to its chart
row on (track, date, race, pgm) and gets key horse_key(name, country). Per horse:
  * one key, equal to the current normalized_name -> unchanged;
  * one key, different (a foreign-bred horse gains its suffix) -> renamed;
  * two or more keys -> SPLIT: the entries are moved to one horse row per key.
The row that already holds a key keeps it; otherwise the horse's largest key keeps the
original id and the others get new rows (no pedigree: pedigree stays on the original
row and is listed for review). Entry-grain tables with a horse_id column are updated
for moved entries.
The live DB is opened read-only and only reported on (--execute refused). Dry run by default.
"""
import csv, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from horse_identity import horse_key, horse_name_with_country  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
EXEC = "--execute" in sys.argv
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else None
if OUT:
    args = [a for a in args if Path(a) != OUT]
db = Path(args[0]).resolve()
live = db == (ROOT / "scripts" / "racing_full.db").resolve() or db.name.startswith("racing_full.db")
if live and EXEC:
    sys.exit("refused: live DB (or a backup of it) is report-only")
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True) if live or not EXEC else sqlite3.connect(db)
sys.stdout.reconfigure(encoding="utf-8")

chart = {}
for f in args[1:]:
    for r in csv.DictReader(open(f, encoding="utf-8")):
        chart[(r["track"], r["date"], int(r["race"]), r["pgm"])] = (r["horse_name"], r["country"] or None)
rows = c.execute("""SELECT e.id, e.horse_id, t.code, rd.race_date, r.race_num, e.program_num
                    FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
                    JOIN tracks t ON t.id=rd.track_id""").fetchall()
horses = {h[0]: h for h in c.execute("SELECT id, name, country, normalized_name, sire_id, dam_id FROM horses")}
by_key_now = {h[3]: h[0] for h in horses.values()}

ent_key, unmatched = {}, Counter()
keys_of = defaultdict(Counter)            # horse_id -> Counter(key)
name_of = {}                              # key -> display name
for eid, hid, trk, d, rn, pgm in rows:
    x = chart.get((trk, d, rn, str(pgm)))
    if x is None:
        unmatched[trk] += 1
        continue
    k = horse_key(*x)
    ent_key[eid] = (hid, k)
    keys_of[hid][k] += 1
    name_of.setdefault(k, horse_name_with_country(*x))
    name_of[k + "\0country"] = x[1]

target = {}                               # key -> horse_id (existing) or None (new row)
for hid, ks in keys_of.items():           # 1) a row whose current key is one of its keys keeps it
    if horses[hid][3] in ks:
        target[horses[hid][3]] = hid
assigned = set(target.values())
pairs = sorted(((n, hid, k) for hid, ks in keys_of.items() for k, n in ks.items()), reverse=True)
for n, hid, k in pairs:                   # 2) largest key of a still-unassigned row keeps the id
    if k in target:
        continue
    if k in by_key_now and by_key_now[k] not in keys_of:
        target[k] = by_key_now[k]         # an existing row with no matched entries already holds it
    elif hid not in assigned:
        target[k] = hid; assigned.add(hid)
    else:
        target[k] = None

renamed = [k for k, hid in target.items() if hid is not None and horses[hid][3] != k]
new_keys = [k for k, hid in target.items() if hid is None]
split = {hid: ks for hid, ks in keys_of.items() if len(ks) > 1}
moved = [eid for eid, (hid, k) in ent_key.items() if target[k] != hid]
orphan = [hid for hid in keys_of if hid not in {v for v in target.values() if v is not None}]

print(f"DB {db.name}: entries {len(rows):,}, matched to a chart row {len(ent_key):,}, unmatched {sum(unmatched.values()):,} {dict(unmatched)}")
print(f"horses with matched entries {len(keys_of):,}: unchanged {len(keys_of) - len(split) - len([k for k in renamed if len(keys_of[target[k]]) == 1]):,}, "
      f"renamed (suffix added) {len([k for k in renamed if len(keys_of[target[k]]) == 1]):,}, SPLIT {len(split):,} "
      f"(new horse rows {len(new_keys):,}, entries moved {len(moved):,}, rows left with no entries {len(orphan):,})")
ped = [hid for hid in split if horses[hid][4] or horses[hid][5]]
print(f"split horses carrying a pedigree (kept on the original row, review): {len(ped)}")
rep = []
for hid, ks in sorted(split.items(), key=lambda kv: horses[kv[0]][1]):
    rep.append(dict(horse_id=hid, name_now=horses[hid][1], keys=" | ".join(f"{name_of[k]} x{n}" for k, n in ks.most_common()),
                    pedigree=bool(horses[hid][4] or horses[hid][5])))
for r in rep[:60]:
    print("  split:", r["name_now"], "->", r["keys"], "(pedigree)" if r["pedigree"] else "")
if OUT:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"rekey_splits_{db.stem}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["horse_id", "name_now", "keys", "pedigree"]); w.writeheader(); w.writerows(rep)
if not EXEC:
    sys.exit(0)

# ---- execute (scratch only)
cur = c.cursor()
for k in renamed:                         # two phases: avoid UNIQUE clashes mid-update
    cur.execute("UPDATE horses SET normalized_name=? WHERE id=?", (f"__tmp__{target[k]}", target[k]))
for k in renamed:
    cur.execute("UPDATE horses SET name=?, country=?, normalized_name=? WHERE id=?",
                (name_of[k], name_of[k + "\0country"], k, target[k]))
for k in new_keys:
    cur.execute("INSERT INTO horses (name, country, normalized_name) VALUES (?, ?, ?)",
                (name_of[k], name_of[k + "\0country"], k))
    target[k] = cur.lastrowid
upd = [(target[k], eid) for eid, (hid, k) in ent_key.items() if target[k] != hid]
cur.executemany("UPDATE entries SET horse_id=? WHERE id=?", upd)
# fetchall() first: a PRAGMA on the same cursor inside the loop ended it after the first table
# (the 11/23 and 11/29 runs updated no derived table; fixed 11/29, derived tables are rebuilt anyway)
tabs = [t for (t,) in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        if t != "entries" and {"entry_id", "horse_id"} <= {r[1] for r in c.execute(f'PRAGMA table_info("{t}")')}]
for t in tabs:
    cur.executemany(f'UPDATE "{t}" SET horse_id=? WHERE entry_id=?', upd)
c.commit()
print(f"executed: {len(renamed)} renamed, {len(new_keys)} new rows, {len(upd)} entries moved; horse_id also updated in {tabs}")
