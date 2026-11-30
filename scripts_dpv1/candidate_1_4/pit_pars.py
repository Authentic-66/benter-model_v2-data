"""1.4 step 4 (roadmap 1.4 item 2): point-in-time (as-of-date) speed-figure pars.

CANDIDATE ONLY. The live module ``speed_figures_dpv1.py`` is imported, never
changed, and this script never writes to the live DB (it opens it read-only).

Modes
-----
* ``off``  = the live frozen path, unchanged: ``load_frozen_stats`` +
  ``frozen_par_times`` + ``compute_entry_speed_figures`` from
  ``speed_figures_dpv1`` under the version in ``speed_par_config.json``.
* ``pit``  = point-in-time pars. Each race's par uses only timed races at the
  same track run on EARLIER DATES (strictly before its race date; same-day
  races excluded). Same cells and rule as the frozen pars:
  fine (track, surface, distance, condition) median if n >= 20 earlier races,
  else coarse (track, surface, distance) median if n >= 10, else no par and
  no figure. Track is never pooled. Figure formula unchanged.

Commands
--------
  prove-off   --db LIVE      OFF recomputed in memory == the live
                             computed_speed_figures_dpv1 table (every row,
                             every column). Read-only.
  check-asof  --db LIVE      PIT cell statistics "as of" the day after the
                             freeze's last race vs the frozen par_times_dpv1
                             rows (a check of the as-of machinery). Read-only.
  build       --db SCRATCH   OFF and PIT figures for every entry; writes the
                             candidate table computed_speed_figures_dpv1_pit
                             (+ _frozen for the comparison) into the SCRATCH
                             DB only; refuses the live DB.
  report      --db SCRATCH   comparison, coverage and burn-in CSVs.
  build-cum   --db SCRATCH   1.4 item 3 ON: PIT figures with horse time from the TOTAL
                             lengths behind the crossing winner (bundle_items.py rules)
                             -> computed_speed_figures_dpv1_pit_cum. Pars unchanged (race
                             final time). Item 3 OFF = the _pit table, untouched.
  prove-cum   --db SCRATCH   _pit_cum vs _pit: pars identical on every row; crossing-first
                             figures identical; DQ official winners that did not cross
                             first listed separately. Read-only.
"""
from __future__ import annotations

import argparse
import bisect
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import speed_figures_dpv1 as sf  # noqa: E402

LIVE_DB = (HERE.parent.parent / "scripts" / "racing_full.db").resolve()
OUT = HERE / "out" / "step4_pit_pars"
PIT_TABLE = "computed_speed_figures_dpv1_pit"
PIT_CUM_TABLE = "computed_speed_figures_dpv1_pit_cum"
FROZEN_TABLE = "computed_speed_figures_dpv1_frozen"
EXISTING = ["CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"]
COLS = ["entry_id", "race_id", "track_id", "horse_time_sec", "par_time_sec",
        "raw_diff", "speed_figure", "par_cell_used", "n_cell"]
_NA = "\x00NA"   # grouping sentinel for a NULL condition (frozen groups NULL too)


def ro(db: str) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{Path(db).as_posix()}?mode=ro", uri=True)


def is_live(db: str) -> bool:
    return Path(db).resolve() == LIVE_DB


# ---------------------------------------------------------------------------
# OFF: the live frozen path
# ---------------------------------------------------------------------------

def figures_off(conn, version=None) -> pd.DataFrame:
    version = version or sf.active_par_version()
    races = sf.load_race_times(conn)
    fine, coarse = sf.load_frozen_stats(conn, version)
    par, n_new = sf.frozen_par_times(fine, coarse, races)
    out = sf.compute_entry_speed_figures(sf.load_entries(conn), par)
    out.attrs["n_new_cells"] = n_new
    out.attrs["version"] = version
    return out


# ---------------------------------------------------------------------------
# PIT: as-of-date pars
# ---------------------------------------------------------------------------

