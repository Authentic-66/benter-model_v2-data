# DED 2026-12-16 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-16T09:01:11`,
pre-race, bridged (`ded1216y.pdf`), 63 rows (`picks/DED_2026-12-16_20261216-0901.*`,
committed dc8eff3). First card after the 12/14 hand-download load. Model on
HOLD (HOLD_STATUS unchanged). **Shadow forward test card #6. Short-price test
card #5. Random control card #5.**

Scored 2026-12-17 afternoon. Read-only on the live model. **Track fast all
night**, all races on dirt.

## Side-by-side (part C)

* Run 12/16 09:10 after the card: **fallback** (closure over 60% after the
  12/14 load -> full side build, 0 diffs). Logged; does not count. Streak
  stayed 0 of 14 (dc8eff3). Doug 12/16: a fallback after a big load is
  expected.

## Pre-race

* **Model:** logged 09:01 CST. Reranker #1 change **R1 only (base #7 → #9)** =
  review race 39. High-confidence #1s **R3 #6, R4 #2, R6 #5, R7 #3, R8 #2 =
  post-test #30–34**. R1 and R2 were maiden claimers with many first-time
  starters (input warnings below).
* **Doug:** sent 1:50 PM CT, before R1 (off 4:45 PM): **all 8 races valid**.
* **Don:** received 9:33 AM CT. POD R4 #9 Shamay (8-1); EP4 R2–R5 and LP4
  R5–R8. No alts.
* **Random:** made **09:01:16 CST** (e289247), before R1.
* Post times (CT, chart): R1 4:45, R2 5:11, R3 5:36, R4 6:01, R5 6:27, R6
  6:53, R7 7:21, R8 7:48.
* **Scratches (chart), 4 — matches Doug's count:** R1 **#6 Moneymakingmiss
  (gate)** and **#10 Gaming Girl (vet)** (the model's 8th and 3rd, both
  first-time starters); R5 #2 Papiringa (vet); **R7 #7 Boohaki (vet; Doug's
  #1, key-race STRONG)**. Doug's R7 #1 scratched, so his #2 #3 Love Getaway
  moved up. No other source's #1 scratched.
* **Late jockey changes: 0.** Every chart rider matches
  `pp_entries_raw.pp_jockey` (the 22 text differences are middle initials
  only, e.g. "Vargas Juan P" vs "Vargas, Juan"). Nothing added to
  `late_jockey_changes.csv`.

## Load (2026-12-17)

* `load_chart.py` on `DED121626USA.pdf`: `backup verified:
  racing_full.db.pre-ded1216res.bak`; `+8r 59e (purged 63 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-16 8 races, 59
  entries, 59 with a finish`. 63 − 59 = the 4 scratches.
* **No DQs, no dead heats, no DNFs.** No claims.
* `score_predictions.py`: 8 races, 59 rows (3,885 total), 4 scratched.
* Pick 4 (per $0.50): early (R2–R5) **2-2-9-2/6 $58.85** (R5 #2 scratched;
  the post-time favourite #6 Blissit stood in and won); late (R5–R8)
  **2/6-5-5-1 $280.85**. Pick 5 (R1–R5) 1-2-2-9-2/6 and (R4–R8) 9-2/6-5-5-1:
  the chart prints no payout figure on either line (pools $45,012 and
  $11,281).

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #1 Tufsi | 9.4 | 20.80 |
| 2 | #2 Cowboy Love | 2.3 (fav) | 6.60 |
| 3 | #2 High Adventure | 4.3 | 10.60 |
| 4 | #9 Shamay | 1.9 (fav) | 5.80 |
| 5 | #6 Blissit | 1.2 (fav) | 4.40 |
| 6 | #5 Ambridge | 0.4 (fav) | 2.80 |
| 7 | #5 Karsyn's Ocean | 10.6 | 23.20 |
| 8 | #1 Dauntless Star | 5.4 | 12.80 |

Four favourites won. R1 trifecta 1-9-3 paid **$2,396.85 per $0.50**
(superfecta $740.68 per $0.10).

## Shadow forward test, card #6 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 59 | 0.6431 | 1 / 4 (of 8) |
| shadow | all | 59 | **0.6416** | 1 / 3 (of 8) |
| live | shippers | 5 | 0.7917 | |
| shadow | shippers | 5 | **0.7517** | |
| live | non-shippers | 54 | **0.6293** | |
| shadow | non-shippers | 54 | 0.6314 | |

Different #1s: **R1 only** (shadow #7 Shelliehasmoney 4th; live #9 Rushing
Brooke 2nd). Shadow slightly better overall tonight, live better on
non-shippers.

