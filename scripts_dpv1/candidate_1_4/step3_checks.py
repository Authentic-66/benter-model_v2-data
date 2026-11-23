"""1.4 step 3: data checks on the scratch DB (read-only).

  python -I step3_checks.py <scratch.db> <out dir> [--meet-json flagged.json]

A. Per track (feeder tracks, with the 8 live tracks as reference), TB races 2022+:
   field size vs entries, final time / distance / surface / condition present,
   final odds and finish position present, winner's win payout, exotic rows.
B. Horse identity (horses are matched by normalized name only):
   * same horse id in two races on the same day (impossible for one horse);
   * chain check: an entry's chart "last raced" (e.g. 26Mar22 8RP) names a race
     that is in the DB, but the horse id has no entry in it -> name mismatch
     or two horses merged / split;
   * pedigree (sire/dam) conflicts are not checkable: charts carry no pedigree.
C. Link check: every DED TB starter 2022+ whose chart "last raced" track had no
   data before the feeders (not one of the 8 live tracks). Is that race now in
   the DB with this horse id in it? By year; top-10 feeder tracks and all.
D. With --meet-json (missing_last_race_tally.py --json output, current meet):
   the no-data-track starters, re-checked against the scratch DB.
"""
import json, re, sqlite3, sys
from collections import Counter
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import equibase_pdf_parser as ep  # noqa: E402  (normalize_name only)

db, out = sys.argv[1], Path(sys.argv[2])
meet_json = sys.argv[sys.argv.index("--meet-json") + 1] if "--meet-json" in sys.argv else None
out.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 200)
FEED = "RP PRM LS OP CBY HOU ARP CD GIL IND".split()
LIVE = "CT DED ELP EVD FG GP LAD MNR".split()
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
q = lambda s: pd.read_sql_query(s, c)

races = q("""SELECT r.id race_id, t.code trk, rd.race_date date, r.race_num rn, r.breed, r.field_size,
             r.final_time, r.distance_yards, r.surface, r.track_condition
             FROM races r JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id""")
ents = q("""SELECT e.id entry_id, e.race_id, e.horse_id, e.program_num, e.finish_pos, e.official_finish_pos,
            e.finish_status, e.final_odds, e.win_payout, e.last_raced_raw, h.normalized_name nname, h.name hname
            FROM entries e JOIN horses h ON h.id=e.horse_id""")
exo = q("SELECT race_id, COUNT(*) n_exotic FROM exotic_payouts GROUP BY race_id")
ents = ents.merge(races[["race_id", "trk", "date", "rn"]], on="race_id")

# ---------------------------------------------------------------- A
tb = races[(races.breed == "Thoroughbred") & (races.date >= "2022-01-01")].copy()
ne = ents.groupby("race_id").size().rename("n_ent")
tb = tb.join(ne, on="race_id").join(exo.set_index("race_id"), on="race_id").fillna({"n_ent": 0, "n_exotic": 0})
# win payout on ANY entry: finish_pos is the order across the line, so a DQ puts the
# win payout on a horse with finish_pos 2 (PRM 2022-05-13 R4)
wins = ents.groupby("race_id").win_payout.max().rename("win_pay")
paid_not_first = ents[ents.win_payout.notna() & (ents.finish_pos != 1)].race_id.unique()
tb = tb.join(wins, on="race_id")
tb["win_paid_not_first"] = tb.race_id.isin(paid_not_first)
eg = ents[ents.race_id.isin(tb.race_id)].groupby("trk").agg(
    entries=("entry_id", "size"), odds_missing=("final_odds", lambda s: int(s.isna().sum())),
    finish_missing=("finish_pos", lambda s: int(s.isna().sum())))
a = tb.groupby("trk").agg(
    races=("race_id", "size"), no_entries=("n_ent", lambda s: int((s == 0).sum())),
    fieldsize_ne_entries=("race_id", lambda ix: int((tb.loc[ix.index, "field_size"] != tb.loc[ix.index, "n_ent"]).sum())),
    no_time=("final_time", lambda s: int(s.isna().sum())), no_dist=("distance_yards", lambda s: int(s.isna().sum())),
    no_surface=("surface", lambda s: int(s.isna().sum())), no_cond=("track_condition", lambda s: int(s.isna().sum())),
    no_win_pay=("win_pay", lambda s: int(s.isna().sum())),
    win_paid_not_first=("win_paid_not_first", "sum"), no_exotics=("n_exotic", lambda s: int((s == 0).sum())))
