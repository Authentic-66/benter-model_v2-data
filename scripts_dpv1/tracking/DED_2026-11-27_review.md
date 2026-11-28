# DED 2026-11-27 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y). Twenty-first
card on 1.3.2, **fourteenth with name matching ON**. One logged run, the
record: `generated_at = 2026-11-27T09:23:16`, pre-race, bridged, 76 rows
(full fields), committed in `5a56ec1` (`picks/DED_2026-11-27_20261127-0923.*`).
Side-by-side run 11/27 after the build: clean, **streak 9 of 14**.

Scored 2026-11-28, from the chart Doug downloaded by hand. Read-only on the
live model.

## Pre-race

* **Model:** logged 09:23 CST. **Reranker #1 change in R1**; high-confidence
  qualifiers **R3 #3, R4 #2, R5 #6, R6 #2, R7 #3** (Test 1 #34–38).
* **Don:** picks, POD (R8 #7 Mo's Little Darlin), EP4 and LP4, posted on X
  in the morning, before post.
* **Doug:** picks sent **2:56 PM CT**. The chart's first off time is R1 at
  **4:43 PM** (chart off times are CT, as on 11/20), so **all 9 races are
  valid**; none is "not before post". The MISSING rows were replaced. No
  11/27 sheet in `DED_Picks.xlsx`. R3 4th pick = #7 (seven-horse field,
  confirmed by Doug).
* **Consensus: none.** No race had the same post-scratch #1 for all three
  (closest: R1 model/Doug #4, Don #2; R2 model/Don #6, Doug #3; R5
  model/Don #6, Doug #5; R6 model/Doug #2, Don #8; R8 Don/Doug #7, model #1;
  R9 model/Don #10, Doug #6). Nothing added to `consensus_top1.csv`.
* **Scratches (from the chart), 7:**
  * R2 #1 Ocean Jackpot (vet): the model's 4th.
  * R5 #7 Autism Authentic (vet; first-time starter): Don's 4th, the
    model's 5th.
  * R6 #9 Dulce Lorefiche (vet): on no list.
  * R8 #8 Mischief Angel (stewards): on no list.
  * R9 #4 Tito (vet); #11 Carrythe Flag and #12 Sergeant Slew (also-eligibles,
    not drawn in). Carrythe Flag was Don's 3rd and the model's 3rd.
  * No high-confidence qualifier, no model #1 and none of Doug's picks
    scratched.
* **Late jockey changes: none.** Every chart rider matched
  `pp_entries_raw.pp_jockey`. Nothing added to `late_jockey_changes.csv`.

## Load (2026-11-28)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED112726USA.pdf`:
  * `backup verified: racing_full.db.pre-ded1127res.bak`.
  * `+9r 69e (purged 76 first) [replaced a pre-race card]`, `"errors": 0`.
  * `loaded: DED 2026-11-27 9 races, 69 entries, 69 with a finish; replaced a
    pre-race card of 76 entries`. 76 − 69 = the 7 scratches.
* **R4 DQ:** `disqualified:pgm=1`, `official:1of1_applied:tote`. #1 Izzy's
  Baby Boy (14.4-1) crossed first and was placed 2nd; **#2 Kingscote (the
  model's #1) was paid as the winner** ($5.40 / $3.60 / $2.40).
  `official_finish_pos` = tote order. No DNFs, dead heats or non-betting
  starters (R2 #10 Runhappy d'Oro "stumbled, bled", eased, 9th of 9, with a
  finish).
