"""Does pp-reranker-1.0 need retraining? Scratch refit in memory only (no pickle written, live DB read-only).
1 reproduce the live pickle from the stored rows; 2 refit with corrected best speed; 3 compare coefficients and
race-grouped cross-validated ranking / log loss; 4 how far the two fits differ on the logged DED rows' best-speed term."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; DPV1 = H.parent
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(DPV1.parent / "scripts"))
import dpv1_pp_reranker_train as rr  # noqa: E402

m = rr.load_reranker()
df = rr.load_dataset(str(DPV1.parent / "scripts/racing_full.db"), DPV1 / m.training_notes["base_model_source"])
print("rows", len(df), "races", df.race_id.nunique())
o = pd.read_csv(H / "results/best_speed_rows.csv")
norm = lambda s: str(s).strip().upper().removesuffix(".0")
fx = {(x.track, x.date, int(x.race), norm(x.pgm)): x for x in o.itertuples()}
k = [(a, b, int(c), norm(d)) for a, b, c, d in zip(df.track, df.race_date, df.race_num, df.program_num)]
hit = [fx[i] for i in k]
st = np.array([h.stored for h in hit]); new = np.array([h.fix for h in hit])
assert all((np.isnan(a) and pd.isna(b)) or a == b for a, b in zip(st, pd.to_numeric(df.pp_best_speed)))
ch = ~((st == new) | (np.isnan(st) & np.isnan(new)))
print("training rows whose best speed changes:", int(ch.sum()), "in", df[ch].race_id.nunique(), "races | in re-read:", sum(h.in_reread for h in hit))
pr = np.array([h.printed for h in hit])
print("stored above printed", int((st > pr).sum()), "| corrected above printed", int((new > pr).sum()), "| mean change", round(float(np.nanmean((new - st)[ch])), 2))
d2 = df.copy(); d2["pp_best_speed"] = new
y = df.y_true.to_numpy(); base = df.base_logit.to_numpy()


def fit(d):
    X, names = rr.build_features(d, m.mode)
    return (*rr.fit_offset_logistic(X, y, d.base_logit.to_numpy(), 1.0), names, X)


w0, b0, names, X0 = fit(df); w1, b1, _, X1 = fit(d2)
print("refit on stored rows reproduces the pickle:", bool(np.allclose(w0, m.coef, atol=1e-6) and abs(b0 - m.intercept) < 1e-6),
      "max coef diff", float(np.max(np.abs(w0 - m.coef))))
print(pd.DataFrame(dict(feature=names, live=m.coef, refit_stored=w0, refit_corrected=w1)).to_string(), "\nintercept", m.intercept, b0, b1)
print("imputed median best speed:", float(pd.to_numeric(df.pp_best_speed).median()), float(np.nanmedian(new)))
for nm, d in (("stored", df), ("corrected", d2)):
    z, _ = rr.cross_val_predict(d, m.mode, 1.0)
    p = 1 / (1 + np.exp(-z)); e = d.copy(); e["z"] = z
    print(nm, "CV log loss", round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()), 5), "top-1 ITM", rr.top_pick_itm(e, "z")[:2])
p = 1 / (1 + np.exp(-base)); print("base (no reranker) log loss", round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()), 5))
z01 = base + X1.to_numpy() @ m.coef + m.intercept
p = 1 / (1 + np.exp(-z01)); print("live pickle on corrected rows (in sample) log loss", round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()), 5))

# paired 95% bootstrap by race of the cross-validated log-loss difference (corrected - stored; stored - base)
P = {}
for nm, d in (("stored", df), ("corrected", d2)):
    z, _ = rr.cross_val_predict(d, m.mode, 1.0); p = 1 / (1 + np.exp(-z)); P[nm] = -(y * np.log(p) + (1 - y) * np.log(1 - p))
p = 1 / (1 + np.exp(-base)); P["base"] = -(y * np.log(p) + (1 - y) * np.log(1 - p))
rng = np.random.default_rng(20261130); rid = df.race_id.to_numpy(); ids = np.unique(rid)
for a, b in (("corrected", "stored"), ("stored", "base"), ("corrected", "base")):
    g = pd.DataFrame(dict(r=rid, v=P[a] - P[b])).groupby("r").v.agg(["sum", "count"]).loc[ids]
    bs = [g["sum"].to_numpy()[i].sum() / g["count"].to_numpy()[i].sum() for i in (rng.integers(0, len(ids), len(ids)) for _ in range(5000))]
    print(f"CV log loss {a} - {b}: {P[a].mean() - P[b].mean():+.5f} ({np.percentile(bs, 2.5):+.5f}, {np.percentile(bs, 97.5):+.5f})")
print("rows where missing == first timer, corrected:", int((X1.pp_best_speed__missing == X1.is_first_timer).sum()), "stored:", int((X0.pp_best_speed__missing == X0.is_first_timer).sum()))