**Running, 6 of 20 cards:** all (389 starters) **live 0.6381** vs shadow
0.6394; shippers (18) live 0.7522 vs **shadow 0.7213**; non-shippers (371)
**live 0.6325** vs shadow 0.6355. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 9-7-2-4 (#10, #6 scr) | 1-9-3-7 | **2nd** (10.8) | **8 of 8** | 1/3 | miss | miss | miss |
| 2 | 4-8-5-3 | 2-5-6-4 | 4th (9.8) | 5 of 9 | 1/3 | miss | miss | miss |
| 3 | 6-2-4-5 | 2-4-1-3 | 5th (2.6) | 2 of 7 | 2/3 | miss | miss | miss |
| 4 | 2-8-5-9 | 9-2-4-5 | **2nd** (4.6) | 4 of 9 | 1/3 | miss | miss | miss |
| 5 | 5-6-7-4 (#2 scr) | 6-5-7-3 | **2nd** (5.1) | 2 of 6 | 3/3 | **hit** $7.80 | **hit** $7.60 | miss |
| 6 | 5-2-4-1 | 5-1-2-3 | **1st** (0.4 fav) | 1 of 6 | 2/3 | miss | miss | miss |
| 7 | 3-1-4-5 (#7 scr) | 5-1-6-4 | 5th (1.0 fav) | 4 of 6 | 1/3 | miss | miss | miss |
| 8 | 2-5-3-8 | 1-3-4-2 | 4th (3.7) | 6 of 8 | 1/3 | miss | miss | miss |

**Model:** post-scratch #1 won **1** (R6), ITM **4 of 8**. $2 win **$2.80 on
$16 (−82.5%)**. Top-3 overlap 12 of 24. **Card log loss 0.6431 per starter
(base 0.6360), Brier 0.227**; 59 starters, sum P(ITM) 22.79 vs 24 ITM. The
reranker made the card log loss worse tonight (0.6360 → 0.6431).

### Reranker (`reranker_changes.csv`), review race 39

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 1 | #7 Shelliehasmoney (4.9) | 4th | #9 Rushing Brooke (10.8) | **2nd** | 5.552 → 5.674 (worse) |

Confirmed: base #7 ran 4th, reranked #9 ran 2nd. Scratches R1 #6 and #10
were not either #1, so both ran (`both_ran` 1).

**Reranker review: 39 of 40.** Race 40 is 12/17 R4 (logged pre-race).

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–39 (fixed reader, 12/03–12/16) | 12 | 3 / 7 | 2 / 6 | 62.28 → 62.10 |
| **pooled** | **39** | **9 / 24** | **10 / 19** | **199.65 → 198.55** |

Tonight the reranked side took the ITM (2nd vs 4th) but lost 0.12 of race
log loss. The reranked #1 leads by 5 ITM with one race left.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 30 | 3 | #6 Ahooga | 64.8 | 9/5 | 2.6 | 5th | – | – |
| 31 | 4 | #2 Chargethe Deal | 61.6 | 9/2 | **4.6** | **2nd** | – | 4.40 |
| 32 | 6 | #5 Ambridge | 78.2 | 9/5 | 0.4 (fav) | **1st** | 2.80 | 2.10 |
| 33 | 7 | #3 Love Getaway | 74.1 | 2/1 | 1.0 (fav) | 5th | – | – |
| 34 | 8 | #2 Bellastone Country | 60.4 | 6/1 | 3.7 | 4th | – | – |

Tonight 1 W, 2 ITM (3.39 expected); place $6.50 on $10 (−35.0%), win $2.80
on $10 (−72.0%). #31 was over 4-1 at final odds (2nd). **Post-test #1–34:
12 W, 23 ITM (22.91 expected); $2 place return −14.7% ($58.00 on $68); $2
win −13.7%. Over 4-1: 6 races, 1 W.** Not evidence of anything (Test 1
failed 11/29; the OOS check found no edge).

## Consensus (`consensus_top1.csv`)

* **R6 #5 Ambridge: WON** at 0.4-1 (fav), $2.80 / $2.10 / $2.10, "gate to
  wire". Model, Doug and Don #1; no scratches. Also post-test #32. Doug's bet
  in R6: $1 exacta box 2,5 (lost, 5-1).
* **R7 #3 Love Getaway: 5th** at 1.0-1 (fav), "pressed, steadied, done" (tight
  quarters on the turn). Doug's #1 #7 Boohaki scratched, so his #2 #3 moved
  up. Also post-test #33. No Doug bet in R7.
* Matches Doug's count; no other race had all three #1s the same.
* File now **48 graded, 20 W, 35 ITM** ($2 win −9.5%). Also fixed tonight: the
  12/12 R5 row's bet field had an unquoted comma (13 fields); quoted, text
  unchanged.

## Doug short-price test (paper; card #5)

`short_price_test.py add --date 2026-12-16` (no `--late` races: Doug's picks
were sent at 1:50 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 1 | #4 Bibby Wicky | 1.9 (fav) | 5th | – |
| 4 | #9 Shamay | 1.9 (fav) | **1st** | 5.80 |
| 5 | #6 Blissit | 1.2 (fav) | **1st** | 4.40 |
| 6 | #5 Ambridge | 0.4 (fav) | **1st** | 2.80 |
| 7 | #3 Love Getaway (post-scratch) | 1.0 (fav) | 5th | – |

Not under 2-1: R2 #4 9.8, R3 #6 2.6, R8 #3 3.8. **Running: 16 of 100, 8 W
(50.0%), implied 42.9%, actual − implied +7.1% (90%: −12.2% to +25.8%), $2
win ROI −7.2%.** Pass mark not met so far (running, not a verdict).

**Model #1s over 5-1 (information only): R1 #9 Rushing Brooke 10.8 (2nd), R2
#4 Lunar Power 9.8 (4th), R5 #5 Aunt Alex 5.1 (2nd). Total 6 races, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #9 | **2nd** | #8 | 6th | #4 | 5th | #7 | 4th |
| 2 | #4 | 4th | #5 | **2nd** | #4 | 4th | #3 | 7th |
| 3 | #6 | 5th | #3 | 4th | #6 | 5th | #3 | 4th |
| 4 | #2 | **2nd** | #9 | **1st** | #9 | **1st** | #2 | **2nd** |
| 5 | #5 | **2nd** | #6 | **1st** | #6 | **1st** | #4 | 6th |
| 6 | #5 | **1st** | #5 | **1st** | #5 | **1st** | #3 | 4th |
| 7 | #3 | 5th | #3 | 5th | #3 (#7 scr) | 5th | #3 | 5th |
| 8 | #2 | 4th | #3 | **2nd** | #3 | **2nd** | #4 | **3rd** |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 1 | 4 | $2.80 (−82.5%) | 12/24 | 1 ($7.80) / 1 ($7.60) / 0 |
| **Don** | **3** | **5** | **$13.00 (−18.8%)** | 13/24 | 2 ($14.40) / 2 ($11.20) / 0 (R7 skipped: a scratched pick) |
| Doug | 3 | 4 | $13.00 (−18.8%) | 12/24 | 1 ($7.80) / 1 ($7.60) / 0 (R7 skipped) |
| Random (control) | 0 | 2 | $0.00 (−100%) | 9/24 | 0 / 0 / 0 |

Winners' prices on the #1s: Model R6 $2.80; Don R4 $5.80, R5 $4.40, R6
$2.80; Doug R4 $5.80, R5 $4.40, R6 $2.80. All seven winning #1s were
favourites. The three longer-priced winners (R1 $20.80, R7 $23.20, R8 $12.80)
were nobody's #1; the model had them 8th, 4th and 6th.

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/17)

The replay added **34 rows (model 12, Don 11, Doug 11)**; all 1,122 earlier
rows unchanged (scratch run first).

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 68 | 16 | −40.2% |
| | Don | 76 | 29 | **+13.4%** |
| | Doug | 68 | 23 | **+16.4%** |
| Meet (37 cards; model 36) | Model | 308 | 87 | −21.8% |
| | Don | 307 | 105 | −2.0% |
| | Doug | 250 | 76 | −9.5% |

Random: see the bet-type section below.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R4 #9 Shamay (8-1) | – | **WON** at 1.9-1 (fav), **$5.80** |
| EP4 R2–R5 | 1,2,3,5,9 / 2,3,6 / 8,9 / 6,7 (60) | $30 | **HIT** 2-2-9-6: **$58.85** (+$28.85) |
| LP4 R5–R8 | 6,7 / 1,5 / 1,3 / 1,2,3,5,8 (40) | $20 | missed: 6-5-5-1 (R7 #5 Karsyn's Ocean at 10.6-1 not on the ticket) |

* **EP4, one combination.** No scratch touched the ticket. R5 #2 Papiringa
  scratched (not on it); the chart lists the R5 leg as 2/6 because the
  post-time favourite #6 Blissit stood in for #2 and won, and #6 was on Don's
  ticket anyway. Legs: R2 #2 (2.3 fav), R3 #2 (4.3), R4 #9 (1.9 fav), R5 #6
  (1.2 fav).
* **LP4** had R5 #6, R6 #5 and R8 #1 and missed R7 (1, 3: 2nd and 5th). No
  scratch touched the ticket (R7 #7 was not on it). Chart late Pick 4
  $280.85.
* Don 12/16: $50 on Pick 4s, $58.85 back; POD 1 of 1.

### Doug's bets and bankroll

DED bets (all lost):

| R | bet | cost | result |
|---|---|---|---|
| 5 | $0.10 superfecta box 4,5,6,7 (24), 6:25 PM | $2.40 | lost (6-5-7-3: #3 Jenny's Day 4th at 38.6) |
| 6 | $1 exacta box 2,5 (2), 6:52 PM | $2.00 | lost (5-1; #2 3rd) |
| 8 | $0.10 superfecta box 2,3,5,8 (24), 7:46 PM | $2.40 | lost (1-3-4-2: #1 Dauntless Star won) |

* $6.80 on the DED card meets the $2 minimum: the **12/16 PP refund (+$3.85)
  was received** by 2:45 PM 12/17.
* Other tracks (personal, out of DED scoring and the replay): 12/13 GP R4
  Pick 6, GP R6, MVR R6, WO R6, LRC R3, FG R7 (all lost) and OP R6 $2 win #5
  paid $7.00 (net −$4.40 for 12/13); 12/16 CT R1, R2, R4 lost and CT R3 paid
  $0.40 on $2.80.
* Bankroll: 43.71 (12/13 reconcile) − 4.40 (12/13) = 39.31; − 3.85 (12/16 PP,
  **posted** 8:55 AM; the row's balance amended from 39.86 because the 12/13
  bets come first) = 35.46; − 16.00 (12/16 bets: $16.40 staked, $0.40 back) =
  19.46; + 3.85 (12/16 refund) = **$23.31 = TwinSpires at 2:45 PM 12/17:
  RECONCILED**.
* 12/17 PP charge −$3.85 → **$19.46**. The 12/17 refund needs at least $2 on
  tonight's DED card.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

No stale last race, and jockey/trainer history for all eight post-scratch #1s
(PP days off = DB days since wherever there is a last race). **R2 #4 Lunar
Power was a first-time starter** carrying the wrong shipper flag (the input
warning said so; coverage 54%): 4th at 9.8.

## Input warnings (saved picks file, 8)

* **First-time starter, shipper flag wrong (6):** R1 #10 Gaming Girl (scr),
  #4 Bibby Wicky (5th; Doug's #1), #3 The Same Forever (**3rd** at 23.9), #6
  Moneymakingmiss (scr); R2 #4 Lunar Power (the model's #1, 4th), #8
  Somethinboutshorty (9th).
* **Stale last race (2):** R5 #4 Quinquela (PP 290 days off, DB 482): 6th at
  5.7. R6 #3 JJ's Joker (PP 53, DB 1,215): 4th at 11.4.
* **Shippers flagged without an input warning (3):** R1 #1 Tufsi (**won**), R2 #5 Mo
  Town Jerome (2nd), #3 Champion Levi (7th). (The SHIPPER lines on the four
  first-time starters above are the wrong-flag cases.)

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-16`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 1 | #1 Tufsi | RP 10-21 | no data for track | 0.207 | 9.4 | **1** |
| 2 | #3 Champion Levi | ARP 07-26 | no data for track | 0.335 | 25.1 | 7 |
| 2 | #5 Mo Town Jerome | RP 10-17 | no data for track | 0.373 | 3.3 | **2** |
| 5 | #4 Quinquela | HOU 03-01 | no data for track | 0.498 | 5.7 | 6 |
| 6 | #3 JJ's Joker | RP 10-24 | no data for track | 0.258 | 11.4 | 4 |

12/16: data tracks 0; no-data tracks 5 starters, 2 ITM vs 1.7 expected, 1 W
vs 0.5. The `cards:` line includes 12-16. (R5 #4 and R6 #3 are the two
stale-last-race input warnings; three of the five last raced at RP.)

| group (11/04–12/16) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 95 | **39** | **30.4** | 9 | 9.7 |
| both | 128 | 50 | 40.4 | 12 | 13.0 |
| all other starters | 1,552 | 589 | 548.2 | 201 | 183.5 |

## Key-race STRONG horses (12/16 report)

| R | horse | finished | odds |
|---|---|---|---|
| 1 | #5 La Chaton | 8th | 12.6 |
| 2 | #5 Mo Town Jerome | **2nd** | 3.3 |
| 2 | #6 My Second Deal | **3rd** | 4.9 |
| 6 | #1 Gamer Nate | **2nd** | 3.2 |
| 7 | #1 Allons Betta Lee | **2nd** | 2.5 |
| 7 | #2 On the Horizon | 6th | 4.0 |
| 7 | #7 Boohaki | scratched (vet) | – |
| 8 | #8 Quik Punch | 8th | 8.1 |

4 of 7 starters in the money, no winner.

## Watch list

None on the 12/16 card. Meet tally (`watch_people_tally.csv`) after 12/16:
T Ronnie P. Ward 61 starts, 7 W, 24 ITM vs 19.14 (+4.86); J Devin H. Magnon
35, 4 W, 11 ITM (−0.10); T Rylee Magnon 11, 1 W, 2 ITM (−1.67); T W.B. Calhoun
24, 6 W, 14 ITM (+5.37). (12/17 card: R1 #8 Little Millie, trainer Ward.)

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/16)

37 cards (model's 12/02 excluded; `PYTHONHASHSEED=0`).

| source | races | win | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|
| Model | 304 | 28%, −24% | 65%, −6% | 12%, −35% | −41% | 3 of 70, −65% |
| Doug | 250 | 30%, −9% | 58%, −18% | 16%, −7% | −48% | 3 of 58, −79% |
| Don | 306 | 34%, −2% | 63%, −10% | 20%, **+10%** | **+21%** | 8 of 71, **+9%** |
| Random (5 cards) | 42 | 12%, −67% | 40%, −28% | 2%, −93% | 0 of 32 | 0 of 10 |

Head to head (249 races): show hits model 165, Doug 144, Don 160. No line is
evidence of an edge.

## Notes for information (Doug)

* **a.** R1 winner **#1 Tufsi** (9.4-1, **$20.80**) was a real shipper from RP
  (last raced 21Oct26 RP, 7th), "bobbled at the start, 4 wide, up late". The
  live model ranked her **last** (10th of 10 before the scratches, 8th of 8
  after; P(ITM) 0.207, coverage 65%); the shadow model also had her outside
  its top four. The R1 trifecta 1-9-3 paid **$2,396.85 for 50¢**.
* **b.** R7 consensus favourite #3 Love Getaway (1.0-1) steadied in tight
  quarters on the turn and ran 5th; R7 winner #5 Karsyn's Ocean paid $23.20.
* **c.** The model's top three in R5 were the first three in another order
  (6-5-7): exacta and trifecta box hits.
