# DED 2026-11-28 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y). Twenty-second
card on 1.3.2, **fifteenth with name matching ON**. One logged run, the
record: `generated_at = 2026-11-28T08:50:48`, pre-race, bridged, 66 rows
(full fields), committed in `2a93a68` (`picks/DED_2026-11-28_20261128-0850.*`).
Side-by-side run 11/28 after the build: clean, **streak 10 of 14** (not
re-run).

Scored 2026-11-29, from the chart Doug downloaded by hand. Read-only on the
live model.

**Test 1 ended tonight and FAILED: $79.50 place back on $80 over 40 bets
(−0.6%), against a pass mark above 0%.** See the Test 1 section.

## Pre-race

* **Model:** logged 08:50 CST. **Reranker #1 changes in R3, R4 and R6.**
  Seven high-confidence #1s: **R1 #6 = Test 1 #39, R2 #1 = #40** (the last
  two); R3, R4, R5, R7 and R8 = post-test #1–5 (`high_conf_post_test.csv`).
* **Don:** picks, POD (R3 #6 Flashy Rich Deal), EP4 and LP4, posted on X in
  the morning, before post.
* **Doug:** R1–R2 sent **4:23 PM CT**, R3–R9 **4:41 PM CT**. The chart's
  first off time is R1 at **4:43 PM** (scheduled 4:40), so **all 9 races are
  valid**; none is "not before post". The MISSING rows were replaced.
* **Consensus: R1 #6, R2 #1, R4 #8, R8 #2** (as expected). The only
  scratches were in R9, so all four still hold after scratches.
* **Scratches (from the chart), 2, both R9 (vet):** #1 Lucky Bead Lady (the
  model's 5th) and #8 Glistening Gal (the model's 7th). On no one's list; no
  high-confidence qualifier or model #1 scratched.
