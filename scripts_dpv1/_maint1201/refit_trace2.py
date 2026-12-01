"""The remaining 0.012 on the September rows: row order / optimizer stopping tolerance, or data? Read-only."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent),str(H.parents[1]/"scripts")]
import dpv1_pp_reranker_train as rr
m=rr.load_reranker(); F=H.parent/m.training_notes["base_model_source"]; S=H.parents[1]/"scripts"
def tight(X,y,o,lam):
    X=np.asarray(X,float); n,k=X.shape; s=X.std(0); s[s==0]=1
    f=lambda t:(lambda z:-(np.sum(y*z-np.logaddexp(0,z)))/n+lam*np.dot(t[:k],t[:k]))(o+X@t[:k]+t[k])
    t=np.zeros(k+1); A=np.c_[X,np.ones(n)]; P=np.diag([2*lam]*k+[0])
    for _ in range(50):
        p=1/(1+np.exp(-(o+A@t))); g=A.T@(p-y)/n+P@t; Hs=(A*(p*(1-p))[:,None]).T@A/n+P; t=t-np.linalg.solve(Hs,g)
    return t,np.abs(g).max(),f(t),f
for nm in ["racing_full.db.pre-gp0904.bak","racing_full.db.pre-maint1201.bak"]:
    d=rr.load_dataset(str(S/nm),F); X,n=rr.build_features(d,m.mode); y=d.y_true.to_numpy(float); o=d.base_logit.to_numpy()
    t,g,fv,f=tight(X,y,o,1/len(d))
    lv=np.r_[m.coef,m.intercept]; w,b=rr.fit_offset_logistic(X,y,o,1.0)
    print(nm,"exact optimum: grad",f"{g:.1e}","| live vs optimum",f"{np.abs(lv-t)[:-1].max():.4f}","| default refit vs optimum",f"{np.abs(w-t[:-1]).max():.4f}",
          "| objective: optimum %.10f live %.10f refit %.10f"%(fv,f(lv),f(np.r_[w,b])))
    r=np.random.default_rng(0); sp=[]
    for i in range(10):
        ix=r.permutation(len(d)); w2,b2=rr.fit_offset_logistic(X.iloc[ix],y[ix],o[ix],1.0); sp.append(np.abs(w2-m.coef).max())
    print("  10 random row orders, default refit: max diff to live",[round(x,4) for x in sp])
    for c in ["race_date","entry_id"]:
        e=d.sort_values(c,kind="stable"); Xe,_=rr.build_features(e,m.mode); w2,b2=rr.fit_offset_logistic(Xe,e.y_true.to_numpy(),e.base_logit.to_numpy(),1.0); print("  sorted by",c,f"{np.abs(w2-m.coef).max():.2e}")
    print("  diffs by feature (default refit - live):",dict(zip(n,np.round(w-m.coef,4))))
