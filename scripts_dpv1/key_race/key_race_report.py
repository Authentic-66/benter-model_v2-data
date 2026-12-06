"""Nightly KEY RACE / NEXT-OUT report (handicapping aid; PHASE_6D_ROADMAP "Key race study", 2026-12-06).

Doug runs it by hand after the card build. NOT part of the pipeline, not a model input. Read-only: the PP
file is parsed in memory and the shadow DB is opened read-only (mode=ro + query_only). Point in time: only
races dated strictly before the card date count.

    python scripts_dpv1/key_race/key_race_report.py --date 2026-12-05
    python scripts_dpv1/key_race/key_race_report.py --date 2026-12-05 --brief      # tables only

For each horse on the card: its last race is the PP's (card date minus days off). That race is looked up in
the shadow DB; if the horse has no start on that date there, the line says "last race not on file". For each
horse that finished ahead of it there, its next start before the card date: date, track, class, finish, and
same / higher / lower class than the key race (registered rule, key_race_core.class_cmp).

Columns: Ahd = horses ahead, Ran = of those, ran back before the card; W / ITM = next-out wins / 1st-3rd;
W+ / ITM+ = the same at same or higher class. STRONG = W >= 2, or Ran >= 2 and ITM+/Ran >= 50%.

--pp-file defaults to "Delta Downs/ded-pps-files/ded<mmdd>y.pdf"; --shadow to the shadow DB; the report is
printed and written to D:/Benter Model_v2 Data/key_race/DED_<date>_key_race.txt (--out to change).
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT_DIR = Path("D:/Benter Model_v2 Data/key_race")
os.environ.setdefault("BENTER_NAME_MATCH_LOG", str(OUT_DIR / "name_matches.jsonl"))  # never the live log
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(REPO / "scripts_dpv1"))
import key_race_core as kc  # noqa: E402

CMP = {1: "higher", 0: "same", -1: "lower"}


def ordinal(n):
    if n is None or n != n:
        return "DNF"
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def md(d):
    return f"{d[5:7]}/{d[8:10]}/{d[2:4]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--pp-file")
    ap.add_argument("--shadow", default=str(kc.DEFAULT_SHADOW))
    ap.add_argument("--track", default="DED")
    ap.add_argument("--out")
    ap.add_argument("--brief", action="store_true")
    a = ap.parse_args()
    D = a.date
    pp = Path(a.pp_file) if a.pp_file else REPO / "Delta Downs/ded-pps-files" / f"{a.track.lower()}{D[5:7]}{D[8:10]}y.pdf"
    import brisnet_pp_parser as bp
    card = bp.parse_pp_file(pp, a.track)
    if card.get("error") or card.get("race_date") != D:
        raise SystemExit(f"PP file problem: {pp} error={card.get('error')} date={card.get('race_date')}")

    db = kc.connect_ro(a.shadow)
    starts = kc.load_starts(db)
    Dn = int(np.datetime64(D, "D").astype(np.int64))
    by_rid = starts.groupby("rid", sort=False)
    names = {}
    conds = {}

    def name(hid):
        if hid not in names:
            r = db.execute("select name from horses where id=?", (int(hid),)).fetchone()
            names[hid] = r[0] if r else "?"
        return names[hid]

    def cond(rid):
        if rid not in conds:
            r = db.execute("select conditions_text from races where id=?", (int(rid),)).fetchone()
            conds[rid] = r[0] if r else None
        return conds[rid]

    def label(tc, cp, purse, rid):
        return kc.class_label(tc, cp, purse, cond(rid))

    L = [f"{a.track} {D}  KEY RACE / NEXT-OUT report  (shadow.db, read-only; only races before {D} count)",
         "Ahd = horses ahead in the last race; Ran = of those, ran back before tonight; W/ITM = next-out wins/1st-3rd;",
         "W+/ITM+ = same or higher class; STRONG = W>=2, or Ran>=2 and ITM+/Ran>=50%.", ""]
    tally = dict(horses=0, on_file=0, not_on_file=0, fts=0, won_last=0, strong=0)
    for race in card["races"]:
        rn = race["race_num"]
        bits = [f"{race['dist_furlongs']:g}f" if race.get("dist_furlongs") else "", race.get("surface") or "",
                f"purse ${race['purse']:,}" if isinstance(race.get("purse"), (int, float)) else "",
                (race.get("conditions") or "")[:60]]
        L.append(f"R{rn}  " + "  ".join(b for b in bits if b))
        L.append(f"  {'#':>3} {'Horse':<20} {'Key race':<34} {'Fin':>4} {'Ahd':>3} {'Ran':>3} {'W':>2} {'ITM':>3} {'W+':>3} {'ITM+':>4}  Flag")
        detail = []
        for h in race["horses"]:
            tally["horses"] += 1
            pgm, nm = h.get("program_num"), h.get("horse_name") or "?"
            head = f"  {str(pgm):>3} {nm[:20]:<20} "
            off = h.get("pp_days_off")
            # The parser gives first-time starters days off 0 (career starts 0); a key race must be before D.
            if off is None or off != off or off <= 0 or h.get("pp_career_starts") == 0:
                tally["fts"] += 1
                L.append(head + "no last race in the PP (first-time starter)")
                continue
            kd = (date.fromisoformat(D) - timedelta(days=int(off))).isoformat()
            r = db.execute("select id from horses where normalized_name=?", (kc_norm(nm),)).fetchone()
            hit = starts[(starts.hid == r[0]) & (starts.d == kd) & (starts.dn < Dn)] if r else starts.iloc[0:0]
            if hit.empty:
                tally["not_on_file"] += 1
                L.append(head + f"last race not on file (PP: {md(kd)})")
                continue
            tally["on_file"] += 1
            k = hit.iloc[0]
            field = by_rid.get_group(k.rid)
            nfield = len(field)
            ahead = field[field.fin_k < k.fin_k].sort_values("fin_k")
            klab = f"{md(k.d)} {k.trk} R{k.rn} {label(k.tc, k.cp, k.purse, k.rid)}"
            fin = f"{ordinal(k.fin)}/{nfield}" if k.fin == k.fin else f"DNF/{nfield}"
            pfin = h.get("pp_last_fin_pos")
            warn = "" if pfin is None or k.fin != k.fin or int(pfin) == int(k.fin) else f"  (PP order {ordinal(pfin)}; official placing used - DQ?)"
            if ahead.empty:
                tally["won_last"] += 1
                L.append(head + f"{klab[:34]:<34} {fin:>5}  won it: nobody ahead{warn}")
                continue
            ran = ahead[ahead.nx_dn.notna() & (ahead.nx_dn < Dn)]
            cmpv = kc.class_cmp(ran.tc, ran.cp, ran.purse, ran.nx_tc, ran.nx_cp, ran.nx_purse)
            w = (ran.nx_fin == 1).to_numpy(); itm = (ran.nx_fin <= 3).to_numpy(); sh = cmpv >= 0
            nw, nitm, nwsh, nitmsh = int(w.sum()), int(itm.sum()), int((w & sh).sum()), int((itm & sh).sum())
            strong = bool(kc.is_strong(nw, len(ran), nitmsh))
            tally["strong"] += strong
            L.append(head + f"{klab[:34]:<34} {fin:>5} {len(ahead):>3} {len(ran):>3} {nw:>2} {nitm:>3} {nwsh:>3} {nitmsh:>4}  "
                     f"{'STRONG' if strong else ''}{warn}")
            if not a.brief:
                detail.append(f"    #{pgm} {nm} - key race {md(k.d)} {k.trk} R{k.rn} {label(k.tc, k.cp, k.purse, k.rid)}, {fin}:")
                cm = dict(zip(ran.eid, cmpv))
                for _, x in ahead.iterrows():
                    who = f"      {ordinal(x.fin):>4} {name(x.hid)[:22]:<22}"
                    if x.eid in cm:
                        c = cm[x.eid]
                        detail.append(who + f" next: {md(x.nx_d)} {x.nx_trk:<4} {label(x.nx_tc, x.nx_cp, x.nx_purse, int(starts_rid(starts, x.nx_eid))):<28} "
                                      f"{ordinal(x.nx_fin):>4}  {CMP.get(c, 'class ?') if c == c else 'class ?'}")
                    else:
                        detail.append(who + " not run back before tonight")
        L.extend(detail)
        L.append("")
    L.append(f"Horses {tally['horses']}: key race on file {tally['on_file']} (won it {tally['won_last']}, STRONG {tally['strong']}), "
             f"last race not on file {tally['not_on_file']}, first-time starters {tally['fts']}.")
    txt = "\n".join(L)
    print(txt)
    out = Path(a.out) if a.out else OUT_DIR / f"{a.track}_{D}_key_race.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(txt + "\n", encoding="utf-8")
    print(f"\nwritten: {out}")


_rid_of = {}


def starts_rid(starts, eid):
    if not _rid_of:
        _rid_of.update(zip(starts.eid, starts.rid))
    return _rid_of[eid]


def kc_norm(name):
    import re
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"\s*\([A-Z]{2,3}\)\s*$", "", name).lower())


if __name__ == "__main__":
    main()
