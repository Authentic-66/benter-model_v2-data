"""Read all 88 stored PP cards from the PDFs with the LIVE loader (load_pp_card.build_card, switch on). One JSON per card
in <out dir> (resumable). No DB write. Usage: read_cards.py <out dir>"""
import json, sys, logging, warnings, sqlite3
from pathlib import Path
logging.disable(50); warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent),str(H.parents[1]/"scripts")]
import brisnet_pp_parser as bp
import load_pp_card as lp
assert bp.pp_speed_fix_on() and bp.pp_reader()=="pdfplumber"
_t=bp.extract_text; memo={}
def once(p,*a):          # build_card asks for the same text twice; read it once
    k=str(p)
    if k not in memo: memo.clear(); memo[k]=_t(p,*a)
    return memo[k]
bp.extract_text=lp.extract_text=once
CACHE=Path("D:/Benter Model_v2 Data/scratch_wide/speed_fix_cache")
import pickle
O=Path(sys.argv[1]); O.mkdir(parents=True,exist_ok=True)
for f in sorted((H.parent/"candidate_speed_fix/results/cards").glob("*.json")):
    o=O/f.name
    if o.exists(): continue
    d=json.loads(f.read_text(encoding="utf-8"))
    ca=pickle.load(open(CACHE/(f.stem+".pkl"),"rb")); bp.extract_text=lp.extract_text=lambda q,*a: ca[("t",str(Path(q)))]; bp.extract_header_boxes=lambda q,*a: ca[("b",str(Path(q)))]; bp.read_spd_cells=lambda q,*a: ca[("c",str(Path(q)))]
    try: c=lp.build_card(d["path"],d["track"])
    except SystemExit as e: print("FAILED",f.name,e,flush=True); sys.exit(1)
    assert (c["track"],c["race_date"])==(d["track"],d["date"]),f.name
    c["spd_stats"]=dict(bp.spd_stats)
    o.write_text(json.dumps(c,default=str),encoding="utf-8"); print(f.name,c["n_horses"],c["spd_stats"],flush=True)
print("DONE",len(list(O.glob("*.json"))))
