"""Where does the 0.038 refit mismatch come from? Read-only; refits in memory."""
import sys, sqlite3
from pathlib import Path
import numpy as np, pandas as pd
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent),str(H.parents[1]/"scripts")]
import dpv1_pp_reranker_train as rr
m=rr.load_reranker(); F=H.parent/m.training_notes["base_model_source"]; S=H.parents[1]/"scripts"
def fit(d):
    X,n=rr.build_features(d,m.mode); w,b=rr.fit_offset_logistic(X,d.y_true.to_numpy(),d.base_logit.to_numpy(),1.0); return w,b
D={}
for nm in ["racing_full.db.pre-ppingest.bak","racing_full.db.pre-gp0904.bak","racing_full.db.pre-classctx.bak","racing_full.db.pre-pacefix.bak","racing_full.db.pre-ded2526.bak","racing_full.db.pre-ded-rebuild.bak","racing_full.db.pre-ppmatch.bak","racing_full.db.pre-ded1010.bak","racing_full.db.pre-maint1201.bak"]:
    p=S/nm
    if not p.exists(): print("absent",nm); continue
    try: d=rr.load_dataset(str(p),F)
    except Exception as e: print(nm,"error",e); continue
    if len(d)==0: print(nm,0); continue
    w,b=fit(d); D[nm]=d
    print(f"{nm:<40} rows {len(d)} races {d.race_id.nunique()} max|coef diff| {np.max(np.abs(w-m.coef)):.2e} intercept diff {abs(b-m.intercept):.2e}",flush=True)
a=D.get("racing_full.db.pre-gp0904.bak"); z=D["racing_full.db.pre-maint1201.bak"]
if a is not None:
    j=a.merge(z,on="entry_id",suffixes=("_a","_z")); print("common rows",len(j),"of",len(a),len(z))
    for c in ["corpus_starts","pp_career_starts","pp_days_off","pp_races_in_60d","pp_running_style","pp_best_speed","y_true","base_logit","program_num","finish_pos"]:
        x,y=j[c+"_a"],j[c+"_z"]; ne=~((x==y)|(x.isna()&y.isna())); print(c,"changed",int(ne.sum()))
    ne=~((j.corpus_starts_a==j.corpus_starts_z)|(j.corpus_starts_a.isna()&j.corpus_starts_z.isna()))
    q=j[ne]; print("corpus_starts change: mean",(q.corpus_starts_z.fillna(0)-q.corpus_starts_a.fillna(0)).mean(),"by track",q.track_a.value_counts().to_dict(),"up",int((q.corpus_starts_z.fillna(0)>q.corpus_starts_a.fillna(0)).sum()))
    print("is_shipper flags changed",int((((j.corpus_starts_a.fillna(0)==0)&(j.pp_career_starts_a>0))!=((j.corpus_starts_z.fillna(0)==0)&(j.pp_career_starts_z>0))).sum()))
    # swap one column at a time back to September values
    k=z.set_index("entry_id").copy(); o=a.set_index("entry_id").reindex(k.index)
    for c in ["corpus_starts","pp_best_speed"]:
        t=k.copy(); t[c]=o[c]; t=t.reset_index(); w,b=fit(t); print("today's rows with Sept",c,"max diff",f"{np.max(np.abs(w-m.coef)):.2e}")
