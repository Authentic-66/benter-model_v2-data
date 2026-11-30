"""Side check, part 3 (READ-ONLY): pp_best_speed vs the figure PRINTED in the PP's own Life box
("Life: 5 0-1-0 $5,907 63"), an independent value. pp_best_speed stored vs re-read (current parser), all pre-fix
cards, plus the post-fix DED cards as stored live."""
import logging, re, sqlite3, sys, warnings
from pathlib import Path
import pandas as pd, pdfplumber
logging.disable(50); warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
c = sqlite3.connect(f"file:{(ROOT/'scripts/racing_full.db').as_posix()}?mode=ro", uri=True)
pp = pd.read_sql_query("SELECT id, source_pdf, track, race_date, race_num, horse_name, pp_best_speed, pp_text_reader FROM pp_entries_raw", c)
d = pd.read_csv(H / "results/live_pp_stale/field_diffs.csv", low_memory=False)
d = d[d.field == "pp_best_speed"].set_index("ppid").current
pp["current"] = pd.to_numeric(pp.id.map(d)).where(pp.id.isin(d.index), pp.pp_best_speed)
where = {x.name.lower(): x for x in ROOT.rglob("*.pdf") if "pps" in str(x.parent).lower()}
n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
rx = re.compile(r"^(\S+)\s+(.+?)\s*(?:\([A-Z/]*\s*\d*\))?\s*(?:\$[\d,]+)?.*?Life:\s*(\d+)\s.*?\$[\d,]+\s+(\d{1,3})\b")
out = []
for pdf, g in pp.groupby("source_pdf"):
    life = {}
    with pdfplumber.open(where[pdf.lower()]) as f:
        for pg in f.pages:
            for l in (pg.extract_text() or "").split("\n"):
                if "Life:" not in l: continue
                m = re.search(r"Life:\s*(\d+)\s.*?\$[\d,]+\s+(\d{1,3})\b", l)
                if m: life[n(l.split("Life:")[0])] = int(m.group(2)); 
    for x in g.itertuples():
        k = n(x.horse_name)
        hit = [v for s, v in life.items() if re.match(r"^\d+[a-z]?" + re.escape(k), s)]
        out.append(dict(id=x.id, pdf=pdf, track=x.track, horse=x.horse_name, stored=x.pp_best_speed, current=x.current,
                        printed=hit[0] if len(set(hit)) == 1 else None, postfix=pd.notna(x.pp_text_reader)))
o = pd.DataFrame(out); o.to_csv(H / "results/live_pp_stale/best_speed_vs_printed.csv", index=False)
for nm, g in o.groupby("postfix"):
    q = g[g.printed.notna()]
    print("post-fix cards (stored)" if nm else "pre-fix cards", "rows", len(g), "printed figure found", len(q))
    print("   stored equals printed:", int((q.stored == q.printed).sum()), "| current parser equals printed:", int((q.current == q.printed).sum()),
          "| stored > printed (impossible if printed is the lifetime best):", int((q.stored > q.printed).sum()), "| current > printed:", int((q.current > q.printed).sum()))
    if not nm:
        z = q[(q.stored != q.current) & ~(q.stored.isna() & q.current.isna())]
        print("   where they differ:", len(z), "stored right", int((z.stored == z.printed).sum()), "current right", int((z.current == z.printed).sum()))
    print("   current >= 105:", int((q.current >= 105).sum()), "of which > printed", int(((q.current >= 105) & (q.current > q.printed)).sum()))
