"""1.4: the FIXED scored-start set and shipper list for the pass mark (registered 2026-11-29).

Read-only on the live DB. One list, used identically by every arm (A, B, C, D), whatever
history each arm can see.

Scored starts = the rows the training frame scores (prepare_training_dpv1.load_full_frame):
entry_features_dpv1 rows at the 5 model tracks (CT, DED, ELP, GP, MNR), race date in the
registered 2024-26 folds (2024-01-01 on), races with at least one recorded finisher
(drop_unrun_races). Taken from the LIVE DB, so the set is the live DB's own: the 28
live-track days added in the wide scratch DB are not in it. Entry ids are the live ids
(the wide DB and every arm DB keep them; checked: 145,551 of 145,551 live rows 2023+).

Group, from the chart's own "Last Raced" field (entries.last_raced_raw), so it does not
depend on which tracks an arm has loaded:
  no_data_shipper  last race at a track with no data in the live DB (any code other than
                   the live DB's 8 tracks CT DED ELP EVD FG GP LAD MNR; foreign codes such
                   as 24Feb24KAR3 included)
  data_track       last race at one of those 8 tracks
  first_time       no last race ('---' or empty)

  python -I make_scored_starts.py            -> registered/scored_starts_2024_26.csv
                                                registered/shipper_list_2024_26.csv (+ sha256)
"""
import csv
import hashlib
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIVE = ROOT / "scripts" / "racing_full.db"
OUT = HERE / "registered"
MODEL_TRACKS = ("CT", "DED", "ELP", "GP", "MNR")
LIVE8 = {"CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"}
# date, race number, track, finish position: 10Dec231GP2 (as step3_checks.lr); foreign codes
# carry no race number: 24Feb24KAR3.
US = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})(\d{1,2})([A-Z]+)(\d*)$")
FOREIGN = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})([A-Z]+)(\d*)$")
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def last_race(s):
    s = (s or "").strip()
    m = US.match(s)
    if m and m.group(2) in MON:
        return m.group(5), f"20{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = FOREIGN.match(s)
    if m and m.group(2) in MON:
        return m.group(4), f"20{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return None, None


def main():
    c = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True)
    q = ",".join("?" * len(MODEL_TRACKS))
    rows = c.execute(f"""
        SELECT f.entry_id, t.code, rd.race_date, r.race_num, e.program_num, h.name, e.finish_pos,
               e.last_raced_raw, r.id
        FROM entry_features_dpv1 f
        JOIN entries e ON e.id = f.entry_id JOIN races r ON r.id = e.race_id
        JOIN race_days rd ON rd.id = r.race_day_id JOIN tracks t ON t.id = rd.track_id
        LEFT JOIN horses h ON h.id = e.horse_id
        WHERE rd.race_date >= '2024-01-01' AND t.code IN ({q})
        ORDER BY rd.race_date, t.code, r.race_num, e.id""", MODEL_TRACKS).fetchall()
    ran = {rid for (rid,) in c.execute("SELECT DISTINCT race_id FROM entries WHERE finish_pos IS NOT NULL")}
    OUT.mkdir(exist_ok=True)
    allrows, ship, bad = [], [], []
    for eid, trk, d, rn, pgm, name, fp, raw, rid in rows:
        if rid not in ran:
            continue
        lt, ld = last_race(raw)
        s = (raw or "").strip()
        if lt is None:
            if s not in ("", "---"):
                bad.append((eid, raw))
            grp = "first_time"
        else:
            grp = "data_track" if lt in LIVE8 else "no_data_shipper"
        rec = dict(entry_id=eid, track=trk, race_date=d, race_num=rn, program_num=pgm, horse=name,
                   finish_pos=fp, last_raced_raw=raw, last_race_track=lt, last_race_date=ld, group=grp)
        allrows.append(rec)
        if grp == "no_data_shipper":
            ship.append(dict(rec, reason=f"last race {ld} at {lt}, a track with no data in the live DB"))
    if bad:
        raise SystemExit(f"unparsed Last Raced values: {bad[:10]}")
    for path, data in ((OUT / "scored_starts_2024_26.csv", allrows), (OUT / "shipper_list_2024_26.csv", ship)):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n"); w.writeheader(); w.writerows(data)
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{path.name}: {len(data)} rows; sha256 {h}")
    from collections import Counter
    print("groups:", dict(Counter(r["group"] for r in allrows)))
    print("shippers by year:", dict(Counter(r["race_date"][:4] for r in ship)),
          "| by model track:", dict(Counter(r["track"] for r in ship)))


if __name__ == "__main__":
    main()