def load_race_times_dated(conn) -> pd.DataFrame:
    df = pd.read_sql_query(
        """SELECT r.id AS race_id, rd.track_id, rd.race_date, r.distance_yards,
                  r.surface, r.track_condition, r.final_time
           FROM races r JOIN race_days rd ON rd.id = r.race_day_id
           WHERE r.distance_yards IS NOT NULL AND r.surface IS NOT NULL""", conn)
    df["final_time_sec"] = df["final_time"].map(sf.parse_final_time_seconds)
    return df


def _asof_stats(df: pd.DataFrame, key: list[str], prefix: str) -> pd.DataFrame:
    """For every race: median and count of timed races in its cell on
    strictly earlier dates."""
    g = df.copy()
    g["_k"] = list(zip(*[g[c].fillna(_NA) if g[c].dtype == object else g[c]
                         for c in key]))
    g = g.sort_values(["_k", "race_date", "race_id"], kind="mergesort")
    med = np.full(len(g), np.nan)
    cnt = np.zeros(len(g), dtype=np.int64)
    keys = g["_k"].to_numpy()
    dates = g["race_date"].to_numpy()
    times = g["final_time_sec"].to_numpy()
    i, n = 0, len(g)
    while i < n:
        k = keys[i]
        pool: list[float] = []
        j = i
        while j < n and keys[j] == k:
            d = dates[j]
            e = j
            while e < n and keys[e] == k and dates[e] == d:
                e += 1
            m = len(pool)
            if m:
                med[j:e] = (pool[m // 2] if m % 2
                            else (pool[m // 2 - 1] + pool[m // 2]) / 2.0)
            cnt[j:e] = m
            for t in times[j:e]:
                if t == t:            # not NaN
                    bisect.insort(pool, float(t))
            j = e
        i = j
    return pd.DataFrame({"race_id": g["race_id"].to_numpy(),
                         f"{prefix}_median": med, f"{prefix}_n": cnt})


def pit_race_pars(races: pd.DataFrame) -> pd.DataFrame:
    fine = _asof_stats(races, sf.FINE_KEY, "fine")
    coarse = _asof_stats(races, sf.COARSE_KEY, "coarse")
    p = races[["race_id", "race_date"] + sf.FINE_KEY].merge(fine, on="race_id")
    p = p.merge(coarse, on="race_id")
    use_fine = p["fine_n"] >= sf.N_MIN_FINE
    use_coarse = (~use_fine) & (p["coarse_n"] >= sf.N_MIN_COARSE)
    p["par_time_sec"] = np.where(use_fine, p["fine_median"],
                                 np.where(use_coarse, p["coarse_median"], np.nan))
    p["par_cell_used"] = np.where(use_fine, "fine",
                                  np.where(use_coarse, "coarse", "insufficient"))
    p["n_cell"] = np.where(use_fine, p["fine_n"], p["coarse_n"]).astype(int)
    return p


def figures_pit(conn, cumulative: bool = False) -> pd.DataFrame:
    races = load_race_times_dated(conn)
    par = pit_race_pars(races)[["race_id", "par_time_sec", "par_cell_used",
                                "n_cell"]]
    e = sf.load_entries(conn)
    e["race_time_sec"] = e["final_time"].map(sf.parse_final_time_seconds)
    if cumulative:  # 1.4 item 3: total lengths behind the crossing winner
        import bundle_items as bi
        e["beaten_lengths"] = e["entry_id"].map(bi.cumulative_lengths(bi.load_margins(conn))).astype(float)
    e["horse_time_sec"] = e["race_time_sec"] + e["beaten_lengths"] * sf.SEC_PER_LENGTH
    e = e.merge(par, on="race_id", how="left")
    e["raw_diff"] = e["par_time_sec"] - e["horse_time_sec"]
    e["speed_figure"] = (sf.SF_BASE + e["raw_diff"] * sf.SEC_TO_POINTS).clip(0, 140)
    return e


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def _same(a: pd.Series, b: pd.Series) -> pd.Series:
    return (a == b) | (a.isna() & b.isna())


def cmd_prove_off(a) -> int:
    conn = ro(a.db)
    off = figures_off(conn)
    tab = pd.read_sql_query(f"SELECT * FROM {sf.SPEED_TABLE}", conn)
    m = tab.merge(off[COLS], on="entry_id", how="outer",
                  suffixes=("_tab", "_off"), indicator=True)
    print(f"db {a.db}\npar version {off.attrs['version']}, "
          f"{off.attrs['n_new_cells']} timed cells not in it")
    print(f"rows: table {len(tab)}, OFF {len(off)}, "
          f"only table {int((m._merge == 'left_only').sum())}, "
          f"only OFF {int((m._merge == 'right_only').sum())}")
    bad = 0
    for c in COLS[1:]:
        x, y = m[c + "_tab"], m[c + "_off"]
        if c == "par_cell_used":
            d = int((~_same(x, y.astype(object))).sum())
        else:
            d = int((~_same(pd.to_numeric(x), pd.to_numeric(y))).sum())
        bad += d
        print(f"  {c:<15} differing rows {d}")
    print("RESULT:", "OFF reproduces the frozen figures EXACTLY" if bad == 0
          and (m._merge == "both").all() else "DIFFERENCES FOUND")
    return 0 if bad == 0 else 1


def cmd_check_asof(a) -> int:
    conn = ro(a.db)
    version = sf.active_par_version()
    last = conn.execute("SELECT last_race_date FROM par_versions_dpv1 "
                        "WHERE par_version=?", (version,)).fetchone()[0]
    fine_f, coarse_f = sf.load_frozen_stats(conn, version)
    races = load_race_times_dated(conn)
    races = races[races.race_date <= last]
    t = races.dropna(subset=["final_time_sec"])
    fine = (t.assign(track_condition=t.track_condition.fillna(_NA))
            .groupby(sf.FINE_KEY)["final_time_sec"]
            .agg(fine_median="median", fine_n="count").reset_index())
    fine["track_condition"] = fine.track_condition.replace(_NA, np.nan)
    # the as-of machinery: stats seen by a race dated the day after `last`
    probe = races.drop_duplicates(sf.FINE_KEY).copy()
    probe["race_date"] = "9999-12-31"
    probe["race_id"] = -np.arange(1, len(probe) + 1)
    probe["final_time_sec"] = np.nan
    st = _asof_stats(pd.concat([races, probe]), sf.FINE_KEY, "fine")
    st = st[st.race_id < 0].merge(probe[["race_id"] + sf.FINE_KEY], on="race_id")
    st = st[st.fine_n > 0]
    out = []
    for name, cand in (("whole-DB groupby <= freeze date", fine),
                       ("as-of machinery", st)):
        m = fine_f.merge(cand, on=sf.FINE_KEY, how="outer",
                         suffixes=("_frz", "_now"), indicator=True)
        both = m[m._merge == "both"]
        dn = int((both.fine_n_frz != both.fine_n_now).sum())
        dm = int((~np.isclose(both.fine_median_frz, both.fine_median_now,
                              rtol=0, atol=1e-9)).sum())
        line = (f"{name}: frozen cells {len(fine_f)}, now {len(cand)}, "
                f"only frozen {int((m._merge == 'left_only').sum())}, "
                f"only now {int((m._merge == 'right_only').sum())}, "
                f"n differs {dn}, median differs {dm}")
        print(line)
        out.append(m.assign(check=name))
    OUT.mkdir(parents=True, exist_ok=True)
    diff = pd.concat(out)
    diff = diff[(diff._merge != "both") | (diff.fine_n_frz != diff.fine_n_now)]
    diff.to_csv(OUT / "check_asof_vs_frozen_diffs.csv", index=False)
    print(f"diff rows -> {OUT / 'check_asof_vs_frozen_diffs.csv'} ({len(diff)})")
    return 0


def _write(conn, table, df):
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"""CREATE TABLE {table} (entry_id INTEGER PRIMARY KEY,
        race_id INTEGER NOT NULL, track_id INTEGER, horse_time_sec REAL,
        par_time_sec REAL, raw_diff REAL, speed_figure REAL,
        par_cell_used TEXT, n_cell INTEGER)""")
    out = df[COLS].astype(object).where(pd.notnull(df[COLS]), None)
    conn.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(COLS))})",
                     list(out.itertuples(index=False, name=None)))