a = a.join(eg)
a["group"] = ["feeder" if t in FEED else "live" for t in a.index]
a = a.sort_values(["group", "races"], ascending=[True, False])
print("A. TB races 2022+ (feeder = new; live = reference)\n", a.to_string())
a.to_csv(out / "step3_A_track_checks.csv")
fs = tb[(tb.trk.isin(FEED)) & (tb.field_size != tb.n_ent)][["trk", "date", "rn", "field_size", "n_ent"]]
fs.to_csv(out / "step3_A_fieldsize_mismatch.csv", index=False)
print("\nfeeder field_size != entries, sample:\n", fs.head(15).to_string(index=False))

# ---------------------------------------------------------------- B
fe = ents[ents.trk.isin(FEED)]
sameday = ents.groupby(["horse_id", "date"]).filter(lambda g: len(g) > 1) if False else None
dup = ents.groupby(["horse_id", "date"]).size()
dup = dup[dup > 1].reset_index()[["horse_id", "date"]]
dd = ents.merge(dup, on=["horse_id", "date"])[["hname", "date", "trk", "rn", "program_num"]].sort_values(["hname", "date"])
dd["feeder_involved"] = dd.groupby(["hname", "date"]).trk.transform(lambda s: s.isin(FEED).any())
print(f"\nB1. same horse id twice on one day: {len(dup)} horse-days "
      f"({int(dd.groupby(['hname','date']).feeder_involved.first().sum())} involve a feeder track)")
print(dd.head(30).to_string(index=False))
dd.to_csv(out / "step3_B1_same_day.csv", index=False)

LR = re.compile(r"^(\d{1,2})([A-Z][a-z]{2})(\d{2})(\d{1,2})([A-Z]+)")
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def lr(s):
    m = LR.match((s or "").strip())
    if not m or m.group(2) not in MON:
        return None, None, None
    return f"20{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}", int(m.group(4)), m.group(5)


p = ents.last_raced_raw.map(lr)
ents["lr_date"], ents["lr_rn"], ents["lr_trk"] = [x[0] for x in p], [x[1] for x in p], [x[2] for x in p]
rkey = races.set_index(["trk", "date", "rn"]).race_id
ents["lr_race_id"] = [rkey.get((t, d, n)) for t, d, n in zip(ents.lr_trk, ents.lr_date, ents.lr_rn)]
inrace = set(zip(ents.race_id, ents.horse_id))
ents["lr_horse_in_it"] = [(r, h) in inrace if pd.notna(r) else None for r, h in zip(ents.lr_race_id, ents.horse_id)]
byrace_names = ents.groupby("race_id").nname.apply(set)
chk = ents[ents.lr_race_id.notna() & (ents.date >= "2022-01-01")].copy()
chk["lr_race_id"] = chk.lr_race_id.astype(int)
chk["feeder_involved"] = chk.trk.isin(FEED) | chk.lr_trk.isin(FEED)
bad = chk[chk.lr_horse_in_it == False].copy()  # noqa: E712
bad["names_in_lr_race"] = bad.lr_race_id.map(lambda r: sorted(byrace_names.get(r, set())))
bad["close_name"] = [next((n for n in names if n.replace(" ", "") == x.replace(" ", "")
                           or n.split("(")[0].strip() == x.split("(")[0].strip()), None)
                     for x, names in zip(bad.nname, bad.names_in_lr_race)]
bad["lr_race_entries"] = bad.lr_race_id.map(ents.groupby("race_id").size()).fillna(0).astype(int)
print(f"\nB2. chain check, entries 2022+ whose 'last raced' race is in the DB: {len(chk):,}; "
      f"horse id not in that race: {len(bad):,} ({len(bad)/max(len(chk),1):.2%})")