* Pick payouts (per $0.50):

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 1/6-4-2-5 | 715.50 |
  | Pick 5 (early) | R1–R5 | 2-1/6-4-2-5 | 4,928.70 |
  | Pick 4 (late) | R6–R9 | 2-6-4-10 | 90.40 |
  | Pick 5 (late) | R5–R9 | 5-2-6-4-10 | 368.35 |

  `1/6`: R2's scratched #1 with the post-time favourite #6, who won. The R9
  AE scratches are not printed in the late Pick 4 (scratched before wagering
  opened; the favourite #10 won anyway).
* `score_predictions.py --track DED --date 2026-11-27`: 9 races, 69 rows
  scored (3,179 total), 7 scratched. Top pick ITM 8 of 9, WIN 4 of 9, show
  ROI +5.6%.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | top-3 wheel | super box | exacta box | superfecta |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 4-2-5-8 | 2-6-1-4 | 4th (2.8 fav) | 2 of 8 (4.8-1) | 1/3 | miss | miss (2 of 4) | 4-2 miss | 44.58 |
| 2 | 6-3-4-7 | 6-5-2-8 | **1st** (0.5 fav) | 1 of 9 | 1/3 | miss | miss (1 of 4) | 6-3 miss | 20.38 |
| 3 | 3-2-7-4 | 4-6-3-2 | **3rd** (0.6 fav) | 4 of 7 (14.7-1) | 1/3 | miss | miss (3 of 4) | 3-2 miss | 108.73 |
| 4 | 2-3-6-8 | 2-1-4-6 | **1st** (1.7 fav, DQ) | 1 of 8 | 1/3 | miss | miss (2 of 4) | 2-3 miss | 112.61 |
| 5 | 6-5-2-4 | 5-6-8-2 | **2nd** (0.5 fav) | 2 of 7 (3.0-1) | 2/3 | miss | miss (3 of 4) | **6-5 hit** | 14.08 |
| 6 | 2-8-1-5 | 2-4-7-3 | **1st** (1.2 fav) | 1 of 8 | 1/3 | miss | miss (1 of 4) | 2-8 miss | 55.88 |
| 7 | 3-6-1-4 | 6-4-3-1 | **3rd** (4.1) | 2 of 6 (2.6-1) | 2/3 | miss | **hit** | 3-6 miss | 6.24 |
| 8 | 1-6-7-5 | 4-1-7-6 | **2nd** (1.1 fav) | 5 of 7 (7.4-1) | 2/3 | miss | miss (3 of 4) | 1-6 miss | 31.61 |
| 9 | 10-6-7-2 | 10-3-6-7 | **1st** (0.9 fav) | 1 of 9 | 2/3 | miss | miss (3 of 4) | 10-6 miss | 21.26 |

**Model:** the #1 won 4 (R2, R4, R6, R9) and was ITM in 8 of 9 (only R1's
reranked #1 missed). $2 win on the #1: **$16.60 on $18 (−7.8%)**: four
short-priced winners. **Top-3 overlap 13 of 27**, the low end.
* Top two: the R5 exacta ($7.20).
* Top four: the R7 superfecta box ($6.24).
* No trifecta or wheel: in six races a long shot (R2 #2 59.6-1, R3 #6 9.9-1,
  R4 #4 13.3-1, R6 #4 33.3-1 and #7, R9 #3 24.7-1) took a top-three place.
* Pick 3 (top two, re-ranked): R4–R6 ($25.00) and R5–R7 ($25.70).

* **R3:** high-confidence #3 Dolabella (85.3, 0.6-1 fav) was 3rd; #2
  Bandit's Escape (83.4, 2.5-1) 4th. #4 Gab (14.7-1, model 4th) won; exacta
  $186.80. #7 Factor the Charlie, a first-time starter at 53% coverage, was
  the model's 3rd (63.0) and ran last.
* **R4:** Kingscote "steadied" and was 2nd past the post; won on the DQ.
* **R8:** #4 Sayyoulovemebaby (7.4-1, model 5th) went wire to wire.
* **Card log loss 0.6369 per starter (Brier 0.222)**, the second weakest of
  the 14 name-matching-ON cards (11/07 0.6430).

### Reranker

One qualifying #1 change (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 1 | #2 Goldie's Moon (4.8-1) | **1st** ($11.60) | #4 KG's Magic (2.8-1 fav) | 4th | 5.407 → 5.517 (worse) |

**Reranker review rule: 24 of 40** (reranked #1 5 W / 16 ITM, base #1 7 W /
11 ITM).

Card log loss **0.6447 (base) → 0.6369 (reranked) per starter**, better
overall (R9 5.0 → 4.2 does most of it); worse in R1–R4 and R7. Top-3
overlap 13 reranked vs 13 base-only (R1 base had #2 Goldie's Moon, the
winner; R8 base had #4, the winner, rr had #7, 3rd; R9 rr #7 4th vs base #2
6th).

Moves of more than 5pp:

| R | horse | base → final | rank among runners (base → final) | finished |
|---|---|---|---|---|
| 2 | #3 Grazed | 37.5 → 42.7 (+5.2) | 3 → 2 | 5th (5.1-1) |
| 3 | #3 Dolabella | 79.7 → 85.2 (+5.6) | 1 → 1 | **3rd** (0.6-1 fav) |
| 3 | #1 Laura's Custom | 23.6 → 17.7 (−5.9) | 4 → 6 | 6th (36.6-1) |
| 4 | #2 Kingscote | 54.4 → 62.2 (+7.9) | 1 → 1 | **1st** (1.7-1 fav) |
| 4 | #1 Izzy's Baby Boy | 36.3 → 30.3 (−6.0) | 4 → 6 | **2nd** (DQ from 1st, 14.4-1) |
| 5 | #5 K R Maximus | 57.5 → 66.5 (+9.0) | 2 → 2 | **1st** (3.0-1) |
| 7 | #5 Varinisi | 39.0 → 44.3 (+5.4) | 5 → 5 | 5th (12.6-1) |
| 8 | #1 Memory Maker | 53.3 → 59.3 (+6.0) | 1 → 1 | **2nd** (1.1-1 fav) |
| 9 | #6 Take This City | 35.3 → 42.5 (+7.2) | 2 → 2 | **3rd** (2.9-1) |
| 9 | #3 Big Roux | 18.1 → 25.6 (+7.5) | 6 → 5 | **2nd** (24.7-1) |
| 9 | #5 Stormcatholic Spot | 16.9 → 11.4 (−5.5) | 7 → 7 | 9th (75.3-1) |

8 of 11 went the right way (Grazed, Varinisi and the Izzy's Baby Boy cut
are the exceptions).

| span | races | #1 changed | reranked #1 W / ITM / $2 win | base-only #1 W / ITM / $2 win |
|---|---|---|---|---|
| 11/27 | 9 | 1 | 4 / 8 / $16.60 (−7.8%) | 5 / 9 / $28.20 (+56.7%) |
| 1.3.2 (10/22–11/27) | 179 | 34 | 51 / 124 / $270.40 (−24.5%) | 54 / 119 / $291.80 (−18.5%) |
| **Meet** | 231 | 39 | 68 / 153 / $381.20 (−17.5%) | 71 / 150 / $440.00 (−4.8%) |

`model_health --model dpv1.3.2-5track-stretch` (logged basis, top-pick
scratches excluded):
* **With-reranker 118/168 vs base-only 113/168** (+5; it was +6 after 11/25).
* Top pick ITM 70.2%, win 28.6%; show ROI −4.3%.
* **Alert:** "top pick ITM over last 29 races is 79.3%, above the 68%
  ceiling". Same hot-run check as on earlier cards; out-of-sample logged
  runs, so a hot run, not leakage.

## High-confidence #1 forward test, Test 1 (`tracking/high_conf_top1.csv`)

Five qualifiers, logged pre-race; none scratched:

| # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 34 | 3 | #3 Dolabella | 85.3 | 9/5 | 0.6 (fav) | **3rd** | – | – |
| 35 | 4 | #2 Kingscote | 62.2 | 5/1 | 1.7 (fav) | **1st** (DQ of #1) | 5.40 | 3.60 |
| 36 | 5 | #6 Bravo Lima | 69.9 | 9/5 | 0.5 (fav) | **2nd** | – | 2.10 |
| 37 | 6 | #2 Vineaux | 63.2 | 5/2 | 1.2 (fav) | **1st** | 4.40 | 3.00 |
| 38 | 7 | #3 Alyse Parker | 68.8 | 3/1 | **4.1** | **3rd** | – | – |

All five were ITM; two 3rds paid nothing to place. Alyse Parker went off at
4.1-1, so she joins the **over-4-1 subset (final odds): now 4**. On the
morning line (reference only), Kingscote (5/1) was over 4-1.

**Test 1: 38 of 40.**
* 15 W, 29 ITM, 24 in the first two. Expected ITM from the logged P(ITM):
  25.51 (22.02 + 3.49 tonight).
* **$2 place: $76.70 on $76 (+0.9%)**, the deciding line (+$8.70 on $10
  tonight).
* $2 win: $70.00 on $76 (−7.9%). Reported, not judged.
* **For a place ROI above 0 at 40, the last 2 qualifiers need more than
  $3.30 back on their $4** (e.g. one placing at a typical $3.30+ price, or
  both placing). Test 2 is cancelled (11/22), so this is for the record, not
  edge evidence (`project_high_conf_pass_mark`).

## Consensus (`tracking/consensus_top1.csv`)

None tonight (see Pre-race). File unchanged: **31 graded, 11 W, 22 ITM**.

## Name matching ON: 11/05–11/27 vs the earlier 1.3.2 cards

| card | name matching | races | starters | #1 W | #1 ITM | sum P(ITM) | ITM | P(ITM) LL | Brier | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.3.2 off (7 cards, 10/22–11/04) | off | 59 | 505 | 12 | 32 (54%) | 158.82 | 177 | 0.609 | 0.210 | $67.80 (−42.5%) |
| 11/25 | on | 8 | 61 | 4 | 7 | 22.25 | 24 | 0.5281 | 0.173 | $16.40 |
| **11/27** | **on** | 9 | 69 | 4 | 8 | 25.52 | 27 | 0.6369 | 0.222 | $16.60 |
| 1.3.2 on (14 cards, 11/05–11/27) | on | 120 | 963 | 39 | 92 (77%) | 333.38 | 360 | **0.5961** | **0.205** | $202.60 (−15.6%) |

ON is still below OFF on log loss (0.5961 vs 0.609) and Brier. The read-only
paired OFF/ON check from the `-run.bak` files still decides it.

## Data issues on the model's top picks (`tracking/top_pick_data_issues.csv`)

None. All nine post-scratch #1s had their last race in the DB (PP days off =
DB days, 9–79; R4 Kingscote's last race was LAD 9/09) and jockey and trainer
history.

## Missing-last-race horses (`missing_last_race_tally.py`, run after scoring)

Two flagged starters, **both from no-data tracks**; no data-track gaps.
The run's `cards:` line includes 11-27 (started after scoring).

| R | horse | last race | model rank | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 4 | #8 Holiday Fantasy | EUR 11/01 | 4 of 8 | 35.4 | 7th | 8.8 |
| 5 | #2 Fifth Prince | KD 9/06 | 3 of 7 | 35.6 | 4th | 32.1 |

Tonight: **no-data tracks 2 starters, ITM 0 vs 0.7 expected, W 0 vs 0.2**;
data tracks 0. Third card running with the no-data group at or below
expectation (2 vs 2.2, 0 vs 1.4, 0 vs 0.7).

| group (11/04–11/27) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 21 | 7 | 6.5 | 1 | 2.1 |
| no-data tracks | 65 | **26** | **20.7** | 4 | 6.7 |
| both | 86 | 33 | 27.2 | 5 | 8.8 |
| all other starters | 946 | 351 | 327.9 | 123 | 109.8 |

The no-data group is still above its P(ITM) over the stretch (26 vs 20.7;
the gap narrows again, from +6.0 to +5.3). The data-track group is
unchanged.

## First-time starters

| R | first-time starters | finishes | model ranks | winner |
|---|---|---|---|---|
| 3 (MSW 43000) | #7 Factor the Charlie | 7th (7.2-1) | **3rd** of 7 (63.0, cov 53%) | #4 Gab |
| 5 (MSW 35000) | #8 Asterion, #3 Cowboy Love (#7 Autism Authentic scratched) | **3rd** (8.8-1), 7th (35.5-1) | 6th, 7th of 7 | #5 K R Maximus |

Tally: **20 maidens with first-time starters, a first-time starter won 6**
(none tonight). R9 (MCL 16000) had none.

R3 is worth a look: a first-time starter at 53% coverage ranked 3rd with
P(ITM) 63.0, above the 60% high-confidence line (he was not the #1, so not a
qualifier). The lift came from trainer first-time-starter stats.

## Low-coverage (<65%) horses

Three, all first-time starters: R3 #7 Factor the Charlie (53%) 7th; R5 #8
Asterion (53%) **3rd**, #3 Cowboy Love (53%) 7th.

## Benchmarks: Don and Doug

* **Scratches on the lists** (re-ranked among runners): Don lost R5 #7 (4th)
  and R9 #11 (3rd). Doug lost none (he picked after the scratches).
* **The model's #1 matched** Don's #1 in R2, R3, R5 and R9, and Doug's in R1
  and R6. Don and Doug matched in R4 and R8. No three-way match.

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2-7-1-4 | **1st** | 2/3 | 4-1-8-2 | 4th | 1/3 | 4-2-5-8 | 4th | 1/3 |
| 2 | 6-3-8-5 | **1st** | 1/3 | 3-6-5-7 | 5th | 2/3 | 6-3-4-7 | **1st** | 1/3 |
| 3 | 3-2-7-6 | **3rd** | 1/3 | 2-3-6-7 | 4th | 2/3 | 3-2-7-4 | **3rd** | 1/3 |
| 4 | 5-3-4-2 | 5th | 1/3 | 5-4-6-8 | 5th | 1/3 | 2-3-6-8 | **1st** | 1/3 |
| 5 | 6-5-8 | **2nd** | 3/3 | 5-6-8-4 | **1st** | 3/3 | 6-5-2-4 | **2nd** | 2/3 |
| 6 | 8-2-5-1 | 5th | 1/3 | 2-5-7-8 | **1st** | 2/3 | 2-8-1-5 | **1st** | 1/3 |
| 7 | 6-4-1-3 | **1st** | 2/3 | 4-3-1-6 | **2nd** | 2/3 | 3-6-1-4 | **3rd** | 2/3 |
| 8 | 7-1-6-4 | **3rd** | 2/3 | 7-4-1-6 | **3rd** | 3/3 | 1-6-7-5 | **2nd** | 2/3 |
| 9 | 10-7-6 | **1st** | 2/3 | 6-10-7-2 | **3rd** | 2/3 | 10-6-7-2 | **1st** | 2/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | top-3 wheel | super box | exacta box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 9 | 4 | **8** | 13/27 | 0 | 1 (R7 $6.24) | 1 (R5 $7.20) | $16.60 (−7.8%) |
| Don | 9 | 4 | 7 | 15/27 | 1 (R5 $14.08) | **2** (R7 $6.24, R8 $31.61) | **2** (R5 $7.20, R7 $11.00) | **$25.60 (+42.2%)** |
| Doug | 9 | 2 | 5 | **18/27** | **2** (R5 $14.08, R8 $31.61) | **2** (R7 $6.24, R8 $31.61) | 1 (R5 $7.20) | $12.40 (−31.1%) |

Doug's top three also hit the R5 and R8 trifectas ($11.60, $50.40).

### Meet to date, by model version (re-ranked among runners, $2 win on #1)

| span | source | races | #1 W | #1 ITM | overlap | $2 win ROI |
|---|---|---|---|---|---|---|
| **11/05–11/27** (name matching ON) | Model | 120 | 39 | 92 (77%) | 207/360 | −15.6% |
| | Don | 120 | 39 | 77 (64%) | 207/360 | −5.6% |
| | Doug | 108 | 29 | 63 (58%) | 171/324 | −23.6% |
| **1.3.2** (10/22–11/27) | Model | 179 | 51 | 124 (69%) | 297/537 | −24.5% |
| | Don | 179 | 58 | 113 (63%) | 307/537 | −8.4% |
| | Doug | 165 | 48 | 99 (60%) | 261/495 | −19.4% |
| **1.3.1** (10/21) | Model | 8 | 2 | 4 (50%) | 15/24 | −40.0% |
| | Don | 8 | 3 | 5 (62%) | 13/24 | +13.7% |
| | Doug | 8 | 3 | 3 (38%) | 10/24 | +18.8% |
| **1.3.0** (10/10–10/17) | Model | 44 | 15 | 25 (57%) | 62/132 | +15.0% |
| | Don (from 10/14) | 35 | 12 | 21 (60%) | 54/105 | −2.3% |
| **Meet** (27 cards) | Model | 231 | 68 | 153 (66%) | 374/693 | −17.5% |
| | Don | 222 | 73 | 139 (63%) | 374/666 | −6.6% |
| | Doug | 173 | 51 | 102 (59%) | 271/519 | −17.6% |
| | Doug, without best guesses | 170 | 49 | 100 (59%) | 265/510 | −20.2% |

The meet $2 win lines ($381.20 model, $414.60 Don, $285.00 Doug) match the
ticket replay, re-run 11/28 with the 11/27 card: 34 rows added (model 12, Don
11, Doug 11), all 805 earlier rows unchanged.

### Don's bets (`tracking/don_bets.csv`)

Graded under the pick scratch rule (a scratched horse runs as the post-time
favourite; lists as made).

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #7 Mo's Little Darlin (ML 4/1) | – | lost, 3rd at 3.8-1, "speed, no late kick" |
| EP4 R2–R5 | 3,6,8 / 2,3 / 3,5 / 5,6,8 (36 × $0.50) | $18 | **lost in R3** (#4 Gab, 14.7-1); R2 (#6), R4 (#2) and R5 (#5) legs right. Paid $715.50 |
| LP4 R6–R9 | 2,5,8 / 1,4,6 / 1,7 / 6,7,10,11 (72 × $0.50) | $36 | **lost in R8** (#4 Sayyoulovemebaby, 7.4-1); R6 (#2) and R7 (#6) right. R9: his #11 Carrythe Flag scratched → favourite #10, who won (and #10 was on the leg too). Paid $90.40 |

$54 on the two Pick 4s, $0 back. No ticket horse in the EP4 scratched.

### Doug's bets and bankroll

From Doug's TwinSpires history (sent 11/28), logged in `doug_bets.csv` and
`bankroll.csv` with the 11/24 and 11/25 bets. All lost:

| date | R | bet | cost | result |
|---|---|---|---|---|
| 11/24 | 5 | $0.10 super 1-3/1-3/1-3/1-8 (30) | $3.00 | lost (2-4-8-3) |
| 11/24 | 8 | $1 exacta box 1,10 | $2.00 | lost (1-8) |
| 11/25 | 5 | $1 exacta box 1,4 | $2.00 | lost (5-3) |
| 11/25 | 8 | $0.10 super 1,4/1,4/6,8,9/1,3-6,8-10 (30) | $3.00 | lost (5-6-10-1) |
| 11/27 | 2 | $1 exacta box 3,6 | $2.00 | lost (6-5) |
| 11/27 | 6 | $0.10 super 2,5,8 ×3 / 1-8 (30) | $0 | **cancelled** by Doug 7:18 PM (would have lost, 2-4-7-3) |

PP files: −$3.85 on 11/25 (11:16 AM) and 11/27 (8:55 AM); refunds +$3.85 on
11/25 3:27 AM (11/24 file) and 11/26 3:38 AM (11/25 file).

**Bankroll $47.54 = TwinSpires (Doug, 11/28 8:34 AM CT): RECONCILE CLOSED.**
59.54 − 5.00 + 3.85 − 3.85 − 2.00 − 3.00 + 3.85 − 3.85 − 2.00 = 47.54, no
difference. **11/27 rebate (+$3.85) pending** ($2.00 on the DED card
qualifies); log it when Doug confirms it posted. The refund rule (credited
around 3:30–5:40 AM the morning after each day he bets at least $2 on the
card; 11/20, 11/21, 11/22, 11/25, 11/26 seen) is noted in `bankroll.csv`.

## Watch list

| R | horse | watch | model rank (runners) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 1 | #3 Fiji's Deal | T Ronnie P. Ward | 8 of 8 | 14.7 | 6th | 25.1 |

No watch-list horses ran. Devin Magnon, Rylee Magnon and W.B. Calhoun had no
mounts or starters.

Meet tally after 11/27 (`watch_people_tally.csv`; logged record runs only):

| who | starts | W | ITM | logged sum P(ITM) | actual ITM | diff |
|---|---|---|---|---|---|---|
| T Ronnie P. Ward | 47 (+1) | 4 | 17 | 14.44 | 17 | +2.56 |
| J Devin H. Magnon | 34 | 4 | 10 | 10.83 | 10 | −0.83 |
| T Rylee Magnon | 11 | 1 | 2 | 3.67 | 2 | −1.67 |
| T W.B. Calhoun | 20 | 5 | 10 | 6.61 | 10 | +3.39 |

## Stablemate entries (`stablemate_tally.py`)

| R | trainer | runners (ML → final, finish) | backed one ahead? |
|---|---|---|---|
| 3 | Judy Beavin | #4 Gab (9/2 → 14.7, **1st**); #5 Everybody (10/1 → 29.8, 5th) | yes |
| 3 | Lee Thomas | #3 Dolabella (9/5 → 0.6, **3rd**); #7 Factor the Charlie (6/1 → 7.2, 7th) | yes |
| 4 | Ruperto Urbina | #4 Beach Blanket (10/1 → 13.3, **3rd**); #1 Izzy's Baby Boy (12/1 → 14.4, **2nd**, DQ from 1st) | no |
| 6 | Phillip Dison | #3 Cozzino (10/1 → 7.1, 4th); #4 Zyanaro (8/1 → 33.3, **2nd**) | no |
| 6 | Juan Larrosa | #8 Double Deals (7/2 → 3.2, 5th); #5 First Flame (9/2 → 10.1, 7th) | yes |

**Meet (10/09–11/27): 121 races with a trainer running two or more.**
* In the 119 with different final odds, **the more heavily backed stablemate
  finished ahead in 79 (66%)**. For any two runners in the same race, the
  shorter price finished ahead **68%** of the time (5,266 of 7,701).
* Backed ones: 26 W / 58 ITM ($2 win $245.00 on $238). Others: 8 W / 28 ITM
  ($381.00 on $238).
* Still no sign of a stable edge either way.

## Things that look off

1. **Second-weakest log loss of the name-matching-ON run (0.6369; 11/07
   0.6430)** on a night the
   #1 was ITM 8 of 9: long shots filled top-three places in six races, and
   the model's 2nd–4th were off the board often (R3 #2 at 83.4 4th, R6 #8 at
   47.8 5th).
2. **R3 first-time starter at 63.0 P(ITM)** (53% coverage, trainer
   first-time-starter lift), ranked above two horses with form; ran last.
   Goes into the queued first-time-starter maiden check.
3. **R1 reranker change cost the winner** (base #1 Goldie's Moon $11.60).
   The meet base-only win line ($440.00, −4.8%) is now $58.80 ahead of the
   reranked one ($381.20); the ITM line still favours the reranker (153 vs
   150). The review rule decides at 40 (24 now).
4. `scripts/racing_full.db.ded1110-run.bak.partial` and Doug's uncommitted
   `DED_Picks.xlsx` are still left as they were.

## Queued (not started)

* Test 1: 38 of 40 (the last 2 need > $3.30 place back on $4).
* Reranker review: 24 of 40.
* Read-only paired name-matching OFF/ON check (now 11/05–11/27).
* PP-date recency fix; first-time-starter maiden check (20 maidens, 6 won).
* 11/27 PP rebate (+$3.85) when Doug confirms.
