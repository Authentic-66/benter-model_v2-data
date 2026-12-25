"""CANDIDATE display-only shipper warning (12/25/2026). card_picks.py untouched. Replays saved record snapshots
through the live print code with and without the proposal:
  3  horse whose newest PP race is at a track outside the live DB, not flagged SHIPPER today -> SHIPPER line
  4  first-time starter flagged SHIPPER -> "FIRST-TIME STARTER" line instead (the flag itself stays in the log)
Checks: with the new lines taken out, the page is identical; probabilities and logged rows are not touched.
    python warning_demo.py <pp_lines.json> 2026-12-22 2026-12-18 2026-12-17
"""
import contextlib, difflib, glob, io, json, sys
from datetime import date
from pathlib import Path
D = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(D), str(D.parent / "scripts")]
import card_picks as cp, card_snapshot as cs  # noqa: E402
LIVE8 = {"CT", "DED", "ELP", "EVD", "FG", "GP", "LAD", "MNR"}
norm = lambda s: str(s).strip().upper()
pp = {(h["race_date"], h["race"], norm(h["pgm"])): h["lines"] for h in json.load(open(sys.argv[1], encoding="utf-8"))}
FLAG = "        ⚠ SHIPPER — check PP directly, model may be blind to prior form"
OLDFTS = "        ⚠ INPUT — first-time starter (no PP race lines): the shipper flag is wrong"


def page(r):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        cp.print_race(r)
    return b.getvalue().splitlines()


def new_page(lines, r, d, frame):
    """The proposal, applied to the printed page: insert / swap warning lines under each horse's row."""
    shipped = {norm(p): bool(s) for p, s in zip(r["table"]["pgm"], r["table"]["_shipper"])}
    dbd = {norm(p): v for p, v in zip(frame["program_num"], frame["days_since_last_race"])}
    order = [norm(p) for p in r["table"].sort_values("P(ITM)", ascending=False)["pgm"]]
    out, cur = [], None
    names = {norm(p): n for p, n in zip(r["table"]["pgm"], r["table"]["horse"])}
    for l in lines:
        t = l.split()
        if len(t) > 2 and t[0].isdigit() and norm(t[1]) in names and names[norm(t[1])] in l:
            cur = norm(t[1]); out.append(l)
            ln = pp.get((d, r["race_num"], cur)) or []
            if ln and ln[0][0] not in LIVE8 and not shipped[cur]:
                pend = f"        ⚠ SHIPPER — last race {date.fromisoformat(ln[0][1]):%d%b%y} at {ln[0][0]} (track not in the DB); the DB's last race is {float(dbd[cur]):.0f} days back. Check PP directly"
                out.append(("PEND", pend))
            continue
        if cur and l == FLAG and not (pp.get((d, r["race_num"], cur)) or []):
            out.append("        ⚠ FIRST-TIME STARTER — no past races; check works and breeding"); continue
        if l == OLDFTS: continue
        out.append(l)
    # a pending line goes after the driver lines of its horse
    fin, hold = [], None
    for l in out:
        if isinstance(l, tuple): hold = l[1]; continue
        if hold and not l.startswith("        ↑") and not l.startswith("        ↓"):
            fin.append(hold); hold = None
        fin.append(l)
    return fin + ([hold] if hold else [])


for d in sys.argv[2:]:
    s = cs.load_snapshot(sorted(glob.glob(str(D / f"logs/card_snapshots/DED_{d}_*.gz")))[-1])
    res, _ = cs.rescore(s); n3 = n4 = 0
    for r, rs in zip(res, s["races"]):
        f = cs.frame_from_json(rs["frame_pre_bridge"])
        r["input_warnings"] = cp.input_warnings(f, [str(p) for p in f["program_num"]], rs["shipper"], str(D.parent / "scripts/racing_full.db"), "DED", d, rs["race_num"])
        a = page(r); b = new_page(a, r, d, f)
        diff = [x for x in difflib.ndiff(a, b) if x[0] in "+-"]
        w = lambda L: [x for x in L if "⚠ SHIPPER" not in x and "FIRST-TIME STARTER" not in x and x != OLDFTS]
        assert w(a) == w(b), "something other than the warning lines changed"
        n3 += sum("track not in the DB" in x for x in diff if x[0] == "+"); n4 += sum("FIRST-TIME STARTER" in x for x in diff if x[0] == "+")
        for x in diff: print(d, f"R{r['race_num']}", x)
    print(d, f"new shipper lines {n3}, first-time starter lines {n4}; everything else on the page identical\n")
