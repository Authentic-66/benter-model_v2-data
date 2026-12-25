"""Prioritized hand-download list of missing results charts (Doug, 2026-12-14). Read-only on every DB.

A chart is "missing" when its (track, date) is a race day in NEITHER the live DB (scripts/racing_full.db)
NOR the shadow DB (D:/Benter Model_v2 Data/shadow/shadow.db). Also left out: a chart already on disk
under the repo (it needs a load, not a download; listed separately) and permanent known gaps.

Universe: every chart a DED starter this meet (10/09 on; a starter = a horse the chart shows running) last ran in,
from the top PP running line on that card, at any track; plus live-track gaps.

Order (Doug, 2026-12-14) only decides the set a file lands in:
  Set 1: every missing FG date since 11/19 first; then the missing last-race charts round-robin by track
     (Kentucky tracks CD KEE TP KD ELP first, then most-used tracks, each track's best race in turn); then
     Kentucky charts named anywhere in a meet starter's PP lines (most starters first) up to 25. A last
     race's weight: each horse counts 2 if it started at DED in the last 3 weeks (likely to run back), else
     1; doubled for races since 9/01.
  Next: any remaining last races, then the rest of the Kentucky charts.
  Then: open known_gaps.csv rows, and ELP/EVD/LAD dates confirmed by a PP line or a chart's Last Raced field.
  Last: CT, GP and MNR catch-up since their last loaded chart, in date order (training data).
Live-track calendar: a date counts when a PP running line or a chart's Last Raced field shows racing there
("confirmed"), or when it is the track's usual race day (2026 weekdays of the last three loaded weeks, plus
the days it raced in the same week of 2025 while its 2025 season was running). ELP/EVD/LAD: confirmed only.
Where race_dates_*.csv covers a track and date (a published calendar), that decides instead: a date on it is
listed, a date it does not show (holidays, end of season) is left out and reported (12/25/2026).
Horses entered at DED but scratched count too (12/25/2026): "entered, scratched" in the reason, after the starters.
The 90-starter missing-last-race tally (--mlr-json) is used as a cross-check only.

    python scripts_dpv1/hand_downloads/priority_list.py --mlr-json <tally.json> --pp-lines <pp_lines.json>
           [--today 2026-12-14] [--out-dir "D:/Benter Model_v2 Data/hand_downloads"]
Writes hand_list.csv / hand_list.html / hand_list_summary.json in --out-dir (the earlier list must be
kept by the caller first). Ticks in the page are kept in the browser (localStorage).
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coverage import (DB8, OUT_OF_SCOPE, PERMANENT_GAPS, UNVERIFIED_LINK, archive_url,  # noqa: E402
                      parse_last_raced, track_info, _known_gaps)
from process_inbox import on_disk_index  # noqa: E402

REPO = HERE.parents[1]
LIVE = REPO / "scripts/racing_full.db"
SHADOW = Path("D:/Benter Model_v2 Data/shadow/shadow.db")
MEET_START = "2026-10-09"
SET = 25


def ro(p):
    return sqlite3.connect(f"file:{Path(p).as_posix()}?mode=ro", uri=True)


def days(db):
    """(track, date) race days with at least one finish recorded."""
    return {(t, d) for t, d in db.execute(
        """select t.code, rd.race_date from race_days rd join tracks t on t.id=rd.track_id
           join races r on r.race_day_id=rd.id join entries e on e.race_id=r.id
           group by rd.id having sum(e.official_finish_pos is not null) > 0""")}


def last_raced_evidence(db, since):
    """(track, date) seen in the Last Raced field of charts run on or after `since`."""
    out = set()
    for (raw,) in db.execute("""select e.last_raced_raw from entries e join races r on r.id=e.race_id
                                join race_days rd on rd.id=r.race_day_id where rd.race_date>=?""", (since,)):
        k = parse_last_raced(raw)
        if k:
            out.add(k)
    return out


def equibase_name(trk, d, tr):
    ctry = "CAN" if tr.get(trk, {}).get("country") == "CAN" else "USA"
    return f"{trk}{d[5:7]}{d[8:10]}{d[2:4]}{ctry}.pdf"


def published_dates():
    """race_dates_*.csv -> ({(track, date) racing}, {track: (first, last)}) from a published calendar."""
    on, span = set(), {}
    for f in sorted(HERE.glob("race_dates_*.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            span[r["track"]] = (r["first"], r["last"])
            on |= {(r["track"], f"{r['first'][:8]}{int(x):02d}") for x in r["race_dates"].split()}
    return on, span


def starters_run(db):
    """(date, race, pgm) of every DED runner this meet (the chart keeps only the horses that ran)."""
    return {(d, rn, str(p)) for d, rn, p in db.execute(
        """select rd.race_date, r.race_num, e.program_num from entries e join races r on r.id=e.race_id
           join race_days rd on rd.id=r.race_day_id join tracks t on t.id=rd.track_id
           where t.code='DED' and rd.race_date>=? and e.finish_status is not null""", (MEET_START,))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mlr-json", required=True)
    ap.add_argument("--pp-lines", required=True)
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--out-dir", default="D:/Benter Model_v2 Data/hand_downloads")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    yday = (date.fromisoformat(a.today) - timedelta(days=1)).isoformat()
    tr = track_info()

    live, shadow = ro(LIVE), ro(SHADOW)
    held = days(live) | days(shadow)
    disk = on_disk_index(REPO)
    ev_lr = last_raced_evidence(live, "2026-06-01") | last_raced_evidence(shadow, "2026-06-01")
    ran = starters_run(live)

    # PP running lines of this meet's DED cards
    pp = [h for h in json.load(open(a.pp_lines, encoding="utf-8")) if (h.get("race_date") or "") >= MEET_START]
    ev_pp = {(t, d) for h in pp for t, d, *_ in h["lines"]}
    evidence = ev_pp | ev_lr
    st = [h for h in pp if (h["race_date"], h["race"], str(h["pgm"])) in ran]
    latest_ded = defaultdict(str)                      # horse -> latest DED start this meet
    for h in st:
        latest_ded[h["horse"]] = max(latest_ded[h["horse"]], h["race_date"])
    # last race of each DED starter (the top PP running line on that card)
    lastrace = defaultdict(list)                       # (trk, date) -> [(card date, race, pgm, horse)]
    for h in st:
        if h["lines"]:
            t, d = h["lines"][0][:2]
            lastrace[(t, d)].append((h["race_date"], h["race"], h["pgm"], h["horse"]))
    entered = defaultdict(list)                        # same, for horses entered but scratched
    for h in pp:
        if h["lines"] and (h["race_date"], h["race"], str(h["pgm"])) not in ran:
            entered[tuple(h["lines"][0][:2])].append((h["race_date"], h["race"], h["pgm"], h["horse"]))
    usage = Counter()                                  # track -> DED starts whose last race was there
    for (t, d), hs in lastrace.items():
        usage[t] += len(hs)
    recent_cut = (date.fromisoformat(yday) - timedelta(days=21)).isoformat()

    def score(k):
        """Horses likely to run at DED again (a DED start in the last 3 weeks) count 2; a race since 9/01 counts 2."""
        hs = {x[3] for x in lastrace[k]}
        return sum((2 if latest_ded[hz] >= recent_cut else 1) for hz in hs) * (2 if k[1] >= "2026-09-01" else 1)

    rows, ondisk, seen = [], [], set()

    def add(section, trk, d, why, damaged=False):
        k = (trk, d)
        if k in held or k in PERMANENT_GAPS or trk in OUT_OF_SCOPE or k in seen:
            return
        seen.add(k)
        if k in disk and not damaged:
            ondisk.append(dict(section=section, track=trk, date=d, why=why)); return
        hs = lastrace.get(k, [])
        rows.append(dict(section=section, track=trk, date=d, why=why, last_of=len({x[3] for x in hs}),
                         score=score(k) if hs else 0))

    def who(k):
        hs = lastrace[k]
        return (f"last race of {len({x[3] for x in hs})} DED starter(s): "
                + "; ".join(f"{c[5:]} R{r} #{p} {n}" for c, r, p, n in sorted(hs)))

    # ---- live-track calendar: dates after the track's last loaded chart
    W = "Mon Tue Wed Thu Fri Sat Sun".split()
    alast, cal, dark = {}, {}, []
    pub_on, pub_span = published_dates()
    for trk in sorted(DB8):
        mine = sorted(d for t, d in held if t == trk)
        last = mine[-1]
        alast[trk] = last
        recent = {date.fromisoformat(d).weekday() for d in mine if d > (date.fromisoformat(last) - timedelta(days=21)).isoformat()}
        y25 = {d for t, d in held if t == trk and d.startswith("2025")}
        end25 = max(y25) if y25 else "2025-01-01"
        start = "2026-11-19" if trk == "FG" else last
        d = date.fromisoformat(start)
        out = []
        while d.isoformat() <= yday:
            ds, d25 = d.isoformat(), (d - timedelta(days=364)).isoformat()
            lo, hi = pub_span.get(trk, ("9", "0"))
            if lo <= ds <= hi:                         # a published calendar covers this date: it decides
                if (trk, ds) in pub_on or (trk, ds) in evidence:
                    out.append((ds, "race date on the published calendar"))
                elif d.weekday() in recent:
                    dark.append((trk, ds))
            elif (trk, ds) in evidence:
                out.append((ds, "confirmed: " + ("PP running line" if (trk, ds) in ev_pp else "chart Last Raced field")))
            elif trk == "FG" and d.weekday() >= 3:     # FG races Thu-Sun; from 11/19, any date not loaded
                out.append((ds, f"usual day ({W[d.weekday()]}); unconfirmed: skip if Equibase has no chart"))
            elif trk not in ("ELP", "EVD", "LAD", "FG") and ds > last and d25 <= end25 and (d.weekday() in recent or (trk, d25) in held):
                out.append((ds, f"usual day ({W[d.weekday()]}); unconfirmed: skip if Equibase has no chart"))
            d += timedelta(days=1)
        cal[trk] = out

    # ---- Set 1: FG gaps since 11/19, then last races (Kentucky first, then round-robin by track usage)
    for ds, why in cal["FG"]:
        add("1 FG", "FG", ds, why + ("; " + who(("FG", ds)) if ("FG", ds) in lastrace else ""))
    pool = defaultdict(list)
    for k in lastrace:
        if k not in held and k not in seen and k[0] not in OUT_OF_SCOPE and k not in PERMANENT_GAPS:
            pool[k[0]].append(k)
    for t in pool:
        pool[t].sort(key=lambda k: (-score(k), -int(k[1].replace("-", ""))))
    track_order = sorted(pool, key=lambda t: (-usage[t], t))
    track_order = [t for t in ("CD", "KEE", "TP", "KD", "ELP") if t in pool] + [t for t in track_order
                                                                              if t not in ("CD", "KEE", "TP", "KD", "ELP")]
    KYT = ("CD", "KEE", "TP", "KD", "ELP")
    ky_any = defaultdict(set)                          # any PP running line of a meet starter, any depth
    for h in st:
        for t, d, *_ in h["lines"]:
            if t in KYT:
                ky_any[(t, d)].add(h["horse"])
    ky_cov = {t: (sum(1 for k in ky_any if k[0] == t), sum(1 for k in ky_any if k[0] == t and k in held)) for t in KYT}
    ky_more = [k for k in sorted(ky_any, key=lambda k: (-len(ky_any[k]), k[0], k[1]), reverse=False)
               if k not in held and k not in lastrace]
    ky_more.sort(key=lambda k: (-len(ky_any[k]), -int(k[1].replace("-", ""))))

    def ky_add(section, k):
        add(section, *k, f"Kentucky: in the PP lines (not the last race) of {len(ky_any[k])} DED starter(s): "
            + ", ".join(sorted(ky_any[k])[:6]) + (" ..." if len(ky_any[k]) > 6 else ""))

    ent = sorted((k for k in entered if k not in held and k not in lastrace),
                 key=lambda k: (-len({x[3] for x in entered[k]}), -int(k[1].replace("-", ""))))

    def ent_add(section, k):
        add(section, *k, f"last race of {len({x[3] for x in entered[k]})} horse(s) entered at DED, scratched: "
            + "; ".join(f"{c[5:]} R{r} #{p} {n}" for c, r, p, n in sorted(entered[k])))

    while any(pool.values()):                          # every missing last race fits in set 1 (7 on 12/14)
        for t in track_order:
            if pool[t] and len(rows) < SET:
                k = pool[t].pop(0)
                add("1 last race", *k, who(k))
        if len(rows) >= SET:
            break
    while ent and len(rows) < SET:
        ent_add("1 last race", ent.pop(0))
    while ky_more and len(rows) < SET:
        ky_add("1 Kentucky", ky_more.pop(0))
    n1 = len(rows)
    # ---- every remaining race a DED starter last ran in (same order), then the rest of Kentucky
    while any(pool.values()):
        for t in track_order:
            if pool[t]:
                k = pool[t].pop(0)
                add("2 last race", *k, who(k))
    for k in ent:
        ent_add("2 last race", k)
    for k in ky_more:
        ky_add("2 Kentucky", k)
    # ---- confirmed live-track dates not yet listed (ELP/EVD/LAD: confirmed only), open known gaps
    for trk in ("DED", "ELP", "EVD", "LAD", "FG"):
        for ds, why in cal[trk]:
            add("3 other", trk, ds, why)
    unread = []
    for t, d, stt in _known_gaps():
        if stt == "open" and len(d) == 10:
            inb = Path("D:/Benter Model_v2 Data/hand_downloads/inbox") / f"{d.replace('-', '')}-usa-{t.lower()}-a-d.standard.pdf"
            if inb.exists():                           # downloaded already; the parser cannot read it
                unread.append((t, d))
                continue
            add("3 other", t, d, "known_gaps.csv (open)" + (
                "; the copy on disk is damaged: download again and save over it" if (t, d) in disk else ""), damaged=True)
    kg_ranges = [(t, d) for t, d, stt in _known_gaps() if stt == "open" and len(d) != 10]
    # ---- last: CT, GP, MNR catch-up since 11/14, in date order (training data, not DED cards)
    catch = sorted(((ds, trk, why) for trk in ("CT", "GP", "MNR") for ds, why in cal[trk]))
    for ds, trk, why in catch:
        add("4 catch-up", trk, ds, why)

    for i, r in enumerate(rows, 1):
        r["rank"] = i
        r["set"] = 1 if i <= n1 else (i - n1 - 1) // SET + (2 if n1 else 1)
        r["route"] = ("LIVE via load_chart.py (backup + checks) + shadow.db" if r["track"] in DB8
                      else "scratch archive.db + shadow.db only (12/06 rule)")
        r["save_as"] = equibase_name(r["track"], r["date"], tr)
        r["url"] = archive_url(r["track"], r["date"], tr)
        r["link_note"] = UNVERIFIED_LINK.get(r["track"], "")

    out = Path(a.out_dir)
    fields = ["rank", "set", "section", "track", "date", "save_as", "route", "last_of", "score", "why",
              "url", "link_note", "status"]
    with open(out / "hand_list.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore"); w.writeheader()
        w.writerows(dict(r, status="") for r in rows)

    missing_by_trk = Counter(t for (t, d) in lastrace if (t, d) not in held)
    starts_missing = Counter()
    for (t, d), hs in lastrace.items():
        if (t, d) not in held:
            starts_missing[t] += len(hs)
    mlr = [r for r in json.load(open(a.mlr_json, encoding="utf-8")) if r.get("group") == "no-data tracks"]
    mlr_keys = {(r["last_trk"], r["last_date"]) for r in mlr}
    summ = {
        "built": datetime.now().isoformat(timespec="seconds"),
        "charts": len(rows), "by_section": dict(Counter(r["section"] for r in rows)),
        "sets": {s: sum(1 for r in rows if r["set"] == s) for s in sorted({r["set"] for r in rows})},
        "live_last_loaded": alast,
        "calendar": {t: len(v) for t, v in cal.items()},
        "ded_starts": len(st), "ded_cards": len({h["race_date"] for h in st}), "last_card": max(h["race_date"] for h in st), "ded_horses": len(latest_ded), "with_last_race": sum(len(v) for v in lastrace.values()),
        "last_race_charts": len(lastrace), "last_race_charts_held": sum(1 for k in lastrace if k in held),
        "tracks": [(t, usage[t], starts_missing[t], missing_by_trk[t]) for t in sorted(usage, key=lambda t: (-usage[t], t))],
        "kentucky_in_set1": [f"{r['track']} {r['date']}" for r in rows if r["set"] == 1 and r["track"] in KYT],
        "kentucky_missing": {t: missing_by_trk[t] for t in ("CD", "KEE", "TP", "KD", "ELP")},
        "kentucky_any_line": {t: {"charts": n, "held": h} for t, (n, h) in ky_cov.items()},
        "mlr_starters": len(mlr), "mlr_races": len(mlr_keys),
        "mlr_races_not_in_pp": sorted(f"{t} {d}" for t, d in mlr_keys if (t, d) not in lastrace),
        "on_disk_not_loaded": ondisk,
        "known_gap_ranges_not_listed": [f"{t} {d}" for t, d in unread + kg_ranges],
        "fan": usage.get("FAN", 0),
        "recent_cut": recent_cut,
        "not_race_dates": [f"{t} {d}" for t, d in dark],
    }
    (out / "hand_list_summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    write_html(out / "hand_list.html", rows, summ, a.today)
    print(json.dumps({k: v for k, v in summ.items() if k not in ("on_disk_not_loaded",)}, indent=1))
    print("on disk, not loaded:", [f"{r['track']} {r['date']}" for r in ondisk])


SECTION = {"1 FG": "FG gap", "1 Kentucky": "Kentucky", "1 last race": "last race", "2 last race": "last race",
           "2 Kentucky": "Kentucky",
           "3 other": "other gap", "4 catch-up": "CT/GP/MNR catch-up"}


def write_html(path, rows, summ, today):
    e = html.escape
    sets = defaultdict(list)
    for r in rows:
        sets[r["set"]].append(r)
    yday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    P = ["<!doctype html><html lang='en'><head><meta charset='utf-8'>",
         "<meta name='viewport' content='width=device-width, initial-scale=1'>",
         "<title>Chart hand-download list</title><style>",
         ":root{color-scheme:light dark;--fg:#1d1d1f;--muted:#6b6b70;--bg:#fff;--line:#e3e3e6;--accent:#2f5d8a;--done:#3a7d44;--tag:#f1f1f4}",
         "@media (prefers-color-scheme:dark){:root{--fg:#ececee;--muted:#a0a0a6;--bg:#18181a;--line:#333338;--accent:#8ab4e0;--done:#7cc488;--tag:#26262a}}",
         "body{font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg);max-width:1100px;margin:2rem auto;padding:0 1rem}",
         "h1{font-size:1.4rem;margin:0 0 .3rem}h2{font-size:1.1rem;margin:2.2rem 0 .3rem}p,li{color:var(--muted)}",
         "table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}",
         "th,td{text-align:left;padding:.3rem .5rem;border-bottom:1px solid var(--line);vertical-align:top}",
         "th{font-weight:600;font-size:.85rem;color:var(--muted)}td.n,th.n{text-align:right}a{color:var(--accent)}",
         "code{font-size:.95em}td.why{font-size:.85em;color:var(--muted)}tr.done td{color:var(--done)}",
         "tr.done td code{text-decoration:line-through}.tag{background:var(--tag);border-radius:4px;padding:0 .35rem;font-size:.85em;white-space:nowrap}",
         ".route{margin:.2rem 0 .6rem;font-size:.9rem}.warn{color:#b26b00;font-size:.85em}table.trk{width:auto}",
         "nav a{margin-right:.6rem}#count{font-weight:600}input[type=checkbox]{width:1.1rem;height:1.1rem}</style></head><body>",
         "<h1>Chart hand-download list</h1>",
         f"<p>Built {e(summ['built'][:16].replace('T', ' '))} (read-only). <b>{summ['charts']} charts</b> missing from both the "
         "live DB and shadow.db; <span id='count'>0</span> ticked. Save each file into "
         "<code>D:/Benter Model_v2 Data/hand_downloads/inbox/</code> under either name shown, one set at a time, then ask "
         "Claude to run the inbox script. Ticks are kept in this browser.</p>",
         "<h2>Most-used last-race tracks this meet</h2>",
         f"<p>{summ['ded_starts']} DED starts on the {summ['ded_cards']} cards from 10/09 to {e(summ['last_card'][5:].replace('-', '/'))} by {summ['ded_horses']} horses; {summ['with_last_race']} had "
         f"a previous race, in {summ['last_race_charts']} different charts ({summ['last_race_charts_held']} already held). "
         "Tracks with 3 or more starts shown; the full table is in hand_list_summary.json.</p>",
         "<table class='trk'><thead><tr><th>Track</th><th class='n'>DED starts with last race there</th>"
         "<th class='n'>of them, chart missing</th><th class='n'>missing charts</th></tr></thead><tbody>"]
    for t, n, nm, nc in summ["tracks"]:
        if n >= 3:
            P.append(f"<tr><td>{e(t)}{' (live)' if t in DB8 else ''}</td><td class='n'>{n}</td><td class='n'>{nm}</td><td class='n'>{nc}</td></tr>")
    P.append("</tbody></table><ul>")
    P += [
        "<li><b>Set 1</b>: the missing FG dates since 11/19 first; then every missing chart a DED starter last ran in "
        "(Kentucky tracks first, then the other tracks, most-used first, each track's best race in turn); then the "
        "Kentucky charts that name the most DED starters, up to 25. A last race's weight: each horse counts 2 if it "
        f"started at DED since {e(summ['recent_cut'][5:])} (likely to run back), else 1; doubled for races since 9/01. "
        f"Kentucky in set 1: {e(', '.join(summ['kentucky_in_set1']) or 'none')}.</li>",
        "<li><b>Kentucky coverage</b>: charts named anywhere in this meet's starters' PP lines, held / total: "
        + e(", ".join(f"{t} {v['held']}/{v['charts']}" for t, v in summ["kentucky_any_line"].items())) + ". "
        "The missing ones are on this list, unless Equibase has no chart.</li>",
        "<li><b>Next sets</b>: any remaining race a DED starter last ran in, then the rest of the Kentucky charts "
        "(most DED starters first, then latest).</li>",
        "<li>Then <b>other gaps</b>: open rows of known_gaps.csv, and ELP/EVD/LAD dates confirmed by a PP line or chart "
        "(these three are listed only when confirmed). "
        + ("Not listed: " + e("; ".join(summ["known_gap_ranges_not_listed"])) + " (needs parser work, not a download). "
           if summ["known_gap_ranges_not_listed"] else "") + "</li>",
        "<li><b>Last: CT, GP and MNR catch-up</b> since each track's last loaded chart, in date order: training data, not DED "
        "cards. Usual race days left out because the published calendar shows no racing: "
        + (e(", ".join(summ["not_race_dates"])) or "none") + ". Last loaded: "
        + ", ".join(f"{t} {d[5:]}" for t, d in sorted(summ["live_last_loaded"].items())) + ".</li>",
        "<li><b>Load target</b> (12/06 rule): live tracks (CT, DED, ELP, EVD, FG, GP, LAD, MNR) load LIVE with "
        "load_chart.py (backup and checks) and into shadow.db; every other track goes to scratch archive.db and shadow.db "
        "only. Shown per set.</li>",
        f"<li>Missing-last-race tally ({summ['mlr_starters']} starters since 11/04): {summ['mlr_races']} races, all covered by the PP lines"
        + ("" if not summ["mlr_races_not_in_pp"] else " except " + e(", ".join(summ["mlr_races_not_in_pp"]))) + ". "
        + ("FAN appears (" + str(summ["fan"]) + ")." if summ["fan"] else "FAN does not appear this meet.") + "</li>"]
    if summ["on_disk_not_loaded"]:
        P.append("<li>Already on disk but not loaded (no download needed, not listed): "
                 + e(", ".join(f"{r['track']} {r['date']}" for r in summ["on_disk_not_loaded"])) + ".</li>")
    P += ["</ul><nav>"] + [f"<a href='#set{k}'>Set {k}</a>" for k in sorted(sets)] + ["</nav>"]
    for k in sorted(sets):
        rs = sets[k]
        nl = sum(1 for r in rs if r["track"] in DB8)
        ns = len(rs) - nl
        rt = []
        if nl:
            rt.append(f"{nl} live-track: <b>LIVE DB via load_chart.py</b> (backup + checks) + shadow.db")
        if ns:
            rt.append(f"{ns} other-track: <b>scratch archive.db + shadow.db only</b>")
        secs = ", ".join(dict.fromkeys(SECTION[r["section"]] for r in rs))
        P.append(f"<h2 id='set{k}'>Set {k}: {len(rs)} files ({e(secs)})</h2><p class='route'>Loads into: {'; '.join(rt)}.</p>")
        P.append("<table><thead><tr><th>✓</th><th>#</th><th>Track</th><th>Date</th><th>File (either name works)</th><th>Loads into</th><th>Section</th>"
                 "<th class='n'>horses</th><th class='n'>weight</th><th>Why</th><th>Link</th></tr></thead><tbody>")
        for r in rs:
            note = r.get("link_note") or ""
            link = f"<a href='{e(r['url'])}'>chart</a>" + (f" <span class='warn' title='{e(note)}'>unverified</span>" if note else "")
            key = f"{r['track']}-{r['date']}"
            P.append(f"<tr><td><input type='checkbox' data-k='{key}' aria-label='{key} downloaded'></td>"
                     f"<td class='n'>{r['rank']}</td><td>{e(r['track'])}</td><td>{r['date']}</td>"
                     f"<td><code>{e(r['save_as'])}</code><br><code>{e(r['url'].rsplit('/', 1)[-1])}</code></td>"
                     f"<td>{'LIVE' if r['track'] in DB8 else 'scratch'} + shadow</td><td><span class='tag'>{e(SECTION[r['section']])}</span></td>"
                     f"<td class='n'>{r['last_of'] or ''}</td><td class='n'>{r['score'] or ''}</td>"
                     f"<td class='why'>{e(r['why'])}</td><td>{link}</td></tr>")
        P.append("</tbody></table>")
    P.append("""<script>
const KEY='hand_list_BUILD';let s={};try{s=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
function paint(){let n=0;document.querySelectorAll('input[data-k]').forEach(b=>{b.checked=!!s[b.dataset.k];
b.closest('tr').classList.toggle('done',b.checked);if(b.checked)n++});document.getElementById('count').textContent=n}
document.addEventListener('change',ev=>{const b=ev.target;if(!b.dataset||!b.dataset.k)return;
if(b.checked)s[b.dataset.k]=1;else delete s[b.dataset.k];try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}paint()});
paint();</script></body></html>""")
    Path(path).write_text("\n".join(P).replace("hand_list_BUILD", "hand_list_" + today.replace("-", "")), encoding="utf-8")


if __name__ == "__main__":
    main()
