"""1.4 step 1, check 3: plausibility of the 580 recovered final times (read-only).

Input: out/live_changed_races.csv (from reparse_identity.py --pdf-list on the 411
differing live charts). For each recovered race:
  * group = live-DB TB races with a final time at the same (track, surface,
    distance in yards); ratio = recovered time / group median; z = (time - group
    mean) / group SD. Groups with fewer than 5 timed live races are scored against
    the recovered races of the same group instead (marked basis=recovered).
  * flag: |z| > 3.
  * independent source: for 2023 races, the Equibase XML chart WIN_TIME
    (D:/From Downloads/2023 Result Charts/<trk><yyyymmdd>tch.xml).
  * spot checks: the printed "FinalTime:" line, re-read from the PDF page words
    (pdfplumber extract_words, a different text path from the parser's
    extract_text), for 12+ races incl. MNR two-furlong races.
Usage: python -I plausibility.py <out dir>
"""
import csv, re, sqlite3, statistics, sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
XMLD = Path(r"D:/From Downloads/2023 Result Charts")
rows = list(csv.DictReader(open(Path(__file__).parent / "out/live_changed_races.csv", encoding="utf-8")))


def secs(t):
    a = str(t).split(":")
    return float(a[-1]) + (60 * int(a[0]) if len(a) > 1 else 0)


c = sqlite3.connect(f"file:{ROOT / 'scripts/racing_full.db'}?mode=ro", uri=True)
grp = defaultdict(list)
for t, s, y, ft in c.execute("""SELECT t.code, r.surface, r.distance_yards, r.final_time FROM races r
        JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id
        WHERE r.breed='Thoroughbred' AND r.final_time IS NOT NULL"""):
    try:
        grp[(t, s, y)].append(secs(ft))
    except ValueError:
        pass
rec = defaultdict(list)
for r in rows:
    rec[(r["track"], r["surface"], int(r["yards"]) if r["yards"] else None)].append(float(r["secs"]))

res = []
for r in rows:
    k = (r["track"], r["surface"], int(r["yards"]) if r["yards"] else None)
    g, basis = grp.get(k, []), "live"
    if len(g) < 5:
        g, basis = rec[k], "recovered"
    x = float(r["secs"])
    med = statistics.median(g) if g else None
    sd = statistics.pstdev(g) if len(g) >= 3 else None
    z = (x - statistics.mean(g)) / sd if sd else None
    xml = None
    if r["date"].startswith("2023"):
        f = XMLD / f"{r['track'].lower()}{r['date'].replace('-', '')}tch.xml"
        if f.exists():
            for rr in ET.parse(f).getroot().findall("RACE"):
                if rr.get("NUMBER") == r["race"]:
                    xml = float(rr.findtext("WIN_TIME") or 0) or None
    res.append(dict(track=r["track"], date=r["date"], race=r["race"], surface=r["surface"], yards=r["yards"],
                    recovered=r["ft"], secs=x, basis=basis, group_n=len(g), group_median=med,
                    ratio=round(x / med, 4) if med else None, z=round(z, 2) if z is not None else None,
                    flag_3sd=bool(z is not None and abs(z) > 3), xml_win_time=xml,
                    xml_match=(abs(xml - x) < 0.015) if xml else None, pdf=r["pdf"]))

# per-group table
by = defaultdict(list)
for x in res:
    by[(x["track"], x["surface"], x["yards"], x["basis"])].append(x)
gt = []
for (t, s, y, b), xs in sorted(by.items(), key=lambda kv: -len(kv[1])):
    rs = [x["ratio"] for x in xs if x["ratio"]]
    gt.append(dict(track=t, surface=s, yards=y, basis=b, recovered_n=len(xs), group_n=xs[0]["group_n"],
                   median_ratio=round(statistics.median(rs), 4) if rs else None,
                   min_ratio=min(rs) if rs else None, max_ratio=max(rs) if rs else None,
                   flagged_3sd=sum(x["flag_3sd"] for x in xs)))

# spot checks via a second text path
want = [x for x in res if x["track"] == "MNR" and x["yards"] == "440"][:4]
want += [x for x in res if x["flag_3sd"]][:4]
seen = {(x["pdf"], x["race"]) for x in want}
for t in ["GP", "LAD", "EVD", "DED", "FG", "CT", "MNR"]:
    for x in res:
        if x["track"] == t and (x["pdf"], x["race"]) not in seen:
            want.append(x); seen.add((x["pdf"], x["race"])); break
spots = []
for x in want:
    p = Path(x["pdf"]) if Path(x["pdf"]).is_absolute() else ROOT / x["pdf"]
    toks = []
    with pdfplumber.open(p) as pdf:
        for page in pdf.pages:
            toks.append(" ".join(w["text"] for w in page.extract_words()))
    text = "\n".join(toks)
    # the race's block: from its "Race N" header to the next header
    hdr = [m for m in re.finditer(r"-\s*Race\s*(\d+)\b", text)]
    blk = ""
    for i, m in enumerate(hdr):
        if m.group(1) == x["race"]:
            blk = text[m.end(): hdr[i + 1].start() if i + 1 < len(hdr) else len(text)]
            break
    m = re.search(r"FinalTime:\s*(\d[\d:.]*\d)", blk)
    line = re.search(r"(?:FractionalTimes:.{0,80})?FinalTime:\s*\S+", blk)
    spots.append(dict(track=x["track"], date=x["date"], race=x["race"], yards=x["yards"], recovered=x["recovered"],
                      printed=m.group(1) if m else None, match=bool(m and m.group(1) == x["recovered"]),
                      printed_line=line.group(0)[:140] if line else "", xml_win_time=x["xml_win_time"], z=x["z"]))

for name, data in (("plausibility_races.csv", res), ("plausibility_groups.csv", gt), ("plausibility_spot_checks.csv", spots)):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)

rs = sorted(x["ratio"] for x in res if x["ratio"])
print("races", len(res), "basis live", sum(x["basis"] == "live" for x in res), "recovered-only", sum(x["basis"] == "recovered" for x in res))
print("ratio median", statistics.median(rs), "min", rs[0], "max", rs[-1])
print("flagged |z|>3:", sum(x["flag_3sd"] for x in res))
for x in res:
    if x["flag_3sd"]:
        print("  FLAG", x["track"], x["date"], "R" + x["race"], x["surface"], x["yards"], x["recovered"], "ratio", x["ratio"], "z", x["z"], "n", x["group_n"], x["basis"])
xm = [x for x in res if x["xml_win_time"]]
print("2023 XML cross-check:", len(xm), "races, match", sum(bool(x["xml_match"]) for x in xm),
      [(x["track"], x["date"], x["race"], x["recovered"], x["xml_win_time"]) for x in xm if not x["xml_match"]])
print("2023 races without an XML:", sum(1 for x in res if x["date"].startswith("2023") and not x["xml_win_time"]))
print("groups:", len(gt))
for g in gt:
    print("  ", g)
print("spot checks:", len(spots), "match", sum(s["match"] for s in spots))
for s in spots:
    print("  ", s)
