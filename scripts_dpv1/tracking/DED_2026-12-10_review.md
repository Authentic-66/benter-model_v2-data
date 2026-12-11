# DED 2026-12-10 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-10T10:18:26`,
pre-race, bridged (`ded1210y.pdf`), 74 rows (`picks/DED_2026-12-10_20261210-1018.*`,
committed e35b840). Built after the FG 11/28 live load. Model on HOLD
(HOLD_STATUS unchanged). **Shadow forward test card #3. Short-price test card
#2. Random control card #2.** First card with the display-only input warnings
(12/10 lines from a no-save run, `input_warnings_DED_2026-12-10.txt`).

Scored 2026-12-10 evening. Read-only on the live model. **Track fast all
night.**

## Side-by-side (part C)

* Run 12/10 after the card: `0 differing cells ... hash equal True`, `picks:
  74 rows, 0 diffs`, **clean, streak 1 of 14**.

## Pre-race

* **Model:** logged 10:18 CST. Reranker #1 changes R1 (#1 → #6), R2 (#9 →
  #11) and R4 (#8 → #6). High-confidence #1s **R3 #9 and R5 #8 = post-test
  #19–20**.
* **Doug:** sent **1:38 PM CT**; R1 off **4:48 PM**: **all 8 races valid**.
  Taken from `DED_2026-12-10_picks.html`.
* **Don:** picks, POD R2 #5 Scar Ship (8-1), EP4 and LP4. Same page. No alts.
* **Random:** made **10:18 CST** (33353fe), before R1.
* Post times (CT, chart): R1 4:48, R2 5:20, R3 5:47, R4 6:15, R5 6:41, R6
  7:08, R7 7:34, R8 8:03.
