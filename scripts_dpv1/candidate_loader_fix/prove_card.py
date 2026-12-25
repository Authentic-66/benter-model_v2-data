"""Scratch proof of the candidate loader on one card. Copies that card's own -run.bak (the live DB just before its PP
load) to the scratch folder, loads the PP with candidate_loader, runs the live speed + feature builds on the copy,
scores with the live card_picks code (no --save: no log, no picks file, no snapshot), and compares every input and
probability with the record run's saved snapshot. "Before" = the record itself.
    python prove_card.py 2026-12-18 [--only 2] [--keep]
--applied (12/25, after the change went live): uses load_pp_card.py itself instead of the candidate, and also compares the
printed page with the saved picks .txt; every line that differs is listed. Results go to results/applied/.
"""
import json, os, shutil, subprocess, sys, glob, hashlib, time
from pathlib import Path
D = Path(__file__).resolve().parents[1]; REPO = D.parent; W = Path("D:/Benter Model_v2 Data/scratch_loader_fix")
date = sys.argv[1]; md = date[5:7] + date[8:10]
W.mkdir(exist_ok=True); db = W / f"ded{md}.db"
os.environ["BENTER_NAME_MATCH_LOG"] = str(W / "name_match_log.jsonl"); os.environ["PYTHONHASHSEED"] = "0"
sys.path[:0] = [str(D), str(REPO / "scripts")]
sys.stdout.reconfigure(encoding="utf-8")
pp = REPO / f"Delta Downs/ded-pps-files/ded{md}y.pdf"
def run(*c):
    t = time.time(); r = subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=REPO)
    print(f"[{time.time()-t:.0f}s] {' '.join(map(str, c))[-120:]} -> {r.returncode}", flush=True)
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit(1)
shutil.copyfile(REPO / f"scripts/racing_full.db.ded{md}-run.bak", db)
only = ["--only", sys.argv[sys.argv.index("--only") + 1]] if "--only" in sys.argv else []
APPLIED = "--applied" in sys.argv
run(D / ("load_pp_card.py" if APPLIED else "candidate_loader_fix/candidate_loader.py"), "load", pp, "--db", db, "--no-backup-check", *only)
run(D / "speed_figures_dpv1.py", "compute", "--db", db)
run(D / "feature_builder_dpv1.py", "build", "--db", db)
import card_picks as cp, card_snapshot as cs
from dpv1_runtime import load_model
import numpy as np
snap = cs.load_snapshot(sorted(glob.glob(str(D / f"logs/card_snapshots/DED_{date}_*.gz")))[-1]); m = snap["meta"]
print("record", m["generated_at"], m["git_commit"])
model = load_model(str(D / "dpv1.pkl")); mlm = cp.ml_lookup(pp, None); norm = lambda s: str(s).strip().upper()
out = {"date": date, "record": m["generated_at"], "races": []}
def eq(a, b):
    na = a is None or a != a; nb = b is None or b != b
    if na or nb: return na and nb
    try: return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError): return str(a) == str(b)
pages = []
recs, _ = cs.rescore(snap); rec = {r["race_num"]: r for r in recs}
for rs in snap["races"]:
    rn = rs["race_num"]
    r = cp.one_race("DED", date, rn, model, str(db), str(pp), mlm, m["iters"], m["seed"], m["use_classctx"])
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()) as buf: cp.print_race(r)
    pages.append(buf.getvalue().splitlines())
    si = r["snapshot_inputs"]; new, old = si["frame_post"], cs.frame_from_json(rs["frame"])
    o = {norm(p): i for i, p in enumerate(old["program_num"])}; diffs = {}
    skip = {"entry_id", "race_id", "horse_id", "trainer_id", "jockey_id", "id"}
    for c in sorted((set(new.columns) & set(old.columns)) - skip):
        k = sum(not eq(new[c].iloc[i], old[c].iloc[o[norm(p)]]) for i, p in enumerate(new["program_num"]))
        if k: diffs[c] = k
    cn = cs._py(dict(si["card"].conditions)); cond = {k: (rs["conditions"].get(k), cn.get(k)) for k in cn if not eq(rs["conditions"].get(k), cn.get(k))}
    d0, d1 = rec[rn]["table"] if "table" in rec[rn] else None, r["table"] if "table" in r else None
    row = lambda res: {norm(x["pgm"]): x for x in cp.prediction_rows([res], track="DED", race_date=date, model=model, model_pkl="dpv1.pkl",
                       picks_file="", generated_at=__import__("datetime").datetime(2026, 1, 1), stamp="x", name_matching=None)}
    a, b = row(rec[rn]), row(r)
    out["races"].append(dict(race=rn, cond=cond, feature_diffs=diffs, horses_same=set(a) == set(b),
        max_dp=max(abs(a[p]["p_itm"] - b[p]["p_itm"]) for p in a), before=[(p, a[p]["horse_name"], a[p]["p_itm"], round(a[p]["p_win"], 4)) for p in sorted(a, key=lambda p: a[p]["rank"])],
        after=[(p, b[p]["p_itm"], round(b[p]["p_win"], 4)) for p in sorted(b, key=lambda p: b[p]["rank"])], cov=[rec[rn].get("coverage"), r.get("coverage")]))
    x = out["races"][-1]; print(f"R{rn} cond {cond} | feature columns changed {diffs} | max dP {x['max_dp']:.4f} | order {'same' if [q[0] for q in x['before']] == [q[0] for q in x['after']] else 'CHANGED'}", flush=True)
    if x["max_dp"] > 0:
        print("  before", [(q[0], q[2]) for q in x["before"]]); print("  after ", [(q[0], q[1]) for q in x["after"]])
R = D / "candidate_loader_fix/results" / ("applied" if APPLIED else ""); R.mkdir(exist_ok=True)
if APPLIED:
    import difflib
    saved = (D / m["picks_file"]).read_text(encoding="utf-8").splitlines()
    a = saved[next(i for i, l in enumerate(saved) if l.startswith("--- Race")):]; b = []
    for q in pages: b += q
    warn = lambda l: any(w in l for w in ("⚠ SHIPPER", "FIRST-TIME STARTER", "first-time starter (no PP race lines)"))
    cut = lambda L: [l.rstrip() for l in L if l.strip()]
    a, b = cut(a), cut(b); a = a[:len(a)]; rn = None; other = {}; kinds = {}
    for l in difflib.ndiff(a, b):
        if l[2:].startswith("--- Race"): rn = int(l[2:].split()[2])
        if l[0] not in "+-": continue
        if warn(l): kinds.setdefault((l[0], "FTS" if "FIRST-TIME" in l else "old FTS note" if "first-time" in l else "new SHIPPER" if "last race" in l else "SHIPPER"), []).append(rn)
        else: other.setdefault(rn, []).append(l)
    print("page: warning lines", {" ".join(k): f"{len(v)} (R{sorted(set(v))})" for k, v in kinds.items()})
    print("page: other changed lines by race", {k: len(v) for k, v in other.items()}); [print("   ", l) for k, v in other.items() if k not in {x["race"] for x in out["races"] if x["cond"]} for l in v[:12]]
    (R / f"page_{date}.txt").write_text("\n".join(b), encoding="utf-8")
    old = json.load(open(D / f"candidate_loader_fix/results/proof_{date}.json")) if (D / f"candidate_loader_fix/results/proof_{date}.json").exists() else None
    if old: print("identical to the 12/25 report's scratch proof:", json.loads(json.dumps(out, default=str))["races"] == old["races"])
json.dump(out, open(R / f"proof_{date}.json", "w"), indent=1, default=str)
if "--keep" not in sys.argv: db.unlink()
