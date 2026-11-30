"""1.4 step 4: train arms A, B, C, D exactly as registered (PHASE_6D_ROADMAP 1.4, 2026-11-29).

SCRATCH ONLY. The live DB is opened read-only (for the live frame's entry ids); the live
model, runbook and pipeline are not touched. ``train_dpv1`` / ``prepare_training_dpv1`` are
imported and never changed.

Per arm, from the single snapshot scratch_wide/wide.db:
  db        backup copy -> scratch_wide/arms/<ARM>/arm.db; delete every race whose track is
            outside the arm's history tracks (whole chain: entry-grain rows, entries, race-grain
            rows, races, race days); computed_speed_figures_dpv1 := the arm's par table
            (A: _frozen = 1.3.2's frozen pars; B, C, D: _pit); integrity + FK check.
  features  feature_builder_targets.py --years 2023,2024,2025,2026 (the year split, proved
            identical to the full build) for the 5 model tracks -> entry_features_dpv1 in arm.db.
  train     train_dpv1's own fold code (add_interaction_features, run_fold) on 1.3.2's PINNED
            96 features (registered/fund_cols_1_3_2.json = live dpv1.pkl fund_cols, in order;
            as _stretch/train_arm.py trained it) with 1.3.2's fixed hyperparameters (half-life 913.125 d, l2 0.001,
            max_iter 400, no interaction terms); rows from 2023-01-01 restricted to the live DB's
            own frame entry ids; folds validating 2024, 2025, 2026 -> fold_preds.csv.
            The validation rows must equal the registered scored-start set exactly.
Each finished stage writes <ARM>/<stage>.done (JSON with its counts and hashes); a rerun skips
finished stages, so an interrupted run restarts from the last finished stage.

  python run_arms.py <ARM> [--stage db|features|train|all]
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
ROOT = DPV1.parent
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts_v2a"))

LIVE = (ROOT / "scripts" / "racing_full.db").resolve()
WIDE = Path("D:/Benter Model_v2 Data/scratch_wide/wide.db")
ARMS_DIR = Path("D:/Benter Model_v2 Data/scratch_wide/arms")
REG = HERE / "registered"
MODEL_TRACKS = ("CT", "DED", "ELP", "GP", "MNR")
LIVE8 = ["CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"]
FEEDERS = ["RP", "PRM", "LS", "OP", "CBY", "HOU", "ARP", "CD", "GIL", "IND"]
ARMS = {  # history tracks (None = every track), par table
    "A": (LIVE8, "computed_speed_figures_dpv1_frozen"),
    "B": (LIVE8 + FEEDERS, "computed_speed_figures_dpv1_pit_cum"),
    "C": (None, "computed_speed_figures_dpv1_pit_cum"),
    "D": (LIVE8, "computed_speed_figures_dpv1_pit_cum"),
}
# 1.4 bundle items ON per arm (registered 2026-11-30, Doug option b): items 1, 3, 5 in B, C, D
# together with items 2 (PIT pars) and 4 (feeders, B/C); A = the unchanged 1.3.2 control.
# Item 3's figure half is the _pit_cum table (pit_pars.py build-cum); its feature half and
# items 1 and 5 are feature_builder_targets.py --bundle.
BUNDLE = {"A": "off", "B": "1,3,5", "C": "1,3,5", "D": "1,3,5"}
# The preview runs of 2026-11-29 (B without items 1, 3, 5; D's db with plain PIT figures) were
# moved to arms/B_preview and arms/D_preview_db; superseded, not used for the verdict.
HALF_LIFE_DAYS, L2, MAX_ITER = 913.125, 0.001, 400   # dpv1.3.2-5track-stretch hyperparameters
TRAIN_FROM, VAL_YEARS = "2023-01-01", (2024, 2025, 2026)
REG_HASH = "3a6ca6ca738e64059242edbcc56a94fdb77d24dfb2a3bff8ab410633addcb82c"
log = logging.getLogger("run_arms")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def done(arm, stage, info=None):
    p = ARMS_DIR / arm / f"{stage}.done"
    if info is None:
        return json.loads(p.read_text()) if p.exists() else None
    info["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p.write_text(json.dumps(info, indent=1))
    log.info("[%s] %s done: %s", arm, stage, info)


def stage_db(arm):
    tracks, par = ARMS[arm]
    d = ARMS_DIR / arm; d.mkdir(parents=True, exist_ok=True)
    db = d / "arm.db"
    tmp = d / "arm.db.building"
    if tmp.exists():
        tmp.unlink()
    src = sqlite3.connect(f"file:{WIDE.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(tmp); src.backup(dst); src.close()
    c = dst
    c.execute("PRAGMA foreign_keys = OFF")
    deleted = {}
    if tracks is not None:
        q = ",".join("?" * len(tracks))
        c.execute("CREATE TEMP TABLE del_r AS SELECT r.id AS id FROM races r JOIN race_days rd ON rd.id=r.race_day_id "
                  f"JOIN tracks t ON t.id=rd.track_id WHERE t.code NOT IN ({q})", tracks)
        c.execute("CREATE TEMP TABLE del_e AS SELECT id FROM entries WHERE race_id IN (SELECT id FROM del_r)")
        tabs = [t for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
        for t in tabs:
            cols = {r[1] for r in c.execute(f'PRAGMA table_info("{t}")').fetchall()}
            if t in ("entries", "races", "race_days"):
                continue
            if "entry_id" in cols:
                n = c.execute(f'DELETE FROM "{t}" WHERE entry_id IN (SELECT id FROM del_e)').rowcount
            elif "race_id" in cols:
                n = c.execute(f'DELETE FROM "{t}" WHERE race_id IN (SELECT id FROM del_r)').rowcount
            else:
                continue
            if n:
                deleted[t] = n
        deleted["entries"] = c.execute("DELETE FROM entries WHERE id IN (SELECT id FROM del_e)").rowcount
        deleted["races"] = c.execute("DELETE FROM races WHERE id IN (SELECT id FROM del_r)").rowcount
        deleted["race_days"] = c.execute(
            "DELETE FROM race_days WHERE id NOT IN (SELECT DISTINCT race_day_id FROM races) AND track_id IN "
            f"(SELECT id FROM tracks WHERE code NOT IN ({q}))", tracks).rowcount
    # The arm's par table becomes the table the feature builder reads.
    c.execute("DELETE FROM computed_speed_figures_dpv1")
    c.execute(f"INSERT INTO computed_speed_figures_dpv1 SELECT * FROM {par} WHERE entry_id IN (SELECT id FROM entries)")
    for t in ("computed_speed_figures_dpv1_pit", "computed_speed_figures_dpv1_frozen",
              "computed_speed_figures_dpv1_pit_cum"):
        c.execute(f"DROP TABLE IF EXISTS {t}")
    c.commit()
    integ = c.execute("PRAGMA integrity_check").fetchone()[0]
    fk = len(c.execute("PRAGMA foreign_key_check").fetchall())
    counts = {k: c.execute(f"SELECT COUNT(*) FROM {k}").fetchone()[0] for k in ("races", "entries", "computed_speed_figures_dpv1")}
    counts["with_figure"] = c.execute("SELECT COUNT(*) FROM computed_speed_figures_dpv1 WHERE speed_figure IS NOT NULL").fetchone()[0]
    counts["tracks_with_races"] = sorted(r[0] for r in c.execute(
        "SELECT DISTINCT t.code FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id"))
    c.execute("VACUUM"); c.close()
    if integ != "ok" or fk:
        raise SystemExit(f"[{arm}] arm DB check failed: integrity {integ}, fk {fk}")
    tmp.replace(db)
    done(arm, "db", {"history_tracks": tracks or "all", "par_table": par, "bundle": BUNDLE[arm], "deleted": deleted, **counts,
                     "integrity": integ, "fk_violations": fk})


def stage_features(arm):
    db = ARMS_DIR / arm / "arm.db"
    logf = ARMS_DIR / arm / "features.log"
    cmd = [sys.executable, str(HERE / "feature_builder_targets.py"), "build", "--db", str(db),
           "--targets", ",".join(MODEL_TRACKS), "--years", "2023,2024,2025,2026",
           "--table", "entry_features_dpv1", "--allow-main-table", "--bundle", BUNDLE[arm], "--lowmem"]
    with open(logf, "w", encoding="utf-8") as fh:
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
    tail = logf.read_text(encoding="utf-8", errors="replace").splitlines()[-3:]
    if r.returncode:
        raise SystemExit(f"[{arm}] feature build failed (exit {r.returncode}); see {logf}: {tail}")
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    n = c.execute("SELECT COUNT(*) FROM entry_features_dpv1").fetchone()[0]
    peak = [l for l in tail if "peak working set" in l]
    done(arm, "features", {"rows": n, "bundle": BUNDLE[arm], "lowmem": True, "log_tail": peak[-1] if peak else tail[-1]})


def live_frame_ids():
    c = sqlite3.connect(f"file:{LIVE.as_posix()}?mode=ro", uri=True)
    q = ",".join("?" * len(MODEL_TRACKS))
    return {r[0] for r in c.execute(
        f"""SELECT f.entry_id FROM entry_features_dpv1 f JOIN entries e ON e.id=f.entry_id JOIN races r ON r.id=e.race_id
            JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
            WHERE rd.race_date >= ? AND t.code IN ({q})""", (TRAIN_FROM, *MODEL_TRACKS))}


def stage_train(arm):
    import train_dpv1 as T
    from prepare_training_dpv1 import (load_full_frame, add_interaction_features, split_feature_columns,
                                       INTERACTION_FEATURES, YearFoldSplitter)
    if sha(REG / "scored_starts_2024_26.csv") != REG_HASH:
        raise SystemExit("registered scored-start file hash does not match the roadmap")
    scored = set(pd.read_csv(REG / "scored_starts_2024_26.csv", usecols=["entry_id"])["entry_id"])
    db = ARMS_DIR / arm / "arm.db"
    df = add_interaction_features(load_full_frame(db, date_min=TRAIN_FROM, tracks=MODEL_TRACKS))
    n0 = len(df)
    keep = live_frame_ids()
    df = df[df["entry_id"].isin(keep)].reset_index(drop=True)
    log.info("[%s] frame %d rows; %d after restricting to the live DB's own rows", arm, n0, len(df))
    # 1.3.2 was trained on a PINNED list (live dpv1.pkl fund_cols, in its order: the 94 of
    # 1.3.1 + the two stretch columns; _stretch/train_arm.py), not on every table column.
    fund_cols = json.loads((REG / "fund_cols_1_3_2.json").read_text())
    avail, _ = split_feature_columns(df.columns)
    missing = sorted(set(fund_cols) - set(avail))
    if len(fund_cols) != 96 or missing:
        raise SystemExit(f"[{arm}] 1.3.2's pinned features: {len(fund_cols)}, absent from the frame: {missing}")
    frames, infos = [], []
    for name, tr, vl in YearFoldSplitter(val_years=VAL_YEARS).split(df):
        preds, info = T.run_fold(df.iloc[tr], df.iloc[vl], fund_cols, HALF_LIFE_DAYS, L2, max_iter=MAX_ITER)
        preds["fold"] = name
        frames.append(preds); infos.append({"fold": name, "n_train": int(len(tr)), "n_val": int(len(vl)),
                                            **{k: float(v) for k, v in info.items()}})
        log.info("[%s] %s: train %d val %d alpha %.4f beta %.4f", arm, name, len(tr), len(vl), info["alpha"], info["beta"])
    fp = pd.concat(frames, ignore_index=True)
    ids = set(fp["entry_id"])
    if ids != scored or len(fp) != len(scored):
        raise SystemExit(f"[{arm}] validation rows != registered scored starts: {len(ids)} vs {len(scored)}; "
                         f"missing {len(scored - ids)}, extra {len(ids - scored)}")
    out = ARMS_DIR / arm / "fold_preds.csv"
    fp.to_csv(out, index=False)
    done(arm, "train", {"rows_train_frame": len(df), "n_fund_cols": len(fund_cols), "folds": infos,
                        "fold_preds": str(out), "fold_preds_sha256": sha(out), "n_val": len(fp)})


def main():
    arm = sys.argv[1].upper()
    stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "all"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    order = ["db", "features", "train"]
    for s in (order if stage == "all" else [stage]):
        if done(arm, s):
            log.info("[%s] %s already done, skipped", arm, s); continue
        {"db": stage_db, "features": stage_features, "train": stage_train}[s](arm)


if __name__ == "__main__":
    main()
