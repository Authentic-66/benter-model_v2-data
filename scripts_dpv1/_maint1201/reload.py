"""Reload the 88 stored PP cards into pp_entries_raw with the fixed reader (Doug 2026-12-01). One transaction.
Rows come from read_a (live loader, full PDF read); read_b (live code on the 11/30 page text) must be equal. Card-level
replace via the live load_pp_card.stage_pp_entries. The corpus link (entry_id, match_status, match_method) is kept per horse.
Usage: reload.py <db> [--commit] [--fail-at N]"""
import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent), str(H.parents[1] / "scripts")]
import load_pp_card as lp  # noqa: E402
from parse_pp_files import CORPUS_TRACKS  # noqa: E402

A = Path("D:/Benter Model_v2 Data/scratch_wide/maint1201/read_a")
B = A.with_name("read_b")
db = Path(sys.argv[1])
man = json.load(open(H / "backup/manifest.json"))
want = [v for k, v in man.items() if "racing_full" in k][0]
assert hashlib.sha256(open(db, "rb").read()).hexdigest() == want, "DB is not the backed-up state"
fa = sorted(A.glob("*.json"))
assert len(fa) == 88 and len(list(B.glob("*.json"))) == 88
cards = []
for f in fa:
    a = json.loads(f.read_text(encoding="utf-8"))
    b = json.loads((B / f.name).read_text(encoding="utf-8"))
    assert a == b, ("read_a != read_b", f.name)
    cards.append(a)
print("read_a == read_b on", len(cards), "cards")
c = sqlite3.connect(str(db), isolation_level=None)  # no implicit transactions
# The live stage_pp_entries calls ensure_pp_raw_table -> executescript, which COMMITS any open transaction (it did in the first
# dry run, 12/01). So the table is ensured BEFORE the transaction, and the call inside is a no-op in THIS script only.
lp.ensure_pp_raw_table(c)
lp.ensure_pp_raw_table = lambda conn: None
ended = []
c.set_trace_callback(lambda q: ended.append(q) if re.match(r"\s*(commit|end|rollback|savepoint|release)", q, re.I) else None)
# Nothing reaches the file before COMMIT: a spilled page that was an unused free-list page is not journaled, so a rollback would
# leave its old bytes changed (first scratch dry run: 2 such pages).
c.execute("pragma cache_spill=off")
assert c.execute("pragma cache_spill").fetchone()[0] == 0
c.execute("begin immediate")
fail_at = int(sys.argv[sys.argv.index("--fail-at") + 1]) if "--fail-at" in sys.argv else None
have = {tuple(r) for r in c.execute("select distinct track,race_date from pp_entries_raw")}
assert have == {(a["track"], a["race_date"]) for a in cards}
pg = lambda s: re.sub(r"\.0$", "", str(s)).strip().upper()
tot, notes = Counter(), []
try:
    for n, a in enumerate(cards, 1):
        if n == fail_at:
            raise RuntimeError(f"deliberate stop at card {n}")
        t, d = a["track"], a["race_date"]
        old = c.execute("select race_num,horse_norm,program_num,entry_id,match_status,match_method,horse_name "
                        "from pp_entries_raw where track=? and race_date=?", (t, d)).fetchall()
        byn, byp = {}, {}
        for r in old:
            byn.setdefault((r[0], r[1]), []).append(r)
            byp.setdefault((r[0], pg(r[2])), []).append(r)
        stat = Counter(r[4] for r in old)
        tot["old"] += len(old)
        tot["new"] += lp.stage_pp_entries(c, a)
        used = set()
        for rid, rn, hn, p, nm in c.execute("select id,race_num,horse_norm,program_num,horse_name from pp_entries_raw "
                                            "where track=? and race_date=?", (t, d)).fetchall():
            q, how = byn.get((rn, hn), []), "name"
            if len(q) != 1:
                q, how = byp.get((rn, pg(p)), []), "program"
            if len(q) == 1:
                o = q[0]
                used.add(o)
                tot["link kept by " + how] += 1
                if how == "program" or o[6] != nm:
                    notes.append((t, d, rn, p, "name", o[6], "->", nm))
                c.execute("update pp_entries_raw set entry_id=?,match_status=?,match_method=? where id=?", (o[3], o[4], o[5], rid))
                continue
            e = c.execute("""select e.id from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id
                join tracks x on x.id=rd.track_id join horses h on h.id=e.horse_id
                where x.code=? and rd.race_date=? and r.race_num=? and h.normalized_name=?""", (t, d, rn, hn)).fetchall()
            if "pending_prediction_card" in stat:
                st = ("pending_prediction_card", None, None)
            elif t in CORPUS_TRACKS and len(e) == 1:
                st = ("matched", "exact_name", e[0][0])
            else:
                st = ("no_race" if set(stat) == {"no_race"} else "no_corpus" if t not in CORPUS_TRACKS else "no_horse", None, None)
            c.execute("update pp_entries_raw set match_status=?,match_method=?,entry_id=? where id=?", (*st, rid))
            tot["new row"] += 1
            notes.append((t, d, rn, p, nm, "NEW ROW", st))
        for r in old:
            if r not in used:
                tot["old row gone"] += 1
                notes.append((t, d, r[0], r[2], r[6], "OLD ROW GONE", r[3]))
    print(dict(tot))
    print(*notes, sep="\n")
    print("linked rows", c.execute("select count(*) from pp_entries_raw where entry_id is not null").fetchone(), "duplicate links",
          c.execute("select count(*) from (select 1 from pp_entries_raw where entry_id is not null group by entry_id having count(*)>1)").fetchone())
    assert c.in_transaction and not ended, ("transaction was ended early", ended)
    if "--commit" in sys.argv:
        c.execute("commit")
        print("COMMITTED")
    else:
        c.execute("rollback")
        print("rolled back (dry run)")
except BaseException:
    if c.in_transaction:
        c.execute("rollback")
    raise
finally:
    c.close()
