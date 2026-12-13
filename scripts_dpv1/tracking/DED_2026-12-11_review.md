# DED 2026-12-11 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-11T09:45:10`,
pre-race, bridged (`ded1211y.pdf`), 72 rows (`picks/DED_2026-12-11_20261211-0945.*`,
committed bc57b1c). First card built with FG 11/21 + 11/26 live; first saved
picks file with the input warnings. Model on HOLD (HOLD_STATUS unchanged).
**Shadow forward test card #4. Short-price test card #3. Random control card #3.**

Scored 2026-12-12 morning. Read-only on the live model. **Track fast all
night**, all races on dirt.

**Don's race-by-race picks** were not on file at the first scoring; Doug sent
them 12/12 evening (taken at scoring, not logged before post). Don's lines
below were filled in then (update 12/12 evening).

## Side-by-side (part C)

* Run 12/11 after the card: `0 differing cells ... hash equal True`, `picks:
  72 rows, 0 diffs`, **clean, streak 2 of 14** (bc57b1c).
* 12/12 card (run 12/12 09:13): clean, **streak 3 of 14** (ff70c83).

## Pre-race

* **Model:** logged 09:45 CST. **No reranker #1 changes.** High-confidence
  #1s **R1 #7, R3 #2, R4 #5, R5 #4, R8 #6 = post-test #21–25**.
* **Doug:** taken 12/12 from `DED_Picks.xlsx`, sheet "DED 12.11.26" (read from
  a copy). The workbook was last saved **4:02 PM CT 12/11**; R1 off **4:41
  PM**, so the sheet existed before every race: **all 9 races valid**.
* **Don:** POD R5 #4 Kingscote, EP4, LP4 (from Doug's note); race picks
  given by Doug 12/12 evening.
* **Random:** made **09:45:15 CST** (24097e5), before R1. Orders reproduce
  from the seed against the pre-chart backup (see loose end e).
* Post times (CT, chart): R1 4:41, R2 5:10, R3 5:37, R4 6:05, R5 6:34, R6
  7:01, R7 7:27, R8 7:54, R9 8:21.
* **Scratches (chart), 11, matching Doug's count:** R1 #1 Perfect Tempo (vet;
  the model's 2nd); **R2 #1 Deal Me Trips, #3 Steel Argument and #9 Gypsy
  Squall (all vet; #9 the model's #1)**; R3 #8 Shalee's Money (vet); R4 #1
  Taken It (vet); R5 #2 Holiday Fantasy (re-entered) and #9 Pathto Success
  (vet); R6 #6 Hedge (vet); R9 #5 Not Behavin (vet) and #11 Take This City
  (also-eligible, not drawn in).
* **Late jockey changes: none.** Every chart rider matches
  `pp_entries_raw.pp_jockey` (the only differences are middle initials, e.g.
  "Barrera Elio J" vs "Barrera, Elio"). No rows added to
  `late_jockey_changes.csv`.

## Load (2026-12-12)

* `load_chart.py` on `DED121126USA.pdf`: `backup verified:
  racing_full.db.pre-ded1211res.bak`; `+9r 61e (purged 72 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-11 9 races, 61
  entries, 61 with a finish`. 72 − 61 = the 11 scratches.
* **No DQs, no dead heats, no DNFs.**
* `score_predictions.py`: 9 races, 61 rows (3,761 total), 11 scratched. (Its
  "top pick 4/8" leaves out R2, where the logged #1 scratched; the
  post-scratch line below counts all nine.)
* Pick 4 (per $0.50): early (R2–R5) 2-2-5-4 **$30.45**; late (R6–R9) 2/6-4-6-5/7/11
  **$48.25**. Pick 5 (R1–R5) $149.15; (R5–R9) $181.15.

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #2 Seraphinas Love | 3.2 | 8.40 |
| 2 | #2 Quikonthetrigger | 2.1 (fav) | 6.20 |
| 3 | #2 Money Train | 3.5 | 9.00 |
| 4 | #5 Memory Maker | 1.0 (fav) | 4.00 |
| 5 | #4 Kingscote | 1.8 (fav) | 5.60 |
| 6 | #2 Thunderhawk | 1.5 (fav) | 5.00 |
| 7 | #4 No Mo Rich | 1.7 (fav) | 5.40 |
| 8 | #6 Polar Wolf | 2.6 | 7.20 |
| 9 | #7 Magamak | 0.8 (fav) | 3.60 |

Six favourites won. R6 #2 Thunderhawk and #7 Purple Heart were both 1.5; the
chart marks #2 as the favourite.

## Shadow forward test, card #4 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 61 | 0.6454 | 4 / 6 (of 8) |
| shadow | all | 61 | **0.6239** | **5 / 6** (of 8) |
| live | shippers | 4 | 0.9667 | |
| shadow | shippers | 4 | **0.7935** | |
| live | non-shippers | 57 | 0.6229 | |
| shadow | non-shippers | 57 | **0.6120** | |

"Of 8" leaves out R2, where the pre-race #1 scratched. The one different #1
on the card: **R9, shadow #7 Magamak WON** (0.8-1, a shipper from RP; live had
him 6th, P(ITM) 24.4) where live #4 Firstup ran 2nd.

