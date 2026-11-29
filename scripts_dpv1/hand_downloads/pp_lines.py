"""Read-only: every dated running line (track, date, race) per horse in every DED PP file.
Same capture as tracking/chart_archive/build/lastrace.py. Output JSON: list of
{card, race, pgm, horse, lines: [[track, date], ...] newest first}.
    python scripts_dpv1/hand_downloads/pp_lines.py <out.json>
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts_dpv1")); sys.path.insert(0, str(ROOT / "scripts"))
import brisnet_pp_parser as bp
CAP = []
_o = bp.last_finish_and_margin
def _cap(b, p=None):
    CAP.append(b); return _o(b, p)
bp.last_finish_and_margin = _cap
out = []
for f in sorted((ROOT / "Delta Downs/ded-pps-files").glob("ded*y.pdf")):
    CAP.clear()
    parsed = bp.parse_pp_file(str(f))
    for race in parsed["races"]:
        for h in race.get("horses", []):
            pgm = str(h.get("program_num") or h.get("pgm")); name = h.get("horse_name") or h.get("name")
            blk = next((b for b in CAP if b and re.match(r"^\s*" + re.escape(pgm) + r"\s+" + re.escape(name) + r"(?![A-Za-z])", b[0])), None)
            lines = []
            if blk:
                for l in blk:
                    d = bp._pp_line_date(l)
                    if not d: continue
                    m = re.match(r"^\s*\d{1,2}[A-Za-z]{3}\d{2}([A-Za-z]+)", l)
                    if m: lines.append([m.group(1).upper(), d.isoformat(), l.strip()[:60]])
            lines.sort(key=lambda x: x[1], reverse=True)
            out.append(dict(card=f.name, race_date=parsed.get("race_date"), race=race.get("race_num"), pgm=pgm, horse=name,
                            block=bool(blk), lines=lines))
    print(f.name, len(out), flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=0)
print("horses", len(out), "with block", sum(o["block"] for o in out))
