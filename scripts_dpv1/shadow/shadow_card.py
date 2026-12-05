"""Shadow forward test (registered 2026-12-05, PHASE_6D_ROADMAP "Shadow forward test"). Doug runs it by hand
AFTER the normal card build (or chart load). NOT part of the pipeline. Never writes the live DB, the live
logs or the live picks folder: every write goes to the shadow DB or the shadow folder.

Card night, after RUNBOOK B (+ C) has finished on live:
    python scripts_dpv1/shadow/shadow_card.py card --date 2026-12-05

  1. Loads the PP card into the shadow DB, if the shadow does not hold that card yet
     (load_pp_card.py load <pp> --db <shadow> --no-backup-check: the shadow keeps no per-card backup).
  2. speed_figures_dpv1.py compute (frozen pars, as live) and the memory-saving feature build
     (candidate_1_4/feature_builder_targets.py --targets DED --lowmem into entry_features_dpv1; proved
     identical to the live builder's rows) on the shadow.
  3. card_picks.py with the same arguments as live (--pp-file) on the shadow, --save with the shadow
     log (<shadow dir>/logs/predictions.jsonl) and picks folder (<shadow dir>/picks/).
  4. Prints, per race, the live and shadow top 4 (logged rank order), '*' = shipper (last PP race at a
     track outside the live DB's 8), and flags the races where the #1 differs. Also written to
     <shadow dir>/compare/DED_<date>.txt.

Chart night, after RUNBOOK A has loaded the chart into live:
    python scripts_dpv1/shadow/shadow_card.py chart --date 2026-12-05 --chart "Delta Downs/ded-results-2026/DED120526USA.pdf"

  1. load_chart.py <chart> --db <shadow> --cache <shadow dir>/cache --no-backup-check.
  2. Scores live (the card of record: latest logged run, skipping tracking/excluded_runs.csv) and shadow
     (latest shadow run) with score_predictions.score_card on the same results, and writes one row per
     side and group (all / shippers / non-shippers) to scripts_dpv1/tracking/shadow_forward_test.csv
     (that card's rows are replaced on a rerun). A card is left out if either run was built after post.
  3. Prints the card and the running totals.

    python scripts_dpv1/shadow/shadow_card.py status      # running totals so far (read-only)

--pp-file defaults to "Delta Downs/ded-pps-files/ded<mmdd>y.pdf". --shadow defaults to
D:/Benter Model_v2 Data/shadow/shadow.db.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sqlite3
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DPV1 = REPO / "scripts_dpv1"
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(DPV1 / "tracking")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_predictions as sp  # noqa: E402
from excluded_runs import built_after_post, is_excluded  # noqa: E402
from shippers import shipper_map  # noqa: E402

LIVE_DB = (REPO / "scripts/racing_full.db").resolve()
LIVE_LOG = DPV1 / "logs/predictions.jsonl"
DEFAULT_SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db")
OUT_CSV = DPV1 / "tracking/shadow_forward_test.csv"
FIELDS = ["race_date", "side", "group", "starters", "itm_logloss_sum", "itm_logloss", "races",
          "top1_scored", "top1_win", "top1_itm", "run_generated_at"]
TRACK = "DED"


def paths(a):
    db = Path(a.shadow).resolve()
    if db == LIVE_DB:
        raise SystemExit("REFUSED: --shadow is the live DB")
    d = db.parent
    return db, d / "logs" / "predictions.jsonl", d / "picks", d / "cache", d / "compare"


def pp_path(a):
    return Path(a.pp_file) if a.pp_file else REPO / "Delta Downs/ded-pps-files" / f"ded{a.date[5:7]}{a.date[8:10]}y.pdf"


def shadow_env(db):
    # Every step's name-match log goes to the shadow folder, never to the live scripts_dpv1/logs/.
    return dict(os.environ, PYTHONIOENCODING="utf-8",
                BENTER_NAME_MATCH_LOG=str(db.parent / "logs" / "name_matches.jsonl"))


def run(cmd, env):
    print("  $", " ".join(str(c) for c in cmd[1:]), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=str(REPO), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    tail = (r.stdout + r.stderr).strip().splitlines()
    for ln in tail[-4:]:
        print("    " + ln)
    if r.returncode != 0:
        raise SystemExit(f"STOPPED: exit {r.returncode}; nothing more was run")
    return r.stdout


def day_kind(db, date):
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        row = c.execute("""SELECT COUNT(DISTINCT r.id), SUM(e.finish_status IS NOT NULL) FROM race_days rd
            JOIN tracks t ON t.id=rd.track_id JOIN races r ON r.race_day_id=rd.id LEFT JOIN entries e ON e.race_id=r.id
            WHERE t.code=? AND rd.race_date=?""", (TRACK, date)).fetchone()
    finally:
        c.close()
    if not row or not row[0]:
        return None
    return "chart" if row[1] else "card"


def latest_run(rows, live=False):
    rows = [r for r in rows if not (live and is_excluded(r))]
    if not rows:
        return None, []
    g = max(r["generated_at"] for r in rows)
    return g, [r for r in rows if r["generated_at"] == g]


def top4(rows):
    by = defaultdict(list)
    for r in rows:
        by[int(r["race_num"])].append(r)
    return {rn: [str(x["pgm"]).strip().upper() for x in sorted(v, key=lambda x: x["rank"])[:4]] for rn, v in by.items()}


def cmd_card(a):
    db, slog, spicks, cache, cmpdir = paths(a)
    pp = pp_path(a)
    if not pp.exists():
        raise SystemExit(f"no PP file {pp}")
    print(f"shadow card: {TRACK} {a.date}  shadow {db}  PP {pp.name}")
    env = shadow_env(db); slog.parent.mkdir(parents=True, exist_ok=True)
    kind = day_kind(db, a.date)
    if kind == "chart":
        raise SystemExit("REFUSED: the shadow already holds this day's CHART (results). Run card before chart.")
    if kind is None:
        run([sys.executable, DPV1 / "load_pp_card.py", "load", pp, "--db", db, "--no-backup-check"], env)
    else:
        print("  card already in the shadow (pre-race card); not reloaded")
    run([sys.executable, DPV1 / "speed_figures_dpv1.py", "compute", "--db", db], env)
    run([sys.executable, DPV1 / "candidate_1_4/feature_builder_targets.py", "build", "--db", db, "--targets", TRACK,
         "--table", "entry_features_dpv1", "--allow-main-table", "--lowmem"], env)
    spicks.mkdir(parents=True, exist_ok=True)
    run([sys.executable, DPV1 / "card_picks.py", "--track", TRACK, "--date", a.date, "--pp-file", pp, "--db", db,
         "--save", "--log-file", slog, "--outdir", spicks], env=env)
    compare(a, slog, cmpdir, pp)


def compare(a, slog, cmpdir, pp):
    lg, live = latest_run(sp.load_predictions(LIVE_LOG, TRACK, a.date), live=True)
    sg, shad = latest_run(sp.load_predictions(slog, TRACK, a.date))
    if not live or not shad:
        raise SystemExit(f"missing run: live {lg}, shadow {sg}")
    ship = shipper_map(pp)
    L, S = top4(live), top4(shad)
    mk = lambda rn, ps: " ".join(f"{p}{'*' if ship.get((rn, p)) else ''}" for p in ps)
    out = [f"{TRACK} {a.date}: live run {lg} vs shadow run {sg}   (* = shipper; top 4 in logged rank order)", ""]
    nd = 0
    for rn in sorted(set(L) | set(S)):
        l, s = L.get(rn, []), S.get(rn, [])
        diff = bool(l and s and l[0] != s[0]); nd += diff
        out.append(f"R{rn:<2} live {mk(rn, l):<22} shadow {mk(rn, s):<22}{'  <-- #1 DIFFERS' if diff else ''}")
    out += ["", f"#1 differs in {nd} of {len(set(L) | set(S))} races; shippers on the card: {sum(ship.values())}"]
    text = "\n".join(out)
    print(text)
    cmpdir.mkdir(parents=True, exist_ok=True)
    (cmpdir / f"{TRACK}_{a.date}.txt").write_text(text + "\n", encoding="utf-8")


def score_side(rows, results, ship):
    scored, _ = sp.score_card(rows, results)
    agg = {g: {"n": 0, "ll": 0.0} for g in ("all", "shippers", "non-shippers")}
    tops = {}
    for r in scored:
        p = min(max(float(r["p_itm"]), 1e-6), 1 - 1e-6); y = 1.0 if r["hit_itm"] else 0.0
        ll = -(y * math.log(p) + (1 - y) * math.log(1 - p))
        sh = bool(ship.get((int(r["race_num"]), str(r["pgm"]).strip().upper())))
        for g in ("all", "shippers" if sh else "non-shippers"):
            agg[g]["n"] += 1; agg[g]["ll"] += ll
        if r["was_top_pick"]:
            tops[int(r["race_num"])] = (r["hit_win"], r["hit_itm"])
    races = {int(r["race_num"]) for r in scored}
    return agg, races, tops


def read_csv(path=None):
    path = Path(path) if path else OUT_CSV
    return list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []


def cmd_chart(a):
    db, slog, spicks, cache, cmpdir = paths(a)
    pp = pp_path(a)
    chart = Path(a.chart)
    print(f"shadow chart: {TRACK} {a.date}  {chart.name} -> {db}")
    if day_kind(db, a.date) == "chart":
        print("  the shadow already holds this chart; not reloaded")
    else:
        slog.parent.mkdir(parents=True, exist_ok=True)
        run([sys.executable, DPV1 / "load_chart.py", chart, "--db", db, "--cache", cache, "--no-backup-check"], shadow_env(db))
    if a.proof_ignore_post_time and not a.out_csv:
        raise SystemExit("REFUSED: --proof-ignore-post-time needs --out-csv (never the real score file)")
    lg, live = latest_run(sp.load_predictions(LIVE_LOG, TRACK, a.date), live=True)
    sg, shad = latest_run(sp.load_predictions(slog, TRACK, a.date)) if slog.exists() else (None, [])
    if not live or not shad:
        raise SystemExit(f"not scored: live run {lg}, shadow run {sg} (the shadow card was not run for {a.date}?)")
    for side, g in (("live", lg), ("shadow", sg)):
        if built_after_post(a.date, g) and not a.proof_ignore_post_time:
            raise SystemExit(f"not scored: the {side} run {g} was built after post (left out of the test)")
    results = sp.fetch_results(str(db), TRACK, a.date)
    ship = shipper_map(pp)
    out_csv = Path(a.out_csv) if a.out_csv else OUT_CSV
    rows = [r for r in read_csv(out_csv) if r["race_date"] != a.date]
    for side, preds, g in (("live", live, lg), ("shadow", shad, sg)):
        agg, races, tops = score_side(preds, results, ship)
        for grp, v in agg.items():
            rows.append({"race_date": a.date, "side": side, "group": grp, "starters": v["n"],
                         "itm_logloss_sum": round(v["ll"], 6), "itm_logloss": round(v["ll"] / v["n"], 4) if v["n"] else "",
                         "races": len(races), "top1_scored": len(tops) if grp == "all" else "",
                         "top1_win": sum(w for w, _ in tops.values()) if grp == "all" else "",
                         "top1_itm": sum(i for _, i in tops.values()) if grp == "all" else "", "run_generated_at": g})
    rows.sort(key=lambda r: (r["race_date"], r["side"], r["group"]))
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print(f"  scored -> {out_csv}")
    show(rows, a.date)


def show(rows, date=None):
    if date:
        print(f"\n{date}:")
        for r in rows:
            if r["race_date"] == date:
                extra = f"  #1 win {r['top1_win']}/{r['top1_scored']}, ITM {r['top1_itm']}/{r['top1_scored']}" if r["group"] == "all" else ""
                print(f"  {r['side']:<6} {r['group']:<12} {r['starters']:>3} starters  ITM log loss {r['itm_logloss']}{extra}")
    cards = sorted({r["race_date"] for r in rows})
    print(f"\nRunning totals, {len(cards)} card(s) (the test reads at 20):")
    tot = defaultdict(lambda: [0, 0.0])
    for r in rows:
        t = tot[(r["side"], r["group"])]; t[0] += int(r["starters"]); t[1] += float(r["itm_logloss_sum"])
    for grp in ("all", "shippers", "non-shippers"):
        l, s = tot[("live", grp)], tot[("shadow", grp)]
        if l[0]:
            print(f"  {grp:<12} live {l[1] / l[0]:.4f}  shadow {s[1] / s[0]:.4f}  (starters {l[0]})")
    if len(cards) >= 20:
        lv = {g: tot[("live", g)][1] / tot[("live", g)][0] for g in ("all", "shippers", "non-shippers") if tot[("live", g)][0]}
        sv = {g: tot[("shadow", g)][1] / tot[("shadow", g)][0] for g in ("all", "shippers", "non-shippers") if tot[("shadow", g)][0]}
        helps = sv["all"] < lv["all"] and sv.get("shippers", 9) < lv.get("shippers", 0) and sv["non-shippers"] <= lv["non-shippers"]
        print(f"  20+ cards: shadow {'HELPS' if helps else 'no clear benefit'} (registered rule; information only)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("card", "chart"):
        s = sub.add_parser(name)
        s.add_argument("--date", required=True); s.add_argument("--pp-file", default=None)
        s.add_argument("--shadow", default=str(DEFAULT_SHADOW))
        if name == "chart":
            s.add_argument("--chart", required=True)
            s.add_argument("--out-csv", default=None, help="proofs only: write the scores elsewhere")
            s.add_argument("--proof-ignore-post-time", action="store_true",
                           help="proofs only (with --out-csv): score a rebuilt card made after post")
    st = sub.add_parser("status"); st.add_argument("--out-csv", default=None)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.cmd == "card":
        cmd_card(a)
    elif a.cmd == "chart":
        cmd_chart(a)
    else:
        show(read_csv(a.out_csv))


if __name__ == "__main__":
    main()
