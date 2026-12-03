"""Read-only: one runners table from scratch_wide/wide.db -> scratch_wide/debut/runners.pkl."""
import sqlite3, re, sys
import pandas as pd
from pathlib import Path
WIDE = Path(__file__).resolve().parents[3] / "scratch_wide" / "wide.db"
OUT = WIDE.parent / "debut" / "runners.pkl"
c = sqlite3.connect(f"file:{WIDE.as_posix()}?mode=ro", uri=True)
df = pd.read_sql("""
select e.id entry_id, e.race_id, d.race_date, t.code track, r.race_num, r.breed,
       e.horse_id, e.trainer_id, tr.name trainer, e.program_num, e.last_raced_raw,
       e.final_odds, e.official_finish_pos fin, e.finish_status, e.win_payout, e.place_payout,
       e.show_payout, coalesce(e.non_betting,0) non_betting
from entries e join races r on r.id=e.race_id join race_days d on d.id=r.race_day_id
join tracks t on t.id=d.track_id left join trainers tr on tr.id=e.trainer_id""", c)
def tkey(n):
    if not n: return None
    if "," in n:
        last, rest = n.split(",", 1)
    else:
        parts = n.split(); last, rest = parts[0], " ".join(parts[1:])
    first = rest.split()[0] if rest.split() else ""
    return re.sub(r"[^a-z]", "", last.lower()) + "|" + re.sub(r"[^a-z]", "", first.lower())
df["tkey"] = df.trainer.map(tkey)
df["race_date"] = pd.to_datetime(df.race_date)
df["debut_chart"] = df.last_raced_raw.str.strip().eq("---")
first = df.groupby("horse_id").race_date.transform("min")
df["debut_db"] = df.race_date.eq(first)
df.to_pickle(OUT)
print(len(df), "rows ->", OUT)
print("trainer ids", df.trainer_id.nunique(), "keys", df.tkey.nunique())