**Running, 4 of 20 cards:** all (265 starters) live 0.6352 vs **shadow
0.6332**; shippers (9) live 0.8291 vs shadow 0.8282; non-shippers (256) live
0.6284 vs shadow 0.6263. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 7-6-2-4 (#1 scr) | 2-3-8-4 | 6th (1.7 fav) | 3 of 7 | 1/3 | miss | miss | miss |
| 2 | 2-8-4-5 (#9, #3, #1 scr) | 2-6-4-7 | **1st** (2.1 fav) | 1 of 6 | 2/3 | miss | miss | miss |
| 3 | 2-6-1-3 | 2-6-3-1 | **1st** (3.5) | 1 of 7 | 2/3 | **hit** $10.20 | miss | **hit** $10.75 |
| 4 | 5-2-7-4 | 5-7-2-4 | **1st** (1.0 fav) | 1 of 6 | 3/3 | miss | **hit** $8.15 | **hit** $3.75 |
| 5 | 4-7-8-5 (#2 scr) | 4-1-6-8 | **1st** (1.8 fav) | 1 of 7 | 1/3 | miss | miss | miss |
| 6 | 5-7-4-2 (#6 scr) | 2-7-4-5 | 4th (2.7) | 4 of 6 | 2/3 | miss | miss | **hit** $5.31 |
| 7 | 7-3-5-4 | 4-7-5-2 | **2nd** (2.7) | 4 of 7 | 2/3 | miss | miss | miss |
| 8 | 6-2-1-5 | 6-1-3-4 | **1st** (2.6) | 1 of 6 | 2/3 | miss | miss | miss |
| 9 | 4-6-3-7 (#5, #11 scr) | 7-4-3-8 | **2nd** (2.4) | 4 of 9 | 2/3 | miss | miss | miss |

**Model:** post-scratch #1 won **5** (R2, R3, R4, R5, R8), ITM **7 of 9**.
$2 win **$32.00 on $18 (+77.8%)**, its best card of the meet. Top-3 overlap
17 of 27. Its top picks alone hit the **early Pick 4 (2-2-5-4, $30.45 per
$0.50)**. **Card log loss 0.6454 per starter (base 0.6472), Brier 0.225**; 61
starters, sum P(ITM) 22.78 vs 27 ITM.

### Reranker (`reranker_changes.csv`)

No #1 changes on 12/11, so nothing is logged and nothing counts. **Reranker
review stays at 35 of 40** (pooled: reranked #1 8 W / 21 ITM, base #1 9 W / 17
ITM, summed P(ITM) LL 179.77 → 178.37). The 12/12 card adds three changed
races (R3, R6, R8), logged pre-race.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 21 | 1 | #7 Crescent Sky | 78.1 | 2/1 | 1.7 (fav) | 6th | – | – |
| 22 | 3 | #2 Money Train | 63.5 | 3/1 | 3.5 | **1st** | 9.00 | 3.20 |
| 23 | 4 | #5 Memory Maker | 72.2 | 9/5 | 1.0 (fav) | **1st** | 4.00 | 2.60 |
| 24 | 5 | #4 Kingscote | 63.8 | 5/1 | 1.8 (fav) | **1st** | 5.60 | 4.40 |
| 25 | 8 | #6 Polar Wolf | 66.5 | 7/2 | 2.6 | **1st** | 7.20 | 4.00 |

Tonight 4 W, 4 ITM (3.44 expected); place $14.20 on $10 (+42.0%), win $25.80
on $10. **Post-test #1–25: 10 W, 19 ITM (16.83 expected); $2 place $46.40 on
$50 (−7.2%); $2 win $52.90 on $50 (+5.8%).** None over 4-1 at final odds.
Not evidence of anything (Test 1 failed 11/29; the OOS check found no edge).

## Consensus (`consensus_top1.csv`)

* **R1 #7 Crescent Sky: LOST**, 6th at 1.7-1 (fav), "pressed, faded".
  Three-way #1 (model, Doug, Don); R1 #1 scratched (the model's 2nd, not a
  #1).
* **R3 #2 Money Train: WON** at 3.5-1, $9.00 / $3.20 / $2.40, "speed, clear,
  urging"; #6 Strike Power Queen (model and Doug 2nd) 2nd. Doug had a $0.10
  super part-wheel in R3 (lost: #3 3rd).
* Don's list (12/12 evening) confirms his #1 in both races (R1 #7, R3 #2).
* File now **44 graded, 17 W, 32 ITM**.

## Doug short-price test (paper; card #3)

`short_price_test.py add --date 2026-12-11` (no `--late` races: the workbook
was saved 4:02 PM, R1 off 4:41 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 1 | #7 Crescent Sky | 1.7 | 6th | – |
| 8 | #4 Candy Constitution | 1.4 (fav) | 4th | – |

Not under 2-1 at final odds: **R2 #2 Quikonthetrigger 2.1** (won, $6.20), so
it does not count; every other Doug #1 was 2.7 or longer.
**Running: 8 of 100, 4 W (50.0%), implied 43.7%, actual − implied +6.3% (90%:
−17.8% to +31.8%), $2 win ROI −14.4%.** Pass mark not met so far (running,
not a verdict).
**Model over-5-1 #1s (information only): none tonight (longest post-scratch
#1 was 3.5). Total 1 race, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #7 | 6th | #7 | 6th | #7 | 6th | #2 | **1st** |
| 2 | #2 (#9 scr) | **1st** | #8 (#3, #1 scr) | 5th | #2 | **1st** | #2 | **1st** |
| 3 | #2 | **1st** | #2 | **1st** | #2 | **1st** | #5 | 7th |
| 4 | #5 | **1st** | #5 | **1st** | #7 | **2nd** | #5 | **1st** |
| 5 | #4 | **1st** | #4 | **1st** | #7 | 5th | #4 | **1st** |
| 6 | #5 | 4th | #5 | 4th | #3 | 6th | #7 | **2nd** |
| 7 | #7 | **2nd** | #4 | **1st** | #7 | **2nd** | #1 | 7th |
| 8 | #6 | **1st** | #4 | 4th | #4 | 4th | #1 | **2nd** |
| 9 | #4 | **2nd** | #7 | **1st** | #6 | 6th | #8 (#11 scr) | 4th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| **Model** | **5** | **7** | **$32.00 (+77.8%)** | 17/27 | 1 ($10.20) / 1 ($8.15) / 3 ($19.81) |
| Don | 5 | 5 | $27.60 (+53.3%) | 16/27 | 3 ($21.00) / 2 ($30.60) / 1 ($3.75) |
| Doug | 2 | 4 | $15.20 (−15.6%) | 16/27 | 2 ($16.50) / 1 ($8.15) / 1 ($3.75) |
| Random (control) | 4 | 6 | $24.20 (+34.4%) | 15/27 | 1 ($5.60) / 1 ($18.05) / 1 ($3.75) |

Random beat Doug tonight on win money: six favourites won, and Random drew
four of the winners (R1 at 3.2 among them). One card says nothing.

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/12)

The replay added **34 rows (model 12, Doug 11, Don 11)**: 23 on the first
run (all 1,054 earlier rows unchanged), then Don's 11 on 12/12 evening (all
1,077 earlier rows unchanged; scratch run first both times).

| span | source | races | #1 W | #1 ITM | $2 win ROI |
|---|---|---|---|---|---|
| after the 12/01 release | Model | 51 | 12 | 31 | −40.7% |
| | Don | 59 | 21 | 40 | **+7.2%** |
| | Doug | 51 | 16 | 29 | **+15.0%** |
| Meet (35 cards) | Model | 291 | 83 | 190 | −20.8% |
| | Don | 290 | 97 | 183 | −4.1% |
| | Doug | 233 | 69 | 135 | −11.7% |
| | Random | 25 (3 cards) | 5 | 13 | see bet-type file |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R5 #4 Kingscote (5-1 ML) | – | **WON** at 1.8-1 (fav), **$5.60** |
| EP4 R2–R5 | 1,3,5,8 / 1,2,6 / 2,5,7 / 4,9 (72) | $36 | **HIT** 2-2-5-4: **4 × $30.45 = $121.80** (+$85.80) |
| LP4 R6–R9 | 2,5,7 / 4,5,7 / 2,4,6 / 5,7 (54) | $27 | **HIT** 2-4-6-7: **2 × $48.25 = $96.50** (+$69.50) |

* **EP4, Doug's count confirmed.** R2 #1 and #3 (both on the ticket)
  scratched and run as the post-time favourite #2 Quikonthetrigger, the
  winner; R5 #9 scratched and runs as the favourite #4 Kingscote, the winner,
  already on the ticket. 2 (R2) × 1 × 1 × 2 (R5) = **4 winning combinations**.
* **LP4 also hit: CONFIRMED 12/12 and recorded.** Under the same rule, R9 #5
  runs as the favourite #7 Magamak, the winner, already on the ticket, so **2
  combinations pay** ($48.25 per $0.50). The chart's Pick 4 payout line lists
  the R9 leg as **5/7/11**, which includes the scratched #5 (and the R6 leg as
  2/6). R6 #6 was not on the ticket.
* Don 12/11: $63 on Pick 4s, $218.30 back; POD 1 of 1.

### Doug's bets and bankroll (TwinSpires' actual payouts)

| track | R | bet | cost | result |
|---|---|---|---|---|
| DED | 2 | $0.10 super box 2,4,7,8 (24) | $2.40 | lost (2-6-4-7; #6 2nd at 37.1-1) |
| DED | 3 | $0.10 super part-wheel 1,2,6/1,2,6/1,2,6/1-7 (24) | $2.40 | lost (2-6-3-1; #3 3rd) |
| CT | 1 | $0.10 super part-wheel 3,5,6/3,5,6/3,5,6/1-3,5,6,8 (18) | $1.80 | lost (personal; not DED scoring) |
| CT | 7 | $0.10 super box 2,3,6,8 (24) | $2.40 | lost (personal; not DED scoring) |

* 12/11 4:28 AM: **12/10 PP refund received, +$3.85** (pending rows marked
  received; amounts unchanged so the running balance stays right).
* 12/11 9:36 AM: 12/11 PP charge (−$3.85, already logged) **posted**.
* Bankroll: 47.01 + 3.85 − 2.40 − 2.40 − 1.80 − 2.40 = **$41.86** after
  12/11 = Doug's figure.
* $4.80 on the DED card: **meets the $2 minimum, so the 12/11 PP refund
  (+$3.85) is PENDING** (amount 0 until it posts).
* 12/12 PP file: −$3.85 → **$38.01** ($41.86 once the 12/11 refund posts).

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

No stale last race, and jockey/trainer history for all nine post-scratch #1s
(PP days off = DB days since in every case). R2 #2 was the post-scratch #1
(logged #1 #9 scratched).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-11`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 1 | #8 Si Graycie Go | HOU 02-07 | no data for track | 0.280 | 2.1 | **3** |
| 4 | #2 Tale of the Tail | FL 10-21 | no data for track | 0.531 | 2.5 | **3** |
| 8 | #4 Candy Constitution | IND 10-08 | no data for track | 0.425 | 1.4 | 4 |
| 9 | #7 Magamak | RP 10-23 | no data for track | 0.244 | 0.8 | **1** |

12/11: data tracks 0; no-data tracks 4 starters, 3 ITM vs 1.5 expected, 1 W
vs 0.5. The `cards:` line includes 12-11.

| group (11/04–12/11) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 86 | **36** | **27.5** | 8 | 8.8 |
| both | 119 | 47 | 37.5 | 11 | 12.1 |
| all other starters | 1,437 | 541 | 503.2 | 185 | 168.4 |

## Key-race STRONG horses (12/11 report)

| R | horse | finished | odds |
|---|---|---|---|
| 1 | #6 Thirtyone | 5th | 6.5 |
| 1 | #8 Si Graycie Go | **3rd** | 2.1 |
| 2 | #3 Steel Argument | scratched (vet) | – |
| 3 | #1 Angel's Anthem | 4th | 2.0 |
| 3 | #7 Saratoga Speak | 6th | 59.6 |
| 4 | #2 Tale of the Tail | **3rd** | 2.5 |
| 4 | #4 Kerrigan's Touch | 4th | 6.4 |
| 5 | #6 Vodka Martini | **3rd** | 3.1 |
| 6 | #1 Ru Mor Starter | 5th | 12.4 |
| 7 | #7 Tuition Man | **2nd** | 2.7 |
| 9 | #4 Firstup | **2nd** | 2.4 |

5 of 10 starters in the money, no winners.

## Watch list

| R | horse | watch | model rank (logged) | finished | odds |
|---|---|---|---|---|---|
| 1 | #8 Si Graycie Go | T W.B. Calhoun | 6 of 8 (5 of 7 runners) | **3rd** | 2.1 |

Meet tally (`watch_people_tally.csv`): T W.B. Calhoun 24 starts (+1), 6 W, 14
ITM vs 8.63 summed P(ITM) (+5.37). Others unchanged.

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/11)

35 cards (model's 12/02 excluded; `PYTHONHASHSEED=0`), rerun 12/12 evening with Don's 12/11 picks; summary by hand.
* Model: show −6% (66%); win −23% (was −26%); top-2 exacta −46%. Head to head (232
  races) show hits 155 vs Doug 134, Don 148.
* Doug: win −12%; top-2 exacta −12%.
* Don: win −5%; top-2 exacta box **+5%** (58 of 289); top-1 Pick 3 +23%; top-2
  Pick 4 +15% (8 of 67).
* Random (3 cards): 5 W, 13 ITM of 25; win −44%.
* No line is evidence of an edge.

## Loose ends from the 12/11 status check

* **a. Don's 12/10 EP4: recorded at $112.50 on $36 (+$76.50)** in
  `don_bets.csv`, the 12/10 review and `DED_bet_type_hits.md` (e4d878c).
* **b. 12/11 Part C: clean, streak 2 of 14** (run 12/11 15:52 UTC, 72 picks,
  0 diffs).
* **c. 12/11 key-race STRONG flags:** written 12/11 09:48
  (`key_race/DED_2026-12-11_key_race.txt`), 11 STRONG; graded above.
* **d. 12/11 input warnings (saved picks file), 9, all "first-time starter
  (no PP race lines): the shipper flag is wrong":** R1 #2 Seraphinas Love
  (**won**) and #4 Pam's Baby; R3 #4 Windeysashaybye and #8 Shalee's Money
  (scratched); R7 #5 Ontheblackhandside (3rd), **#4 No Mo Rich (won, 1.7
  fav)**, #6 Zembiec the Lion, #2 Peelay's Illusion and #1 Mo Secret.
* **e. Random 12/11: 24097e5, 09:45:15 CST.** `random_picks.py --verify` now
  prints MISMATCH for every race on 12/10 and 12/11, because it rebuilds the
  field from the live DB, which no longer holds the scratched horses once the
  chart is loaded. Rebuilt from the pre-chart backups
  (`pre-ded1211res.bak`, `pre-ded1210res.bak`), **all orders reproduce on both
  nights.** Tool limitation only (verify works until the chart load); not
  changed.

## Shadow DB: FG 11/21, 11/26, 11/28

Already in `shadow.db`: loaded 12/11 morning right after the 09:39 backup
`shadow.db.pre-fg1121-1128.bak`, before the 12/11 shadow card. FG 11/21 9
races, 68 entries; 11/26 10 races, 85 entries; 11/28 9 races, 65 entries; 0
errors, all with a finish. Not reloaded (a second load would duplicate).

## Notes for information (Doug)

* **a.** The R1 winner **#2 Seraphinas Love** was a **first-time starter**,
  10/1 morning line, bet to **3.2-1**, carrying the **wrong shipper flag**
  (the input warning said so). She was **Random's #1**; the model had her 4th
  (P(ITM) 35.6).
* **b.** **R2 lost three horses to vet scratches** (#1 Deal Me Trips, #3
  Steel Argument, #9 Gypsy Squall), including **both the model's top pick
  (#9) and Don's (#3)**; program #1 Deal Me Trips (his 3rd pick) went too, so
  his top pick moved to his 2nd, #8 Dixie's Astro (5th). Post-scratch the model's #2 Quikonthetrigger won at 2.1
  (fav), as did Doug's and Random's #1.
* **c.** The R7 winner #4 No Mo Rich (1.7 fav) was also a first-time starter
  with the wrong shipper flag; the model had him 4th.
* **d.** R9: the shadow's #1 Magamak (RP shipper) won at 0.8-1; live had him
  6th of 11.
