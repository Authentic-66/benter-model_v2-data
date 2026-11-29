"""Coverage of DED starters' previous races, and the ranked hand-download list. Read-only on every DB.

For every DED Thoroughbred starter 2022-01-01 onward (finish recorded), the previous three races are
found from
  * the DED PP file's running lines, when the starter is on a PP card we hold (current meet), else
  * the chart chain: the starter's "Last Raced" field (entries.last_raced_raw, e.g. 24Oct268RP2), then
    the same horse's Last Raced in THAT chart (from a DB, or from a parsed archive chart in the parse
    cache), and so on. A chart we do not hold ends the chain there ("unknown" beyond it).
A race is "in the DB" if its (track, date) is a race day in the DB being measured. Coverage:
  * last race: previous race in the DB;
  * last 3: every one of the previous 3 races (fewer if the horse had fewer) is known and in the DB.
Reported for starters whose previous race was at another track (not DED).

Ranking of missing charts (track + date not in the DB, not in the archive, not logged 'none' by the
retired downloader): weight 3 for a horse's previous race, 2 for the 2nd, 1 for the 3rd, doubled for
starters on the current meet's cards (race date >= MEET_START).

    python scripts_dpv1/hand_downloads/coverage.py report --db <db> [--arch-cache <dir>] --pp-lines <json> --out <dir>
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from equibase_pdf_parser import normalize_name  # noqa: E402

CA = REPO / "scripts_dpv1/tracking/chart_archive"
MEET_START = "2026-10-09"
WEIGHT = {1: 3, 2: 2, 3: 1}
MEET_X = 2
# Starters before 2023 are history only in the 1.4 plan (train from 2023, 2022 as history; Doug 11/27),
# so their previous races count half (Doug 11/29: "make sure the first 100 rows are the best ones").
PRE2023_X = 0.5
# Not US/Canada Thoroughbred tracks (Equibase static charts are US/Canada only): never listed.
OUT_OF_SCOPE = {"MEY", "HCH", "ASC", "HIP"}
# Codes Equibase itself prints in DED charts' Last Raced field, but whose archive URL has never been
# tried (no request since the downloader was retired): the link is shown as unverified.
UNVERIFIED_LINK = {"HCN": "Equibase code from its own DED charts' Last Raced field (2024-26), PP 'Hcn'; link never tried",
                   "EUR": "Equibase code from its own DED charts' Last Raced field (Oct-Nov 2026), PP 'Eur'; link never tried",
                   "GPW": "Gulfstream Park West (closed); link never tried",
                   "AP": "Arlington Park (closed 2021); link never tried"}
DB8 = {"CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"}   # tracks with charts in the live DB
LR_RE = re.compile(r"^(\d{1,2})([A-Za-z]{3})(\d{2})(\d{0,2}?)([A-Za-z]+)(\d{0,2})$")
MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
def _known_gaps():
    """Open rows of tracking/chart_archive/known_gaps.csv: always listed, wherever they rank."""
    with open(CA / "known_gaps.csv", encoding="utf-8") as fh:
        return [(r["track"], r["date"], r.get("status", "open")) for r in csv.DictReader(fh)]


KNOWN_GAPS = [(t, d) for t, d, st in _known_gaps() if st == "open"]
PERMANENT_GAPS = {(t, d) for t, d, st in _known_gaps() if st == "permanent"}


def parse_last_raced(raw):
    """'24Oct268RP2' -> ('RP', '2026-10-24'); '---' / empty -> None (first start)."""
    if not raw:
        return None
    m = LR_RE.match(raw.strip())
    if not m or m[2].lower() not in MON:
        return None
    try:
        d = date(2000 + int(m[3]), MON[m[2].lower()], int(m[1]))
    except ValueError:
        return None
    return m[5].upper(), d.isoformat()


def ro(db):
    return sqlite3.connect(f"file:{Path(db).resolve().as_posix()}?mode=ro", uri=True)


class Charts:
    """Charts we hold: race days of a DB, plus (optionally) parsed archive charts not loaded in it."""

    def __init__(self, db, arch_cache=None):
        c = ro(db)
        self.in_db = {(t, d) for t, d in c.execute(
            "SELECT t.code, rd.race_date FROM race_days rd JOIN tracks t ON t.id = rd.track_id")}
        # horse entry in a chart: (track, date, norm name) -> (last_raced_raw, claimed_in_race)
        self.entry = {}
        for t, d, nm, lr, cl in c.execute(
                """SELECT t.code, rd.race_date, h.normalized_name, e.last_raced_raw, e.claimed_in_race
                   FROM entries e JOIN races r ON r.id = e.race_id JOIN race_days rd ON rd.id = r.race_day_id
                   JOIN tracks t ON t.id = rd.track_id JOIN horses h ON h.id = e.horse_id"""):
            self.entry[(t, d, nm)] = (lr, cl)
        c.close()
        self.in_arch = set()
        if arch_cache:
            for f in glob.glob(str(Path(arch_cache) / "*.json")):
                try:
                    p = json.loads(Path(f).read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                t, d = p.get("track_code"), p.get("race_date")
                if not t or not d or not p.get("race_count") or (t, d) in self.in_db:
                    continue
                self.in_arch.add((t, d))
                for r in p.get("races") or []:
                    for e in r.get("entries") or []:
                        nm = normalize_name(e.get("horse_name") or "")
                        self.entry.setdefault((t, d, nm), (e.get("last_raced_raw"), e.get("claimed_in_race")))
        self.none = set()
        for lp in glob.glob(str(REPO / "chart_download_log_*.csv")):
            for r in csv.DictReader(open(lp, encoding="ascii", errors="replace")):
                if r["status"] == "none":
                    self.none.add((r["track"], r["date"]))

    def held(self, k):
        return k in self.in_db or k in self.in_arch


def starters(db):
    c = ro(db)
    rows = c.execute(
        """SELECT e.id, rd.race_date, r.race_num, e.program_num, h.name, h.normalized_name,
                  e.last_raced_raw
           FROM entries e JOIN races r ON r.id = e.race_id JOIN race_days rd ON rd.id = r.race_day_id
           JOIN tracks t ON t.id = rd.track_id JOIN horses h ON h.id = e.horse_id
           WHERE t.code = 'DED' AND rd.race_date >= '2022-01-01' AND e.finish_pos IS NOT NULL
             AND (r.breed = 'Thoroughbred' OR r.breed IS NULL)""").fetchall()
    c.close()
    return [dict(entry_id=a, date=b, race=r, pgm=str(p).strip().upper(), horse=h, norm=n, lr=lr)
            for a, b, r, p, h, n, lr in rows]


def pp_map(pp_lines_json):
    """(race_date, race_num, pgm) -> [(track, date), ...] newest first, from the PP files."""
    out = {}
    if not pp_lines_json or not Path(pp_lines_json).exists():
        return out
    for o in json.load(open(pp_lines_json, encoding="utf-8")):
        if o.get("block") and o.get("race_date"):
            key = (o["race_date"], int(o["race"]), str(o["pgm"]).strip().upper())
            out[key] = [(t, d, txt) for t, d, txt in o["lines"] if d < o["race_date"]]
    return out


def chains(st, ch: Charts, pp):
    """Attach prev = [(track, date) ...] (up to 3), complete flag, source, claimed_in."""
    for s in st:
        lines = pp.get((s["date"], s["race"], s["pgm"]))
        prev, complete, claimed = [], False, None
        if lines is not None:
            s["source"] = "pp"
            prev = [(t, d) for t, d, _ in lines[:3]]
            complete = True       # a PP block shows every recent start (ten lines)
        else:
            s["source"] = "chart"
            cur = parse_last_raced(s["lr"])
            if cur is None:
                complete = True   # first start
            while cur is not None and len(prev) < 3:
                prev.append(cur)
                e = ch.entry.get((cur[0], cur[1], s["norm"]))
                if e is None:
                    break         # chart not held (or horse not found in it): chain stops
                if len(prev) == 1:
                    claimed = e[1]
                nxt = parse_last_raced(e[0])
                if nxt is None:
                    complete = True
                cur = nxt
            if len(prev) == 3:
                complete = True
        if s["source"] == "pp" and prev:
            e = ch.entry.get((prev[0][0], prev[0][1], s["norm"]))
            claimed = e[1] if e else None
        s["prev"], s["complete"], s["claimed_in"] = prev, complete, claimed
    return st


def covered(s, held):
    p1 = bool(s["prev"]) and held(s["prev"][0])
    p3 = s["complete"] and all(held(k) for k in s["prev"])
    return p1, p3


def coverage_table(st, held, label=""):
    """{group: (n, last-race covered, last-3 covered)} for starters whose previous race was not DED."""
    out = defaultdict(lambda: [0, 0, 0])
    for s in st:
        if not s["prev"] or s["prev"][0][0] == "DED":
            continue
        p1, p3 = covered(s, held)
        nodata = s["prev"][0][0] not in DB8
        for g in ("all", s["date"][:4]) + (("meet",) if s["date"] >= MEET_START else ()) \
                + (("claimed-in",) if s["claimed_in"] else ()) + (("no-data trk",) if nodata else ()):
            o = out[g]; o[0] += 1; o[1] += p1; o[2] += p3
    return dict(out)


def missing_rank(st, ch: Charts):
    score, starts, lastrace, meet = Counter(), Counter(), Counter(), Counter()
    for s in st:
        for k, key in enumerate(s["prev"], 1):
            if ch.held(key) or key in ch.none or key in PERMANENT_GAPS or key[0] in OUT_OF_SCOPE:
                continue
            w = WEIGHT[k] * (MEET_X if s["date"] >= MEET_START else 1) * (PRE2023_X if s["date"] < "2023-01-01" else 1)
            score[key] += w; starts[key] += 1
            lastrace[key] += k == 1; meet[key] += s["date"] >= MEET_START
    for g in KNOWN_GAPS:   # always listed
        if not ch.held(g):
            score.setdefault(g, 0); starts.setdefault(g, 0)
    order = sorted(score, key=lambda k: (-score[k], -starts[k], k[1], k[0]))
    return [dict(rank=i, track=k[0], date=k[1], score=score[k], starts=starts[k], as_last_race=lastrace[k],
                 meet_starts=meet[k], known_gap=k in KNOWN_GAPS) for i, k in enumerate(order, 1)]


def track_info():
    tr = {r["track_code"]: r for r in csv.DictReader(open(CA / "tracks.csv", encoding="utf-8"))}
    return tr


def archive_url(track, d, tr):
    ctry = "can" if tr.get(track, {}).get("country") == "CAN" else "usa"
    y, ymd = d[:4], d.replace("-", "")
    return f"https://www.equibase.com/static/chart/{y}/{ctry}/{track.lower()}/{ymd}-{ctry}-{track.lower()}-a-d.standard.pdf"


def build(db, arch_cache, pp_lines):
    ch = Charts(db, arch_cache)
    st = chains(starters(db), ch, pp_map(pp_lines))
    return ch, st


HAND_DIR = Path("D:/Benter Model_v2 Data/hand_downloads")
LIST_FIELDS = ["rank", "set", "track", "date", "starts", "as_last_race", "meet_starts", "score", "known_gap",
               "url", "link_note", "status"]


def write_hand_list(rows, summary_lines, outdir=HAND_DIR):
    """hand_list.csv + hand_list.html, in priority order, sets of 25."""
    import html
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "hand_list_summary.json").write_text(json.dumps(summary_lines, indent=1), encoding="utf-8")
    with open(outdir / "hand_list.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=LIST_FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    done = sum(1 for r in rows if r.get("status"))
    sets = defaultdict(list)
    for r in rows:
        sets[int(r["set"])].append(r)
    e = html.escape
    parts = ["<!doctype html><html lang='en'><head><meta charset='utf-8'>",
             "<meta name='viewport' content='width=device-width, initial-scale=1'>",
             "<title>DED chart hand-download list</title><style>",
             ":root{color-scheme:light dark;--fg:#1d1d1f;--muted:#6b6b70;--bg:#fff;--line:#e3e3e6;--accent:#2f5d8a;--done:#3a7d44}",
             "@media (prefers-color-scheme:dark){:root{--fg:#ececee;--muted:#a0a0a6;--bg:#18181a;--line:#333338;--accent:#8ab4e0;--done:#7cc488}}",
             "body{font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg);max-width:980px;margin:2rem auto;padding:0 1rem}",
             "h1{font-size:1.4rem;margin:0 0 .3rem}h2{font-size:1.05rem;margin:2rem 0 .4rem}p,li{color:var(--muted)}",
             "table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}",
             "th,td{text-align:left;padding:.3rem .5rem;border-bottom:1px solid var(--line)}th{font-weight:600;font-size:.85rem;color:var(--muted)}",
             "td.n{text-align:right}a{color:var(--accent)}tr.done td{color:var(--done);text-decoration:line-through}",
             "tr.done td.st{text-decoration:none}.warn{color:#b26b00;font-size:.85em}nav a{margin-right:.6rem}</style></head><body>",
             "<h1>DED chart hand-download list</h1>",
             f"<p>{len(rows)} charts, {done} done. Download one set at a time into "
             "<code>D:/Benter Model_v2 Data/hand_downloads/inbox/</code>, then ask Claude to run the inbox script. "
             "Ranked by DED starts filled: a horse's last race counts 3, its 2nd race back 2, its 3rd 1; "
             "starters on the current meet's cards count double.</p><ul>"]
    parts += [f"<li>{e(s)}</li>" for s in summary_lines] + ["</ul><nav>"]
    parts += [f"<a href='#set{k}'>Set {k}</a>" for k in sorted(sets)[:40]]
    parts.append("</nav>")
    for k in sorted(sets):
        rs = sets[k]
        parts.append(f"<h2 id='set{k}'>Set {k} (ranks {rs[0]['rank']}–{rs[-1]['rank']})</h2><table><thead><tr>"
                     "<th>Rank</th><th>Track</th><th>Date</th><th>DED starts</th><th>as last race</th>"
                     "<th>this meet</th><th>Equibase archive link</th><th>Status</th></tr></thead><tbody>")
        for r in rs:
            gap = " (known gap)" if str(r.get("known_gap")) in ("True", "1") else ""
            cls = " class='done'" if r.get("status") else ""
            note = r.get("link_note") or ""
            link = f"<a href='{e(r['url'])}'>chart PDF</a>" + (f" <span class='warn' title='{e(note)}'>unverified</span>" if note else "")
            parts.append(f"<tr{cls}><td class='n'>{r['rank']}</td><td>{e(r['track'])}{gap}</td><td>{r['date']}</td>"
                         f"<td class='n'>{r['starts']}</td><td class='n'>{r['as_last_race']}</td>"
                         f"<td class='n'>{r['meet_starts']}</td><td>{link}</td>"
                         f"<td class='st'>{e(r.get('status') or '')}</td></tr>")
        parts.append("</tbody></table>")
    parts.append("</body></html>")
    (outdir / "hand_list.html").write_text("\n".join(parts), encoding="utf-8")


def read_hand_list(outdir=HAND_DIR):
    with open(Path(outdir) / "hand_list.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fmt_cov(tab, groups):
    lines = []
    for g in groups:
        if g in tab:
            n, a, b = tab[g]
            lines.append(f"  {g:<11} {n:>6}   last race {a:>6} ({a / n:6.1%})   last 3 {b:>6} ({b / n:6.1%})")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("--db", required=True)
    r.add_argument("--arch-cache")
    r.add_argument("--pp-lines", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--write-list", action="store_true", help="also write D:/.../hand_downloads/hand_list.{csv,html}")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ch, st = build(a.db, a.arch_cache, a.pp_lines)
    groups = ["all", "2022", "2023", "2024", "2025", "2026", "meet", "claimed-in", "no-data trk"]
    live = coverage_table(st, lambda k: k in ch.in_db)
    witharch = coverage_table(st, ch.held)
    src = Counter(s["source"] for s in st)
    print(f"DED TB starters 2022+: {len(st)} ({dict(src)}); previous race at another track: {live['all'][0]}")
    print("Coverage, DB as given:\n" + fmt_cov(live, groups))
    print("Coverage, DB + archive charts:\n" + fmt_cov(witharch, groups))
    ranked = missing_rank(st, ch)
    tr = track_info()
    with open(out / "ranked_missing.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ranked[0]) + ["url", "in_tracks_csv"]); w.writeheader()
        for x in ranked:
            w.writerow(dict(x, url=archive_url(x["track"], x["date"], tr), in_tracks_csv=x["track"] in tr))
    # diminishing returns on top of DB + archive
    steps = [0, 25, 50, 100, 200, 500, len(ranked)]
    dim = []
    for n in steps:
        add = {(x["track"], x["date"]) for x in ranked[:n]}
        tab = coverage_table(st, lambda k: ch.held(k) or k in add); t = tab["all"]
        y = [sum(tab[g][i] for g in ("2023", "2024", "2025", "2026") if g in tab) for i in range(3)]
        dim.append((n, t[0], t[1], t[2], y[0], y[1], y[2]))
    print("Diminishing returns (DB + archive + top N):        all starters          2023+ starters")
    for n, tot, a1, a3, yt, y1, y3 in dim:
        print(f"  top {n:>5}: last race {a1 / tot:6.1%}   last 3 {a3 / tot:6.1%}   |   {y1 / yt:6.1%}   {y3 / yt:6.1%}")
    json.dump({"live": live, "with_archive": witharch, "dim": dim, "n_missing": len(ranked),
               "generated": datetime.now().isoformat(timespec="seconds")},
              open(out / "coverage_summary.json", "w"), indent=1)
    claimed = [s for s in st if s["claimed_in"] and s["prev"] and s["prev"][0][0] != "DED"]
    with open(out / "claimed_in.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["ded_date", "race", "pgm", "horse", "prev_track", "prev_date", "prev_in_db", "prev_held"])
        for s in sorted(claimed, key=lambda s: s["date"]):
            w.writerow([s["date"], s["race"], s["pgm"], s["horse"], s["prev"][0][0], s["prev"][0][1],
                        s["prev"][0] in ch.in_db, ch.held(s["prev"][0])])
    print(f"claimed-in starters (claimed in a previous race at another track, known from a chart we hold): {len(claimed)}")
    if a.write_list:
        rows = [dict(x, set=(x["rank"] - 1) // 25 + 1, url=archive_url(x["track"], x["date"], tr),
                     link_note=UNVERIFIED_LINK.get(x["track"], ""), status="")
                for x in ranked]
        n, a1, a3 = witharch["all"]
        summ = [f"Built {datetime.now():%Y-%m-%d %H:%M} from {Path(a.db).name}"
                + (" + the archive charts" if a.arch_cache else "") + ".",
                f"DED starters 2022+ whose previous race was at another track: {n}. Now covered: last race "
                f"{a1 / n:.1%}, last 3 {a3 / n:.1%}."]
        summ += [f"After the top {d[0]}: last race {d[2] / d[1]:.1%}, last 3 {d[3] / d[1]:.1%} "
                 f"(2023+ starters: {d[5] / d[4]:.1%}, {d[6] / d[4]:.1%})." for d in dim[1:-1]]
        summ.append("Starters before 2023 count half (history only in the 1.4 plan). Left out: permanent gaps "
                    + ", ".join(f"{t} {d}" for t, d in sorted(PERMANENT_GAPS)) + "; non-US/Canada codes "
                    + ", ".join(sorted(OUT_OF_SCOPE)) + ".")
        summ.append("Links marked 'unverified' (hover for why): "
                    + ", ".join(sorted({x['track'] for x in ranked if x['track'] in UNVERIFIED_LINK})) + ".")
        write_hand_list(rows, summ)
        print("hand list written:", HAND_DIR / "hand_list.html")


if __name__ == "__main__":
    main()
