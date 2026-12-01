"""Proof after the reload (read-only). Usage: reload_proof.py <db> <backup db> [<read dir>]"""
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent), str(H.parents[1] / "scripts")]
import load_pp_card as lp  # noqa: E402

R = Path(sys.argv[3] if len(sys.argv) > 3 else "D:/Benter Model_v2 Data/scratch_wide/maint1201/read_b")
ro = lambda p: sqlite3.connect(f"file:{Path(p).resolve().as_posix()}?mode=ro", uri=True)
c, o = ro(sys.argv[1]), ro(sys.argv[2])
ok = True


def say(b, *a):
    global ok
    ok &= bool(b)
    print("PASS" if b else "FAIL", *a)


say(c.execute("pragma integrity_check").fetchone() == ("ok",), "integrity")
# 1 every stored field of every row equals the re-read
mem = sqlite3.connect(":memory:")
for f in sorted(R.glob("*.json")):
    lp.stage_pp_entries(mem, json.loads(f.read_text(encoding="utf-8")))
skip = {"id", "entry_id", "match_status", "match_method"}
cc = [r[1] for r in mem.execute("pragma table_info(pp_entries_raw)") if r[1] not in skip]
q = "select " + ",".join(f'"{x}"' for x in cc) + " from pp_entries_raw order by track,race_date,race_num,id"
a, b = c.execute(q).fetchall(), mem.execute(q).fetchall()
bad = sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))
say(bad == 0, f"1 all {len(cc)} stored fields equal the re-read: rows {len(a)} vs {len(b)}, differing {bad}")
say(c.execute("select count(*) from pp_entries_raw where pp_text_reader is not 'pdfplumber'").fetchone()[0] == 0, "1b every row read with pdfplumber")
# 2 best speed never above the printed lifetime best
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
rx = re.compile(r"Life:\s*(\d+)\s+\d+\s*-\s*\d+\s*-\s*\d+\s+\$\d{1,3}(?:,\d{3})*\s*(\d{1,3})?(?!\S)")
out = []
for f in sorted((H.parent / "candidate_speed_fix/results/cards").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    life = {}
    for x in d["life"]:
        m = rx.search(x["right"])
        if m:
            life.setdefault(norm(x["left"]), set()).add((int(m[1]), int(m[2]) if m[2] else None))
    for rn, p, nm, bs, ls in c.execute("select race_num,program_num,horse_name,pp_best_speed,pp_last_speed from pp_entries_raw "
                                       "where track=? and race_date=?", (d["track"], d["date"])):
        pg, h = re.sub(r"\.0$", "", str(p)).lower(), norm(nm)
        hit = list({v for s, vs in life.items() if s.startswith(pg + h) or re.match(r"^\d{1,2}[a-z]?" + re.escape(h), s) for v in vs})
        one = hit[0] if len(hit) == 1 else (None, None)
        out.append((d["track"], d["date"], rn, p, nm, bs, ls, *one))
t = pd.DataFrame(out, columns="track date race pgm horse best last starts printed".split())
for k in ("best", "last", "starts", "printed"):
    t[k] = pd.to_numeric(t[k])
v = t[t.printed.notna()]
say((v["best"] > v.printed).sum() == 0, f"2 best speed above the printed lifetime best: {int((v['best'] > v.printed).sum())} of {len(v)} rows "
    f"with a printed figure (equal {int((v['best'] == v.printed).sum())}, below {int((v['best'] < v.printed).sum())})")
say((v["last"] > v.printed).sum() == 0, f"2b last speed above the printed lifetime best: {int((v['last'] > v.printed).sum())}")
w = v[v.starts <= 8]
say((w["best"] != w.printed).sum() == 0, f"2c 8 or fewer starts equal the printed figure: {int((w['best'] == w.printed).sum())} of {len(w)}")
print("rows whose box was not matched by name:", t[t.starts.isna()][["track", "date", "race", "horse", "best"]].values.tolist())


# 3 nothing else in the DB changed
def th(con, tb):
    h = hashlib.sha256()
    for r in con.execute(f'select * from "{tb}"'):
        h.update(repr(r).encode())
    return h.hexdigest()


tabs = lambda con: sorted(r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"))
say(tabs(c) == tabs(o), "3 same tables")
diff = [x for x in tabs(c) if x != "pp_entries_raw" and th(c, x) != th(o, x)]
say(not diff, f"3b all other {len(tabs(c)) - 1} tables identical to the backup", diff)
SC = "select group_concat(sql) from (select sql from sqlite_master where name not like 'sqlite_%' order by name)"
say(c.execute(SC).fetchone() == o.execute(SC).fetchone(), "3c schema identical")
# 4 links to the corpus kept
L = lambda con: dict(con.execute("select entry_id,track||race_date||race_num||upper(program_num) from pp_entries_raw where entry_id is not null"))
x, y = L(c), L(o)
say(set(y) <= set(x), f"4 corpus links kept: {len(set(y) & set(x))} of {len(y)}; new {len(set(x) - set(y))}")
S = "select track,race_date,race_num,horse_norm,pp_best_speed,pp_last_speed from pp_entries_raw"
sp = {tuple(r[:4]): r[4:] for r in o.execute(S)}
nb = nl = m = 0
for r in c.execute(S):
    s = sp.get(tuple(r[:4]))
    if s:
        m += 1
        nb += s[0] != r[4]
        nl += s[1] != r[5]
print(f"changed from stored: best speed {nb}, last speed {nl} of {m} rows matched by name")
sys.exit(not ok)
