import sys, pickle
from collections import Counter, defaultdict
sys.argv = ["x"]
src = open("exotics_study/explore.py", encoding="utf-8").read().split("band = lambda")[0]
exec(src.replace("Path(__file__).resolve().parent", "Path('exotics_study')"))
for trk, w in (("HOU","P3"),("IND","P4"),("SA","P4"),("FON","P3"),("CNL","P3")):
    L=[]; multi=Counter(); ks=Counter(); allr=Counter()
    for y in YEARS:
        for s in pickle.load(open(OUT/f"tickets_{y}.pkl","rb"))["seqs"]:
            if s["t"]==trk and s["w"]==w:
                legs=[l[0] for l in s["legs"]]; fav=[l[1][0] for l in s["legs"]]
                r=pk_ret(pk_tickets(legs,fav)["a top 2"],s["pays"])
                L.append((r,s["d"],s["n"],s["pays"],s["pool"],[l[1][:2] for l in s["legs"]]))
                multi[len(s["pays"])]+=1; ks[tuple(sorted(k for _,k,_ in s["pays"]))]+=1
                allr[any("ALL" in p for p,_,_ in s["pays"])]+=1
    print(trk,w,len(L),"rows/seq",dict(multi),"ks",dict(ks),"with ALL",dict(allr))
    for x in sorted(L,key=lambda x:-x[0])[:7]: print("  ",x)