for g, sub in (("feeder involved", bad[bad.feeder_involved]), ("live only", bad[~bad.feeder_involved])):
    n = int(chk.feeder_involved.sum()) if g == "feeder involved" else int((~chk.feeder_involved).sum())
    print(f"   {g}: {len(sub):,} of {n:,} ({len(sub)/max(n,1):.2%}); last race loaded with 0 entries: "
          f"{int((sub.lr_race_entries == 0).sum())}; near-identical name in that race: {int(sub.close_name.notna().sum())}")
bad[["hname", "trk", "date", "rn", "last_raced_raw", "lr_race_entries", "close_name", "feeder_involved"]].to_csv(
    out / "step3_B2_chain_breaks.csv", index=False)
print("   breaks where the last race HAS entries (identity candidates):")
print(bad[bad.lr_race_entries > 0][["hname", "trk", "date", "rn", "last_raced_raw", "feeder_involved"]].to_string(index=False))

# ---------------------------------------------------------------- C
ded = ents[(ents.trk == "DED") & (ents.date >= "2022-01-01")].merge(
    races[["race_id", "breed"]], on="race_id")
ded = ded[(ded.breed == "Thoroughbred") & ded.lr_trk.notna() & ~ded.lr_trk.isin(LIVE)].copy()
ded["year"] = ded.date.str[:4]
ded["lr_in_window"] = ded.lr_date >= "2022-01-01"
ded["top10"] = ded.lr_trk.isin(FEED)
ded["status"] = [
    "linked" if h is True else
    ("race in DB, horse id not in it" if h is False else
     ("day in DB, race missing" if (t, d) in set(zip(races.trk, races.date)) else
      ("track not loaded" if t not in FEED else ("last race before 2022" if d < "2022-01-01" else "chart missing"))))
    for h, t, d in zip(ded.lr_horse_in_it, ded.lr_trk, ded.lr_date)]
ded[["hname", "date", "rn", "program_num", "last_raced_raw", "lr_trk", "lr_date", "top10", "status"]].to_csv(
    out / "step3_C_ded_shipper_links.csv", index=False)
rows = []
for scope, sub in (("all no-data tracks", ded), ("top-10 feeders", ded[ded.top10]),
                   ("top-10, last race 2022+", ded[ded.top10 & ded.lr_in_window])):
    for y in ["2022", "2023", "2024", "2025", "2026", "2023+", "all"]:
        s = sub if y == "all" else (sub[sub.year >= "2023"] if y == "2023+" else sub[sub.year == y])
        st = Counter(s.status)
        rows.append(dict(scope=scope, ded_year=y, starters=len(s), linked=st["linked"],
                         link_rate=round(st["linked"] / max(len(s), 1), 4),
                         **{k: st[k] for k in ("race in DB, horse id not in it", "day in DB, race missing",
                                               "chart missing", "last race before 2022", "track not loaded")}))
cdf = pd.DataFrame(rows)
cdf.to_csv(out / "step3_C_link_rates.csv", index=False)
print("\nC. DED TB starters 2022+ whose last race was at a no-data track\n", cdf.to_string(index=False))
print("\nnot linked, top-10, by track and reason:\n",
      ded[ded.top10 & (ded.status != "linked")].groupby(["lr_trk", "status"]).size().unstack(fill_value=0).to_string())

# ---------------------------------------------------------------- D
if meet_json:
    st = json.load(open(meet_json, encoding="utf-8"))
    nd = [r for r in st if r.get("group") == "no-data tracks"]
    keys = set(zip(ents.nname, ents.date))
    for r in nd:
        r["in_scratch"] = (ep.normalize_name(r["horse"]), r["last_date"]) in keys
        r["top10"] = r["last_trk"] in FEED
    d = pd.DataFrame(nd)
    print(f"\nD. current meet, no-data-track starters (scored cards): {len(d)}; last race now in scratch DB: "
          f"{int(d.in_scratch.sum())}; of the {int(d.top10.sum())} from top-10 tracks: {int(d[d.top10].in_scratch.sum())}")
    print(d.groupby("last_trk").agg(n=("horse", "size"), in_scratch=("in_scratch", "sum")).sort_values("n", ascending=False).to_string())
    d.to_csv(out / "step3_D_meet_no_data.csv", index=False)
