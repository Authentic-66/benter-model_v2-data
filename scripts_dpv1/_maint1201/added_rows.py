"""Added rows and duplicates after the reload (read-only). Usage: added_rows.py <db>"""
import sqlite3, sys, json, glob
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
o = sqlite3.connect("file:../scripts/racing_full.db.pre-maint1201.bak?mode=ro", uri=True)
K = "select track,race_date,race_num,horse_norm from pp_entries_raw"
new, old = c.execute(K).fetchall(), o.execute(K).fetchall()
print("added", sorted(set(new) - set(old)), "gone", sorted(set(old) - set(new)))
print("duplicate (card,race,horse):", len(new) - len(set(new)), "| duplicate (card,race,program):", c.execute("select count(*) from (select 1 from pp_entries_raw group by track,race_date,race_num,program_num having count(*)>1)").fetchone()[0],
      "(backup", o.execute("select count(*) from (select 1 from pp_entries_raw group by track,race_date,race_num,program_num having count(*)>1)").fetchone()[0], ") | duplicate links:", c.execute("select count(*)-count(distinct entry_id) from pp_entries_raw where entry_id is not null").fetchone()[0])
for t, d, n, h in sorted(set(new) - set(old)):
    print(c.execute("select source_pdf,race_num,program_num,horse_name,pp_trainer,pp_jockey,pp_sire,pp_ml_text,pp_best_speed,pp_last_speed,match_status,match_method,entry_id from pp_entries_raw where track=? and race_date=? and race_num=? and horse_norm=?", (t, d, n, h)).fetchone())
    print("   corpus:", c.execute("""select e.id,x.code,rd.race_date,r.race_num,e.program_num,h.name,e.finish_pos from pp_entries_raw p join entries e on e.id=p.entry_id join races r on r.id=e.race_id join race_days rd on rd.id=r.race_day_id join tracks x on x.id=rd.track_id join horses h on h.id=e.horse_id where p.track=? and p.race_date=? and p.race_num=? and p.horse_norm=?""", (t, d, n, h)).fetchall())
    print("   race programs on card:", c.execute("select group_concat(program_num,' ') from pp_entries_raw where track=? and race_date=? and race_num=?", (t, d, n)).fetchone()[0])
