"""Holdout COUNT ONLY for the proposed rule (no finish, payout or odds-band result read beyond selection)."""
import pandas as pd
from common import load, HOLDOUT, PKL
from trainer_pit import add_trainer_pit
full = pd.read_pickle(PKL)
df = load(HOLDOUT, full)
d = add_trainer_pit(df[df.debut].copy(), full)
sel = d[(d.tband == "unknown") & (d.band == "under 2-1") & d.show_pool]
print("holdout bets, show / ALL / unknown trainer / under 2-1:", len(sel), " by year:", sel.race_date.dt.year.value_counts().sort_index().to_dict())
print("unknown share of holdout debuts by year:", d.groupby(d.race_date.dt.year).tband.apply(lambda s: round((s == 'unknown').mean(), 2)).to_dict())
