"""Shadow look back (Doug, 2026-12-05): LOOK BACK, NOT A TEST. Information only.

Rebuilds this meet's logged DED cards (10/10 on; 12/02 left out, built after the races; only cards with
results) on two scratch DBs with the same code, then compares them:
  CONTROL = a plain copy of the live DB;  SHADOW = the shadow DB (live + every archive/hand chart).
Both are rebuilt from results-loaded DBs, so each card is the starters only (post-scratch) and the
features are point-in-time (strictly earlier dates), as in the 11/29 archive impact check.

    python scripts_dpv1/shadow/look_back.py rebuild --db <control.db|shadow.db> --tag control|shadow --out <dir>
    python scripts_dpv1/shadow/look_back.py report --out <dir>

rebuild: card_picks.py per card (same arguments as live: --pp-file), --save with a scratch --log-file,
         --outdir and name-match log under <dir>/picks_<tag>/. Refuses the live DB. The DB's features must
         already be built (speed_figures_dpv1 compute + the memory-saving feature build).
report:  #1 and top-4 changes, biggest P(ITM) moves, how much of the change is shippers; and scores on the
         results (#1 win and ITM, top-4 hits, ITM log loss all / shippers / non-shippers). Shipper = last
         PP race at a track outside the live DB's 8 (as the forward test). Writes <dir>/look_back.md.
"""
from __future__ import annotations

import argparse, json, math, os, subprocess, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DPV1 = REPO / "scripts_dpv1"
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_predictions as sp  # noqa: E402
from shippers import shipper_map  # noqa: E402

LIVE_DB = (REPO / "scripts/racing_full.db").resolve()
DATES = ["2026-10-10", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17", "2026-10-21", "2026-10-22",
         "2026-10-23", "2026-10-24", "2026-10-28", "2026-10-29", "2026-10-30", "2026-11-04", "2026-11-05",
         "2026-11-06", "2026-11-07", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-14", "2026-11-18",
         "2026-11-19", "2026-11-20", "2026-11-21", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-28",
         "2026-12-03"]   # 12/02 left out (built after the races); 12/04, 12/05 have no results yet


def pp(d):
    return REPO / "Delta Downs/ded-pps-files" / f"ded{d[5:7]}{d[8:10]}y.pdf"


def cmd_rebuild(a):
    db = Path(a.db).resolve()
    if db == LIVE_DB:
        raise SystemExit("REFUSED: live DB")
    out = Path(a.out) / f"picks_{a.tag}"; out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BENTER_NAME_MATCH_LOG=str(out / "name_matches.jsonl"))
    for d in (a.dates.split(",") if a.dates else DATES):
        log = out / f"DED_{d}.jsonl"
        if log.exists():
            log.unlink()
        r = subprocess.run([sys.executable, str(DPV1 / "card_picks.py"), "--track", "DED", "--date", d, "--pp-file", str(pp(d)),
                            "--db", str(db), "--save", "--log-file", str(log), "--outdir", str(out / "picks")],
                           cwd=str(DPV1), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (out / f"DED_{d}.stdout.txt").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr, encoding="utf-8")
        n = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0
        print(d, "rc", r.returncode, "rows", n, flush=True)
        if r.returncode != 0 or not n:
            raise SystemExit(f"STOPPED at {d}: see {out / f'DED_{d}.stdout.txt'}")


def load(out, tag):
    res = {}
    for d in DATES:
        f = out / f"picks_{tag}" / f"DED_{d}.jsonl"
        rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()]
        g = max(r["generated_at"] for r in rows)
        res[d] = [r for r in rows if r["generated_at"] == g]
    return res


