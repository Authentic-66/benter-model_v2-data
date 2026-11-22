"""Feeder scoping 2d (read-only): par-cell coverage for feeder tracks, from the 2023 chart XMLs.

For each track: 2023 Thoroughbred races with a winning time, by (surface, distance) and by
(surface, distance, condition), then scaled to 2022-26 and to a 2022-24 history window by the
number of charts on disk per year (supply.csv). Cell minimums as speed_figures_dpv1:
fine (track, surface, distance, condition) n >= 20; coarse (track, surface, distance) n >= 10.
Usage: python -I pars.py <out dir> <xml dir> <supply.csv> TRK [TRK ...]
"""
import os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
OUT, XMLD, SUP = sys.argv[1], sys.argv[2], sys.argv[3]
TRK = set(sys.argv[4:])
fine = defaultdict(Counter); coarse = defaultdict(Counter); notime = Counter(); tb = Counter()
for fn in sorted(os.listdir(XMLD)):
    m = re.match(r"^([a-z]+)(\d{8})tch\.xml$", fn)
    if not m or m.group(1).upper() not in TRK:
        continue
    t = m.group(1).upper()
    try:
        root = ET.parse(os.path.join(XMLD, fn)).getroot()
    except ET.ParseError:
        continue
    for r in root.findall("RACE"):
        if (r.findtext("BREED") or "").strip() != "TB":
            continue
        tb[t] += 1
        wt = float(r.findtext("WIN_TIME") or 0)
        if wt <= 0:
            notime[t] += 1
            continue
        surf = (r.findtext("SURFACE") or "").strip()  # D dirt, T turf, A all-weather
        key = (surf, (r.findtext("DISTANCE") or "").strip() + (r.findtext("DIST_UNIT") or "").strip())
        coarse[t][key] += 1
        fine[t][key + ((r.findtext("TRK_COND") or "").strip(),)] += 1
sup = pd.read_csv(SUP).set_index("track")
rows = []
for t in sorted(TRK):
    if t not in sup.index:
        continue
    d23 = max(int(sup.loc[t, "disk_2023"]), 1)
    s_all = sum(int(sup.loc[t, f"disk_{y}"]) for y in range(2022, 2027)) / d23
    s_hist = sum(int(sup.loc[t, f"disk_{y}"]) for y in range(2022, 2025)) / d23
    n = sum(coarse[t].values())
    r = dict(track=t, tb_races_2023=tb[t], timed_2023=n, untimed_2023=notime[t], coarse_cells=len(coarse[t]),
             fine_cells=len(fine[t]), scale_2022_26=round(s_all, 2), scale_2022_24=round(s_hist, 2))
    for lab, s in (("all", s_all), ("hist", s_hist)):
        cc = {k: v * s for k, v in coarse[t].items()}; ff = {k: v * s for k, v in fine[t].items()}
        r[f"est_races_{lab}"] = round(n * s)
        r[f"coarse_ok_{lab}"] = sum(1 for v in cc.values() if v >= 10)
        r[f"fine_ok_{lab}"] = sum(1 for v in ff.values() if v >= 20)
        # share of timed races that would get a par (fine, else coarse)
        cov = sum(v for k, v in ff.items() if v >= 20 or cc[k[:2]] >= 10)
        r[f"race_share_with_par_{lab}"] = round(cov / max(n * s, 1e-9), 3)
    r["top_cells_2023"] = " ".join(f"{s}{d}:{v}" for (s, d), v in coarse[t].most_common(6))
    rows.append(r)
df = pd.DataFrame(rows).sort_values("est_races_all", ascending=False)
df.to_csv(os.path.join(OUT, "pars_coverage.csv"), index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 90)
print(df.to_string())
