"""CANDIDATE PP-loader fixes (12/25/2026). NOT LIVE: load_pp_card.py is untouched. Same command line as
load_pp_card.py; refuses to write to the live DB.

  1  distance "1m70yds" (any clean "Nm##yds")        -> N*1760 + ## yards      (was blank)
  1b distance "1ˆ Mile" (U+02C6, the caret Brisnet's PDF really prints for 1/16) -> 1,870 yards (was 1,760)
     "1„ Mile" (U+201E, 1/8) -> 1,980 yards (was 1,760)
  2  race type "OClm" -> STARTEROPTIONALCLAIMING     (was ALLOWANCEOPTIONALCLAIMING); "OC" unchanged
Anything not matched exactly goes to the live function, so garbled text stays as it is today.

    python candidate_loader.py load <pp.pdf> --db <scratch db> [--only 1,1b,2]
"""
import re, sys
from pathlib import Path
D = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(D), str(D.parent / "scripts")]
import load_pp_card as L  # noqa: E402

LIVE_DIST, LIVE_TYPE = L.parse_distance, L.parse_race_type
ON = {"1", "1b", "2"}
YDS = re.compile(r"(?<!\S)(\d)m(\d{2})yds(?!\S)")
GLYPH = {"\u02c6": 0.0625, "\u201e": 0.125}
MILE_GLYPH = re.compile(r"(?<!\S)(\d)([\u02c6\u201e]) Miles?(?!\S)")


def parse_distance(c):
    if c and "1" in ON:
        m = YDS.search(c)
        if m:
            y = int(m[1]) * 1760 + int(m[2])
            return y / 220, y
    if c and "1b" in ON:
        m = MILE_GLYPH.search(c)
        if m:
            f = (int(m[1]) + GLYPH[m[2]]) * 8.0
            return f, int(round(f * 220))
    return LIVE_DIST(c)


def parse_race_type(c):
    if c and "2" in ON and c.split():
        head = c.split()[0].lstrip(L._HEAD_ARTIFACTS).upper()
        if head.startswith("TM"):
            head = head[2:].lstrip(L._HEAD_ARTIFACTS)
        if head == "OCLM":
            return "STARTEROPTIONALCLAIMING"
    return LIVE_TYPE(c)


L.parse_distance, L.parse_race_type = parse_distance, parse_race_type

if __name__ == "__main__":
    if "--only" in sys.argv:
        i = sys.argv.index("--only"); ON.clear(); ON.update(sys.argv[i + 1].split(",")); del sys.argv[i:i + 2]
    db = sys.argv[sys.argv.index("--db") + 1] if "--db" in sys.argv else None
    if sys.argv[1:2] != ["inspect"] and (not db or Path(db).resolve() == L.DEFAULT_DB.resolve()):
        raise SystemExit("REFUSED: the candidate loader needs --db <scratch copy>, never the live DB")
    raise SystemExit(L._cli())