def cmd_report(a):
    out = Path(a.out)
    C, S = load(out, "control"), load(out, "shadow")
    resdb = str(Path(a.results_db).resolve()) if a.results_db else str(out / "control.db")
    lines = ["# Shadow look back (LOOK BACK, NOT A TEST)", "",
             f"{len(DATES)} DED cards, {DATES[0]} to {DATES[-1]} (12/02 left out: built after the races; 12/04 and 12/05: no results yet).",
             "Both sides rebuilt from results-loaded DBs with the same code (card_picks with the card's PP file), so each card is "
             "its starters only. CONTROL = plain copy of the live DB; SHADOW = live + every archive and hand-downloaded chart. "
             "Shipper = last PP race at a track outside the live DB's 8. Information only.", ""]
    n_r = n1 = n4 = 0; moves = []; ch1 = defaultdict(int); ch4 = defaultdict(int); ship_tot = 0; n_h = 0
    score = {t: {"top1": 0, "w": 0, "i": 0, "t4w": 0, "t4itm": 0, "races": 0,
                 "ll": defaultdict(lambda: [0, 0.0])} for t in ("control", "shadow")}
    for d in DATES:
        sm = shipper_map(pp(d))
        results = sp.fetch_results(resdb, "DED", d)
        byr = {t: defaultdict(list) for t in ("control", "shadow")}
        for t, src in (("control", C), ("shadow", S)):
            for r in src[d]:
                byr[t][int(r["race_num"])].append(r)
        for rn in sorted(byr["control"]):
            c = sorted(byr["control"][rn], key=lambda x: x["rank"]); s = sorted(byr["shadow"][rn], key=lambda x: x["rank"])
            key = lambda r: str(r["pgm"]).strip().upper()
            n_r += 1
            c1, s1 = key(c[0]), key(s[0])
            if c1 != s1:
                n1 += 1; ch1["shipper involved" if (sm.get((rn, c1)) or sm.get((rn, s1))) else "no shipper"] += 1
            if {key(x) for x in c[:4]} != {key(x) for x in s[:4]}:
                n4 += 1
                diff = {key(x) for x in c[:4]} ^ {key(x) for x in s[:4]}
                ch4["shipper involved" if any(sm.get((rn, p)) for p in diff) else "no shipper"] += 1
            sp_ = {key(x): x for x in s}
            for x in c:
                y = sp_.get(key(x))
                if y is not None:
                    n_h += 1; ship_tot += bool(sm.get((rn, key(x))))
                    moves.append((abs(y["p_itm"] - x["p_itm"]), y["p_itm"] - x["p_itm"], d, rn, key(x), x["horse_name"],
                                  bool(sm.get((rn, key(x)))), x["p_itm"], y["p_itm"]))
        for t, src in (("control", C), ("shadow", S)):
            scored, _ = sp.score_card(src[d], results)
            by = defaultdict(list)
            for r in scored:
                by[int(r["race_num"])].append(r)
                p = min(max(float(r["p_itm"]), 1e-6), 1 - 1e-6); y = 1.0 if r["hit_itm"] else 0.0
                ll = -(y * math.log(p) + (1 - y) * math.log(1 - p))
                sh = bool(sm.get((int(r["race_num"]), str(r["pgm"]).strip().upper())))
                for g in ("all", "shippers" if sh else "non-shippers"):
                    score[t]["ll"][g][0] += 1; score[t]["ll"][g][1] += ll
            for rn, rs in by.items():
                rs.sort(key=lambda r: r["rank"]); sc = score[t]; sc["races"] += 1
                top = rs[0]; sc["top1"] += 1; sc["w"] += top["hit_win"]; sc["i"] += top["hit_itm"]
                sc["t4w"] += any(r["hit_win"] for r in rs[:4]); sc["t4itm"] += sum(r["hit_itm"] for r in rs[:4])
    moves.sort(reverse=True)
    big = [m for m in moves if m[0] >= 0.05]
    lines += ["## Shadow vs control: how much the picks change", "",
              f"- Races: {n_r}. **#1 changes: {n1}** ({n1 / n_r:.0%}); shipper involved (old or new #1 a shipper): {ch1['shipper involved']}, no shipper: {ch1['no shipper']}.",
              f"- **Top-4 set changes: {n4}** ({n4 / n_r:.0%}); a shipper among the horses that moved in or out: {ch4['shipper involved']}, none: {ch4['no shipper']}.",
              f"- P(ITM) moves: mean {sum(m[0] for m in moves) / len(moves) * 100:.2f} pts over {len(moves)} horses; "
              f"{len(big)} horses moved 5 pts or more, {sum(m[6] for m in big)} of them shippers "
              f"(shippers are {ship_tot} of {n_h} horses, {ship_tot / n_h:.0%}).",
              f"- Mean move, shippers {sum(m[0] for m in moves if m[6]) / max(1, sum(m[6] for m in moves)) * 100:.2f} pts; "
              f"non-shippers {sum(m[0] for m in moves if not m[6]) / max(1, sum(not m[6] for m in moves)) * 100:.2f} pts.", "",
              "Biggest P(ITM) moves (control -> shadow):", "", "| card | race | pgm | horse | shipper | control | shadow | move |", "|---|---|---|---|---|---|---|---|"]
    for m in moves[:15]:
        lines.append(f"| {m[2]} | R{m[3]} | {m[4]} | {m[5]} | {'yes' if m[6] else ''} | {m[7]:.3f} | {m[8]:.3f} | {m[1] * 100:+.1f} |")
    lines += ["", "## Scored against the results", "", "| | control | shadow |", "|---|---|---|"]
    c, s = score["control"], score["shadow"]
    fmt = lambda x, n: f"{x}/{n} ({x / n:.1%})"
    lines += [f"| #1 win | {fmt(c['w'], c['top1'])} | {fmt(s['w'], s['top1'])} |",
              f"| #1 ITM | {fmt(c['i'], c['top1'])} | {fmt(s['i'], s['top1'])} |",
              f"| winner in top 4 | {fmt(c['t4w'], c['races'])} | {fmt(s['t4w'], s['races'])} |",
              f"| ITM finishers in top 4 (of 3 a race) | {c['t4itm']} ({c['t4itm'] / c['races']:.2f}/race) | {s['t4itm']} ({s['t4itm'] / s['races']:.2f}/race) |"]
    for g in ("all", "shippers", "non-shippers"):
        cn, cl = c["ll"][g]; sn, sl = s["ll"][g]
        lines.append(f"| ITM log loss, {g} ({cn} starters) | {cl / cn:.4f} | {sl / sn:.4f} |")
    lines += ["", "Look back, not a test: these cards were seen before the shadow existed, the samples are small, and "
              "nothing here can change the live model or lift HOLD_STATUS. The registered forward test decides."]
    (out / "look_back.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rebuild"); r.add_argument("--db", required=True); r.add_argument("--tag", required=True, choices=["control", "shadow"])
    r.add_argument("--out", required=True); r.add_argument("--dates", default=None)
    p = sub.add_parser("report"); p.add_argument("--out", required=True); p.add_argument("--results-db", default=None)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    (cmd_rebuild if a.cmd == "rebuild" else cmd_report)(a)


if __name__ == "__main__":
    main()
