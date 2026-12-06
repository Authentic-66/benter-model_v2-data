# DED 2026-12-04 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-04T10:17:44`,
pre-race, bridged (`ded1204y.pdf`), 84 rows, committed in b9f85b5
(`picks/DED_2026-12-04_20261204-1017.*`). Built by Doug before the 12/02 and
12/03 charts were loaded, so jockey and trainer stats were two cards behind.
Model on HOLD (HOLD_STATUS unchanged): no real-money bets on model signals.

Scored 2026-12-06 from the chart Doug downloaded. Read-only on the live model.
**Track muddy all night (R1–R9).**

## Side-by-side (part C)

* 12/04 build: run 12/04 before any chart load: **clean, streak 1 of 14**
  (see the 12/03 review).

## Pre-race

* **Model:** logged 10:17 CST. Reranker #1 changes in **R1** (base #4 →
  #6) and **R8** (base #1 → #8); both qualify. Three high-confidence #1s
  (P(ITM) > 0.60): **R1 #6, R3 #6, R6 #7 = post-test #9–11**.
* **Don:** picks, POD (R8 #8 Trupeg's Dynasty, 5-1), EP4 and LP4. **Taken
  12/06 from `DED_2026-12-04_picks.html`** (not logged before scoring). No alts.
* **Doug:** sent **2:55 PM CT**; the chart's first off time is R1 at **4:41
  PM**, so **all 9 races are valid**. Also taken 12/06 from the picks HTML.
* **Scratches (from the chart), 6:** R2 #11 Codeof Parapluie and #12 Running
  Production (also-eligibles not drawn in; #12 was Doug's #1); R5 #7 Real Silk
  (vet); R8 #3 Allons Betta Lee (vet); R9 #6 Hermosa Italiana (vet; the model's
  and Don's #1) and #11 Midnight Cigarette (also-eligible).
* **Late jockey changes, 5** (`late_jockey_changes.csv`): **Casey Fusilier rode
  nothing on the card**: R3 #1 Money Drop → Chris Rosier, R4 #2 Bobby's Native
  One (the model's #1) → Thomas Pompell, R6 #8 Dukede Vere (Don's #1) → Elio
  Barrera, R8 #1 Tensas Lu Lu (base #1, Doug's #1) → Chris Rosier. Also R9 #2
  Pop Lockand Drop, Rhett Migues → Baron Spann. None of the four Fusilier
  mounts hit the board. The chart gives no reasons.

## Load (2026-12-06)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED120426USA.pdf`:
  `backup verified: racing_full.db.pre-ded1204res.bak`;
  `+9r 78e (purged 84 first) [replaced a pre-race card]`, `"errors": 0`;
  `loaded: DED 2026-12-04 9 races, 78 entries, 77 with a finish; replaced a
  pre-race card of 84 entries`. 84 − 78 = the 6 scratches.
* **One DNF:** R3 #7 Countryspiritrisin (53.4-1), "in back, trailed, eased"
  (stored `DNF`, counted as a starter off the board). No DQs, no dead heats.
* `score_predictions.py --track DED --date 2026-12-04`: 9 races, 78 rows
  scored (3,496 total), 6 scratched, 1 DNF. Top pick ITM 6 of 8, WIN 2 of 8
  (R9's logged #1 scratched).
* Shadow chart step: chart loaded into `shadow.db`; **not scored** (no shadow
  card for 12/04; expected, the test starts 12/05).
* Pick payouts (per $0.50): Pick 4 (early, R2–R5) 4/11/12-3-5-10 **$1,072.45**;
  Pick 4 (late, R6–R9) 9-2-3/8-9 **$2,047.30**; Pick 5 (R1–R5) $2,404.25;
  Pick 5 (R5–R9) $805.60.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box | superfecta |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-4-1-2 | 1-6-4-2 | **2nd** (1.6) | 3 of 7 (1.3 fav) | 3/3 | miss | **hit** $7.00 | **hit** $2.77 | 2.77 |
| 2 | 4-6-3-2 | 4-9-3-2 | **1st** (1.2 fav) | 1 of 10 | 2/3 | miss | miss | miss | 27.11 |
| 3 | 6-3-2-1 | 3-2-6-5 | **3rd** (2.2) | 2 of 7 (1.6 fav) | 3/3 | miss | **hit** $7.45 | miss | 8.48 |
| 4 | 2-9-8-7 | 5-9-4-8 | 6th (4.9) | 5 of 9 (6.5-1) | 1/3 | miss | miss | miss | 38.43 |
| 5 | 3-5-6-9 | 10-5-3-9 | **3rd** (2.7) | 5 of 9 (16.0-1) | 2/3 | miss | miss | miss | 172.55 |
| 6 | 7-1-8-9 | 9-3-2-1 | 5th (2.8) | 4 of 9 (3.4-1) | 0/3 | miss | miss | miss | 141.42 |
| 7 | 1-3-9-7 | 2-7-1-3 | **3rd** (5.9) | 5 of 9 (39.0-1) | 1/3 | miss | miss | miss | 548.85 |
| 8 | 8-1-4-9 | 8-7-5-2 | **1st** (2.1) | 1 of 9 | 1/3 | miss | miss | miss | 228.48 |
| 9 | 5-8-10-9 | 9-10-8-5 | 4th (2.0 fav) | 4 of 9 (7.6-1) | 2/3 | miss | miss | **hit** $52.68 | 52.68 |

R9: the logged #1 #6 Hermosa Italiana scratched (vet), so #5 Flora Bound is the
post-scratch #1.

**Model:** the #1 won **2** (R2, R8) and was ITM in **6 of 9**. $2 win on the
#1: **$10.60 on $18 (−41.1%)**. Top-3 overlap 15 of 27. Trifecta boxes R1,
R3 ($14.45); superfecta boxes R1, R9 ($55.45).
**Card log loss 0.5654 per starter (base 0.5869), Brier 0.192**; 78 starters,
sum P(ITM) 25.06 vs 27 ITM.

* **R7:** #2 Baseball Lover (39.0-1, the model's 5th of 9) won: $157.80
  exacta, $548.85 superfecta.
* Muddy all night; no adjustment in the model for it.

### Reranker

Two qualifying #1 changes (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 1 | #4 Nopenottonight (4.4-1) | **3rd** | #6 Mahoney Road (1.6-1) | **2nd** | 3.684 → 3.359 (better) |
| 8 | #1 Tensas Lu Lu (3.8-1) | 6th | #8 Trupeg's Dynasty (2.1-1) | **1st** | 6.171 → 5.961 (better) |

Review races 30 and 31 (the 12/05 review has the tally at 32 of 40). The
reranker improved log loss in 8 of 9 races tonight (all but R6).

## Post-test high-confidence log, for the record only (`high_conf_post_test.csv`)

Not part of Test 1 (ended 11/28, failed) and not evidence of anything.

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 9 | 1 | #6 Mahoney Road | 61.2 | 2/1 | 1.6 | **2nd** | – | 3.00 |
| 10 | 3 | #6 Alotlikechocolate | 70.1 | 5/2 | 2.2 | **3rd** | – | – |
| 11 | 6 | #7 Captain Junuh | 62.7 | 2/1 | 2.8 | 5th | – | – |

Tonight: 0 W, 2 ITM (1.94 expected); $2 place $3.00 on $6.

## Consensus (`consensus_top1.csv`)

* **R1 #6 Mahoney Road: CONFIRMED.** Three-way #1 before and after scratches
  (none in R1); all three lists hold the same four horses. **2nd at 1.6-1**,
  $3.00 place, "unhurried, bid, clear 2nd"; #1 My Uncle Leon (1.3-1 fav)
  won.
* **R2 #4 Hold My Hat: CONFIRMED (post-scratch).** Doug's #1 #12 Running
  Production scratched (also-eligible), so Doug's list is 4-3-9 and #4 is the
  three-way #1. **WON at 1.2-1 (fav)**, $4.40, "all out, prevailed".
* No Doug bet in either race. File now **38 graded, 13 W, 27 ITM**.

## Benchmarks: model, Don and Doug (post-scratch)

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-1-4-2 | **2nd** | 3/3 | 6-1-4-2 | **2nd** | 3/3 | 6-4-1-2 | **2nd** | 3/3 |
| 2 | 4-6-3-9 | **1st** | 2/3 | 4-3-9 | **1st** | 3/3 | 4-6-3-2 | **1st** | 2/3 |
| 3 | 3-6-2-1 | **1st** | 3/3 | 3-6-2-7 | **1st** | 3/3 | 6-3-2-1 | **3rd** | 3/3 |
| 4 | 9-8-2-4 | **2nd** | 1/3 | 1-2-8-5 | 5th | 0/3 | 2-9-8-7 | 6th | 1/3 |
| 5 | 3-4-9-5 | **3rd** | 1/3 | 5-3-6 | **2nd** | 2/3 | 3-5-6-9 | **3rd** | 2/3 |
| 6 | 8-7-9-1 | 7th | 1/3 | 7-9-1-6 | 5th | 1/3 | 7-1-8-9 | 5th | 0/3 |
| 7 | 9-3-7-8 | 9th | 1/3 | 3-8-9-7 | 4th | 0/3 | 1-3-9-7 | **3rd** | 1/3 |
| 8 | 8-1-6-7 | **1st** | 1/3 | 1-4-8-9 | 6th | 1/3 | 8-1-4-9 | **1st** | 1/3 |
| 9 | 3-5-8 | 9th | 1/3 | 5-8-9 | 4th | 2/3 | 5-8-10-9 | 4th | 2/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | exacta box | trifecta box | super box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 9 | 2 | **6** | **15/27** | 0 | 2 ($14.45) | **2** ($55.45) | $10.60 (−41.1%) |
| Don | 9 | **3** (R2, R3, R8) | **6** | 14/27 | 1 ($5.70) | 2 ($14.45) | 1 ($2.77) | **$15.80 (−12.2%)** |
| Doug | 9 | 2 (R2, R3) | 4 | **15/27** | 1 ($5.70) | **3** ($40.95) | 1 ($2.77) | $9.60 (−46.7%) |

Meet to date: see the 12/05 review (the replay was re-run once for both cards).

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #8 Trupeg's Dynasty (5-1) | – | **WON** at 2.1-1, $6.20 |
| EP4 R2–R5 | 4,6 / 2,3,6 / 2,8,9 / 3,4,9 | $27 | lost in R4 (#5 Breaker Wave, 6.5-1) and R5 (#10, 16.0-1); R2, R3 right. Paid $1,072.45 |
| LP4 R6–R9 | 7,8,9 / 3,7,9 / 1,6,7,8 / 3,6 | $36 | lost in R7 (#2, 39.0-1) and R9 (#9, 7.6-1); R9 #6 scratched → fav #5 (4th). Paid $2,047.30 |

$63 on the two Pick 4s, $0 back.

### Doug's bets and bankroll

| track | R | bet | cost | result |
|---|---|---|---|---|
| DED | 3 | $0.10 super 2,3,6 / 2,3,6 / 2,3,6 / 1-7 (24) | $2.40 | **WON** 3-2-6-5: TwinSpires **$8.45** (chart $8.48) |
| GP | 9 | $0.10 super 4,6,9 ×3 / 2-4,6-9 (24) | $2.40 | **WON $5.24** (personal) |
| FG | 6 | $0.10 super 2-4 ×3 / 1-4,6 (12) | $1.20 | lost (personal) |
| BEL | 8 | $1 exacta box 4,5 | $2.00 | lost (personal) |
| OP | 7 | $1 exacta 4/5 | $1.00 | lost (personal) |

DED wagering $2.40 (qualified the PP rebate, refunded 12/05 3:56 AM). Bankroll
after 12/04: **$45.06 = TwinSpires (reconciled 12/04 evening)**. The 12/03
−$0.05 was the R7 superfecta: TwinSpires paid $12.53, the chart $12.58 (dime
rounding); amended in `bankroll.csv` and `doug_bets.csv`, **RESOLVED**. Rule
(Doug 12/06): always log TwinSpires' actual payout, chart figure in the note.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None. Every post-scratch #1 had PP days off = DB days (9–87; R7 #1 Purrrfect
Rhythm last ran LAD 9/8, 87 days, in the DB) and jockey and trainer history.

## Missing-last-race horses

See the 12/05 review (one tally run through 12/05).

## Watch list

| R | horse | watch | model rank (logged) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 2 | #1 Native Requite | T Ronnie P. Ward | 8 | 17.2 | 5th | 18.6 |
| 8 | #10 Pot's Paycheck | T Ronnie P. Ward | 9 | 20.8 | 9th | 23.7 |

## Things that look off

1. **Casey Fusilier rode none of his four mounts** (and none of five on 12/05).
   The model's R4 #1 and Doug's R8 #1 were among them. The build used the PP
   rider's (Fusilier's) jockey stats for those horses; reported only, nothing
   changed.
2. Picks for Don and Doug were not logged before scoring; taken from the picks
   HTML (Doug told).
