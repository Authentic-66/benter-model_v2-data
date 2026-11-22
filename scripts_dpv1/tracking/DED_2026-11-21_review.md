# DED 2026-11-21 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y). Eighteenth
card on 1.3.2, **eleventh with name matching ON**. One logged run, the
record: `generated_at = 2026-11-21T07:40:39`, pre-race, bridged, 87 rows
(full fields), commit `8382e69` (`picks/DED_2026-11-21_20261121-0740.*`).
Side-by-side after the build: clean, **streak 6 of 14**.

Read-only on the live model: no changes to 1.3.2, the rerankers or the
Piece 1–4 code.

## Pre-race

* **Model:** logged 07:40 CST. **Reranker #1 changes in R3, R4, R5 and R7**,
  logged pre-race in `reranker_changes.csv`. High-confidence qualifiers R6,
  R8 and R9 were written to `high_conf_top1.csv` pre-race (Test 1).
* **Don:** picks, POD, EP4 and LP4 were posted on X before post.
* **Doug:** away all day; logged `MISSING` that morning, then replaced by his
  picks, **sent 8:22 AM, before post: all 9 races valid** (`ed22ed4`).
* **Consensus: R8 #4 He's Just Lucky** (logged pre-race in
  `consensus_top1.csv`). It was still the three-way post-scratch #1: #5
  Double Salty was scratched, and he was everyone's 4th and the model's 2nd.
* **Scratches (from the chart), 14 in all.** They match Doug's list.
  * R1 #6 Flashy Rich Deal (re-entered): Don's and Doug's #1.
  * R2 #7 Coattails (vet).
  * R3 #9 Trabr's Creed (trainer).
  * R4 #1 Ry Ry (vet): the model's 2nd. Also #11 Magical Deal and #12
    She's a Target (also-eligibles).
  * R5 #11 Louisiana Native and #12 Ahooga (also-eligibles). Louisiana
    Native was the model's 2nd.
  * R6 #5 Beulah K (vet).
  * R7 #7 Runninginthemoney (vet). Also #11 Uxmal and #12 Forsaken
    (also-eligibles); **Uxmal was the model's #1**, via the reranker.
  * R8 #5 Double Salty (vet): the model's 2nd, at 62.9.
  * R9 #5 Red Power (vet).