* **Scratches (chart), 9, matching Doug's count:** R1 #12 Mo's Little
  Darlin and #11 Shining Away (also-eligibles); **R2 #11 Hay Jude
  (also-eligible; the model's #1)** and #10 Skenes Crews (vet); R3 #1 Into
  Everything (vet); R5 #6 A Lotta Shance and #3 Black Candy (vet); R7 #4
  Tiedthe Knot (vet); R8 #1 Battle Star (vet).
* **Late jockey changes, 2, both to Theodrick Ledet:** R1 #6 Jailhouse
  Religion (PP Juan Vargas; **the model's #1, pulled up**); R3 #6 Meaner
  Than Mean (PP Jose Florian; 6th at 49.8-1).

## Load (2026-12-10)

* `load_chart.py` on `DED121026USA.pdf`: `backup verified:
  racing_full.db.pre-ded1210res.bak`; `+8r 65e (purged 74 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-10 8 races, 65
  entries, 63 with a finish`. 74 − 65 = the 9 scratches.
* **No DQs, no dead heats.** **2 DNFs:** R1 #6 Jailhouse Religion ("pulled
  up, walked off") and R7 #7 Creole Lady ("brief bid, done, eased").
* `score_predictions.py`: 8 races, 65 rows (3,700 total), 9 scratched.
* Pick 4 (per $0.50): early (R2–R5) 1/10/11-1/9-6-2 **$37.50**; late
  (R5–R8) 2-8-5-6 **$359.70**. Pick 5 (R1–R5) $90.85; (R4–R8) $2,204.10.

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #1 Classic Embrace | 0.8 (fav) | 3.60 |
| 2 | #1 Tdzshininluckystar | 2.6 (fav) | 7.20 |
| 3 | #9 More Wickedly | 0.5 (fav) | 3.00 |
| 4 | #6 Clearly Majestic | 1.1 (fav) | 4.20 |
| 5 | #2 Charco | 2.7 | 7.40 |
| 6 | #8 Moonlight Max | 0.9 (fav) | 3.80 |
| 7 | #5 Mo Sky | 7.5 | 17.00 |
| 8 | #6 Cain Bridge | 6.9 | 15.80 |

## FG hand downloads loaded live (maintenance, 12/10)

All three were put in `Fair Grounds/fg-results-2026/` by Doug and loaded with
`load_chart.py` (each with its own verified backup); `known_gaps.csv` rows
closed.

| chart | result | backup | horses now with their last race |
|---|---|---|---|
| FG 11/28 (10:11, before the 12/10 card) | +9r 65e, 0 errors | pre-fg1128res.bak | Griolet (DED 12/09 R4 winner) |
| FG 11/21 (evening, after the DED chart) | +9r 68e, 0 errors; R8 dead heat for 1st | pre-fg1121res.bak | Tdzshininluckystar, Hay Jude (12/10 R2), Tonteria (12/05 R2) |
| FG 11/26 (evening) | +10r 85e, 0 errors | pre-fg1126res.bak | Astrologysprotege (R5), Charlie Prime (R6) |

FG 11/21 and 11/26 were loaded after tonight's card, so the 12/10 picks did
not see them; the next card build uses them. shadow.db does not have them yet
(shadow takes DED charts only nightly).

## Shadow forward test, card #3 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 65 | 0.5946 | 2 / 5 (of 7) |
| shadow | all | 65 | **0.5938** | **3 / 5** (of 7) |

No shippers by the shadow's rule tonight (the live shipper flags were three
first-time starters). Shadow's four different #1s: **R1 #1 Classic Embrace
WON** (live #1 pulled up), R3 #10 Spicy Mustard 2nd (live #9 won), **R7 #5 Mo
Sky WON** (7.5-1; live #1 3rd), R8 #5 Its Billy Baroo 4th (live #8 3rd).

**Running, 3 of 20 cards:** all (204 starters) live **0.6321** vs shadow
0.6359; shippers (5) live 0.7191 vs shadow 0.8560; non-shippers (199) live
0.6300 vs shadow 0.6304. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 6-1-4-5 | 1-9-7-2 | **DNF** (16.7, pulled up) | 2 of 10 | 1/3 | miss | miss | miss |
| 2 | 9-5-1-3 (#11 scr) | 1-6-4-5 | 7th (3.7) | 3 of 9 | 1/3 | miss | miss | miss |
| 3 | 9-10-2-8 | 9-10-8-3 | **1st** (0.5 fav) | 1 of 9 | 2/3 | **hit** $2.30 | miss | miss |
| 4 | 6-8-1-7 | 6-8-2-5 | **1st** (1.1 fav) | 1 of 10 | 2/3 | **hit** $10.50 | miss | miss |
| 5 | 8-1-2-5 | 2-1-8-5 | **3rd** (1.3 fav) | 3 of 6 | 3/3 | miss | **hit** $13.80 | **hit** $5.35 |
| 6 | 7-2-8-6 | 8-2-5-7 | 4th (3.9) | 3 of 8 | 2/3 | miss | miss | miss |
| 7 | 1-7-5-2 | 5-3-1-6 | **3rd** (2.5) | 3 of 6 (7.5-1) | 2/3 | miss | miss | miss |
| 8 | 8-5-4-7 | 6-4-8-5 | **3rd** (3.0) | 5 of 7 (6.9-1) | 2/3 | miss | miss | miss |

**Model:** #1 won **2** (R3, R4), ITM **5 of 8**. $2 win **$7.20 on $16
(−55.0%)**. Top-3 overlap 15 of 24, its best this week. **Card log loss
0.5946 per starter (base 0.6144), Brier 0.198**; 65 starters, sum P(ITM)
21.63 vs 24 ITM.

### Reranker (`reranker_changes.csv`)

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 1 | #1 Classic Embrace (0.8 fav) | **1st** | #6 Jailhouse Religion (16.7) | **DNF** (pulled up) | 7.010 → 6.954 (better) |
| 2 | #9 Slewssongofthenile | 7th | #11 Hay Jude | **scratched** | not a review race |
| 4 | #8 Ampitup (5.2) | **2nd** | #6 Clearly Majestic (1.1 fav) | **1st** | 4.974 → 5.140 (worse) |

* **R2 and the scratch rule.** The review counts a race only when the two #1s
  differ **among the horses that ran** (`both_ran` = 1). Hay Jude scratched,
  so among the runners the base and reranked orders both start with #9
  Slewssongofthenile: **not a qualifying race** (logged with `both_ran` 0,
  same as 11/07 R2). So tonight adds **two** review races, not three: **R1 =
  race 34, R4 = race 35.**
* **R1:** the DNF counts as a starter off the board.

**Reranker review: 35 of 40.**

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–35 (fixed reader, 12/03–12/10) | 8 | 2 / 4 | 1 / 4 | 42.40 → 41.92 |
| **pooled** | **35** | **8 / 21** | **9 / 17** | **179.77 → 178.37** |

The reranked #1 leads by 4 ITM with 5 races left; at worst it ends 1
behind, so "clearly behind" (6 or more) cannot be met (roadmap note, 12/10).
Still logged to 40.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 19 | 3 | #9 More Wickedly | 64.3 | 3/1 | 0.5 | **1st** | 3.00 | 2.10 |
| 20 | 5 | #8 Our Favorite Son | 66.1 | 3/1 | 1.3 (fav) | **3rd** | – | – |

Tonight 1 W, 2 ITM (1.30 expected); place $2.10 on $4. **Post-test #1–20: 6
W, 15 ITM (13.39 expected); $2 place $32.20 on $40 (−19.5%); $2 win $27.10
on $40 (−32.3%).** Not evidence of anything.

## Consensus (`consensus_top1.csv`)

* **R4 #6 Clearly Majestic: CONFIRMED.** Three-way #1, no R4 scratches.
  **WON at 1.1-1**, $4.20 / $2.60 / $2.40; #8 Ampitup (everyone's 2nd) 2nd.
* No other three-way #1 after scratches (R2: model #9, Don #5, Doug #1).
* File now **42 graded, 16 W, 31 ITM**.

## Doug short-price test (paper; card #2)

`short_price_test.py add --date 2026-12-10` (no `--late` races: picks 1:38
PM, R1 4:48 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 1 | #1 Classic Embrace | 0.8 | **1st** | 3.60 |
| 4 | #6 Clearly Majestic | 1.1 | **1st** | 4.20 |
| 6 | #8 Moonlight Max | 0.9 | **1st** | 3.80 |

Not under 2-1 at final odds: R3 #10 Spicy Mustard **2.3** (2nd) and R5 #2
Charco **2.7** (won, $7.40), so neither counts.
**Running: 6 of 100, 4 W (66.7%), implied 47.5%, actual − implied +19.1%
(90%: −10.8% to +49.1%), $2 win ROI +14.2%.** Pass mark not met so far
(running, not a verdict).
**Model over-5-1 #1s (information only): R1 #6 Jailhouse Religion 16.7-1,
pulled up. Total 1 race, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #6 | DNF | #1 | **1st** | #1 | **1st** | #9 (#11 scr) | **2nd** |
| 2 | #9 (#11 scr) | 7th | #5 | 4th | #1 | **1st** | #5 | 4th |
| 3 | #9 | **1st** | #9 | **1st** | #10 | **2nd** | #7 | 9th |
| 4 | #6 | **1st** | #6 | **1st** | #6 | **1st** | #2 | **3rd** |
| 5 | #8 | **3rd** | #8 | **3rd** | #2 | **1st** | #5 | 4th |
| 6 | #7 | 4th | #8 | **1st** | #8 | **1st** | #8 | **1st** |
| 7 | #1 | **3rd** | #2 | 5th | #2 | 5th | #7 | DNF |
| 8 | #8 | **3rd** | #5 | 4th | #8 | **3rd** | #7 | 5th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 2 | 5 | $7.20 (−55.0%) | 15/24 | 2 ($12.80) / 1 ($13.80) / 1 ($5.35) |
| Don | 4 | 5 | $14.60 (−8.7%) | 14/24 | 2 ($12.80) / 1 ($2.80) / 2 ($12.18) |
| **Doug** | **5** | **7** | **$26.20 (+63.7%)** | 14/24 | 3 ($27.10) / 2 ($16.60) / 3 ($25.47) |
| Random (control) | 1 | 3 | $3.80 (−76.2%) | 9/24 | 0 / 0 / 0 |

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/10)

The replay added 34 rows (model 12, Don 11, Doug 11); all 1,020 earlier rows
unchanged (scratch run first).

| span | source | races | #1 W | #1 ITM | $2 win ROI |
|---|---|---|---|---|---|
| after the 12/01 release | Model | 42 | 7 | 24 | −66.1% |
| | Don | 50 | 16 | 35 | −1.1% |
| | Doug | 42 | 14 | 25 | **+21.5%** |
| Meet (34 cards) | Model | 282 | 78 | 183 | −24.0% |
| | Don | 281 | 92 | 178 | −6.0% |
| | Doug | 224 | 67 | 131 | −11.5% |
| | Random | 16 (2 cards) | 1 | 7 | −88.1% |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R2 #5 Scar Ship (8-1 ML) | – | lost, 4th at 3.8-1 |
| EP4 R2–R5 | 1,5,10,11 / 8,9,10 / 6,7,8 / 2,8 (72) | $36 | **HIT** 1-9-6-2, $37.50 per $0.50 × 3 combos = **$112.50** (+$76.50; Doug confirmed 12/11) |
| LP4 R5–R8 | 2,5,8 / 2,7,8 / 1,2 / 1,5,8 (54) | $27 | lost in R7 (#5, 7.5-1) and R8 (#6, 6.9-1); R8 #1 scratched → fav #5 (4th). Paid $359.70 |

**EP4 and the scratch rule:** R2 #10 and #11, both on Don's leg, scratched
and run as the post-time favourite #1, the winner. The leg then holds #1
three times, so **three combinations pay: 3 × $37.50 = $112.50 on $36**
(the chart lists the winning R2 numbers as 1/10/11). **Confirmed by Doug
12/11: record $112.50 on $36 (+$76.50)**; the TwinSpires result line lists
1,10,11 as winning in that leg. ($37.50 was the per-$0.50 price.) Don 12/10:
$63 on Pick 4s, $112.50 back; POD 0 of 1.

### Doug's bets and bankroll (TwinSpires' actual payouts)

| R | bet | cost | result |
|---|---|---|---|
| 5 | $0.10 super box 1,2,5,8 (24) | $2.40 | **WON** 2-1-8-5: TwinSpires **$5.33** (chart $5.35) |

$2.40 on the DED card: **meets the $2 minimum, so the 12/10 PP refund
(+$3.85) is due 12/11 morning: logged as PENDING (amount 0), not received.**
Bankroll: $47.93 (after the 12/10 PP) − 2.40 + 5.33 = **$50.86**; $54.71
once the refund posts.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

No stale last race, and jockey/trainer history for all eight post-scratch #1s.
Notes only: R1 #6 Jailhouse Religion pulled up after a late rider change; R2
#9 was the post-scratch #1 (Hay Jude scratched).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-10`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 1 | #2 Perfect Delight | DED 11/18 R6 | no contest, no result exists | 0.180 | 6.1 | 4 |
| 1 | #3 Fern Spirit | DED 11/18 R6 | same | 0.150 | 34.1 | 9 |
| 1 | #7 My Idea | DED 11/18 R6 | same | 0.083 | 76.5 | **3** |
| 1 | #10 Eskenforave and Ak | DED 11/18 R6 | same | 0.176 | 25.2 | 7 |
| 2 | #1 Tdzshininluckystar | FG 11/21 | chart loaded after the run | 0.298 | 2.6 | **1** |
| 5 | #7 Astrologysprotege | FG 11/26 | chart loaded after the run | 0.305 | 16.8 | 5 |
| 6 | #3 Charlie Prime | FG 11/26 | chart loaded after the run | 0.347 | 56.5 | 5 |

The tally files the 11/18 R6 horses as "chart incomplete at run": that race
was declared a no contest, so the DB rightly holds no result. Its "loaded
after run (2026-12-11)" date is UTC (loaded 12/10 evening CST). 12/10: data
tracks 7 starters, 2 ITM vs 1.5; no-data 0.

| group (11/04–12/10) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 82 | **33** | **26.0** | 7 | 8.4 |
| both | 115 | 44 | 36.0 | 10 | 11.6 |
| all other starters | 1,380 | 517 | 481.8 | 177 | 161.2 |

## Key-race STRONG horses (12/10 report)

| R | horse | finished | odds |
|---|---|---|---|
| 1 | #9 Cheyenne Moon | **2nd** ("dueled, just missed") | 7.0 |
| 3 | #3 Rockaby Baby | 4th | 72.6 |
| 3 | #6 Meaner Than Mean | 6th | 49.8 |
| 6 | #4 Poppa Magic | 7th | 33.9 |
| 8 | #1 Battle Star | scratched (vet) | – |

1 of 4 starters in the money.

## Watch list

| R | horse | watch | model rank (logged) | finished | odds |
|---|---|---|---|---|---|
| 2 | #6 Lee Street | T Ronnie P. Ward | 11 of 11 | **2nd** | 44.8 |
| 2 | #9 Slewssongofthenile | T Ronnie P. Ward | 2 (post-scratch #1) | 7th | 3.7 |
| 3 | #3 Rockaby Baby | T Ronnie P. Ward | 9 | 4th | 72.6 |
| 7 | #3 Inawinner | T Ronnie P. Ward | 5 of 7 | **2nd** | 8.3 |

Meet tally (`watch_people_tally.csv`): T Ronnie P. Ward 61 starts (+4), 7 W,
24 ITM vs 19.14 summed P(ITM) (+4.86). Others unchanged.

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/10)

34 cards (model's 12/02 excluded; `PYTHONHASHSEED=0`); summary by hand.
* Model: show −7% (65%); win −26%; top-2 exacta −46%. Head to head (223
  races) show hits 148 vs Doug 130, Don 143.
* Doug: win −11% (was −14%); top-2 exacta −12%; a second top-2 Pick 4 hit
  (12/10 early).
* Don: win −6%; top-2 exacta box **+4%** (55 of 280).
* Random (2 cards): 1 W, 7 ITM of 16; win −88%.
* No line is evidence of an edge.

## Notes for information (Doug)

* **a.** The R2 winner **#1 Tdzshininluckystar** (2.6-1) was one of the
  horses whose last race (FG 11/21) was not on file at card time (flagged by
  the stale-last-race warning). The model had him 4th (P(ITM) 29.8);
  post-scratch 3rd. FG 11/21 is now loaded.
* **b.** The R8 winner **#6 Cain Bridge** (6.9-1, $15.80) was a first-time
  starter carrying the wrong shipper flag (the warning said so). The model
  had him 6th of 8 (30.9).
* **c.** Watch-list trainer **Ronnie Ward ran 2nd twice**: R2 #6 Lee Street
  (44.8-1, the model's last) and R7 #3 Inawinner (8.3-1).
