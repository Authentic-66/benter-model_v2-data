"""Feeder step 5, step 1 (build wide, test narrow): the memory-saving feature build.

CANDIDATE ONLY. ``feature_builder_dpv1.py`` is imported and never changed; this
script refuses the live DB.

What it changes: only WHICH ROWS are kept. Every module still computes over
every entry at every track (all of history, exactly as the live builder), and
each module's output is then cut to the TARGET entries straight away, so the
15 feature frames and the final merge hold only the target rows instead of
every entry in the DB. The raw frame, the prior-race context and every
module's internal computation are the live builder's, unchanged.

Targets = entries at the tracks in ``--targets`` (a comma list of track
codes), or every entry with ``--targets all`` (which must reproduce the live
builder's table exactly).

    python scripts_dpv1/candidate_1_4/feature_builder_targets.py build --db SCRATCH \
        --targets CT,DED,ELP,GP,MNR --table entry_features_dpv1_tgt
    python scripts_dpv1/candidate_1_4/feature_builder_targets.py prove --db SCRATCH \
        --full entry_features_dpv1 --subset entry_features_dpv1_tgt --targets CT,DED,ELP,GP,MNR

``prove``: every target row and every column of the subset table equals the full
build's row (NULLs equal, same stored type), and the subset table has exactly
the target entries. Prints the result and exits 1 on any difference.
Peak memory of the process (Windows peak working set) is logged at the end of a build.
"""
from __future__ import annotations

import argparse
import ctypes
import gc
import json
import logging
import sqlite3
import sys
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "new_features"))
import feature_builder_dpv1 as fb  # noqa: E402
sys.path.insert(0, str(HERE))
import bundle_items as bi  # noqa: E402
import lowmem  # noqa: E402
from contextlib import nullcontext  # noqa: E402

log = logging.getLogger("feature_builder_targets")
LIVE_DB = (HERE.parents[1] / "scripts" / "racing_full.db").resolve()


