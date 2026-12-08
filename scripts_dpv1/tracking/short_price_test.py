"""Doug short-price test (registered 2026-12-08, PHASE_6D_ROADMAP "Doug short-price test").
Paper only. Read-only on the live DB; appends to tracking/short_price_test.csv.

  python scripts_dpv1/tracking/short_price_test.py add --date YYYY-MM-DD [--late 1,2]   # after the card is scored
  python scripts_dpv1/tracking/short_price_test.py status                  # running totals only

Rows:
  arm DOUG_SHORT  Doug's top pick (first listed pick that ran; no alt), picks logged before post
                  (doug_picks.csv; MISSING / PASS / blank rows and races run before the picks
                  arrived are left out by the scorer when logging), final odds < 2.0.
  arm MODEL_LONG  information only: the model's post-scratch #1 (highest P(ITM) among the horses
                  that ran, record run, excluded_runs.csv rules, built-after-post runs left out),
                  final odds > 5.0.
implied = 1/(odds+1) normalised over the race's betting runners; win = a $2 win payout
(dead heat counts, paying as charted). Non-betting starters are not picks.
PASS (DOUG_SHORT, at 100 races or meet end): mean(win - implied) > 0 AND the 90% bootstrap interval's
lower end > -0.02 (10,000 race resamples, seed 20261208) AND $2 win ROI > -5%.
"""
import argparse, csv, json, sqlite3, sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
TR = ROOT / "scripts_dpv1/tracking"
sys.path.insert(0, str(TR))
OUT = TR / "short_price_test.csv"
START_AFTER = "2026-12-05"   # the 208 races already seen (through 12/05) don't count
TARGET = 100
COLS = ["arm", "race_date", "race_num", "pgm", "final_odds", "implied_win", "official_finish", "won", "win_payout_2", "logged"]
J = """from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id"""


def rows():
    if not OUT.exists():
        return []
    return list(csv.DictReader(open(OUT, encoding="utf-8")))


def card(d):
    db = sqlite3.connect(f"file:{ROOT}/scripts/racing_full.db?mode=ro", uri=True)
    run = {}
    for rn, pgm, off, wp, nb, odds in db.execute(f"""select r.race_num, e.program_num, e.official_finish_pos, e.win_payout,
            e.non_betting, e.final_odds {J} where t.code='DED' and rd.race_date=?""", (d,)):
        if not nb:
            run.setdefault(rn, {})[str(pgm)] = (off, wp or 0.0, odds)
    if not any(off == 1 for h in run.values() for off, _, _ in h.values()):
        raise SystemExit(f"DED {d}: no chart results loaded; score the card first")
    imp = {}
    for rn, h in run.items():
        raw = {p: 1 / (o + 1) for p, (_, _, o) in h.items() if o and o > 0}
        s = sum(raw.values())
        imp.update({(rn, p): v / s for p, v in raw.items()})
    return run, imp


def doug_tops(d, run):
    out = {}
    for r in csv.DictReader(open(TR / "doug_picks.csv", encoding="utf-8")):
        if r["track"] != "DED" or r["race_date"] != d or (r.get("pass_flag") or "").strip() == "1":
            continue
        rn = int(r["race_num"])
        picks = [r[f"pick{i}"].strip() for i in range(1, 5) if r[f"pick{i}"].strip()]
        ran = [p for p in picks if p in run.get(rn, {})]
        if ran:
            out[rn] = ran[0]
    return out


def model_tops(d, run):
    from excluded_runs import built_after_post, is_excluded
    best = {}
    for l in open(ROOT / "scripts_dpv1/logs/predictions.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["track"] != "DED" or r["race_date"] != d or is_excluded(r):
            continue
        k = r["race_num"]
        if k not in best or r["generated_at"] > best[k][0]:
            best[k] = (r["generated_at"], {})
        if r["generated_at"] == best[k][0]:
            best[k][1][r["pgm"]] = r["p_itm"]
    out = {}
    for rn, (g, ps) in best.items():
        if built_after_post(d, g):
            continue
        ran = [p for p in run.get(rn, {}) if p in ps]
        if ran:
            out[rn] = max(ran, key=lambda p: ps[p])
    return out


def add(d, late=()):
    if d <= START_AFTER:
        raise SystemExit(f"{d} is on or before {START_AFTER}: already seen, does not count")
    have = rows()
    if any(r["race_date"] == d for r in have):
        raise SystemExit(f"{d} already recorded")
    run, imp = card(d)
    new = []
    for arm, tops, keep in (("DOUG_SHORT", doug_tops(d, run), lambda o: o < 2.0),
                            ("MODEL_LONG", model_tops(d, run), lambda o: o > 5.0)):
        for rn in sorted(tops):
            if arm == "DOUG_SHORT" and rn in late:   # picks arrived after this race went off
                continue
            p = tops[rn]; off, wp, o = run[rn][p]
            if o is None or (rn, p) not in imp or not keep(o):
                continue
            new.append({"arm": arm, "race_date": d, "race_num": rn, "pgm": p, "final_odds": o,
                        "implied_win": round(imp[(rn, p)], 6), "official_finish": off, "won": int(wp > 0),
                        "win_payout_2": wp, "logged": "pre-post"})
    with open(OUT, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLS)
        if not have:
            w.writeheader()
        w.writerows(new)
    print(f"DED {d}: +{sum(r['arm'] == 'DOUG_SHORT' for r in new)} Doug short-price, "
          f"+{sum(r['arm'] == 'MODEL_LONG' for r in new)} model over-5-1")
    status()


def summary(rs, ci):
    n = len(rs)
    if not n:
        return "0 races", None
    w = np.array([float(r["won"]) for r in rs]); p = np.array([float(r["implied_win"]) for r in rs])
    pay = sum(float(r["win_payout_2"]) for r in rs)
    d = w - p
    rng = np.random.default_rng(20261208)
    bs = np.array([d[rng.integers(0, n, n)].mean() for _ in range(10000)])
    lo, hi = np.percentile(bs, [(100 - ci) / 2, 100 - (100 - ci) / 2])
    roi = pay / (2.0 * n) - 1
    txt = (f"{n} races | wins {int(w.sum())} ({w.mean():.1%}) | implied {p.mean():.1%} | actual-implied "
           f"{d.mean():+.1%} [{ci}%: {lo:+.1%}, {hi:+.1%}] | $2 win ROI {roi:+.1%}")
    return txt, (d.mean() > 0 and lo > -0.02 and roi > -0.05)


def status():
    rs = rows()
    t, ok = summary([r for r in rs if r["arm"] == "DOUG_SHORT"], 90)
    n = sum(r["arm"] == "DOUG_SHORT" for r in rs)
    print(f"Doug short-price (under 2-1), {n}/{TARGET}: {t}")
    if ok is not None:
        print(f"  pass mark {'met' if ok else 'not met'} so far" + (" -- FINAL at 100" if n >= TARGET else " (running, not a verdict)"))
    t2, _ = summary([r for r in rs if r["arm"] == "MODEL_LONG"], 95)
    print(f"Model over-5-1 (information only): {t2}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); s = a.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("add"); x.add_argument("--date", required=True)
    x.add_argument("--late", default="", help="race numbers run before Doug's picks arrived, e.g. 1,2")
    s.add_parser("status")
    g = a.parse_args()
    add(g.date, {int(v) for v in g.late.split(",") if v}) if g.cmd == "add" else status()
