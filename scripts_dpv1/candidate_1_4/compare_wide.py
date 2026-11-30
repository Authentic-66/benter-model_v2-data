"""Feeder step 5, steps 2-3 proofs: the WIDE scratch DB against feeder_cand_022.db (read-only).

  python -I compare_wide.py feeders   # feeder-track rows identical, by natural key
  python -I compare_wide.py shippers  # K Dog, Faire Plaisir, Lucy Pearl, Ambrose re-keyed
  python -I compare_wide.py pit       # PIT figures identical on the 18 tracks of feeder_cand_022,
                                      # apart from rows the added race days can move
Ids differ between the two DBs (different load order), so every row is compared on a
natural key: races (track, date, race_num); entries (track, date, race_num, program_num)
with horse/jockey/trainer/owner ids replaced by their normalized names (horse: name key +
country); exotic payouts (track, date, race_num, wager_type, wager_name, winning_numbers,
base_amount). Writes CSVs to WIDE_DIR/proof/.
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

OLD = Path("D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_022.db")
WIDE_DIR = Path("D:/Benter Model_v2 Data/scratch_wide")
WIDE = WIDE_DIR / "wide.db"
OUT = WIDE_DIR / "proof"
FEEDERS = ["RP", "PRM", "LS", "OP", "CBY", "HOU", "ARP", "CD", "GIL", "IND"]
LIVE8 = ["CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"]


def ro(p):
    return sqlite3.connect(f"file:{Path(p).as_posix()}?mode=ro", uri=True)


def cols(c, t):
    return [r[1] for r in c.execute(f'PRAGMA table_info("{t}")')]


def days(c, tracks):
    q = ",".join("?" * len(tracks))
    return {(t, d) for t, d in c.execute(f"SELECT t.code, rd.race_date FROM race_days rd JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q})", tracks)}


def races(c, tracks):
    rc = [x for x in cols(c, "races") if x not in ("id", "race_day_id")]
    q = ",".join("?" * len(tracks))
    out = {}
    for row in c.execute(f"SELECT t.code, rd.race_date, r.race_num, {', '.join('r.' + x for x in rc)} FROM races r "
                         f"JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q})", tracks):
        out[row[:3]] = dict(zip(rc, row[3:]))
    return out


def entries(c, tracks):
    ec = [x for x in cols(c, "entries") if x not in ("id", "race_id", "horse_id", "jockey_id", "trainer_id", "owner_id")]
    q = ",".join("?" * len(tracks))
    out = {}
    for row in c.execute(f"""SELECT t.code, rd.race_date, r.race_num, e.program_num,
                 h.normalized_name, h.country, j.normalized_name, tr.normalized_name, o.normalized_name,
                 {', '.join('e.' + x for x in ec)}
                 FROM entries e JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id
                 JOIN tracks t ON t.id=rd.track_id LEFT JOIN horses h ON h.id=e.horse_id
                 LEFT JOIN jockeys j ON j.id=e.jockey_id LEFT JOIN trainers tr ON tr.id=e.trainer_id
                 LEFT JOIN owners o ON o.id=e.owner_id WHERE t.code IN ({q})""", tracks):
        out[row[:4]] = dict(zip(["horse", "horse_country", "jockey", "trainer", "owner"] + ec, row[4:]))
    return out


def exotics(c, tracks):
    q = ",".join("?" * len(tracks))
    out = Counter()
    for row in c.execute(f"""SELECT t.code, rd.race_date, r.race_num, x.wager_type, x.wager_name, x.winning_numbers,
                 x.base_amount, x.qualifier, x.payoff, x.pool, x.carryover FROM exotic_payouts x JOIN races r ON r.id=x.race_id
                 JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q})""", tracks):
        out[row] += 1
    return out


def horse_attrs(c, tracks):
    """normalized horse key -> pedigree/attributes (sire, dam names), for horses with an entry at these tracks."""
    q = ",".join("?" * len(tracks))
    return {r[0]: r[1:] for r in c.execute(f"""SELECT DISTINCT h.normalized_name, h.country, h.sex, h.color, h.foaled_date,
                 s.normalized_name, d.normalized_name FROM entries e JOIN races r ON r.id=e.race_id
                 JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id JOIN horses h ON h.id=e.horse_id
                 LEFT JOIN sires s ON s.id=h.sire_id LEFT JOIN dams d ON d.id=h.dam_id WHERE t.code IN ({q})""", tracks)}


def _diff(a, b, label, added_days, w):
    only_a = [k for k in a if k not in b]
    only_b = [k for k in b if k not in a]
    changed = [k for k in a if k in b and a[k] != b[k]]
    added = [k for k in only_b if (k[0], k[1]) in added_days]
    other_b = [k for k in only_b if (k[0], k[1]) not in added_days]
    print(f"{label}: old {len(a):,}, wide {len(b):,}; identical {len(a) - len(only_a) - len(changed):,}; "
          f"changed {len(changed)}; only in old {len(only_a)}; only in wide {len(only_b)} "
          f"(on added days {len(added)}, other {len(other_b)})")
    for k in changed[:2000]:
        fld = [f for f in a[k] if a[k][f] != b[k].get(f)]
        w.writerow([label, "changed", *k, ";".join(f"{f}: {a[k][f]!r} -> {b[k].get(f)!r}" for f in fld)[:500]])
    for k in only_a:
        w.writerow([label, "only_old", *k, ""])
    for k in other_b:
        w.writerow([label, "only_wide_not_added_day", *k, ""])
    for k in added:
        w.writerow([label, "added_day", *k, ""])
    return len(changed) + len(only_a) + len(other_b)


def cmd_feeders():
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = ro(OLD), ro(WIDE)
    da, db_ = days(a, FEEDERS), days(b, FEEDERS)
    added = db_ - da
    print("feeder race days: old", len(da), "wide", len(db_), "| added in wide:", sorted(added), "| only in old:", sorted(da - db_))
    bad = 0
    with open(OUT / "feeder_rows_diff.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["table", "kind", "track", "date", "race", "pgm_or_more", "detail"])
        bad += _diff(races(a, FEEDERS), races(b, FEEDERS), "races", added, w)
        bad += _diff(entries(a, FEEDERS), entries(b, FEEDERS), "entries", added, w)
        xa, xb = exotics(a, FEEDERS), exotics(b, FEEDERS)
        xo = [k for k in xa if xa[k] != xb.get(k, 0)]
        xn = [k for k in xb if xb[k] != xa.get(k, 0)]
        xn_added = [k for k in xn if (k[0], k[1]) in added and k not in xa]
        xn_other = [k for k in xn if k not in xn_added]
        print(f"exotic_payouts: old {sum(xa.values()):,}, wide {sum(xb.values()):,}; differing in old {len(xo)}; "
              f"in wide {len(xn)} (added days {len(xn_added)}, other {len(xn_other)})")
        for k in xo:
            w.writerow(["exotic_payouts", "only_or_diff_old", *k[:3], "", repr(k[3:])])
        for k in xn_other:
            w.writerow(["exotic_payouts", "only_or_diff_wide", *k[:3], "", repr(k[3:])])
        bad += len(xo) + len(xn_other)
        ha, hb = horse_attrs(a, FEEDERS), horse_attrs(b, FEEDERS)
        hd = [k for k in ha if k in hb and ha[k] != hb[k]]
        print(f"horses with a feeder start: old {len(ha):,}, wide {len(hb):,}; attributes differ for {len(hd)} "
              f"(reported, not counted: a horse's pedigree comes from whichever chart created it)")
        for k in hd:
            w.writerow(["horses", "attrs_differ", k, "", "", "", f"{ha[k]} -> {hb[k]}"])
    print("FEEDER ROWS IDENTICAL (apart from added days)" if bad == 0 else f"NOT IDENTICAL: {bad} rows", "->", OUT / "feeder_rows_diff.csv")
    return 0 if bad == 0 else 1


SHIPPERS = {"K Dog": 50406, "Faire Plaisir": 50409, "Lucy Pearl": 50415, "Ambrose": 50416}


def cmd_shippers():
    live = ro(Path(__file__).resolve().parents[2] / "scripts" / "racing_full.db")
    b = ro(WIDE)
    ok = True
    for name, lid in SHIPPERS.items():
        lrow = live.execute("SELECT id, name, normalized_name, country FROM horses WHERE id=?", (lid,)).fetchone()
        key = lrow[2]
        hs = b.execute("SELECT id, name, country FROM horses WHERE normalized_name=?", (key,)).fetchall()
        sims = b.execute("SELECT id, name, country FROM horses WHERE normalized_name LIKE ?", (key + "%",)).fetchall()
        print(f"{name}: live id {lid} ({lrow[1]!r}, key {key!r}); wide rows with that key: {hs}; key-prefix rows: {sims}")
        for hid, _, _ in hs:
            ents = b.execute("""SELECT t.code, rd.race_date, r.race_num, e.finish_pos FROM entries e JOIN races r ON r.id=e.race_id
                     JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE e.horse_id=? ORDER BY rd.race_date""", (hid,)).fetchall()
            trks = Counter(x[0] for x in ents)
            print(f"   id {hid}: {len(ents)} starts {dict(trks)}; last 4: {ents[-4:]}")
            if hid != lid or not any(t in FEEDERS for t in trks) or "DED" not in trks:
                ok = False
        if len(hs) != 1:
            ok = False
    print("SHIPPERS RE-KEYED (one horse, live id kept, feeder + DED history)" if ok else "SHIPPER CHECK FAILED")
    return 0 if ok else 1


def pit_rows(c, tracks, table="computed_speed_figures_dpv1_pit"):
    q = ",".join("?" * len(tracks))
    return {r[:4]: r[4:] for r in c.execute(f"""SELECT t.code, rd.race_date, r.race_num, e.program_num,
             s.horse_time_sec, s.par_time_sec, s.raw_diff, s.speed_figure, s.par_cell_used, s.n_cell
             FROM {table} s JOIN entries e ON e.id=s.entry_id JOIN races r ON r.id=e.race_id
             JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id WHERE t.code IN ({q})""", tracks)}


def cmd_pit():
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = ro(OLD), ro(WIDE)
    trk18 = sorted(set(LIVE8) | set(FEEDERS))
    da, db_ = days(a, trk18), days(b, trk18)
    added = db_ - da
    removed = da - db_
    # a PIT par at track T on date D uses T's timed races on dates < D only: an added or removed
    # race day at T on date X can move T's figures on dates > X, and nothing else.
    first_change = {}
    for t, d in added | removed:
        first_change[t] = min(first_change.get(t, "9999"), d)
    # races dropped or changed between the two DBs also move later pars at their track
    ra, rb = races(a, trk18), races(b, trk18)
    for k in set(ra) ^ set(rb):
        first_change[k[0]] = min(first_change.get(k[0], "9999"), k[1])
    for k in set(ra) & set(rb):
        if ra[k] != rb[k]:
            first_change[k[0]] = min(first_change.get(k[0], "9999"), k[1])
    print("tracks with an added/removed/changed race (first date):", dict(sorted(first_change.items())))
    pa, pb = pit_rows(a, trk18), pit_rows(b, trk18)
    by = defaultdict(Counter)
    unexplained = []
    with open(OUT / "pit_diff.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["kind", "track", "date", "race", "pgm", "old", "wide"])
        for k, v in pa.items():
            t, d = k[0], k[1]
            if k not in pb:
                kind = "only_old"
            elif pb[k] == v:
                by[t]["identical"] += 1; continue
            else:
                kind = "changed"
            expl = t in first_change and d > first_change[t]
            if kind == "only_old" and (t, d) in removed:
                expl = True
            by[t][kind + ("_explained" if expl else "_UNEXPLAINED")] += 1
            w.writerow([kind + ("" if expl else "_UNEXPLAINED"), *k, v, pb.get(k)])
            if not expl:
                unexplained.append(k)
        for k in pb:
            if k not in pa:
                by[k[0]]["new_row_on_added_day" if (k[0], k[1]) in added else "new_row_OTHER"] += 1
                if (k[0], k[1]) not in added:
                    w.writerow(["new_row_OTHER", *k, None, pb[k]]); unexplained.append(k)
    for t in trk18:
        print(f"  {t:4s} {dict(by[t])}")
    print("PIT IDENTICAL on the 18 tracks apart from rows after an added/changed race day at the same track"
          if not unexplained else f"NOT IDENTICAL: {len(unexplained)} unexplained rows", "->", OUT / "pit_diff.csv")
    return 0 if not unexplained else 1


if __name__ == "__main__":
    sys.exit({"feeders": cmd_feeders, "shippers": cmd_shippers, "pit": cmd_pit}[sys.argv[1]]())
