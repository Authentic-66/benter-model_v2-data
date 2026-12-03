"""Step 1: debut counts by track and year (all years, counts only, no grading)."""
import pandas as pd
from pathlib import Path
df = pd.read_pickle(Path(__file__).resolve().parents[3] / "scratch_wide/debut/runners.pkl")
df = df[~df.breed.isin(["QuarterHorse", "Arabian"]) & df.race_date.ge("2022-01-01")]
df["year"] = df.race_date.dt.year
out = []
d = df[df.debut_chart]
tab = d.pivot_table(index="track", columns="year", values="entry_id", aggfunc="count", fill_value=0)
tab["total"] = tab.sum(axis=1); tab = tab.sort_values("total", ascending=False)
tab.loc["ALL"] = tab.sum()
out.append("Debut runners (chart Last Raced = ---), Thoroughbred, 2022-2026-11-28\n" + tab.to_string())
A = df[df.debut_chart & ~df.debut_db]
B = df[~df.debut_chart & df.debut_db]
out.append(f"\nAll runners 2022+: {len(df):,}; chart debut {df.debut_chart.sum():,} ({df.debut_chart.mean():.1%}); "
           f"DB-first-start {df.debut_db.sum():,}; both {(df.debut_chart & df.debut_db).sum():,}")
out.append(f"\nA. Chart says debut, DB has an EARLIER start for the horse: {len(A)}")
out.append(A.groupby("year").size().to_string())
A.to_csv("results/step1_disagree_A.csv", index=False)
out.append(f"\nB. Chart says raced before, DB has no earlier start (prior race outside archive): {len(B):,}")
out.append(B.groupby("year").size().to_string())
# B where the chart's last-raced track code is an archive track -> worth a look
codes = set(df.track)
import re
def lr_track(s):
    m = re.match(r"\d{1,2}[A-Za-z]{3}\d{2}(\d{1,2})([A-Z]+?)(\d+)$", str(s).strip())
    return m.group(2) if m else None
B = B.assign(lr_track=B.last_raced_raw.map(lr_track))
B2 = B[B.lr_track.isin(codes)]
out.append(f"   of which the chart's last race is at an archive track: {len(B2):,}")
out.append(B2.groupby("year").size().to_string())
B2.to_csv("results/step1_disagree_B_archive_track.csv", index=False)
txt = "\n".join(out); print(txt); open("results/step1_counts.txt", "w").write(txt)