def peak_mb() -> float:
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = wintypes.HANDLE
    f = ctypes.windll.psapi.GetProcessMemoryInfo
    f.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]; f.restype = wintypes.BOOL
    f(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return c.PeakWorkingSetSize / 2**20


def build_features_targets(conn, cfg, targets, year=None, bundle=frozenset(), low=False):
    with (lowmem.patched() if low else nullcontext()):
        return _build_switched(conn, cfg, targets, year, bundle)


def _build_switched(conn, cfg, targets, year, bundle):
    """bundle: the 1.4 items switched ON (bundle_items.py); empty = OFF = the live code path."""
    if "5" in bundle:
        with bi.item5_patched():
            return _build(conn, cfg, targets, year, bundle)
    return _build(conn, cfg, targets, year, bundle)


def _build(conn, cfg, targets, year, bundle):
    raw = fb.load_raw(conn)
    if "3" in bundle:  # item 3: total lengths behind the crossing winner replaces the own margin
        cum = bi.cumulative_lengths(bi.load_margins(conn))
        raw["beaten_lengths"] = raw["entry_id"].map(cum).astype(float)
        log.info("item 3 ON: beaten_lengths = total lengths behind the crossing winner")
    raw = fb.derive_row_local(raw)
    active = {k for k, v in cfg["features"].items() if v.get("active")}
    log.info("Config %s - %d active features", cfg["version"], len(active))
    keep = raw["track_code"].isin(targets) if targets else raw["track_code"].notna()
    if year is not None:  # year split: only this year's target rows are kept (history is still all rows)
        keep &= raw["race_date"].astype(str).str[:4] == str(year)
    tids = set(raw.loc[keep, "entry_id"])
    log.info("targets %s%s: %d of %d entries", ",".join(sorted(targets)) if targets else "all",
             f" year {year}" if year is not None else "", len(tids), len(raw))

    def cut(f):
        return f[f["entry_id"].isin(tids)].copy() if len(f) else f

    log.info("  before context: peak %.0f MB", peak_mb())
    ctx = fb.build_context(raw)
    log.info("  after context (incl. career counts): peak %.0f MB", peak_mb())
    frames = [cut(raw[["entry_id", "race_id", "horse_id", "trainer_id", "jockey_id", "race_date", "track_id"]])]
    for name, fn in fb.DPV1_MODULES:
        t0 = time.perf_counter()
        result = fn(raw, ctx, cfg, active)
        log.info("  [dpv1 %s] %d cols in %.1fs (peak %.0f MB)", name, len(result.columns) - 1,
                 time.perf_counter() - t0, peak_mb())
        if len(result.columns) > 1:
            frames.append(cut(result))
        del result; gc.collect()
    import stretch_run
    t0 = time.perf_counter()
    result = stretch_run.compute_for_builder(conn, active)
    if len(result.columns) > 1:
        log.info("  [dpv1 stretch_run] %d cols in %.1fs", len(result.columns) - 1, time.perf_counter() - t0)
        frames.append(cut(result))
    del result; gc.collect()
    for b, fn in fb.V1_BUCKETS.items():
        if not any(cfg["features"][k]["bucket"] == b for k in active if k in cfg["features"]):
            continue
        t0 = time.perf_counter()
        result = fn(raw, cfg)
        log.info("  [v1 bucket %d] %d cols in %.1fs", b, len(result.columns) - 1, time.perf_counter() - t0)
        frames.append(cut(result)); del result; gc.collect()
    del raw, ctx; gc.collect()
    # The merge, the active-feature check and the column drop: the live builder's lines, unchanged.
    log.info("Merging %d frames...", len(frames))
    out = frames[0]
    for f in frames[1:]:
        dupes = (set(f.columns) & set(out.columns)) - {"entry_id"}
        if dupes:
            log.info("    superseded by an earlier frame: %s", sorted(dupes))
            f = f.drop(columns=list(dupes))
        out = out.merge(f, on="entry_id", how="left")
    produced = set(out.columns)
    missing = sorted(active - produced)
    if missing:
        raise RuntimeError(f"{len(missing)} active feature(s) were not produced: {missing}")
    extra = sorted(produced - active - {"entry_id", "race_id", "horse_id", "trainer_id", "jockey_id",
                                         "race_date", "track_id"})
    if extra:
        log.warning("dropping %d non-active columns: %s", len(extra), extra)
        out = out.drop(columns=extra)
    if "1" in bundle:
        out, n1 = bi.apply_item1(conn, out)
        log.info("item 1 ON: %d target rows take the PP's newer days off", n1)
    if "5" in bundle:
        log.info("item 5 ON: trainer/jockey days since last win as of start of day")
    log.info("Final frame: %d rows x %d columns", len(out), len(out.columns))
    return out


def _targets(s):
    return None if s.lower() == "all" else {t.strip().upper() for t in s.split(",") if t.strip()}


def cmd_build(a):
    if Path(a.db).resolve() == LIVE_DB:
        sys.exit("refused: candidate builder never writes the live DB")
    if a.table == fb.FEATURES_TABLE and not a.allow_main_table:
        sys.exit(f"refused: writing {fb.FEATURES_TABLE} needs --allow-main-table (scratch only)")
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    conn = sqlite3.connect(a.db)
    t0 = time.perf_counter()
    if not a.years:
        df = build_features_targets(conn, cfg, _targets(a.targets), bundle=bi.parse_items(a.bundle), low=a.lowmem)
        fb.write_table(conn, df, a.table)
        log.info("done - %d rows to %s in %.1fs; peak working set %.0f MB", len(df), a.table,
                 time.perf_counter() - t0, peak_mb())
        return 0
    # Year split: one full module pass per year, each keeping only that year's target rows.
    # The first year replaces the table (write_table: schema types + indexes); later years
    # append to it with the same column order. Each year is committed before the next starts.
    schema = json.loads(fb.FEATURE_SCHEMA.read_text(encoding="utf-8"))["columns"]
    cols, n = None, 0
    for i, y in enumerate(int(x) for x in a.years.split(",")):
        df = build_features_targets(conn, cfg, _targets(a.targets), year=y, bundle=bi.parse_items(a.bundle), low=a.lowmem)
        if i == 0:
            fb.write_table(conn, df, a.table); cols = list(df.columns)
        else:
            if list(df.columns) != cols:
                raise RuntimeError(f"year {y}: columns differ from the first year")
            if df["entry_id"].duplicated().any():
                raise ValueError(f"year {y}: duplicate entry_ids")
            df.to_sql(a.table, conn, if_exists="append", index=False,
                      dtype={c: schema[c] for c in df.columns if c in schema})
            conn.commit()
        n += len(df)
        log.info("year %d: %d rows written (total %d); peak working set so far %.0f MB", y, len(df), n, peak_mb())
        del df; gc.collect()
    log.info("done - %d rows to %s in %.1fs (years %s); peak working set %.0f MB", n, a.table,
             time.perf_counter() - t0, a.years, peak_mb())
    return 0


def cmd_prove(a):
    conn = sqlite3.connect(f"file:{Path(a.db).as_posix()}?mode=ro", uri=True)
    tg = _targets(a.targets)
    cols_f = [r[1] for r in conn.execute(f"PRAGMA table_info({a.full})")]
    cols_s = [r[1] for r in conn.execute(f"PRAGMA table_info({a.subset})")]
    ok = True
    if cols_f != cols_s:
        print("COLUMNS DIFFER:", set(cols_f) ^ set(cols_s), "(or order)"); ok = False
    types_f = {r[1]: r[2] for r in conn.execute(f"PRAGMA table_info({a.full})")}
    types_s = {r[1]: r[2] for r in conn.execute(f"PRAGMA table_info({a.subset})")}
    if types_f != types_s:
        print("DECLARED TYPES DIFFER:", {c: (types_f.get(c), types_s.get(c)) for c in types_f if types_f.get(c) != types_s.get(c)}); ok = False
    if tg:
        q = ",".join("?" * len(tg))
        want = f"SELECT entry_id FROM {a.full} f JOIN tracks t ON t.id=f.track_id WHERE t.code IN ({q})"
        args = sorted(tg)
    else:
        want, args = f"SELECT f.entry_id FROM {a.full} f WHERE 1", []
    if a.years:
        ys = [y.strip() for y in a.years.split(",")]
        want += f" AND substr(f.race_date,1,4) IN ({','.join('?' * len(ys))})"
        args = args + ys
    n_want = conn.execute(f"SELECT count(*) FROM ({want})", args).fetchone()[0]
    n_sub = conn.execute(f"SELECT count(*) FROM {a.subset}").fetchone()[0]
    n_extra = conn.execute(f"SELECT count(*) FROM {a.subset} WHERE entry_id NOT IN ({want})", args).fetchone()[0]
    print(f"target entries in the full build: {n_want}; rows in the subset table: {n_sub}; subset rows not targets: {n_extra}")
    if n_want != n_sub or n_extra:
        ok = False
    common = [c for c in cols_f if c in cols_s]
    sel = ", ".join(f'"{c}", typeof("{c}")' for c in common)
    d1 = conn.execute(f"SELECT count(*) FROM (SELECT {sel} FROM {a.full} WHERE entry_id IN ({want}) "
                      f"EXCEPT SELECT {sel} FROM {a.subset})", args).fetchone()[0]
    d2 = conn.execute(f"SELECT count(*) FROM (SELECT {sel} FROM {a.subset} EXCEPT "
                      f"SELECT {sel} FROM {a.full} WHERE entry_id IN ({want}))", args).fetchone()[0]
    print(f"rows in full-not-subset: {d1}; rows in subset-not-full: {d2}  (all {len(common)} columns, values and stored types)")
    if d1 or d2:
        ok = False
        bad = []
        for c in common:
            n = conn.execute(f'SELECT count(*) FROM {a.full} f JOIN {a.subset} s USING(entry_id) '
                             f'WHERE f."{c}" IS NOT s."{c}" OR typeof(f."{c}") != typeof(s."{c}")').fetchone()[0]
            if n:
                bad.append((c, n))
        print("columns that differ:", bad[:30])
    print("IDENTICAL" if ok else "NOT IDENTICAL")
    return 0 if ok else 1


def _cli():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--db", required=True); b.add_argument("--targets", required=True)
    b.add_argument("--table", default="entry_features_dpv1_tgt")
    b.add_argument("--config", default=str(fb.DEFAULT_CONFIG))
    b.add_argument("--allow-main-table", action="store_true")
    b.add_argument("--years", default=None, help="year split, e.g. 2023,2024,2025,2026")
    b.add_argument("--lowmem", action="store_true", help="memory fix (lowmem.py), identical output")
    b.add_argument("--bundle", default="off", help="1.4 items ON, e.g. 1,3,5 (default off = live path)")
    b.set_defaults(func=cmd_build)
    v = sub.add_parser("prove")
    v.add_argument("--db", required=True); v.add_argument("--targets", required=True)
    v.add_argument("--full", default=fb.FEATURES_TABLE); v.add_argument("--subset", default="entry_features_dpv1_tgt")
    v.add_argument("--years", default=None)
    v.set_defaults(func=cmd_prove)
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(_cli())
