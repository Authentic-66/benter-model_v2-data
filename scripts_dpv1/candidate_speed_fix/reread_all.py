"""Re-read every stored PP card (live DB read-only) three ways: live parser, candidate switch off, candidate switch on.
One JSON per card in results/cards (resumable). Also the PP's own Life-box best, read by position (not by the parser)."""
import json
import logging
import os
import pickle
import re
import sqlite3
import sys
import warnings
from pathlib import Path

import pdfplumber

logging.disable(50); warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H))
import pp_speed_fix as fx  # noqa: E402

bp = fx.bp
OUT = H / "results" / "cards"; OUT.mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(f"file:{(ROOT / 'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
cards = c.execute("SELECT source_pdf, track, race_date, COUNT(*) FROM pp_entries_raw GROUP BY 1,2,3 ORDER BY 2,3").fetchall()
where = {x.name.lower(): x for x in ROOT.rglob("*.pdf") if "pps" in str(x.parent).lower()}
if len(sys.argv) > 1:       # shard i/n
    i, m_ = map(int, sys.argv[1].split("/")); cards = cards[i::m_]
cache = {}


def memo(f, tag):      # page text, boxes and SPD cells of one card are read once (and kept in CACHE for reruns)
    def g(p, *a):
        k = (tag, str(p))
        if k not in cache:
            cache[k] = f(p, *a)
        return cache[k]
    return g


bp.extract_header_boxes = memo(bp.extract_header_boxes, "b")
bp.extract_text = memo(bp.extract_text, "t")
fx.read_cells = memo(fx.read_cells, "c")
CACHE = Path(os.environ.get("SPEED_FIX_CACHE", H / "results" / "cache")); CACHE.mkdir(parents=True, exist_ok=True)
life_rx = re.compile(r"Life:\s*(\d+)\s+(\d+)\s*-\s*(\d+)\s*-\s*(\d+)\s+\$[\d,]+(?:\s+(\d{1,3}))?(?!\S)")
js = lambda o: json.dumps(o, default=str)
for pdf, track, date, n in cards:
    o = OUT / f"{track}_{date}_{pdf}.json"
    if o.exists():
        continue
    p = where.get(pdf.lower())
    if p is None:
        print("NO FILE", pdf, flush=True); continue
    cache.clear(); fx.stats.clear()
    pk = CACHE / (o.stem + ".pkl")
    if pk.exists():
        cache.update(pickle.load(open(pk, "rb")))
    live = bp.parse_pp_file(p, track)
    os.environ["BENTER_PP_SPEED_FIX"] = "off"; off = fx.parse_pp_file(p, track)
    os.environ["BENTER_PP_SPEED_FIX"] = "on"; on = fx.parse_pp_file(p, track)
    if "life" not in cache:
        life = []
        with pdfplumber.open(p) as f:
            for pg in f.pages:
                ws = pg.extract_words()
                for l in (w for w in ws if w["text"].startswith("Life:")):
                    row = sorted((w for w in ws if abs(w["top"] - l["top"]) < 3), key=lambda w: w["x0"])
                    left = " ".join(w["text"] for w in row if w["x1"] < l["x0"] - 150)
                    right = " ".join(w["text"] for w in row if w["x0"] >= l["x0"] - 1)
                    m = life_rx.search(right)
                    life.append(dict(page=pg.page_number, left=left, right=right,
                                     starts=int(m.group(1)) if m else None,
                                     best=int(m.group(5)) if m and m.group(5) else None))
            cache["life"] = life
        pickle.dump(cache, open(pk, "wb"))
    life = cache["life"]
    same = js(off) == js(live)
    o.write_text(js(dict(pdf=pdf, track=track, date=date, path=str(p), stored=n, off_equals_live=same,
                         stats=dict(fx.stats), live=live, on=on, life=life)), encoding="utf-8")
    print(pdf, n, "off==live", same, fx.stats, flush=True)