* **Late jockey changes:** none. Every chart rider was compared with
  `pp_entries_raw.pp_jockey` (Nava-Marin's hyphen is the same rider). Harry
  Hernandez rode 6 of his 7 PP mounts; the 7th, R8 #5 Double Salty, was a
  vet scratch. He won R6 and R7 and ran 2nd in R9.

## Load (2026-11-21, night)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED112126USA.pdf`:
  * `backup verified: racing_full.db.pre-ded1121res.bak`.
  * `+9r 73e (purged 87 first) [replaced a pre-race card]`, `"errors": 0`.
  * `loaded: DED 2026-11-21 9 races, 73 entries, 73 with a finish; replaced a
    pre-race card of 87 entries`. 87 − 73 = the 14 scratches.
* No DNFs, no DQs, no dead heats, no non-betting starters. Finish orders
  match Doug's for all 9 races.
* Pick payouts (per $0.50). Slots like `1/5` list a scratched horse with the
  post-time favourite that won, which tickets on the scratched horse took:

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 3/7-8-1/5/11/12-3 | 102.60 |
  | Pick 5 (early) | R1–R5 | 10-3/7-8-1/5/11/12-3 | 918.75 |
  | Pick 4 (late) | R6–R9 | 1/5-7/9/11/12-2/5-5/10 | **30.65** |
  | Pick 5 (late) | R5–R9 | 3-1/5-7/9/11/12-2/5-5/10 | 103.50 |

* `score_predictions.py --track DED --date 2026-11-21`: 9 races, 73 rows
  scored (2,987 total), 14 scratched. Its own line (logged #1, so it excludes
  R7, where Uxmal was scratched): top pick ITM 6 of 8, WIN 2 of 8, show ROI
  +21.9%.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | top-3 wheel | super box | exacta box | $0.10 super |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 5-8-9-7 | 10-4-3-1 | 5th (2.1 fav) | 8 of 9 (9.3-1, first-time starter) | 0/3 | miss | miss (0 of 4) | 5-8 miss | 1,477.03 |
| 2 | 4-3-2-6 | 3-4-2-6 | **2nd** | 2 of 6 (1.5-1 fav) | 3/3 | **hit** | **hit** | **4-3 hit** | 4.97 |
| 3 | 6-4-2-3 | 8-6-11-3 | **2nd** | 5 of 10 (6.0-1) | 1/3 | miss | miss (2 of 4) | 6-4 miss | 274.77 |
| 4 | 9-5-2-6 | 5-9-7-10 | **2nd** | 2 of 9 (0.9-1 fav) | 2/3 | miss | miss (2 of 4) | **9-5 hit** | 42.07 |
| 5 | 3-2-7-8 | 3-9-7-2 | **1st** (3.7) | 1 of 10 | 2/3 | miss | miss (3 of 4) | 3-2 miss | 67.51 |
| 6 | 1-4-7-3 | 1-6-7-3 | **1st** (0.4 fav) | 1 of 6 | 2/3 | miss | miss (3 of 4) | 1-4 miss | 17.30 |
| 7 | 9-5-1-10 | 9-8-5-10 | **1st** (2.2 fav) | 1 of 9 | 2/3 | miss | miss (3 of 4) | 9-5 miss | 75.34 |
| 8 | 4-2-1-6 | 2-4-6-1 | **2nd** | 2 of 5 (1.1-1 fav) | 2/3 | miss | **hit** | **4-2 hit** | 1.07 |
| 9 | 3-2-10-6 | 10-2-6-3 | 4th | 3 of 9 (1.9-1 fav) | 2/3 | miss | **hit** | 3-2 miss | 4.98 |

**Model:** the #1 won 3 (R5, R6, R7) and was ITM in 7 of 9. $2 win on the #1:
**$18.60 on $18 (+3.3%)**. Top-3 overlap 16 of 27.
* Top two: the R2, R4 and R8 exactas ($4.90, $5.10, $4.40).
* Top three: the R2 trifecta ($7.85) and wheel ($4.97).
* Top four: the R2, R8 and R9 superfecta boxes ($4.97, $1.07, $4.98).

The payouts were low: the favourite won 6 of 9 (R2, R4, R6, R7, R8, R9).

* **R1 (maiden special weight):** first-time starter #10 Guidon (9.3-1, model
  8th of 9, cov 53%) won by 9. #4 Alotlikechocolate (12.9-1, model 5th) was
  2nd, and #3 Waittilnextyear (6.9-1, IND shipper, model last) 3rd. The
  model's #1, #5 Perfect Saint (2.1-1 fav; last race at DEL, missing), ran
  5th. The superfecta paid $1,477.03.
* **R3:** #8 Flotation Station (6.0-1, model 5th) held on. The 1.6-1
  favourite, #3 Josh's Dream (model 4th), was 4th.
* **R7:** after Uxmal scratched, the post-scratch #1 was #9 Simplexity, which
  was the base #1 too. He won as the favourite ($6.40).
* **R9:** high-confidence #3 One Sure Hit (2.3-1) weakened to 4th. #10
  Wolfcamp (1.9-1 fav, model 3rd) came from last (see Watch list).
* **Card log loss 0.6148 per starter (Brier 0.212)**, the fourth worst of the
  eleven name-matching-ON cards (11/07 0.643, 11/06 0.631, 11/05 0.622).

### Reranker

Three qualifying #1 changes tonight (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 3 | #4 V Cut (3.9-1) | 7th | #6 Jamesy's Empire (4.6-1) | **2nd** | 6.414 → 6.281 (better) |
| 4 | #5 Annie's Allie (0.9-1 fav) | **1st** | #9 Redriver Storm (2.3-1) | **2nd** | 5.087 → 5.473 (worse) |
| 5 | #2 That's Apriority (3.2-1 fav) | 4th | #3 Ole Mister (3.7-1) | **1st** ($9.40) | 5.747 → 5.700 (better) |
| 7 | #9 Simplexity | **1st** | #11 Uxmal | scratched | not qualifying (`both_ran = 0`) |

