# DED 2026-12-02 — card review (BUILT AFTER POST: accuracy only)

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. First card after the 2026-12-01 maintenance release (fixed PP speed
reader). Scored 2026-12-04 from the chart Doug downloaded that morning.
Read-only on the live model.

**The card was built after the races:** Doug ran it 12/03 at 09:27 CST from
`ded1202y.pdf` (`picks/DED_2026-12-02_20261203-0927.*`, snapshot
`DED_2026-12-02_20261203-092744`, committed in 22b855c). This review scores
the model's accuracy only. The card does **not** count for consensus, the
post-test high-confidence log, the reranker review, the ticket replay, the
bet-type hits or anything else that needs picks logged before post (Doug,
12/04).

## Build checks

* **No 12/02 result was in the DB at build time.** `racing_full.db.ded1203-run.bak`
  (taken 12/03 09:30, three minutes after the 09:27 build) holds DED 12/02 as
  a pre-race card: 8 races, 68 entries, 0 finish positions, 0 official
  finishes, 0 final odds, 0 win payouts, 0 final times. The card's own
  `ded1202-run.bak` (12/03 09:18) held 0 rows for the day, and the previous
  card (11/28) had its results loaded.
* **Record run = 09:27.** A second 12/02 run is in the log at **09:45**: its
  snapshot shows `card_picks --date 2026-12-02` with `--pp-file ded1203y.pdf`
  (the **12/03** PP file), run after the 12/03 card was loaded. It has no picks
  file on disk and is not a record. 67 of its 68 P(ITM) values differ from
  09:27; post-scratch #1s score the same (3 W, 6 ITM) either way.
  `score_predictions.py` scored both runs and its headline uses the latest
  (09:45), so the numbers below are computed on the 09:27 run directly.
  Tracking scripts that pick "the latest run" were told: `watch_people_tally.py`
  and `missing_last_race_tally.py` use 09:27 for 12/02; `ticket_replay.py` and
  `bet_type_hits.py` leave the model's 12/02 picks out (Don's count).
* Side-by-side (part C) was **not run** for this build, and it can no longer be
  checked (the 12/03 and 12/04 builds replaced it).

## Load (2026-12-04)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED120226USA.pdf`:
  `backup verified: racing_full.db.pre-ded1202res.bak`;
  `+8r 58e (purged 68 first) [replaced a pre-race card]`, `"errors": 0`;
  `loaded: DED 2026-12-02 8 races, 58 entries, 56 with a finish`.
  68 − 58 = 10 scratches.
