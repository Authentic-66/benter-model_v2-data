"""Live parser (after the edit), switch off and on, against the 11/30 scratch outputs on all 88 cards (cached page text)."""
import json, os, pickle, sys, logging, warnings
from pathlib import Path
logging.disable(50); warnings.filterwarnings("ignore")
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent),str(H.parents[1]/"scripts")]
import brisnet_pp_parser as bp
js=lambda o: json.dumps(o,default=str)
C=Path("D:/Benter Model_v2 Data/scratch_wide/speed_fix_cache"); n=bad=0; st={}
for f in sorted((H.parent/"candidate_speed_fix/results/cards").glob("*.json")):
    d=json.loads(f.read_text(encoding="utf-8")); cache=pickle.load(open(C/(f.stem+".pkl"),"rb")); p=d["path"]
    bp.extract_text=lambda q,*a: cache[("t",str(q))]; bp.extract_header_boxes=lambda q,*a: cache[("b",str(q))]; bp.read_spd_cells=lambda q,*a: cache[("c",str(q))]
    r={}
    for sw in ("off","on"):
        os.environ["BENTER_PP_SPEED_FIX"]=sw; r[sw]=js(bp.parse_pp_file(Path(p),d["track"]))
        if sw=="on":
            for k,v in bp.spd_stats.items(): st[k]=st.get(k,0)+v
    ok=r["off"]==js(d["live"]) and r["on"]==js(d["on"]); n+=1; bad+=not ok
    if not ok: print("DIFF",f.name,r["off"]==js(d["live"]),r["on"]==js(d["on"]))
print("cards",n,"different",bad,"race lines (on):",st)
