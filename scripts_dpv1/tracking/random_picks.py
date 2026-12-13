"""RANDOM pick source: a control group (Doug, 2026-12-09). Read-only on the live DB.

    python scripts_dpv1/tracking/random_picks.py --date 2026-12-09            # make the card's picks
    python scripts_dpv1/tracking/random_picks.py --date 2026-12-09 --verify   # re-derive from the seed

For each race on the loaded PP card (live DB entries for DED on that date), ALL runners on the card are
shuffled into a full random finishing order. Seed = <yyyymmdd> * 1,000,000 + a 6-digit number from the
OS's secure random source, recorded with the UTC and local time it was made. The order is
numpy.random.default_rng(seed).permutation of the card's program numbers sorted by (race, program number
as written), one generator for the whole card, races in order. --verify rebuilds every order from the
recorded seed and checks it. Before the chart is loaded it reads the card from the live DB; after, it reads
the card's pre-chart backup scripts/racing_full.db.pre-ded<mmdd>res.bak (checked against its .json sidecar:
date, no results, sha256), because the chart load replaces the PP entries with the chart's runners.

Written to tracking/random_picks.csv in the pick-file format (track, race_date, race_num, pick1-pick4,
alt, source, note) plus `order` (the full random order, dash-separated), `seed` and `generated_at`.
Source name "Random". Scratches are handled at scoring like the other sources: post-scratch promotion =
the next horse in the race's random order.

Refuses: a card that already has Random picks (no re-rolls), and a card whose results are loaded (picks
must be made before post). Random is NOT part of consensus, the short-price test or any registered test.
"""
import argparse, csv, datetime as dt, hashlib, json, secrets, sqlite3, sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "scripts_dpv1/tracking/random_picks.csv"
COLS = ["track", "race_date", "race_num", "pick1", "pick2", "pick3", "pick4", "alt", "source", "note",
        "order", "seed", "generated_at"]
J = """from entries e join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id
       join tracks t on t.id=rd.track_id join horses h on h.id=e.horse_id"""


def card(d, track="DED", db_path=None):
    db = sqlite3.connect(f"file:{db_path or ROOT / 'scripts/racing_full.db'}?mode=ro", uri=True)
    rows = db.execute(f"select r.race_num, e.program_num, h.name, e.official_finish_pos {J} "
                      "where t.code=? and rd.race_date=? order by r.race_num, e.id", (track, d)).fetchall()
    return rows


def orders(rows, seed):
    rng = np.random.default_rng(seed)
    races = {}
    for rn, pgm, name, _ in rows:
        races.setdefault(rn, []).append(str(pgm))
    return {rn: [p[i] for i in rng.permutation(len(p))] for rn, p in sorted(races.items())
            for p in [sorted(p, key=lambda x: (len(x), x))]}


def existing():
    return list(csv.DictReader(open(OUT, encoding="utf-8"))) if OUT.exists() else []


def make(d):
    have = existing()
    if any(r["race_date"] == d for r in have):
        raise SystemExit(f"DED {d} already has Random picks (no re-rolls); use --verify")
    rows = card(d)
    if not rows:
        raise SystemExit(f"no DED card loaded for {d}")
    if any(off is not None for *_, off in rows):
        raise SystemExit(f"DED {d}: results are loaded; random picks must be made before post")
    seed = int(d.replace("-", "")) * 1_000_000 + secrets.randbelow(1_000_000)
    now = dt.datetime.now(dt.timezone.utc)
    stamp = f"{now.isoformat(timespec='seconds')} ({now.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')})"
    names = {(rn, str(p)): n for rn, p, n, _ in rows}
    out = []
    for rn, o in orders(rows, seed).items():
        top = (o + [""] * 4)[:4]
        out.append({"track": "DED", "race_date": d, "race_num": rn, "pick1": top[0], "pick2": top[1],
                    "pick3": top[2], "pick4": top[3], "alt": "", "source": "Random",
                    "note": f"made {stamp} before post; {len(o)} on the card", "order": "-".join(o),
                    "seed": seed, "generated_at": now.isoformat(timespec="seconds")})
    with open(OUT, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLS)
        if not have:
            w.writeheader()
        w.writerows(out)
    print(f"Random picks DED {d}: seed {seed}, made {stamp}")
    for r in out:
        top4 = [f"#{p} {names[(r['race_num'], p)]}" for p in r["order"].split("-")[:4]]
        print(f"  R{r['race_num']}: " + " · ".join(top4))


def pre_chart_db(d):
    """The card's pre-chart backup (racing_full.db.pre-ded<mmdd>res.bak), checked against its .json sidecar.

    Picks are made from the PP card; the chart load later replaces the card's entries with the chart's
    runners (scratches drop out), so the live DB no longer holds the card the picks were made from. The
    pre-chart backup does. Returns (path, note) or exits if the backup is missing or does not fit."""
    bak = ROOT / f"scripts/racing_full.db.pre-ded{d[5:7]}{d[8:10]}res.bak"
    side = Path(str(bak) + ".json")
    if not bak.exists() or not side.exists():
        raise SystemExit(f"DED {d}: pre-chart backup {bak.name} (+ .json) not found; cannot verify")
    meta = json.load(open(side, encoding="utf-8"))
    day = meta.get("day_in_backup") or {}
    if meta.get("chart_date") != d or meta.get("track") != "DED":
        raise SystemExit(f"DED {d}: {side.name} is for {meta.get('track')} {meta.get('chart_date')}")
    if day.get("with_finish") != 0:
        raise SystemExit(f"DED {d}: {bak.name} already holds results (with_finish={day.get('with_finish')})")
    h = hashlib.sha256()
    with open(bak, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    if h.hexdigest() != meta.get("sha256"):
        raise SystemExit(f"DED {d}: {bak.name} sha256 does not match its .json sidecar")
    return bak, f"{bak.name} (sha256 ok, {day.get('races')} races, {day.get('entries')} entries, no results)"


def verify(d):
    rs = [r for r in existing() if r["race_date"] == d]
    if not rs:
        raise SystemExit(f"no Random picks for {d}")
    seed = int(rs[0]["seed"])
    live = card(d)
    if live and all(off is None for *_, off in live):
        src, note = None, "live DB (results not loaded yet)"
    else:
        src, note = pre_chart_db(d)
    rows = card(d, db_path=src)
    got = orders(rows, seed)
    bad = [r["race_num"] for r in rs if "-".join(got.get(int(r["race_num"]), [])) != r["order"]]
    bad += [f"extra R{rn}" for rn in got if str(rn) not in {r["race_num"] for r in rs}]
    print(f"DED {d} seed {seed}, card from {note}: "
          + ("all orders reproduce" if not bad else f"MISMATCH races {bad}"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--date", required=True); a.add_argument("--verify", action="store_true")
    g = a.parse_args()
    verify(g.date) if g.verify else make(g.date)
