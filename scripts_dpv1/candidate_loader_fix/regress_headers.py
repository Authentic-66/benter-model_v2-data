"""Read-only: live vs candidate parse of every PP race header held (pp_entries_raw), checked against the chart."""
import sqlite3, sys, collections, csv
from pathlib import Path
import candidate_loader as C
L = C.L; REPO = Path(__file__).resolve().parents[2]
l = sqlite3.connect(f"file:{(REPO/'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
s = sqlite3.connect("file:D:/Benter Model_v2 Data/shadow/shadow.db?mode=ro", uri=True)
ch = {(t, d, n): (rt, y) for t, d, n, rt, y in s.execute("""select t.code,rd.race_date,r.race_num,r.race_type,r.distance_yards from races r
  join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id where rd.race_date>='2026-05-01'""")}
q = l.execute("select track,race_date,race_num,pp_conditions,count(*) from pp_entries_raw group by 1,2,3").fetchall()
n = lambda x: (x or "").upper().replace(" ", ""); cnt = collections.Counter(); rows = []
for t, d, r, c, k in q:
    a = (C.LIVE_DIST(c)[1], C.LIVE_TYPE(c)); b = (C.parse_distance(c)[1], C.parse_race_type(c)); h = ch.get((t, d, r))
    pa, pb = L.parse_claiming_price(c, a[1]), L.parse_claiming_price(c, b[1])
    assert pa == pb, (t, d, r)
    cnt["races"] += 1
    if a == b: cnt["unchanged"] += 1; continue
    for i, nm in enumerate(("distance", "type")):
        if a[i] != b[i]:
            v = "no chart" if not h or h[1 - i] is None else ("now matches chart" if (b[i] == h[1] if i == 0 else n(b[i]) == n(h[0])) else "STILL WRONG")
            cnt[(nm, v, "DED meet" if t == "DED" and d >= "2026-10-09" else "other")] += 1
            rows.append([t, d, r, k, c, nm, a[i], b[i], h[1 - i] if h else "", v])
print(*cnt.items(), sep="\n")
w = csv.writer(open(Path(__file__).parent / "results/header_changes.csv", "w", newline="", encoding="utf-8"))
w.writerow("track date race horses header item live candidate chart check".split()); w.writerows(rows)