* **Late jockey change, 1:** R4 #1 Topofthe Rock, PP Adrian B. Ramos → rode
  David Cardoso (the model's 6th, 7th at 31.2-1). Every other chart rider
  matched `pp_entries_raw.pp_jockey`. Logged in `late_jockey_changes.csv`.

## Load (2026-11-29)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED112826USA.pdf`:
  * `backup verified: racing_full.db.pre-ded1128res.bak`.
  * `+9r 64e (purged 66 first) [replaced a pre-race card]`, `"errors": 0`.
  * `loaded: DED 2026-11-28 9 races, 64 entries, 64 with a finish; replaced a
    pre-race card of 66 entries`. 66 − 64 = the 2 scratches.
* No DQs, DNFs, dead heats or non-betting starters. R4 #5 Briterdayzahead
  set a new track record (4f).
* Pick payouts (per $0.50):

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 5-3-5-5 | 45.25 |
  | Pick 5 (early) | R1–R5 | 4-5-3-5-5 | 333.85 |
  | Pick 4 (late) | R6–R9 | 1-1-2-2 | 83.35 |
  | Pick 5 (late) | R5–R9 | 5-1-1-2-2 | 215.00 |

* `score_predictions.py --track DED --date 2026-11-28`: 9 races, 64 rows
  scored (3,243 total), 2 scratched. Top pick ITM 6 of 9, WIN 3 of 9, show
  ROI −19.4%.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | top-3 wheel | super box | exacta box | superfecta |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-3-7-4 | 4-6-7-3 | **2nd** (1.3) | 4 of 7 (6.1-1) | 2/3 | miss | **hit** | 6-3 miss | 13.25 |
| 2 | 1-2-6-5 | 5-7-2-3 | 7th (1.5 fav) | 4 of 7 (3.4-1) | 1/3 | miss | miss (2 of 4) | 1-2 miss | 50.02 |
| 3 | 3-2-6-1 | 3-5-2-4 | **1st** (1.3 fav) | 1 of 7 | 2/3 | miss | miss (2 of 4) | 3-2 miss | 12.15 |
| 4 | 8-5-7-4 | 5-3-7-4 | 5th (4.8) | 2 of 8 (1.2-1 fav) | 2/3 | miss | miss (3 of 4) | 8-5 miss | 13.86 |
| 5 | 6-7-1-5 | 5-1-6-7 | **3rd** (2.1 fav) | 4 of 7 (3.2-1) | 2/3 | miss | **hit** | 6-7 miss | 12.25 |
| 6 | 3-7-2-1 | 1-2-4-3 | 4th (13.8) | 4 of 8 (1.8-1) | 1/3 | miss | miss (3 of 4) | 3-7 miss | 23.35 |
| 7 | 1-7-6-4 | 1-2-7-6 | **1st** (4.4) | 1 of 7 | 2/3 | miss | miss (3 of 4) | 1-7 miss | 13.88 |
| 8 | 2-1-4-7 | 2-1-7-5 | **1st** (0.9 fav) | 1 of 7 | 2/3 | miss | miss (3 of 4) | **2-1 hit** | 10.30 |
| 9 | 3-2-7-5 | 2-3-4-5 | **2nd** (1.4 fav) | 2 of 6 (1.8-1) | 2/3 | miss | miss (3 of 4) | **3-2 hit** | 15.00 |

**Model:** the #1 won 3 (R3, R7, R8) and was ITM in 6 of 9. $2 win on the
#1: **$19.20 on $18 (+6.7%)**. **Top-3 overlap 16 of 27.**
* Top two: the R8 and R9 exactas ($4.80, $5.90) and the R7–R9 Pick 3
  ($24.35).
* Top four: the R1 and R5 superfecta boxes ($13.25, $12.25).
* No trifecta or wheel: in every race a horse outside the model's top three
  took a top-three place (the longest: R2 #7 12.6-1, R3 #5 16.2-1, R6 #4
  26.2-1, R8 #7 10.9-1).

* **R2:** high-confidence #1 Play On Player (68.7, 1.5-1 fav) "brief speed,
  done", last of 7. #5 Prytania (model 4th) won and #7 Running Faith (model
  6th, 12.6-1) was 2nd: both by Aurelius Maximus (see the sire check below).
* **R4:** the reranker moved #8 Pretty Fast (4.8-1) over base #1 #5
  Briterdayzahead, who won at 1.2-1 ("much best", new track record).
* **R6:** reranked #1 #3 Ahooga (13.8-1) 4th; base #1 #7 He's Readyto Win
  (1.1-1 fav) 7th; #1 Blondate (model 4th, 1.8-1) won.
* **Card log loss 0.6244 per starter (Brier 0.217)**, about the ON-run
  average (0.598).

### Reranker

Three qualifying #1 changes (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 3 | #2 He's Wicked (2.8-1) | 3rd | #3 Star Strummer (1.3-1 fav) | **1st** ($4.60) | 3.971 → 4.062 (worse) |
| 4 | #5 Briterdayzahead (1.2-1 fav) | **1st** ($4.40) | #8 Pretty Fast (4.8-1) | 5th | 5.316 → 5.353 (worse) |
| 6 | #7 He's Readyto Win (1.1-1 fav) | 7th | #3 Ahooga (13.8-1) | 4th | 5.198 → 5.414 (worse) |

**Reranker review rule: 27 of 40** (was 24). Reranked #1 **6 W / 17 ITM**,
base #1 **8 W / 13 ITM**. Tonight: one change won the race (R3), one lost
the winner (R4), and in R6 neither placed.

Card log loss **0.6216 (base) → 0.6244 (reranked) per starter**, worse
overall; worse in six races (R1–R4, R6, R7), better in R5, R8 and R9.
Top-3 overlap 16 reranked vs 15 base-only (R4: reranked 8-5-7 had #5 and #7;
base 5-8-2 had only #5).

Moves of more than 5pp:

| R | horse | base → final | rank among runners (base → final) | finished |
|---|---|---|---|---|
| 2 | #7 Running Faith | 35.5 → 30.1 (−5.4) | 5 → 6 | **2nd** (12.6-1) |
| 3 | #6 Flashy Rich Deal | 44.6 → 38.9 (−5.7) | 3 → 3 | 5th (2.7-1) |
| 3 | #4 Hadean Star | 26.9 → 34.0 (+7.2) | 6 → 6 | 4th (24.9-1) |
| 4 | #7 Echo Down | 33.6 → 40.6 (+7.0) | 5 → 3 | **3rd** (8.4-1) |
| 4 | #2 Mr. Goodtime | 35.4 → 29.6 (−5.8) | 3 → 5 | 6th (44.9-1) |
| 5 | #5 Daddy's Last Sweet | 32.3 → 38.1 (+5.8) | 5 → 4 | **1st** (3.2-1) |
| 5 | #4 Just a Tap Away | 36.0 → 30.2 (−5.8) | 4 → 6 | 6th (7.3-1) |
| 6 | #6 Midnight Streak | 36.0 → 29.3 (−6.7) | 4 → 6 | 5th (25.9-1) |

6 of 8 went the right way (Running Faith and Hadean Star are the exceptions).

| span | races | #1 changed | reranked #1 W / ITM / $2 win | base-only #1 W / ITM / $2 win |
|---|---|---|---|---|
| 11/28 | 9 | 3 | 3 / 6 / $19.20 (+6.7%) | 3 / 7 / $19.00 (+5.6%) |
| 1.3.2 (10/22–11/28) | 188 | 37 | 54 / 130 / $289.60 (−23.0%) | 57 / 126 / $310.80 (−17.3%) |
| **Meet** | 240 | 42 | 71 / 159 / $400.40 (−16.6%) | 74 / 157 / $459.00 (−4.4%) |

`model_health --model dpv1.3.2-5track-stretch` (logged basis, top-pick
scratches excluded):
* **With-reranker 124/177 vs base-only 120/177** (+4; it was +5 after 11/27).
* Top pick ITM 70.1%, win 28.8%; show ROI −5.1%.
* **Alert:** "top pick ITM over last 30 races is 76.7%, above the 68%
  ceiling". Same hot-run check as on earlier cards; out-of-sample logged
  runs, so a hot run, not leakage.

## High-confidence #1 forward test, Test 1 (`tracking/high_conf_top1.csv`) — COMPLETE, FAILED

The last two qualifiers, logged pre-race; neither scratched:

| # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 39 | 1 | #6 Takethe Hint | 76.0 | 9/5 | 1.3 | **2nd** | – | 2.80 |
| 40 | 2 | #1 Play On Player | 68.7 | 2/1 | 1.5 (fav) | 7th | – | – |

**Test 1 final, 40 of 40** (checked from the chart and `high_conf_top1.csv`):
* **$2 place: $79.50 back on $80, ROI −0.6%.** The pass mark was a place ROI
  above 0%: **FAILED.** (38 graded: $76.70 on $76; tonight +$2.80 on $4.)
* Reported, not judged: 15 W, 30 ITM (expected 26.96 from the logged
  P(ITM)), 25 in the first two. $2 win $70.00 on $80 (−12.5%). Over-4-1
  subset (final odds): 4 bets, $6.40 place on $8.
* It agrees with the out-of-sample check (625 place bets, −17.1%;
  `overlay_test.md` section 6). The model's confidence was roughly right
  (30 ITM vs 27.0 expected), but these horses are short-priced, so the
  place payouts don't cover the misses. **There is no edge in betting the
  model's high-confidence #1 to place; no more high-confidence place tests
  are planned.** Written in `PHASE_6D_ROADMAP.md` ("RESULT 2026-11-29").
* **Open for Doug:** the pre-registered rule says a Test 1 failure puts the
  model on hold and HOLD_STATUS gets written. Neither was done this session.

### Post-test qualifiers, for the record only (`tracking/high_conf_post_test.csv`)

Not part of Test 1 and not evidence of anything (Doug, 11/28).

| post # | R | horse | P(ITM) | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 1 | 3 | #3 Star Strummer | 69.2 | 1.3 (fav) | **1st** | 4.60 | 3.00 |
| 2 | 4 | #8 Pretty Fast | 63.6 | **4.8** | 5th | – | – |
| 3 | 5 | #6 Strawberry Streets | 67.0 | 2.1 (fav) | **3rd** | – | – |
| 4 | 7 | #1 Lieutenant Charm | 66.4 | **4.4** | **1st** | 10.80 | 4.80 |
| 5 | 8 | #2 Sassi Strutter | 71.2 | 0.9 (fav) | **1st** | 3.80 | 2.40 |

3 W, 4 ITM (3.37 expected). $2 place $10.20 on $10 (+2.0%); $2 win $19.20
on $10.

## Consensus (`tracking/consensus_top1.csv`)

Four three-way #1s, all unchanged after scratches (only R9 had any):

| R | horse | final odds | finished | $2 W / P / S | Doug's bet |
|---|---|---|---|---|---|
| 1 | #6 Takethe Hint | 1.3 | **2nd** | – / 2.80 / 2.20 | none |
| 2 | #1 Play On Player | 1.5 (fav) | 7th | – | $0.10 super box 1,2,3,6 (lost) |
| 4 | #8 Pretty Fast (reranked #1) | 4.8 | 5th | – | $1 exacta box 5,8 (lost) |
| 8 | #2 Sassi Strutter | 0.9 (fav) | **1st** | 3.80 / 2.40 / 2.40 | none |

Tonight 1 W, 2 ITM of 4. File now **35 graded, 12 W, 24 ITM**. The four
11/24 and 11/25 rows that said "not known yet" in `doug_bet` now say "none":
Doug's history (logged 11/28) shows no bet in those races.

## Name matching ON: 11/05–11/28 vs the earlier 1.3.2 cards

| card | name matching | races | starters | #1 W | #1 ITM | sum P(ITM) | ITM | P(ITM) LL | Brier | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.3.2 off (7 cards, 10/22–11/04) | off | 59 | 505 | 12 | 32 (54%) | 158.82 | 177 | 0.609 | 0.210 | $67.80 (−42.5%) |
| 11/27 | on | 9 | 69 | 4 | 8 | 25.52 | 27 | 0.6369 | 0.222 | $16.60 |
| **11/28** | **on** | 9 | 64 | 3 | 6 | 26.42 | 27 | 0.6244 | 0.217 | $19.20 |
| 1.3.2 on (15 cards, 11/05–11/28) | on | 129 | 1,027 | 42 | 98 (76%) | 359.80 | 387 | **0.5979** | **0.206** | $221.80 (−14.0%) |

ON is still below OFF on log loss (0.5979 vs 0.609) and Brier. The read-only
paired OFF/ON check from the `-run.bak` files still decides it.

## Data issues on the model's top picks (`tracking/top_pick_data_issues.csv`)

One: **R8 #2 Sassi Strutter**, stale last race. Her last start was the LS
6/27 $125k turf stake (3rd), a track not in the corpus; the DB's last race is
EVD 6/06 (PP days off 154, DB 175). She won at 0.9-1. The other eight #1s
had PP days off = DB days (14–113) and jockey and trainer history.

## Missing-last-race horses (`missing_last_race_tally.py`, run after scoring)

Four flagged starters, **all from no-data tracks**; no data-track gaps. The
run's `cards:` line includes 11-28 (started after scoring finished).

| R | horse | last race | model rank | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 3 | #6 Flashy Rich Deal (Don's POD) | CD 6/27 | 3 of 7 | 38.9 | 5th | 2.7 |
| 4 | #6 Shake Up | EUR 11/01 | 8 of 8 | 18.8 | 8th | 13.8 |
| 8 | #2 Sassi Strutter | LS 6/27 | **1** of 7 | 71.2 | **1st** | 0.9 |
| 8 | #3 Tiz in Sight | IND 9/17 | 5 of 7 | 32.7 | 5th | 3.6 |

Tonight: **no-data tracks 4 starters, ITM 1 vs 1.6 expected, W 1 vs 0.5**;
data tracks 0. Fourth card running with the no-data group at or below its
expected ITM.

| group (11/04–11/28) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 21 | 7 | 6.5 | 1 | 2.1 |
| no-data tracks | 69 | **27** | **22.3** | 5 | 7.2 |
| both | 90 | 34 | 28.8 | 6 | 9.3 |
| all other starters | 1,006 | 377 | 352.7 | 131 | 118.1 |

The no-data group is still above its P(ITM) over the stretch (27 vs 22.3;
the gap narrows again, from +5.3 to +4.7).

## First-time starters

| R | first-time starters | finishes | model ranks | winner |
|---|---|---|---|---|
| 3 (MSW 43000) | #1 Letmethinkaboutit | 6th (7.5-1) | 4th of 7 (35.3, cov 53%) | #3 Star Strummer |

R5 (MSW 35000) had none. Tally: **21 maidens with first-time starters, a
first-time starter won 6** (none tonight).

## Low-coverage (<65%) horses

Two, both R3: #6 Flashy Rich Deal (62%, no-data shipper) 5th; #1
Letmethinkaboutit (53%, first-time starter) 6th.

## Benchmarks: Don and Doug

* **Scratches on the lists:** none (R9's #1 and #8 were on no list).
* **Three-way #1s** in R1, R2, R4 and R8 (consensus). The model and Doug
  also share their top four in R1.

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-4-7-2 | **2nd** | 3/3 | 6-3-7-4 | **2nd** | 2/3 | 6-3-7-4 | **2nd** | 2/3 |
| 2 | 1-2-6-3 | 7th | 1/3 | 1-2-3-6 | 7th | 1/3 | 1-2-6-5 | 7th | 1/3 |
| 3 | 6-3-2-5 | 5th | 2/3 | 6-2-3-1 | 5th | 2/3 | 3-2-6-1 | **1st** | 2/3 |
| 4 | 8-5-3-1 | 5th | 2/3 | 8-5-3-2 | 5th | 2/3 | 8-5-7-4 | 5th | 2/3 |
| 5 | 7-6-1-5 | 4th | 2/3 | 1-6-5-7 | **2nd** | 3/3 | 6-7-1-5 | **3rd** | 2/3 |
| 6 | 1-7-3-2 | **1st** | 1/3 | 7-2-1-3 | 7th | 2/3 | 3-7-2-1 | 4th | 1/3 |
| 7 | 6-3-7-1 | 4th | 1/3 | 6-1-7-4 | 4th | 2/3 | 1-7-6-4 | **1st** | 2/3 |
| 8 | 2-1-4-3 | **1st** | 2/3 | 2-1-4-3 | **1st** | 2/3 | 2-1-4-7 | **1st** | 2/3 |
| 9 | 2-3-7-6 | **1st** | 2/3 | 2-3-5-7 | **1st** | 2/3 | 3-2-7-5 | **2nd** | 2/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | top-3 wheel | super box | exacta box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 9 | 3 | **6** | 16/27 | 0 | **2** (R1 $13.25, R5 $12.25) | 2 (R8 $4.80, R9 $5.90) | **$19.20 (+6.7%)** |
| Don | 9 | 3 | 4 | 16/27 | 1 (R1 $13.25) | 1 (R5 $12.25) | **3** (R1 $16.90, R8 $4.80, R9 $5.90) | $15.00 (−16.7%) |
| Doug | 9 | 2 | 4 | **18/27** | 1 (R5 $12.25) | **2** (R1 $13.25, R5 $12.25) | 2 (R8 $4.80, R9 $5.90) | $9.40 (−47.8%) |

Don's top three hit the R1 trifecta ($14.90), Doug's the R5 trifecta
($17.20).

### Meet to date, by model version (re-ranked among runners, $2 win on #1)

| span | source | races | #1 W | #1 ITM | overlap | $2 win ROI |
|---|---|---|---|---|---|---|
| **11/05–11/28** (name matching ON) | Model | 129 | 42 | 98 (76%) | 223/387 | −14.0% |
| | Don | 129 | 42 | 81 (63%) | 223/387 | −6.4% |
| | Doug | 117 | 31 | 67 (57%) | 189/351 | −25.5% |
| **1.3.2** (10/22–11/28) | Model | 188 | 54 | 130 (69%) | 313/564 | −23.0% |
| | Don | 188 | 61 | 117 (62%) | 323/564 | −8.8% |
| | Doug | 174 | 50 | 103 (59%) | 279/522 | −20.9% |
| **1.3.1** (10/21) | Model | 8 | 2 | 4 (50%) | 15/24 | −40.0% |
| | Don | 8 | 3 | 5 (62%) | 13/24 | +13.7% |
| | Doug | 8 | 3 | 3 (38%) | 10/24 | +18.8% |
| **1.3.0** (10/10–10/17) | Model | 44 | 15 | 25 (57%) | 62/132 | +15.0% |
| | Don (from 10/14) | 35 | 12 | 21 (60%) | 54/105 | −2.3% |
| **Meet** (28 cards) | Model | 240 | 71 | 159 (66%) | 390/720 | −16.6% |
| | Don | 231 | 76 | 143 (62%) | 390/693 | −7.0% |
| | Doug | 182 | 53 | 106 (58%) | 289/546 | −19.1% |
| | Doug, without best guesses | 179 | 51 | 104 (58%) | 283/537 | −21.6% |

The meet $2 win lines ($400.40 model, $429.60 Don, $294.40 Doug) match the
ticket replay, re-run 11/29 with the 11/28 card: 34 rows added (model 12, Don
11, Doug 11), all 839 earlier rows unchanged.

### Don's bets (`tracking/don_bets.csv`)

Graded under the pick scratch rule (a scratched horse runs as the post-time
favourite; lists as made). No ticket horse scratched.

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R3 #6 Flashy Rich Deal (ML 4/1) | – | lost, 5th at 2.7-1, "4 wide, no threat" |
| EP4 R2–R5 | 1,2 / 2,3,6 / 3,5,8 / 6,7 (36 × $0.50) | $18 | **lost in R2** (#5 Prytania, 3.4-1) **and R5** (#5 Daddy's Last Sweet, 3.2-1); R3 (#3) and R4 (#5) legs right. Paid $45.25 |
| LP4 R6–R9 | 1,3,7 / 3,6,7 / 1,2 / 2,3,7 (54 × $0.50) | $27 | **lost in R7** (#1 Lieutenant Charm, 4.4-1); R6 (#1), R8 (#2) and R9 (#2) legs right. Paid $83.35 |

$45 on the two Pick 4s, $0 back.

### Doug's bets and bankroll

Reported by Doug 11/29, logged in `doug_bets.csv` and `bankroll.csv`. All
lost:

| track | R | bet | cost | result |
|---|---|---|---|---|
| DED | 2 | $0.10 super box 1,2,3,6 (24) | $2.40 | lost (5-7-2-3) |
| DED | 3 | $0.10 super 2,3,6 ×3 / 1-7 (24) | $2.40 | lost (3-5-2-4) |
| CT | 1 | $0.10 super 6,7 / 6,7 / 2,4,5 / 1-7 (24) | $2.40 | lost (personal; out of DED scoring and the replay) |
| DED | 4 | $1 exacta box 5,8 | $2.00 | lost (5-3) |

* **Correction to the 11/28 note:** the 11/27 refund (+$3.85, 11/28 4:26 AM)
  and the 11/28 PP file (−$3.85, 8:30 AM) both posted **before** the 8:34 AM
  $47.54, so they are in it and cancel out. Logged as two 11/28 rows;
  $47.54 unchanged.
* After the 11/28 bets: 47.54 − 9.20 = **$38.34**. DED wagering $6.80
  qualifies for the PP rebate.
* **11/28 PP refund +$3.85 posted 11/29.** **Bankroll $42.19 = TwinSpires
  (Doug, 11/29 11:47 AM CT): RECONCILED** (38.34 + 3.85). Nothing pending.

## Watch list

| R | horse | watch | model rank (runners) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 2 | #6 Walksonwater | T Ronnie P. Ward | 3 of 7 | 49.7 | 5th | 8.3 |
| 5 | #1 She Sails | T Ronnie P. Ward | 3 of 7 | 59.7 | **2nd** | 2.6 |
| 7 | #7 Chicanery | T W.B. Calhoun | 2 of 7 | 53.8 | **3rd** | 1.8 (fav) |

No watch-list horses ran. Devin Magnon and Rylee Magnon had no mounts or
starters.

Meet tally after 11/28 (`watch_people_tally.csv`; logged record runs only):

| who | starts | W | ITM | logged sum P(ITM) | actual ITM | diff |
|---|---|---|---|---|---|---|
| T Ronnie P. Ward | 49 (+2) | 4 | 18 | 15.53 | 18 | +2.47 |
| J Devin H. Magnon | 34 | 4 | 10 | 10.83 | 10 | −0.83 |
| T Rylee Magnon | 11 | 1 | 2 | 3.67 | 2 | −1.67 |
| T W.B. Calhoun | 21 (+1) | 5 | 11 | 7.15 | 11 | +3.85 |

## Stablemate entries (`stablemate_tally.py`)

| R | trainer | runners (ML → final, finish) | backed one ahead? |
|---|---|---|---|
| 1 | Austin Shamsie | #1 Mr.Ronnie (10/1 → 13.6, 5th); #3 Deal Me Trips (6/1 → 18.5, 4th) | no |
| 2 | Jayde Gelner | #7 Running Faith (10/1 → 12.6, **2nd**); #4 Simply Grace (10/1 → 24.8, 6th) | yes |
| 2 | Samuel Breaux | #2 Gem Sauce (9/2 → 3.4, **3rd**); #3 Show Respect (6/1 → 5.5, 4th) | yes |
| 3 | Allen Landry | #3 Star Strummer (9/5 → 1.3, **1st**); #2 He's Wicked (3/1 → 2.8, **3rd**) | yes |
| 3 | Dane Noel | #1 Letmethinkaboutit (5/1 → 7.5, 6th); #4 Hadean Star (10/1 → 24.9, 4th) | no |
| 4 | Anthony Arey | #7 Echo Down (12/1 → 8.4, **3rd**); #2 Mr. Goodtime (20/1 → 44.9, 6th) | yes |
| 6 | Shelton Zenon, Sr. | #8 Bourbon Or Wine (15/1 → 18.0, 8th); #4 Toms Lucky Mo (6/1 → 26.2, **3rd**) | no |

**Meet (10/09–11/28): 126 races with different final odds** among a
trainer's runners (2 more had the same odds and are left out).
* **The more heavily backed stablemate finished ahead in 83 (66%)**. For any
  two runners in the same race, the shorter price finished ahead **68%** of
  the time (5,399 of 7,890).
* Backed ones: 27 W / 62 ITM ($2 win $249.60 on $252). Others: 8 W / 30 ITM
  ($381.00 on $252).
* Still no sign of a stable edge either way.

## Sire check: Aurelius Maximus (read-only, Doug's question)

R2 had three Aurelius Maximus runners: #5 Prytania (won, 3.4-1), #7 Running
Faith (2nd, 12.6-1, the model's 6th) and #4 Simply Grace (6th). #4 and #7
are both trained by Jayde Gelner for Norman Stables. Nothing was changed.

**a. Does the model use sire? No.**
* The live model `dpv1.pkl` (243 inputs) has no sire, dam or pedigree input.
  The only names that mention breeding are eight race-type labels for
  Louisiana-bred stakes ("STARTERSTAKES Louisiana Bred …").
* The six sire progeny rates are excluded on purpose
  (`prepare_training_dpv1.DPV1_LEAKY_FEATURES`). The chart loader only fills
  in `horses.sire_id` when a horse wins (pedigree is printed only on the
  `Winner:` line), so "sire known" gives away "won at some point". The v10
  sire indices (`sire_dirt_index_v10` and the others) are deferred and not
  built.
* The live reranker (12 inputs: shipper, first-timer, PP career starts, days
  off, races in 60 days, best speed, running style) and the shadow class
  reranker (15 class inputs) have none either. `pp_entries_raw.pp_sire` is
  stored at the card load but nothing reads it.

**b. Aurelius Maximus starters.** The fair sample is the model-scored DED
starts: every one has a PP sire line, so the winners-only fill in the DB
can't bias it.

| sample | starts (horses) | W | ITM | model exp W / ITM | tote exp W / ITM | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| **DED model-scored, 10/10–11/28** | **45 (32)** | **13** | **25** | 5.59 / 16.47 | 7.76 / 21.25 | $120.60 on $90 (+34%) | $123.50 on $90 (+37%) |
| — trained by Gelner | 10 | 2 | 5 | 1.45 / 4.18 | 1.92 / 5.04 | $8.00 on $20 | $28.60 on $20 |
| — other trainers | 35 | 11 | 20 | 4.14 / 12.30 | 5.85 / 16.21 | $112.60 on $70 | $94.90 on $70 |
| DED, all DB dates (2024–26)* | 159 (46) | 36 | 82 | – | 28.04 / 77.87 | −2.4% | +18.4% |
| All tracks (DED, EVD, FG, LAD, CT)* | 467 (54) | 96 | 239 | – | 81.07 / 224.44 | −17.7% | −0.1% |
| All tracks, PP-identified horses only | 309 (37) | 49 | 157 | – | 48.36 / 140.45 | −22.2% | +2.7% |

\* Biased upward: 17 of the 54 horses are known to be by Aurelius Maximus
only through the DB's winners-only sire field, so horses that never won
mostly aren't in these rows.

Tote expectations are from final odds (each runner's 1/(odds+1), scaled to
sum to 1 in the race; ITM by the Harville formula).

How unusual is 13 wins against 5.6 expected?
* Among the 22 sires with 15 or more model-scored DED starts, Aurelius
  Maximus is **first** on wins and on ITM against the model (win z 3.4, ITM
  z 2.8). If the model were calibrated, the best of 22 sires would reach a
  win z that high about **3% of the time** (2,000 simulations).
* **But the model under-predicts DED as a whole:** all 1,983 scored starts
  gave 241 W vs 218.6 expected and 720 ITM vs 654.8. Scaled by that (about
  1.10), Aurelius Maximus is 13 W vs about 6.2 and 25 ITM vs about 18.1.
* **The tote saw most of it:** 7.8 wins and 21.3 ITM expected (win z 2.2,
  ITM z 1.3). The +34% / +37% ROI comes from a few prices: Secret Injustice
  ($34.80 win, 16.4-1) and Maximum Return ($17.60) are $52.40 of the $120.60
  win return. Without Secret Injustice it is $85.80 on $88 (−2.5%).
* Over the longer history, which is outside the model, the PP-identified
  horses won what the tote expected (49 vs 48.4) and placed a little more
  (157 ITM vs 140.5); $2 win −22%, place +3%.
* This sire was picked **after** a race that made it stand out, and 2 of the
  45 starts are that race.

**c. Trainer Jayde Gelner at DED (side note).** The DB has 'Gelner, Jayde'
(817 starts) and an empty 'Gelner Jayde J' row (0 entries, harmless);
'Gelner, Scott' is a different trainer and is left out.

| sample | starts (horses) | W | ITM | model exp W / ITM | tote exp W / ITM | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| DED 2026 meet | 44 (29) | 8 | 20 | 4.53 / 13.46 (36 scored: 7 W, 16 ITM) | 6.52 / 18.93 | +54.5% | +13.6% |
| DED, all DB dates | 259 (108) | 43 | 115 | – | 50.75 / 138.39 | −23.7% | −19.6% |
| All tracks | 815 (158) | 123 | 386 | – | 140.22 / 397.72 | −32.3% | −18.9% |

33 of Gelner's 259 DED starts were Aurelius Maximus progeny.

**Verdict.**
* **Aurelius Maximus: too small to tell.** There is a hint that the model
  under-rates this sire's runners (13 W from 45 starts against about 6
  expected, spread over 32 horses and many trainers, not just Gelner). But
  the market priced most of it, the sample is small, it was picked after the
  fact, and the longer history shows no win edge against the tote. It isn't
  a betting signal. If pedigree is ever tried as a model input, the PP sire
  line (which is complete for every PP horse) is the clean source, not
  `horses.sire_id`.
* **Gelner: nothing there.** Over 259 DED starts the stable ran below what
  the tote expected (43 W vs 50.8, 115 ITM vs 138.4). The good meet (8 W on
  44) is within noise.

## Things that look off

1. **Test 1 failed** (−0.6% place over 40). It matches the out-of-sample
   −17.1%; the model has no place edge on its confident #1s. The
   pre-registered "model on hold / HOLD_STATUS" step is Doug's call and has
   not been taken.
2. **Reranker had a bad night on log loss** (worse in six races; 0.6216 →
   0.6244). On the review count it went 1 good (R3), 1 bad (R4), 1 neutral
   (R6). Base-only is now $58.60 ahead of the reranked line on $2 win over
   the meet ($459.00 vs $400.40); the ITM count still favours the reranker
   (159 vs 157). The review rule decides at 40 (27 now).
3. **R2 consensus favourite last** (Play On Player, 1.5-1, Test 1 #40).
4. `scripts/racing_full.db.ded1110-run.bak.partial` and Doug's uncommitted
   `DED_Picks.xlsx` are still left as they were. The 11/28 chart PDF is
   committed with this load.

## Queued (not started)

* Test 1: **DONE, failed**; HOLD_STATUS decision with Doug.
* Reranker review: 27 of 40.
* Read-only paired name-matching OFF/ON check (now 11/05–11/28).
* PP-date recency fix; first-time-starter maiden check (21 maidens, 6 won).
