"""1.4 item 1: raw PP text for 20 changed DED starts (19 shippers + Wave Maker, the one data-track row), for the hand check."""
import re, sqlite3, sys
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H.parent)); sys.stdout.reconfigure(encoding="utf-8")
import brisnet_pp_parser as bp
d = pd.read_csv(H / "results/bundle/item1/item1_changed_rows.csv"); d = d[(d.track == "DED") & (d.reread_days == d.new)]
own = d.chart_last_track.isin("CT DED ELP EVD FG GP LAD MNR".split())
k = pd.concat([d[~own].sample(19, random_state=20261130), d[own]]).sort_values(["race_date", "race_num"])
k.to_csv(H / "results/bundle/item1/handcheck_pick.csv", index=False)
c = sqlite3.connect("file:D:/Benter Model_v2 Data/scratch_archive_impact/control.db?mode=ro", uri=True)
orig = bp.last_race_date_from_block
for pdf, g in k.groupby("source_pdf"):
    blocks = []
    bp.last_race_date_from_block = lambda b: (blocks.append(list(b)), orig(b))[1]
    bp.parse_pp_file(ROOT / "Delta Downs/ded-pps-files" / pdf)
    for x in g.itertuples():
        key = re.sub("[^a-z]", "", x.name.lower())
        bl = [b for b in blocks if key in re.sub("[^a-z]", "", " ".join(b[:6]).lower())]
        dt = [l for l in bl[0] if bp._pp_line_date(l)] if bl else []
        hist = c.execute("""SELECT rd.race_date, t.code FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
            JOIN tracks t ON t.id=rd.track_id WHERE e.horse_id=(SELECT horse_id FROM entries WHERE id=?) AND rd.race_date<?
            ORDER BY 1 DESC LIMIT 1""", (x.entry_id, x.race_date)).fetchall()
        print(f"== {x.race_date} R{x.race_num} #{x.program_num} {x.name} | old {x.old} new {x.new} | DB last {hist} | chart {x.last_raced_raw} | blocks {len(bl)}")
        for l in dt[:2]:
            print("   PP:", re.sub(r"\s+", " ", l).strip()[:110])