def cmd_build(a) -> int:
    if is_live(a.db):
        raise SystemExit("REFUSED: build writes candidate tables; never the live DB")
    conn = sqlite3.connect(a.db)
    off = figures_off(conn)
    print(f"OFF: version {off.attrs['version']}, "
          f"{off.attrs['n_new_cells']} timed cells not in it")
    pit = figures_pit(conn)
    for name, df in (("OFF", off), ("PIT", pit)):
        print(f"{name}: {len(df)} entries, {df.speed_figure.notna().sum()} "
              f"with a figure ({100 * df.speed_figure.notna().mean():.1f}%)")
    _write(conn, FROZEN_TABLE, off)
    _write(conn, PIT_TABLE, pit)
    conn.commit()
    print(f"wrote {FROZEN_TABLE} + {PIT_TABLE} to {a.db} "
          f"(computed_speed_figures_dpv1 untouched)")
    return 0


def cmd_report(a) -> int:
    conn = ro(a.db)
    q = f"""SELECT p.entry_id, t.code AS track, rd.race_date, p.race_id,
                   e.finish_pos, r.track_condition,
                   p.par_time_sec AS par_pit, p.speed_figure AS fig_pit,
                   p.par_cell_used AS tier_pit, p.n_cell AS n_pit,
                   f.par_time_sec AS par_frz, f.speed_figure AS fig_frz,
                   f.par_cell_used AS tier_frz
            FROM {PIT_TABLE} p JOIN {FROZEN_TABLE} f USING (entry_id)
            JOIN entries e ON e.id = p.entry_id
            JOIN races r ON r.id = p.race_id
            JOIN race_days rd ON rd.id = r.race_day_id
            JOIN tracks t ON t.id = rd.track_id"""
    d = pd.read_sql_query(q, conn)
    d["year"] = d.race_date.str[:4]
    d["month"] = d.race_date.str[:7]
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. coverage by track x year
    cov = (d.groupby(["track", "year"])
           .agg(entries=("entry_id", "size"),
                pit_pct=("fig_pit", lambda s: 100 * s.notna().mean()),
                frozen_pct=("fig_frz", lambda s: 100 * s.notna().mean()))
           .round(1).reset_index())
    cov.to_csv(OUT / "coverage_track_year.csv", index=False)
    piv = cov.pivot(index="track", columns="year", values="pit_pct")
    print("PIT coverage (% of entries with a figure) by track x year:")
    print(piv.to_string(na_rep="-"))
    pivf = cov[cov.track.isin(EXISTING)].pivot(index="track", columns="year",
                                               values="frozen_pct")
    print("\nFROZEN coverage, existing tracks (reference):")
    print(pivf.to_string(na_rep="-"))

    # 2. burn-in: monthly coverage and first months at thresholds
    mon = (d.groupby(["track", "month"])
           .agg(entries=("entry_id", "size"),
                pit_pct=("fig_pit", lambda s: 100 * s.notna().mean()))
           .reset_index())
    mon.to_csv(OUT / "coverage_track_month.csv", index=False)
    rows = []
    for tr, g in mon.groupby("track"):
        g = g.sort_values("month")
        ref = d[(d.track == tr) & (d.year >= "2025")].fig_pit.notna().mean() * 100
        first_fig = d[(d.track == tr) & d.fig_pit.notna()].race_date.min()

        def first_at(th):
            hit = g[g.pit_pct >= th]
            return hit.month.iloc[0] if len(hit) else None
        rows.append({"track": tr, "first_race": d[d.track == tr].race_date.min(),
                     "first_pit_figure": first_fig,
                     "first_month_50pct": first_at(50),
                     "first_month_80pct": first_at(80),
                     "pit_pct_2025_26": round(ref, 1)})
    burn = pd.DataFrame(rows)
    burn.to_csv(OUT / "burn_in.csv", index=False)
    print("\nBurn-in:")
    print(burn.to_string(index=False))

    # 3. PIT vs frozen, existing tracks, 2025-26
    c = d[d.track.isin(EXISTING) & (d.year >= "2025")]
    rows = []
    for tr, g in list(c.groupby("track")) + [("ALL 8", c)]:
        b = g.dropna(subset=["fig_pit", "fig_frz"])
        rp = g.drop_duplicates("race_id").dropna(subset=["par_pit", "par_frz"])
        dif = b.fig_pit - b.fig_frz
        rows.append({
            "track": tr, "entries": len(g),
            "frozen_pct": round(100 * g.fig_frz.notna().mean(), 1),
            "pit_pct": round(100 * g.fig_pit.notna().mean(), 1),
            "both": len(b),
            "frz_mean": round(b.fig_frz.mean(), 2), "pit_mean": round(b.fig_pit.mean(), 2),
            "frz_sd": round(b.fig_frz.std(), 2), "pit_sd": round(b.fig_pit.std(), 2),
            "diff_mean": round(dif.mean(), 2), "diff_sd": round(dif.std(), 2),
            "abs_diff_p50": round(dif.abs().median(), 2),
            "abs_diff_p95": round(dif.abs().quantile(.95), 2),
            "abs_diff_gt5_pct": round(100 * (dif.abs() > 5).mean(), 1),
            "pearson": round(b.fig_pit.corr(b.fig_frz), 4),
            "spearman": round(b.fig_pit.corr(b.fig_frz, method="spearman"), 4),
            "races": len(rp),
            "par_diff_mean_s": round((rp.par_pit - rp.par_frz).mean(), 3),
            "par_diff_sd_s": round((rp.par_pit - rp.par_frz).std(), 3),
            "tier_same_pct": round(100 * (g.tier_pit == g.tier_frz).mean(), 1),
        })
    cmp_ = pd.DataFrame(rows)
    cmp_.to_csv(OUT / "pit_vs_frozen_2025_26.csv", index=False)
    print("\nPIT vs FROZEN, existing tracks, 2025-26 (entries with both figures):")
    print(cmp_.to_string(index=False))

    # 4. figure distribution quantiles
    qs = [.05, .25, .5, .75, .95]
    dist = []
    for tr, g in list(c.groupby("track")) + [("ALL 8", c)]:
        for col, nm in (("fig_frz", "frozen"), ("fig_pit", "pit")):
            s = g[col].dropna()
            dist.append({"track": tr, "pars": nm, "n": len(s),
                         **{f"q{int(x * 100)}": round(s.quantile(x), 1) for x in qs}})
    pd.DataFrame(dist).to_csv(OUT / "figure_quantiles_2025_26.csv", index=False)

    # 5. tier transitions + where figures appear/disappear
    tt = pd.crosstab(c.tier_frz, c.tier_pit, margins=True)
    tt.to_csv(OUT / "tier_transitions_2025_26.csv")
    print("\nTier transitions (rows frozen, cols PIT), existing tracks 2025-26:")
    print(tt.to_string())
    return 0


