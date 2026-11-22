"""Feeder scoping 2c (read-only on the live side): quality of a throwaway parse of sample charts.

The sample PDFs were copied into <scratch>/pdfs/<TRK>/ and loaded with the existing loader:
  python scripts/db_loader.py pipeline --db <scratch>/parse_check.db --schema scripts/db_schema.sql
         --pdf-dir <scratch>/pdfs --cache <scratch>/cache
Usage: python -I parse_check.py <scratch dir>
"""
import json, re, sqlite3, sys
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
S = Path(sys.argv[1])
c = sqlite3.connect(f"file:{S / 'parse_check.db'}?mode=ro", uri=True)
pf = pd.read_sql_query("SELECT source_pdf, races_found, races_loaded, success, error_message, warnings_json FROM parsed_files", c)
pf["folder"] = pf.source_pdf.map(lambda p: Path(p).parent.name)
LR = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})(\d{1,2})([A-Z]+)")
r = pd.read_sql_query("""SELECT t.code, rd.source_pdf, r.id race_id, r.breed, r.surface, r.distance_yards, r.final_time,
    r.fractional_times, r.field_size, r.race_type, r.purse, r.track_condition,
    (SELECT count(*) FROM entries e WHERE e.race_id=r.id) n_ent
    FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id""", c)
r["folder"] = r.source_pdf.map(lambda p: Path(p).parent.name)
e = pd.read_sql_query("""SELECT e.race_id, e.finish_pos, e.official_finish_pos, e.final_odds, e.last_raced_raw, e.jockey_id,
    e.trainer_id, e.weight_lbs, e.pace_calls_json, e.win_payout, e.place_payout, e.show_payout, e.beaten_lengths, e.non_betting
    FROM entries e""", c)
e = e.merge(r[["race_id", "folder", "breed"]], on="race_id")
rows = []
for fol, g in pf.groupby("folder"):
    rr = r[r.folder == fol]; tb = rr[rr.breed == "Thoroughbred"]
    ee = e[(e.folder == fol) & (e.breed == "Thoroughbred")]
    w = [x for s in g.warnings_json.dropna() for x in json.loads(s)]
    won = ee[ee.finish_pos == 1]
    rows.append(dict(
        track=fol, pdfs=len(g), ok=int((g.success == 1).sum()), skipped=int((g.success == 0).sum()),
        races_found=int(g.races_found.sum()), races_loaded=int(g.races_loaded.sum()),
        codes=" ".join(sorted(rr.code.unique())),
        TB=len(tb), QH=int((rr.breed == "Quarter Horse").sum()) + int((rr.breed == "QuarterHorse").sum()),
        other_breed=" ".join(f"{k}:{v}" for k, v in rr.breed.fillna("NULL").value_counts().items() if k not in ("Thoroughbred", "Quarter Horse", "QuarterHorse")),
        tb_entries=len(ee),
        entries_eq_field=round(float((tb.n_ent == tb.field_size).mean()), 3) if len(tb) else None,
        no_dist=int(tb.distance_yards.isna().sum()), no_surface=int(tb.surface.isna().sum()),
        no_final_time=int(tb.final_time.isna().sum()), no_fractions=int((tb.fractional_times.fillna("[]") == "[]").sum()),
        no_purse=int(tb.purse.isna().sum()), no_cond=int(tb.track_condition.isna().sum()),
        surfaces=" ".join(f"{k}:{v}" for k, v in tb.surface.value_counts().items()),
        no_finish=round(float(ee.finish_pos.isna().mean()), 4), no_odds=round(float(ee.final_odds.isna().mean()), 4),
        lr_parsed=round(float(ee.last_raced_raw.fillna("").map(lambda s: bool(LR.match(s.strip())) or s.strip().startswith("---")).mean()), 4),
        no_jockey=round(float(ee.jockey_id.isna().mean()), 4), no_trainer=round(float(ee.trainer_id.isna().mean()), 4),
        no_weight=round(float(ee.weight_lbs.isna().mean()), 4), no_pace=round(float(ee.pace_calls_json.isna().mean()), 4),
        no_beaten=round(float(ee[ee.finish_pos > 1].beaten_lengths.isna().mean()), 4),
        races_without_win_pay=int((ee.groupby("race_id").win_payout.apply(lambda s: s.notna().any()) == False).sum()),
        warnings=len(w),
        top_warn="; ".join(f"{k[:60]} x{v}" for k, v in pd.Series([re.sub(r"\d+", "#", str(x)) for x in w]).value_counts().head(3).items()) if w else "",
        errors="; ".join(g.error_message.dropna().astype(str).unique())[:200]))
df = pd.DataFrame(rows)
df.to_csv(S / "parse_check.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 120)
print(df.drop(columns=["top_warn", "errors"]).to_string())
print(df[["track", "top_warn", "errors"]].to_string())
