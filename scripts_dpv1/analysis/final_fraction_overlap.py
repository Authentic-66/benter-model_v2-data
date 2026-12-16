"""Final-fraction study, redundancy check (Doug, 2026-12-16). READ-ONLY (mode=ro).

How much does the last-race final-fraction figure (final_fraction.py) overlap
the model's own last_str_gain / last_str_gain_rank_pct (stretch_run.py, the
live definition, computed here on shadow.db)?

* Correlations (Pearson and Spearman), per starter, between
  last_ff (s/f, lower = faster) and last_str_gain (lengths, higher = better),
  and between last_ff_rank_pct (0 = fastest in that last race's field) and
  last_str_gain_rank_pct (0 = best gain). Signs are flipped for the first
  pair so that + means "agree".
* In the study's race set (final_fraction.py results()), how often the fastest
  closer is also the starter with the top last_str_gain (ties: lower program
  number), against chance (1 / starters with both values).
Overall, DED only, and per period.

  python scripts_dpv1/analysis/final_fraction_overlap.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import final_fraction as ff  # noqa: E402
from stretch_run import last_race_features  # noqa: E402


def corr_block(d: pd.DataFrame) -> dict:
    a = d.dropna(subset=["last_fig", "last_str_gain"])
    b = d.dropna(subset=["last_ff_rank", "last_str_gain_rank_pct"])
    return dict(
        n=len(a),
        pearson=-a.last_fig.corr(a.last_str_gain),
        spearman=-a.last_fig.corr(a.last_str_gain, method="spearman"),
        n_rank=len(b),
        rank_pearson=b.last_ff_rank.corr(b.last_str_gain_rank_pct),
        rank_spearman=b.last_ff_rank.corr(b.last_str_gain_rank_pct, method="spearman"))


def main():
    con = sqlite3.connect(f"file:{ff.SHADOW}?mode=ro", uri=True)
    races, ents = ff.build(con)
    # within-field rank of the figure in each race (0 = fastest), then the previous start's value
    r = ents.groupby("race_id").fig.rank(method="min")
    n = ents.groupby("race_id").fig.transform("count")
    ents["ff_rank"] = ((r - 1) / (n - 1)).where(n > 1)
    ents = ents.sort_values(["horse_id", "rdate", "race_id"])
    ents["last_ff_rank"] = ents.groupby("horse_id").ff_rank.shift()
    ents.loc[ents.groupby("horse_id").rdate.shift() == ents.rdate, "last_ff_rank"] = np.nan
    sg = last_race_features(con)[["entry_id", "last_str_gain", "last_str_gain_rank_pct"]]
    ents = ents.merge(sg, on="entry_id", how="left")
    st = ents[(ents.rdate >= "2019-01-01") & (ents.non_betting.fillna(0) != 1)
              & (ents.fin.notna() | (ents.fs == "DNF"))]

    print("CORRELATIONS (per starter; + = the two measures agree)")
    for name, d in [("all", st), ("DED", st[st.trk == "DED"]),
                    ("discovery 2019-23", st[st.rdate < "2024"]), ("holdout 2024-26", st[st.rdate >= "2024"])]:
        c = corr_block(d)
        print(f"  {name:<18} figure vs gain: n {c['n']:>7}, Pearson {c['pearson']:.3f}, Spearman {c['spearman']:.3f}"
              f" | rank vs rank: n {c['n_rank']:>7}, Pearson {c['rank_pearson']:.3f}, Spearman {c['rank_spearman']:.3f}")

    res = ff.results(ents)
    keep = set(res.race_id)
    rows = []
    for rid, g in st[st.race_id.isin(keep)].groupby("race_id"):
        g = g.assign(pn=pd.to_numeric(g.pgm.str.extract(r"(\d+)")[0], errors="coerce"), pa=g.pgm.fillna(""))
        f = g[g.last_fig.notna()]
        top_ff = f.sort_values(["last_fig", "pn", "pa"]).iloc[0]
        s = g[g.last_str_gain.notna()]
        if s.empty:
            continue
        top_sg = s.assign(neg=-s.last_str_gain).sort_values(["neg", "pn", "pa"]).iloc[0]
        both = g[g.last_fig.notna() & g.last_str_gain.notna()]
        rows.append(dict(race_id=rid, rdate=top_ff.rdate, trk=top_ff.trk,
                         same=int(top_ff.entry_id == top_sg.entry_id),
                         chance=1 / len(both) if len(both) else np.nan))
    o = pd.DataFrame(rows)
    print("\nFASTEST CLOSER = TOP last_str_gain HORSE (study race set)")
    for name, d in [("all", o), ("DED", o[o.trk == "DED"]),
                    ("discovery 2019-23", o[o.rdate < "2024"]), ("holdout 2024-26", o[o.rdate >= "2024"])]:
        print(f"  {name:<18} races {len(d):>6}: same horse {d.same.mean() * 100:5.1f}%  (chance {d.chance.mean() * 100:4.1f}%)")


if __name__ == "__main__":
    main()
