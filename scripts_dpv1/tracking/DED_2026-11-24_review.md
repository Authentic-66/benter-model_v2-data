# DED 2026-11-24 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y). Nineteenth
card on 1.3.2, **twelfth with name matching ON**. One logged run, the
record: `generated_at = 2026-11-24T07:35:55`, pre-race, bridged, 65 rows
(full fields), commit `8e66739` (`picks/DED_2026-11-24_20261124-0735.*`).
Side-by-side after the build: clean, streak 7 of 14.

Scored 2026-11-27 (Thanksgiving week: the chart was downloaded by hand and
loaded together with 11/25's). Read-only on the live model.

## Pre-race

* **Model:** logged 07:35 CST. **Reranker #1 changes in R3, R4 and R5**,
  logged pre-race in `reranker_changes.csv`. High-confidence qualifier R2 #3
  Candy Girl Miss (64.7) written to `high_conf_top1.csv` pre-race (Test 1
  #29).
* **Don:** picks, POD (R5 #1 Midnight Breeze), EP4 and LP4 posted on X
  before post.
* **Doug:** logged `MISSING` that morning, then replaced by his picks, **sent
  8:08 AM, before post: all 8 races valid** (`db3865d`).
* **Consensus: R1 #7 Ripple's Rocket and R2 #3 Candy Girl Miss** (logged
  pre-race). Neither race had a scratch, so both stayed three-way #1s.
* **Scratches (from the chart), 3:** R3 #7 Metallic Maid (vet), R4 #5
  Stroll Trippin (stewards), R6 #6 Special Stormy (vet). None was on the
  model's, Don's or Doug's list.
* **Late jockey changes: none.** Every chart rider matches
  `pp_entries_raw.pp_jockey`. Harry Hernandez rode all six of his PP mounts
  and **won three** (R1, R3, R7); R5 #4 2nd, R4 #2 4th, R8 #6 7th.

## Load (2026-11-27)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED112426USA.pdf`:
  * `backup verified: racing_full.db.pre-ded1124res.bak`.
  * `+8r 62e (purged 65 first) [replaced a pre-race card]`, `"errors": 0`.
  * `loaded: DED 2026-11-24 8 races, 62 entries, 62 with a finish; replaced a
    pre-race card of 65 entries`. 65 − 62 = the 3 scratches.
* Loaded **after the 11/25 side-by-side** and before the 11/25 chart.
* No DNFs, DQs, dead heats or non-betting starters.
* R1's chart shows a **show price above the place price** for the winner
  ($5.00 / $2.60 / $5.80; 2nd $4.60 / $6.80). Checked in the PDF text: that
  is what the chart prints (small WPS pool, $18,374), not a parse error.
* Pick payouts (per $0.50):

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 6-7/9-6-2 | 86.50 |
  | Pick 5 (early) | R1–R5 | 7-6-7/9-6-2 | 203.00 |
  | Pick 4 (late) | R5–R8 | 2-4-1-1 | 396.55 |
  | Pick 5 (late) | R4–R8 | 6-2-4-1-1 | 1,739.00 |

  The R3 leg `7/9` is the scratched #7 with the post-time favourite #9.
* `score_predictions.py --track DED --date 2026-11-24`: 8 races, 62 rows
  scored (3,049 total), 3 scratched. Top pick ITM 5 of 8, WIN 3 of 8, show
  ROI +3.1%.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | top-3 wheel | super box | exacta box | $0.10 super |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 7-4-2-6 | 7-1-4-3 | **1st** (1.5 fav) | 1 of 7 | 2/3 | miss | miss (2 of 4) | 7-4 miss | 7.55 |
| 2 | 3-6-2-5 | 6-2-5-3 | 4th | 2 of 6 (2.1-1 fav) | 2/3 | miss | **hit** | 3-6 miss | 12.69 |
| 3 | 8-9-10-1 | 9-10-8-1 | **3rd** | 2 of 9 (1.6-1 fav) | 3/3 | **hit** | **hit** | 8-9 miss | 5.98 |
| 4 | 7-8-2-6 | 6-1-7-2 | **3rd** (1.8 fav) | 4 of 8 (2.0-1) | 1/3 | miss | miss (3 of 4) | 7-8 miss | 15.45 |
| 5 | 1-2-3-5 | 2-4-8-3 | 6th | 2 of 8 (1.1-1 fav) | 1/3 | miss | miss (2 of 4) | 1-2 miss | 30.37 |
| 6 | 1-2-9-5 | 4-2-9-3 | 7th (12.0) | 6 of 8 (**37.1-1**) | 2/3 | miss | miss (2 of 4) | 1-2 miss | 568.88 |
| 7 | 1-5-3-2 | 1-3-4-6 | **1st** (1.7 fav) | 1 of 6 | 2/3 | miss | miss (2 of 4) | 1-5 miss | 4.49 |
| 8 | 1-10-6-7 | 1-8-2-3 | **1st** (2.6 fav) | 1 of 10 | 1/3 | miss | miss (1 of 4) | 1-10 miss | 73.77 |

**Model:** the #1 won 3 (R1, R7, R8, all favourites) and was ITM in 5 of 8.
$2 win on the #1: **$17.60 on $16 (+10.0%)**. Top-3 overlap 14 of 24.
* Top two: no exacta.
* Top three: the R3 trifecta ($13.25) and wheel ($5.98).
* Top four: the R2 and R3 superfecta boxes ($12.69, $5.98).

* **R2:** high-confidence and consensus #3 Candy Girl Miss (3.0-1) showed
  speed and faded to 4th. #6 Onedayatatime (2.1-1 fav, the model's 2nd) won.
* **R5:** the reranker's #1 #1 Midnight Breeze (Don's POD, 3.1-1) was never a
  threat (6th); the base #1 #2 Sarah's Rolling (1.1-1 fav) went gate to wire.
* **R6:** #4 Husker Butch won at **37.1-1** (model 6th of 8, 27.3), "all out,
  held on". Exacta $165.10, trifecta $575.00, superfecta $568.88. The model's
  #1, #1 Our Majestic, was 12.0-1 on the board and ran 7th. The model's 2nd
  and 3rd ran 2nd and 3rd.
* **Card log loss 0.6042 per starter (Brier 0.210)**, 8th of the 13
  name-matching-ON cards.

### Reranker

Three qualifying #1 changes (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 3 | #9 Princess Peach (1.6-1 fav) | **1st** | #8 Kathleen's Ace (3.6-1) | **3rd** | 4.314 → 4.032 (better) |
| 4 | #2 Obsidian Storm (6.3-1, GRP shipper, no DB history) | 4th | #7 Miss Leona (1.8-1 fav) | **3rd** | 4.965 → 4.929 (better) |
| 5 | #2 Sarah's Rolling (1.1-1 fav) | **1st** | #1 Midnight Breeze (3.1-1) | 6th | 5.112 → 5.349 (worse) |

**Reranker review rule: 21 of 40** (reranked #1 4 W / 14 ITM, base #1 6 W /
9 ITM). Tonight it cost two winners (R3, R5) and gained one ITM (R4). The
base-only #1 won 5 tonight ($27.00) against 3 for the reranked #1 ($17.60).

Card log loss **0.6135 (base) → 0.6042 (reranked) per starter**, better. The
reranker was better in six races and worse in R5 and R7.

Moves of more than 5pp:

| R | horse | base → final | rank among runners (base → final) | finished |
|---|---|---|---|---|
| 1 | #4 Beaudreaux | 50.9 → 58.1 (+7.1) | 3 → 2 | **3rd** (9.0-1) |
| 1 | #5 Ay Ay Ron | 39.4 → 33.7 (−5.7) | 4 → 5 | 7th (23.5-1) |
| 2 | #2 RT's Cajun Star | 60.3 → 53.5 (−6.7) | 2 → 3 | **2nd** (3.2-1) |
| 3 | #2 Ruler's Princess | 24.4 → 17.6 (−6.8) | 7 → 7 | 9th (44.1-1) |
| 6 | #2 Clearly Majestic | 42.6 → 47.6 (+5.0) | 2 → 2 | **2nd** (2.7-1) |

4 of 5 went the right way (only RT's Cajun Star, cut and 2nd, did not).

| span | races | #1 changed | reranked #1 W / ITM / $2 win | base-only #1 W / ITM / $2 win |
|---|---|---|---|---|
| 11/24 | 8 | 3 | 3 / 5 / $17.60 (+10.0%) | 5 / 5 / $27.00 (+68.8%) |

Meet and 1.3.2 lines through 11/25 are in the 11/25 review.

## High-confidence #1 forward test, Test 1 (`tracking/high_conf_top1.csv`)

| R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 2 | #3 Candy Girl Miss | 64.7 | 5/2 | 3.0 | 4th | – | – |

Not over 4-1 on final odds or the morning line.

**Test 1: 29 of 40.** 11 W, 20 ITM, 19 in the first two. Expected ITM from the
logged P(ITM): 19.23. **$2 place: $63.10 on $58 (+8.8%)** (the deciding line);
$2 win $50.40 on $58 (−13.1%). Over-4-1 subset (final odds): still 3. Test 2
was cancelled on 11/22 (OOS −17.1%), so Test 1 runs to 40 for the record.

## Consensus (`tracking/consensus_top1.csv`)

| R | horse | final odds | finished | win / place / show |
|---|---|---|---|---|
| 1 | #7 Ripple's Rocket | 1.5 (fav) | **1st**, gate to wire by 8 | $5.00 / $2.60 / $5.80 |
| 2 | #3 Candy Girl Miss | 3.0 | 4th | – |

Doug's bets on them: not known yet (TwinSpires history to come).

## Data issues on the model's top picks (`tracking/top_pick_data_issues.csv`)

None. All eight post-scratch #1s had their last race at DED in the DB (PP
days off = DB days, 12–40) and jockey and trainer history. R6 #1 Our Majestic
was the longest-priced #1 on the card (12.0-1; 7th).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-11-25`)

Six flagged starters, **all from no-data tracks**; no data-track gaps (the
11/21 chart was loaded before the 11/24 build). R4 #5 Stroll Trippin (LRL) was
flagged on the PP and scratched.

| R | horse | last race | model rank | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 4 | #1 K Dog | EUR 10/31 (no DB history) | 7 of 8 | 27.7 | **2nd** | 4.1 |
| 4 | #2 Obsidian Storm | GRP 9/27 (no DB history; base #1) | 3 of 8 | 44.3 | 4th | 6.3 |
| 4 | #4 Too Much Guitar | HOU 3/29 | 8 of 8 | 14.4 | 8th | 62.8 |
| 7 | #4 Faire Plaisir | CD 11/15/2025 (no DB history) | 5 of 6 | 37.6 | **3rd** | 1.9 |
| 7 | #5 Ritzaphena | RP 10/10 | 2 of 6 | 58.8 | 5th | 15.4 |
| 8 | #9 Magnificent Rags | LRL 9/27 | 5 of 10 | 32.3 | 8th | 4.2 |

Tonight: **no-data tracks 6 starters, ITM 2 vs 2.2 expected, W 0 vs 0.7**;
data tracks 0. Stretch totals are in the 11/25 review.

## First-time starters

None on the card (R2 and R3 maiden claimers had none). Tally unchanged: 15
maidens with first-time starters, a first-time starter won 6.

## Low-coverage (<65%) horses

R4 #1 K Dog (64.6%, EUR shipper, no DB history; model 7th of 8) **2nd** at
4.1-1. R7 #4 Faire Plaisir (64.6%, CD shipper, 374 days off; model 5th of 6)
**3rd** at 1.9-1. (R4 #2 Obsidian Storm, 66%, the base #1: 4th.)

## Benchmarks: Don and Doug

No scratched horse was on any list. **The model's #1 matched** Don's #1 in R1,
R2, R4, R5 and R7, and Doug's in R1, R2 and R8. All three agreed in R1 and R2
(the consensus).

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 7-2-4-1 | **1st** | 2/3 | 7-2-4-5 | **1st** | 2/3 | 7-4-2-6 | **1st** | 2/3 |
| 2 | 3-6-2-1 | 4th | 2/3 | 3-4-5-6 | 4th | 1/3 | 3-6-2-5 | 4th | 2/3 |
| 3 | 9-2-1-8 | **1st** | 1/3 | 9-10-6-8 | **1st** | 2/3 | 8-9-10-1 | **3rd** | 3/3 |
| 4 | 7-1-6-2 | **3rd** | 3/3 | 2-1-7-8 | 4th | 2/3 | 7-8-2-6 | **3rd** | 1/3 |
| 5 | 1-2-3-4 | 6th | 1/3 | 2-3-1-8 | **1st** | 1/3 | 1-2-3-5 | 6th | 1/3 |
| 6 | 7-2-9-5 | 6th | 2/3 | 5-3-9-7 | 5th | 1/3 | 1-2-9-5 | 7th | 2/3 |
| 7 | 1-4-3-6 | **1st** | 3/3 | 4-3-1-5 | **3rd** | 3/3 | 1-5-3-2 | **1st** | 2/3 |
| 8 | 6-3-8-1 | 7th | 1/3 | 1-10-7-9 | **1st** | 1/3 | 1-10-6-7 | **1st** | 1/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | top-3 wheel | super box | exacta box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 8 | 3 | **5** | 14/24 | 1 (R3 $5.98) | 2 (R2 $12.69, R3 $5.98) | 0 | $17.60 (+10.0%) |
| Don | 8 | 3 | 4 | **15/24** | **2** (R4 $15.45, R7 $4.49) | **2** (R4 $15.45, R7 $4.49) | 0 | $15.60 (−2.5%) |
| Doug | 8 | **4** | **5** | 13/24 | 1 (R7 $4.49) | 0 | **1** (R3 $9.10) | **$21.60 (+35.0%)** |

### Don's bets (`tracking/don_bets.csv`)

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R5 #1 Midnight Breeze (ML 7/2) | – | lost, 6th at 3.1-1 |
| EP4 R2–R5 | 1,2,3,6 / 1,2,8,9 / 7 / 1,2 (32 × $0.50) | $16 | lost in R4 (#6 Spun Silk; his single #7 ran 3rd); R2 and R3 legs right |
| LP4 R5–R8 | 1,2,3 / 2,5,7,9 / 1,3,4 / 3,6 (72 × $0.50) | $36 | lost in R6 (#4 Husker Butch, 37.1-1); R5 leg right |

$52 on the two Pick 4s, $0 back.

### Doug's bets and bankroll

**Open.** Doug sends his TwinSpires history tonight; 11/24–11/27 bets,
payouts, the 11/25 PP purchase and any rebates are logged from it. The last
reconciled balance is $59.54 (11/24, after the 11/24 PP file).

## Watch list

| R | horse | watch | model rank (runners) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 4 | #3 She'sa Target | T Ronnie P. Ward | 6 of 8 | 28.1 | 5th | 33.2 |

No watch-list horses ran. Devin Magnon, Rylee Magnon and W.B. Calhoun had no
mounts or starters. Meet tally (`watch_people_tally.csv`, through 11/25): T
Ronnie P. Ward 46 starts, 4 W, 17 ITM vs 14.29 expected (+2.71).

## Stablemate entries (`stablemate_tally.py`)

| R | trainer | runners (ML → final, finish) | backed one ahead? |
|---|---|---|---|
| 1 | Brett Brinkman | #6 Benjamino (5/1 → 7.9, 5th); #4 Beaudreaux (9/2 → 9.0, **3rd**) | no |
| 6 | Isai Gonzalez | #5 Tango Mike Mike (7/2 → 4.0, 5th); #4 Husker Butch (15/1 → 37.1, **1st**) | no |

The R6 winner at 37.1-1 was the less-backed half of an Isai Gonzalez entry.
Meet totals through 11/25 are in the 11/25 review.

## Things that look off

1. **The reranker cost two winners** (R3 Princess Peach, R5 Sarah's Rolling,
   both favourites and both the base #1), though its card log loss was better.
   One card; the rule is judged at 40 races (21 now).
2. **R6 at 37.1-1** (Husker Butch, model 6th of 8). Nothing in his data
   flags it: last race at DED, full coverage (89%).
3. The 11/25 card was built (by Doug, 11:17–11:37 on 11/25) **before this
   chart was loaded**. See the 11/25 review for what that changed.