**Reranker review rule: 18 of 40** (reranked #1 4 W / 12 ITM, base #1 4 W
/ 7 ITM). Tonight the reranked #1 was ITM in all three qualifying races,
against one for the base #1. In R4 the base #1, Don's POD, won.

Card log loss **0.6050 (base) → 0.6148 (reranked) per starter**, worse
tonight. The reranker was better in R2, R3, R5 and R7, and worse in R1, R4,
R6, R8 and R9. Top-3 overlap: 16 reranked vs 15 base-only (R2: the reranked
3rd, #2 Brittany's Dream, ran 3rd; R1 and R9 were a wash).

Moves of more than 5pp:

| R | horse | base → final | rank among runners (base → final) | finished |
|---|---|---|---|---|
| 1 | #9 Not Behavin | 35.8 → 43.8 (+8.0) | 4 → 3 | 8th (7.2-1) |
| 1 | #10 Guidon | 26.0 → 20.5 (−5.4) | 6 → 8 | **1st** (9.3-1) |
| 2 | #2 Brittany's Dream | 40.7 → 48.2 (+7.5) | 5 → 3 | **3rd** (3.6-1) |
| 3 | #3 Josh's Dream | 35.6 → 40.7 (+5.0) | 4 → 4 | 4th (1.6-1 fav) |
| 4 | #7 Mo Kitty | 22.2 → 17.0 (−5.2) | 6 → 9 | **3rd** (26.9-1) |
| 6 | #3 Milliganmikeandme | 41.3 → 46.9 (+5.6) | 4 → 4 | 4th (11.9-1) |
| 9 | #3 One Sure Hit | 53.9 → 63.7 (+9.8) | 1 → 1 | 4th (2.3-1) |
| 9 | #4 Daat | 17.7 → 23.5 (+5.8) | 8 → 6 | 7th (16.9-1) |

1 of 8 went the right way (Brittany's Dream). The two it cut, Guidon and Mo
Kitty, both hit the board; Guidon won.

| span | races | #1 changed | reranked #1 W / ITM / $2 win | base-only #1 W / ITM / $2 win |
|---|---|---|---|---|
| 11/21 | 9 | 3 | 3 / 7 / $18.60 (+3.3%) | 3 / 5 / $13.00 (−27.8%) |
| 1.3.2 (10/22–11/21) | 154 | 28 | 40 / 104 / $219.80 (−28.6%) | 41 / 99 / $222.80 (−27.7%) |
| **Meet** | 206 | 33 | 57 / 133 / $330.60 (−19.8%) | 58 / 130 / $371.00 (−10.0%) |

`model_health --model dpv1.3.2-5track-stretch` (logged basis, top-pick
scratches excluded):
* **With-reranker 98/143 vs base-only 93/143** (+5; it was +3).
* Top pick ITM 68.5%, win 25.9%; show ROI −6.6%.
* **Alert:** "top pick ITM over last 29 races is 82.8%, above the 68%
  ceiling". This is the same hot-run check as on earlier cards. These are
  out-of-sample logged runs, so it is a hot run, not leakage.

## High-confidence #1 forward test, Test 1 (`tracking/high_conf_top1.csv`)

Three qualifiers, all logged pre-race:

| R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 6 | #1 Miss River Rat | 65.0 | 8/5 | 0.4 (fav) | **1st** | 2.80 | 2.20 |
| 8 | #4 He's Just Lucky | 74.1 | 8/5 | 1.4 | **2nd** | – | 3.00 |
| 9 | #3 One Sure Hit | 63.7 | 6/1 | 2.3 | 4th | – | – |

None was over 4-1 on final odds. On the morning line (reference only), R9
(6/1) was over 4-1, and it ran 4th.

**Test 1: 28 of 40.**
* 11 W, 20 ITM, 19 in the first two. Expected ITM from the logged P(ITM):
  18.59 (16.56 + 2.03 tonight).
* **$2 place: $63.10 on $56 (+12.7%)**. This is the deciding line (pass mark
  set 2026-11-21, PHASE_6D_ROADMAP).
* $2 win: $50.40 on $56 (−10.0%). Reported, not judged.
* Over-4-1 subset (final odds): still 3.
* **Test 1 passes if the last 12 qualifiers return more than $16.90 on their
  $24** (a place ROI better than −29.6% over those 12). As written in the
  roadmap, a pass only shows the result has not collapsed. Test 2 decides.

## Name matching ON: 11/05–11/21 vs the earlier 1.3.2 cards

Same basis as before: the record run, among starters, logged P(ITM) not
renormalised, #1 re-ranked among runners.

| card | name matching | races | starters | #1 W | #1 ITM | sum P(ITM) | ITM | P(ITM) LL | Brier | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.3.2 off (7 cards, 10/22–11/04) | off | 59 | 505 | 12 | 32 (54%) | 158.82 | 177 | 0.609 | 0.210 | $67.80 (−42.5%) |
| **11/21** | **on** | 9 | 73 | 3 | 7 | 23.24 | 27 | 0.6148 | 0.212 | $18.60 |
| 1.3.2 on (11 cards, 11/05–11/21) | on | 95 | 771 | 28 | 72 (76%) | 262.35 | 285 | **0.5972** | **0.206** | $152.00 (−20.0%) |

ON is still below OFF on log loss (0.5972 vs 0.609) and Brier. The read-only
paired OFF/ON check from the `-run.bak` files still decides it.

## Data issues on the model's top picks (`tracking/top_pick_data_issues.csv`)

* **R1 #5 Perfect Saint: stale last race.** His last race was DEL 10/02, a
  track with no data in the DB. His DB last race is EVD 5/09 (1 DB start), so
  PP days off 50 vs DB days 196. He ran 5th at 2.1-1 (fav).
* **R7:** the post-scratch #1 was #9 Simplexity, after the full-field #1 #11
  Uxmal (AE) was scratched. Simplexity won.
* The other seven had their last race in the DB (PP days off = DB days,
  15–82) and jockey and trainer history.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-11-21`)

Four flagged starters, **all from no-data tracks**. They match Doug's list.
Two more flagged on the PP scratched (R1 #6 Flashy Rich Deal, CD; R7 #11
Uxmal, EUR).

| R | horse | last race | model rank | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 1 | #3 Waittilnextyear | IND 7/27 (no DB history) | 9 of 9 | 18.7 | **3rd** | 6.9 |
| 1 | #5 Perfect Saint | DEL 10/02 | 1 of 9 | 47.9 | 5th | 2.1 (fav) |
| 4 | #10 Galene | BTP 10/02 (no DB history) | 8 of 9 | 22.0 | 4th | 10.9 |
| 6 | #7 Misty Mood | ARP 6/20 | 3 of 6 | 48.2 | **3rd** | 6.1 |

Tonight: **no-data tracks 4 starters, ITM 2 vs 1.4 expected, W 0 vs 0.5**;
data tracks 0.

| group (11/04–11/21) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 21 | 7 | 6.5 | 1 | 2.1 |
| no-data tracks | 52 | **24** | **16.4** | 4 | 5.3 |
| both | 73 | 31 | 22.9 | 5 | 7.4 |
| all other starters | 767 | 278 | 261.1 | 98 | 87.4 |

The no-data group is still well above its P(ITM) over the stretch (24 vs
16.4). The data-track group is on expectation. (The first tally run started
before the card was scored and left 11/21 out; this is the re-run. The
runbook now says to start it after `score_predictions.py`.)

## First-time starters

| R | first-time starters | finishes | model ranks | winner |
|---|---|---|---|---|
| 1 (MSW 35000) | #10 Guidon | **1st (9.3-1)** | 8th of 9 | **#10 Guidon (first-timer)** |

Tally: **15 maidens with first-time starters, a first-time starter won 6**
(R1 added). R9 (MCL 5000) had none.

## Low-coverage (<65%) horses

R1 #10 Guidon (53%, first-time starter) **1st**; R1 #3 Waittilnextyear (62%,
IND shipper, no DB history) **3rd**. Both were in the model's bottom two.

## Benchmarks: Don and Doug

* **Scratches on the lists:**
  * Don lost R1 #6 (his #1), R2 #7 (3rd), R6 #5 (2nd) and R8 #5 (4th).
  * Doug lost R1 #6 (his #1), R2 #7, R5 #11, R6 #5, R7 #7 and R8 #5.
* **The model's #1 matched** Don's #1 in R3, R6 and R8, and Doug's #1 in R2,
  R4 and R8. All three agreed only in R8 (the consensus).

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8-5-9 | 7th | 0/3 | 3-8-5 | **3rd** | 1/3 | 5-8-9-7 | 5th | 0/3 |
| 2 | 3-4-1 | **1st** | 2/3 | 4-3-6 | **2nd** | 2/3 | 4-3-2-6 | **2nd** | 3/3 |
| 3 | 6-3-2-8 | **2nd** | 1/3 | 2-6-3-5 | 6th | 1/3 | 6-4-2-3 | **2nd** | 1/3 |
| 4 | 5-9-2-10 | **1st** | 2/3 | 9-2-4-10 | **2nd** | 1/3 | 9-5-2-6 | **2nd** | 2/3 |
| 5 | 2-3-8-7 | 4th | 1/3 | 2-8-9 | 4th | 1/3 | 3-2-7-8 | **1st** | 2/3 |
| 6 | 1-3-4 | **1st** | 1/3 | 4-1-7 | 5th | 2/3 | 1-4-7-3 | **1st** | 2/3 |
| 7 | 1-9-5-8 | 7th | 2/3 | 8-9-1 | **2nd** | 2/3 | 9-5-1-10 | **1st** | 2/3 |
| 8 | 4-2-6 | **2nd** | 3/3 | 4-2-6 | **2nd** | 3/3 | 4-2-1-6 | **2nd** | 2/3 |
| 9 | 2-10-6-3 | **2nd** | 3/3 | 10-6-2-3 | **1st** | 3/3 | 3-2-10-6 | 4th | 2/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | top-3 wheel | super box | exacta box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 9 | **3** | **7** | **16/27** | 1 (R2 $4.97) | 3 (R2 $4.97, R8 $1.07, R9 $4.98) | 3 (R2 $4.90, R4 $5.10, R8 $4.40) | **$18.60 on $18 (+3.3%)** |
| Don | 9 | **3** | 6 | 15/27 | 2 (R8 $1.07, R9 $4.98) | 1 (R9 $4.98) | **4** (R2, R4, R8, R9 $11.20) | $11.60 on $18 (−35.6%) |
| Doug | 9 | 1 | 6 | **16/27** | 2 (R8 $1.07, R9 $4.98) | 1 (R9 $4.98) | 3 (R2, **R7 $30.30**, R8) | $5.80 on $18 (−67.8%) |

Don's and Doug's top three also hit the R8 and R9 trifectas ($3.45,
$16.20), and the model's top three hit the R2 trifecta ($7.85).

### Meet to date, by model version (re-ranked among runners, $2 win on #1)

| span | source | races | #1 W | #1 ITM | overlap | $2 win ROI |
|---|---|---|---|---|---|---|
| **11/05–11/21** (name matching ON) | Model | 95 | 28 | 72 (76%) | 162/285 | −20.0% |
| | Don | 95 | 27 | 59 (62%) | 163/285 | −15.4% |
| | Doug | 83 | 21 | 48 (58%) | 128/249 | −25.1% |
| **1.3.2** (10/22–11/21) | Model | 154 | 40 | 104 (68%) | 252/462 | −28.6% |
| | Don | 154 | 46 | 95 (62%) | 263/462 | −14.9% |
| | Doug | 140 | 40 | 84 (60%) | 218/420 | −19.5% |
| **1.3.1** (10/21) | Model | 8 | 2 | 4 (50%) | 15/24 | −40.0% |
| | Don | 8 | 3 | 5 (62%) | 13/24 | +13.7% |
| | Doug | 8 | 3 | 3 (38%) | 10/24 | +18.8% |
| **1.3.0** (10/10–10/17) | Model | 44 | 15 | 25 (57%) | 62/132 | +15.0% |
| | Don (from 10/14) | 35 | 12 | 21 (60%) | 54/105 | −2.3% |
| **Meet** (24 cards) | Model | 206 | 57 | 133 (65%) | 329/618 | −19.8% |
| | Don | 197 | 61 | 121 (61%) | 330/591 | −11.5% |
| | Doug | 148 | 43 | 87 (59%) | 228/444 | −17.4% |
| | Doug, without best guesses | 145 | 41 | 85 (59%) | 222/435 | −20.5% |

The meet $2 win lines ($330.60 model, $348.80 Don, $244.40 Doug) match the
ticket replay. It was re-run 11/21 night with the 11/21 card: 34 rows added,
all 703 earlier rows unchanged (`886a0ff`).

### Don's bets (`tracking/don_bets.csv`)

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R4 #5 Annie's Allie (ML 4/1) | – | **WON** at 0.9-1 (fav), $3.80 |
| EP4 R2–R5 | 3,4,7 / 2,3,6 / 2,5,9 / 2,3 (54 × $0.50) | $27 | lost in R3 (#8 Flotation Station, 6.0-1); the R2, R4 and R5 legs were right |
| LP4 R6–R9 | 1,5 / 1,5,9 / 2,4 / 2,6,10 (36 × $0.50) | $18 | **HIT twice**: 1-9-2-10 and 5-9-2-10, $30.65 each = **$61.30** |

$45 on the two Pick 4s, **$61.30 back** (+36.2%). The LP4 paid **two
combinations**: his R6 #5 Beulah K was scratched, and the track substitutes the
post-time favourite for a scratched horse in multi-race bets. So #5 became #1
Miss River Rat, who won (the chart's R6 leg is `1/5`). Both 1-9-2-10 and
5-9-2-10 won (confirmed by Doug, 11/21). In the EP4, the R2 leg's scratched
#7 likewise took the favourite #3 (on the ticket; won).

### Doug's bets (`tracking/doug_bets.csv`)

| track R | bet | ticket | cost | result |
|---|---|---|---|---|
| GP 9 | $2 show | #7 | $2.00 | lost (personal) |
| DMR 3 | $0.10 superfecta part-wheel | 1,4 / 1,4 / 1,3-6 / 1,3-6 (12) | $1.20 | **won $11.68** (+$10.48; personal) |
| FG 9 | $2 place | #8 | $2.00 | lost (personal) |
| **DED 7** | $0.10 superfecta box | 1,5,8,9 (24) | $2.40 | lost (9-8-5-10) |
| CT 4 | $0.10 superfecta wheel | 2,3,4 / 2,3,4 / 2,3,4 / ALL (18) | $1.80 | lost (personal) |
| **DED 8** | $0.10 superfecta key | 4 / 2,6 / ALL / ALL (12) | $1.20 | lost (2-4-6-1; the consensus key ran 2nd) |
| CT 5 | $1 exacta box | 6,7 | $2.00 | lost (personal) |

Day: **$12.60 wagered, $11.68 returned, −$0.92.** DED wagering is $3.60, so
**11/21 qualifies for the PP rebate.** The personal bets are kept out of DED
scoring and the replay.

**Bankroll** (`tracking/bankroll.csv`):
* From $69.06 after 11/20: −3.85 (11/21 PP, 7:28 AM) = $65.21.
* +3.85 (11/20 rebate, landed 11/21) = $69.06.
* GP −2.00; DMR −1.20 + 11.68; FG −2.00 = **$75.54, matching Doug's TwinSpires
  balance at 7:21 PM**.
* DED R7 −2.40, CT R4 −1.80, DED R8 −1.20, CT R5 −2.00 = **$68.14**.
* The 11/21 rebate (+$3.85) is logged when it lands.

## Watch list

| R | horse | watch | model rank (runners) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 3 | #10 Theboyz Warning | T Ronnie P. Ward | 7 of 10 | 15.8 | 10th | 21.2 |
| 4 | #12 She's a Target | T Ronnie P. Ward | – | – | scratched (AE) | – |

There were no watch-list horses on the card. Devin Magnon, Rylee Magnon and
W.B. Calhoun had no mounts or starters.

**Added from Doug's trip notes** (`watch_list.csv`):
* **R8 #4 He's Just Lucky.** Doug: hopped at the start, made the lead on the
  backstretch and was caught in the stretch. Chart: "hopped at the start,
  quickly rushed to the front, took the advantage around the turn, proved no
  match for the winner, but was a clear second". He led by a head in the
  stretch and was beaten 2 1/2, at 1.4-1.
* **R9 #10 Wolfcamp.** Doug: came from last on the backstretch to win by
  about a length. Chart: 9th of 9 at the 1/4, 7th at the 1/2, 4th in the
  stretch, **won by 2 1/4** (the chart margin is longer than Doug's
  "about a length"); "void of early speed, racing in the rear, moved up
  between horses around the second turn, made a wide rally, drove clear".
  1.9-1 fav, model 3rd, Doug's #1.

Meet tally after 11/21 (`watch_people_tally.csv`; logged record runs only):

| who | starts | W | ITM | logged sum P(ITM) | actual ITM | diff |
|---|---|---|---|---|---|---|
| T Ronnie P. Ward | 44 (+1) | 4 | 17 | 13.87 | 17 | +3.13 |
| J Devin H. Magnon | 34 | 4 | 10 | 10.83 | 10 | −0.83 |
| T Rylee Magnon | 11 | 1 | 2 | 3.67 | 2 | −1.67 |
| T W.B. Calhoun | 20 | 5 | 10 | 6.61 | 10 | +3.39 |

## Stablemate entries (`stablemate_tally.py`)

| R | trainer | runners (ML → final, finish) | backed one ahead? |
|---|---|---|---|
| 3 | Shelton Zenon, Sr. | #1 U Rascal U (12/1 → 22.6, 8th); #7 FJ's Flaco (15/1 → 48.7, 9th) | yes |
| 4 | Isai Gonzalez | #10 Galene (3/1 → 10.9, 4th); #4 Vern (12/1 → 42.3, 6th) | yes |
| 7 | Jonathan Wong | #9 Simplexity (5/2 → 2.2, **1st**); #1 Pathto Success (7/2 → 6.3, 7th) | yes |
| 9 | Samuel Breaux | #1 In Full Motion (15/1 → 20.3, 6th); #8 Biblical Stones (10/1 → 50.6, 8th) | yes |

**Meet (10/09–11/21): 110 races with a trainer running two or more.**
* In the 108 with different final odds, **the more heavily backed stablemate
  finished ahead in 73 (68%)**. For any two runners in the same race, the
  shorter price finished ahead **68%** of the time (4,798 of 7,051).
* Backed ones: 24 W / 52 ITM of 108 ($2 win $207.40 on $216). Others: 7 W /
  23 ITM ($304.80 on $216).
* There is still no sign of a stable edge either way.

## Things that look off

1. **Don's LP4 paid two combinations, $61.30** (confirmed by Doug: the track
   substitutes the post-time favourite for a scratched horse in multi-race
   bets). The ticket replay and `bet_type_hits.py` now grade Pick 3/4/5 tickets
   the same way (see `DED_ticket_replay.md`).
2. **Fourteen scratches, including four model top-two horses**: R4 #1 Ry Ry,
   R5 #11 Louisiana Native, R8 #5 Double Salty, and the reranked R7 #1 Uxmal
   (an also-eligible). The reranker's R7 change could not be judged.
3. **The reranker's two big cuts both hit the board** (Guidon won R1, Mo
   Kitty 3rd in R4), and the card log loss was worse with it (0.6148 vs
   0.6050). Its #1 changes still went 3 for 3 ITM. This is one card; the rule
   is judged at 40 races (18 now).
4. **New untracked file `chart_download_log_20261121.csv` in the repo root.**
   The chart archive is paused to ≥11/27. Doug to check; it is not touched
   here.
5. The `-run.bak.partial` from 11/18
   (`scripts/racing_full.db.ded1110-run.bak.partial`) is still on disk,
   waiting on Doug.

## Queued (not started)

* **Next card: Tuesday 11/24, first post 1:30 PM.** Thanksgiving week: DED
  races Tuesday and Wednesday afternoons. Build it (B + C) that morning once
  Doug sends the PP file name. Side-by-side streak 6 of 14.
* High-confidence Test 1: 28 of 40. Then Test 2 (60 fresh races, paper $2
  place), per PHASE_6D_ROADMAP.
* Read-only paired name-matching OFF/ON check, now on 11/05–11/21, from the
  `-run.bak` files.
* PP-date recency fix (top of the queue; needs the OFF/ON validation first).
* First-time-starter maiden check (15 maidens with first-time starters; a
  first-time starter won 6).
* MNR 10/05 chart: retry after 11/21 (now due). MNR 11/08–11/11 charts are
  on disk (chart archive) and held: live-DB gaps, not loaded.
