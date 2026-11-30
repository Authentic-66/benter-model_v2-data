"""Side check (Doug 2026-11-30), READ-ONLY on the live DB: PP cards stored before parser fix 87ee6fa.

Pre-fix cards = pp_entries_raw rows with no pp_text_reader (that column came in with the same-day reader
guard; DED 2026-10-15 is the first post-fix card). Every such PP file is re-read with the CURRENT parser
(standard reader, pdfplumber) and every stored parser field compared. To separate the 87ee6fa fix from the
reader change, the file is also read with the parser as it stood just before the fix (given as argv[1], a
folder holding brisnet_pp_parser.py at 87ee6fa^), same reader.
Then: which differing rows are in pp-reranker-1.0's training rows (load_dataset's own join, with the fold
file named in the model), and which reranker features differ.
  python live_pp_stale_check.py <dir of the pre-fix parser>
"""
import importlib.util
import re
import sqlite3
import sys
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
H = Path(__file__).resolve().parent; DPV1 = H.parent; ROOT = DPV1.parent
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
import brisnet_pp_parser as bp  # noqa: E402
import dpv1_pp_reranker_train as rr  # noqa: E402

sp = importlib.util.spec_from_file_location("bp_prefix", Path(sys.argv[1]) / "brisnet_pp_parser.py")
old = importlib.util.module_from_spec(sp); sys.modules["bp_prefix"] = old; sp.loader.exec_module(old)
R = H / "results" / "live_pp_stale"; R.mkdir(parents=True, exist_ok=True)
DB = ROOT / "scripts" / "racing_full.db"
c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
pp = pd.read_sql_query("SELECT * FROM pp_entries_raw WHERE pp_text_reader IS NULL ORDER BY id", c)
FEAT = list(bp.PP_FEATURE_COLUMNS)
COLS = ["program_num", "horse_name", "pp_trainer", "pp_jockey", "pp_sire", "pp_ml_text", "pp_surface", "pp_conditions"] + FEAT
n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
where = {x.name.lower(): x for x in ROOT.rglob("*.pdf") if "pps" in str(x.parent).lower()}


def rows(mod, path, track):
    out = {}
    o = mod.parse_pp_file(path, track)
    for r in o["races"]:
        for h in r["horses"]:
            d = {"program_num": str(h["program_num"]), "horse_name": h["horse_name"], "pp_trainer": h.get("trainer"),
                 "pp_jockey": h.get("jockey"), "pp_sire": h.get("sire"), "pp_ml_text": h.get("ml"),
                 "pp_surface": r.get("surface"), "pp_conditions": r.get("conditions")}
            d.update({k: h.get(k) for k in FEAT})
            out[(int(r["race_num"]), n(h["horse_name"]))] = d
    return out, o.get("error")


def same(a, b):
    a = None if a is None or (isinstance(a, float) and pd.isna(a)) else a
    b = None if b is None or (isinstance(b, float) and pd.isna(b)) else b
    if a is None or b is None:
        return a is None and b is None
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return str(a) == str(b)


diffs, card, gone, extra = [], [], [], []
for (pdf, track, date), g in pp.groupby(["source_pdf", "track", "race_date"], sort=False):
    p = where.get(pdf.lower())
    if p is None:
        card.append(dict(pdf=pdf, track=track, date=date, stored=len(g), note="PP FILE NOT FOUND")); continue
    new, err = rows(bp, p, track); pre, _ = rows(old, p, track)
    nd = 0; nx = 0; seen = set()
    for x in g.itertuples():
        k = (int(x.race_num), n(x.horse_name)); seen.add(k)
        if k not in new:
            gone.append((pdf, x.race_num, x.program_num, x.horse_name)); continue
        bad = [f for f in COLS if not same(getattr(x, f), new[k][f])]
        for f in bad:
            diffs.append(dict(ppid=x.id, pdf=pdf, track=track, date=date, race=x.race_num, pgm=x.program_num, horse=x.horse_name,
                              field=f, stored=getattr(x, f), current=new[k][f], prefix=pre.get(k, {}).get(f),
                              fix_changes_it=k in pre and not same(pre[k][f], new[k][f])))
        nd += bool(bad)
    ex = [k for k in new if k not in seen]; extra += [(pdf,) + k for k in ex]
    card.append(dict(pdf=pdf, track=track, date=date, stored=len(g), reread=len(new), differ=nd, not_in_reread=len(seen - set(new)),
                     new_in_reread=len(ex), note=err or ""))
    print(card[-1], flush=True)
card = pd.DataFrame(card); d = pd.DataFrame(diffs)
card.to_csv(R / "cards.csv", index=False); d.to_csv(R / "field_diffs.csv", index=False)
print("\ncards", len(card), "stored rows", int(card.stored.sum()), "| rows differing:", d.ppid.nunique(),
      "| of which the pre-fix parser (same reader) also differs from current on a differing field:", d[d.fix_changes_it].ppid.nunique())
print("stored rows not in re-read:", len(gone), gone[:10], "| re-read rows not stored:", len(extra), extra[:10])
print(d.groupby("track").ppid.nunique().to_string())
print(d.groupby("field").agg(rows=("ppid", "nunique"), fix=("fix_changes_it", "sum")).sort_values("rows", ascending=False).to_string())

ds = rr.load_dataset(str(DB), DPV1 / "dpv1_fold_predictions_20260831_corpus_only.csv")
print("\nreranker rows reproduced today:", len(ds), "races", ds.groupby(["track", "race_date", "race_num"]).ngroups, "(trained on 1,910 / 259)")
key = pp[["id", "track", "race_date", "race_num", "program_num"]].copy()
key["k"] = key.program_num.astype(str).str.strip().str.upper()
ds["k"] = ds.program_num.astype(str).str.strip().str.upper()
t = ds.merge(key[["id", "track", "race_date", "race_num", "k"]], on=["track", "race_date", "race_num", "k"], how="left")
print("training rows on pre-fix cards:", int(t.id.notna().sum()))
tr = d[d.ppid.isin(set(t.id.dropna().astype(int)))]
print("training rows with any differing field:", tr.ppid.nunique(), "races", tr.drop_duplicates(["track", "date", "race"]).shape[0])
use = ["pp_career_starts", "pp_days_off", "pp_races_in_60d", "pp_running_style", "pp_best_speed"]
u = tr[tr.field.isin(use)]
print("training rows whose RERANKER INPUTS differ:", u.ppid.nunique(), "races", u.drop_duplicates(["track", "date", "race"]).shape[0])
print(u.groupby("field").agg(rows=("ppid", "nunique"), fix=("fix_changes_it", "sum")).to_string())
u.to_csv(R / "reranker_training_input_diffs.csv", index=False)
print(u.head(40).to_string())
print("other differing fields in those training rows:\n", tr.groupby("field").ppid.nunique().sort_values(ascending=False).to_string())