* Track **fast**, cloudy 61–68°.
* **Scratches (10):** R3 #10 Our Friend Armando (vet; the model's #1), #11
  Hexed and #12 Visions of War (also-eligibles); R4 #1 Hit Song (vet); R5 #1
  **Gomarkgo (stewards; the model's #1)**; R7 #5 Wicked No Mo (vet); R8 #3
  Barricade (re-entered; ran 12/03 R2, 3rd), #4 Chupapi Munyayo, #7 Huey
  Duey and #8 Asaasy (vet).
* **DNF, 2:** R3 #1 Brooke Town (62.4-1, "trailed, eased") and R7 #6 Cairo's
  Chic (9.5-1, "trailed, eased to wire"); stored `finish_status = 'DNF'`,
  scored as starters that missed the board.
* No DQs, dead heats or non-betting starters. **No late jockey changes**
  (every chart rider matches `pp_entries_raw.pp_jockey`).
* Pick 4 (R2–R5) 3-9-4-1/2 paid $132.85; Pick 5 (R1–R5) $682.75; Pick 4
  (R5–R8) 1/2-6-3-6 $145.45; Pick 5 (R4–R8) $1,162.95 (per $0.50).

## Model accuracy, built after post (09:27 run, re-ranked among runners)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap |
|---|---|---|---|---|---|
| 1 | 5-4-8-1 | 5-2-8-4 | **1st** (4.0) | 1 of 8 | 2/3 |
| 2 | 5-6-1-4 | 3-6-5-2 | **3rd** (8.9) | 6 of 8 (2.4 fav) | 2/3 |
| 3 | 9-7-8-4 | 9-4-6-2 | **1st** (2.5) | 1 of 9 | 1/3 |
| 4 | 3-8-9-2 | 4-8-2-3 | 4th (0.9 fav) | 6 of 8 (9.8-1) | 1/3 |
| 5 | 7-4-3-6 | 2-3-4-7 | 4th (2.6) | 5 of 6 (1.8 fav) | 2/3 |
| 6 | 6-2-8-3 | 6-3-1-8 | **1st** (1.4 fav) | 1 of 8 | 1/3 |
| 7 | 1-4-2-7 | 3-1-2-7 | **2nd** (2.6) | 5 of 6 (2.8-1) | 2/3 |
| 8 | 2-6-9-5 | 6-2-1-5 | **2nd** (1.8) | 2 of 5 (6.9-1) | 2/3 |

**Built after post:** #1 won 3 of 8 and was ITM in 6 of 8; $2 win on the #1
would have returned $21.80 on $16. Top-3 overlap 13 of 24; one top-2 exacta
(R8, $32.40). **Log loss 0.6195 per starter reranked (0.6270 base), Brier
0.218**; 58 starters, sum P(ITM) 20.44 vs 24 ITM.

R3 and R5 lost the logged #1 to scratches: in R3 the next horse (#9 Parole
Pass) won; in R5 #7 Cause I'm Rollin was 4th. The reranker changed the #1
among runners in R2, R5 and R7 (for the record only: not in the review).

## Don (picks before post; they count)

| R | Don (post-scratch) | #1 fin | overlap |
|---|---|---|---|
| 1 | 4-5-3-8 | 4th (0.5 fav) | 1/3 |
| 2 | 7-6-8-3 | 8th (7.7) | 1/3 |
| 3 | 9-7-2 (#10 scr) | **1st** (2.5) | 1/3 |
| 4 | 3-8-4-2 | 4th (0.9 fav) | 2/3 (super box hit, $22.37) |
| 5 | 4-2-7 (#1 scr) | **3rd** (2.2) | 2/3 |
| 6 | 6-3-1-2 | **1st** (1.4 fav) | 3/3 (exacta $14.80, trifecta $32.90) |
| 7 | 1-3-6-7 | **2nd** (2.6) | 2/3 (exacta box $15.70) |
| 8 | 2-1-9 (#4 scr) | **2nd** (1.8) | 2/3 |

Don: #1 2 W / 5 ITM, $2 win $11.80 on $16 (−26.2%), overlap 14/24.
**Doug: MISSING** (no 12/02 picks; 8 rows logged as MISSING). No consensus.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #2 Luvto Win (5-1) | – | lost, 2nd at 1.8-1 |
| EP4 R2–R5 | 3,6,7,8 / 9,10 / 3,4,8 / 1,2,4 | $36 | **WON $265.70**: R3 #10 scratched → fav #4; #9 won. R5 #1 scratched → fav #2, which won and was also on the leg: 2 winning combos × $132.85 |
| LP4 R5–R8 | 1,2,4 / 1,3,6 / 1,3 / 1,2,4 | $27 | lost in R8 (#6 Powerful, 6.9-1); R8 #4 scratched → fav #9 (5th). Paid $145.45 |

$63 on the two Pick 4s, **$265.70 back**.

## Watch list

| R | horse | watch | model rank (logged) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 1 | #1 Give Em Hail Gayle | T Ronnie P. Ward | 4 | 32.6 | 6th | 72.7 |
| 6 | #6 Pure Breeze | T W.B. Calhoun | **1** | 64.8 | **1st** | 1.4 |
| 7 | #4 My Hintof Platinum | T Ronnie P. Ward | 2 | 49.7 | 5th | 7.7 |

## Bankroll

The 12/02 PP file was **never charged** by TwinSpires (Doug, 12/04); noted in
`bankroll.csv` with no amount. No bets on 12/02.
