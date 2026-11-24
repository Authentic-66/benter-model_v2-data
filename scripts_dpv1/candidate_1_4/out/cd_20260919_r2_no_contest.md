# CD 2026-09-19 R2: what the chart shows (for Doug)

Chart: `Churchill Downs/cd-results-2026/20260919-usa-cd-a-d.standard.pdf`, page "Race 2".

* Maiden Special Weight, 2yo, 6 1/2 f dirt, fast. Purse $120,000, **"Value of Race: $0"**.
* **Horse table has no Odds column** (header: `LastRaced Pgm HorseName(Jockey) Wgt M/E PP Start 1/4 1/2 Str Fin Comments`),
  and **no W/P/S payout table or exotic payouts** are printed.
* "Start: Good for all except 5, 6".
* Fractions 22.75, 46.12, 1:11.04; **Final Time 1:17.49**; time from gate 1:19.69; run-up 45 ft.
* Finish as printed (every Comments cell says no contest):

| Fin | Pgm | Horse | Comment |
|---|---|---|---|
| 1 by 4 1/4 | 10 | Vukota | declared-nocontest |
| 2 by 11 1/4 | 3 | Frozenknife | declared-nocontest |
| 3 by 7 1/4 | 7 | Reinforcement | declared-nocontest |
| 4 | 1 | Koivun | declared-nocontest |
| --- | 9 | Lutkenhaus | nocontest, eq-amb (injured) |
| --- | 8 | Ritornello | declared-nocontest (fell) |
| --- | 6 | Midnight Rumble | nocontest, walked off (fell) |
| --- | 2 | Shacklebolt | nocontest, eq-amb (fell) |
| --- | 4 | Steve Wood | declared-nocontest (fell) |
| --- | 5 | Industrious | nocontest, eq-amb (fell) |

* A "Winner:" line is still printed (Vukota, bay colt by Vekoma out of AP Pepper).
* Footnote: Lutkenhaus "up close, injured and had to be loaded into the equine ambulance";
  Ritornello, Midnight Rumble, Shacklebolt, Steve Wood and Industrious "fell over fallen rival";
  the first four "no contest".

**Why it was flagged:** it is one of the 8 feeder races that loaded with 0 horses before
parser 0.2.2 (no Odds column), and the no-contest wording plus Value $0 means it may not be
an official result.

**Update 11/23 (Doug): confirmed no contest; dropped from the candidate data (excluded_races.csv). The rest of this note is what the chart showed.**

**How it was in the scratch DB** (`feeder_cand_022.db`, race id 47375): 10 entries, all
`non_betting=1`, no odds, no payouts; finish_pos 1-4 for pgm 10, 3, 7, 1 and NULL for the
other 6; official_finish_pos NULL; final time 1:17.49.
