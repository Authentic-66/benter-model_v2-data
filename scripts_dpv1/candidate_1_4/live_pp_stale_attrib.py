"""Side check, part 2 (READ-ONLY): (i) control, the same field comparison on post-fix DED cards (should be ~0);
(ii) attribution on every pre-fix card: how many stored rows the pre-fix parser (87ee6fa^) reproduces with
pdfplumber and with pdftotext, against the current parser (pdfplumber).   argv[1] = pre-fix parser dir"""
import importlib.util, os, re, sqlite3, sys, warnings
from pathlib import Path
import pandas as pd
warnings.filterwarnings("ignore")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H.parent)); sys.path.insert(0, str(ROOT / "scripts")); sys.stdout.reconfigure(encoding="utf-8")
import brisnet_pp_parser as bp
sp = importlib.util.spec_from_file_location("bp_prefix", Path(sys.argv[1]) / "brisnet_pp_parser.py")
old = importlib.util.module_from_spec(sp); sys.modules["bp_prefix"] = old; sp.loader.exec_module(old)
c = sqlite3.connect(f"file:{(ROOT/'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
pp = pd.read_sql_query("SELECT * FROM pp_entries_raw ORDER BY id", c)
FEAT = list(bp.PP_FEATURE_COLUMNS)
RR = ["pp_career_starts", "pp_days_off", "pp_races_in_60d", "pp_running_style", "pp_best_speed"]
n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
where = {x.name.lower(): x for x in ROOT.rglob("*.pdf") if "pps" in str(x.parent).lower()}
def rows(mod, p, t, reader):
    os.environ["BENTER_PP_READER"] = reader
    o = mod.parse_pp_file(p, t)
    return {(int(r["race_num"]), n(h["horse_name"])): h for r in o["races"] for h in r["horses"]}
def same(a, b):
    a = None if a is None or (isinstance(a, float) and pd.isna(a)) else a
    b = None if b is None or (isinstance(b, float) and pd.isna(b)) else b
    if a is None or b is None: return a is None and b is None
    try: return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError): return str(a) == str(b)
def count(g, new, cols):
    return sum(any(not same(getattr(x, f), new.get((int(x.race_num), n(x.horse_name)), {}).get(f)) for f in cols) for x in g.itertuples())
print("CONTROL post-fix cards (current parser vs stored):")
for pdf in ["ded1015y.pdf", "ded1017y.pdf", "ded1104y.pdf", "ded1118y.pdf", "ded1128y.pdf"]:
    g = pp[pp.source_pdf == pdf]
    new = rows(bp, where[pdf], "DED", "pdfplumber")
    bad = {f: sum(not same(getattr(x, f), new.get((int(x.race_num), n(x.horse_name)), {}).get(f)) for x in g.itertuples()) for f in FEAT}
    print("  ", pdf, len(g), "rows; differing on any feature:", count(g, new, FEAT), {k: v for k, v in bad.items() if v})
out = []
for (pdf, t, d), g in pp[pp.pp_text_reader.isna()].groupby(["source_pdf", "track", "race_date"], sort=False):
    p = where[pdf.lower()]; r = dict(pdf=pdf, track=t, date=d, rows=len(g))
    for tag, mod, rd in (("cur_plumber", bp, "pdfplumber"), ("prefix_plumber", old, "pdfplumber"), ("prefix_pdftotext", old, "pdftotext")):
        try:
            new = rows(mod, p, t, rd)
            r[tag] = count(g, new, FEAT); r[tag + "_rr"] = count(g, new, RR)
        except Exception as e:
            r[tag] = f"ERR {str(e)[:40]}"
    out.append(r); print(r, flush=True)
o = pd.DataFrame(out); o.to_csv(H / "results/live_pp_stale/attribution.csv", index=False)
print(o.drop(columns=["pdf", "date"]).groupby("track").sum().to_string()); print(o.select_dtypes("number").sum().to_string())