def cmd_build_cum(a) -> int:
    if is_live(a.db):
        raise SystemExit("REFUSED: build-cum writes a candidate table; never the live DB")
    sys.path.insert(0, str(HERE))
    conn = sqlite3.connect(a.db)
    cum = figures_pit(conn, cumulative=True)
    print(f"PIT cum: {len(cum)} entries, {cum.speed_figure.notna().sum()} with a figure "
          f"({100 * cum.speed_figure.notna().mean():.1f}%)")
    _write(conn, PIT_CUM_TABLE, cum)
    conn.commit()
    print(f"wrote {PIT_CUM_TABLE} to {a.db} (_pit, _frozen, computed_speed_figures_dpv1 untouched)")
    return 0


def cmd_prove_cum(a) -> int:
    conn = ro(a.db)
    d = pd.read_sql_query(f"""SELECT p.entry_id, p.race_id, p.par_time_sec par_p, c.par_time_sec par_c,
        p.par_cell_used cell_p, c.par_cell_used cell_c, p.n_cell n_p, c.n_cell n_c,
        p.speed_figure fig_p, c.speed_figure fig_c, p.horse_time_sec ht_p, c.horse_time_sec ht_c,
        e.finish_pos, e.official_finish_pos FROM {PIT_TABLE} p JOIN {PIT_CUM_TABLE} c USING (entry_id)
        JOIN entries e ON e.id = p.entry_id""", conn)
    n_p = conn.execute(f"SELECT COUNT(*) FROM {PIT_TABLE}").fetchone()[0]
    n_c = conn.execute(f"SELECT COUNT(*) FROM {PIT_CUM_TABLE}").fetchone()[0]
    same = lambda x, y: (d[x] == d[y]) | (d[x].isna() & d[y].isna())  # noqa: E731
    ok = n_p == n_c == len(d)
    print(f"rows: _pit {n_p}, _pit_cum {n_c}, joined {len(d)}")
    for a1, a2, nm in (("par_p", "par_c", "par_time_sec"), ("cell_p", "cell_c", "par_cell_used"), ("n_p", "n_c", "n_cell")):
        bad = int((~same(a1, a2)).sum()); ok &= bad == 0
        print(f"{nm}: {bad} rows differ")
    w = d[d.finish_pos == 1]
    bad = int((~(same("fig_p", "fig_c")[w.index])).sum()); ok &= bad == 0
    print(f"crossed first (finish_pos 1): {len(w)} rows, figure differs on {bad}")
    dq = d[(d.official_finish_pos == 1) & (d.finish_pos != 1)]
    dq_ch = dq[~same("fig_p", "fig_c")[dq.index]]
    print(f"official winners that did not cross first (DQ): {len(dq)}; figure changed on {len(dq_ch)} (expected, not a failure)")
    OUT.mkdir(parents=True, exist_ok=True)
    dq.to_csv(OUT / "item3_dq_official_winners.csv", index=False)
    b = d[d.finish_pos > 1]
    ch = ~same("fig_p", "fig_c")[b.index]
    print(f"beaten (crossing 2nd+): {len(b)}; figure changed {int(ch.sum())}; gained a figure "
          f"{int((b.fig_p.isna() & b.fig_c.notna()).sum())}; lost a figure {int((b.fig_p.notna() & b.fig_c.isna()).sum())}")
    dd = (b.fig_c - b.fig_p).dropna()
    print(f"beaten, figure change (cum - own): mean {dd.mean():.2f}, median {dd.median():.2f}, p5 {dd.quantile(.05):.2f}, p95 {dd.quantile(.95):.2f}")
    print("PROOF PASS" if ok else "PROOF FAIL")
    return 0 if ok else 1


def _cli() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["prove-off", "check-asof", "build", "report", "build-cum", "prove-cum"])
    p.add_argument("--db", required=True)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    return {"prove-off": cmd_prove_off, "check-asof": cmd_check_asof,
            "build": cmd_build, "report": cmd_report,
            "build-cum": cmd_build_cum, "prove-cum": cmd_prove_cum}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(_cli())
