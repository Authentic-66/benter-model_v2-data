# DED 2026-12-12 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-12T09:11:53`,
pre-race, bridged (`ded1212y.pdf`), 71 rows (`picks/DED_2026-12-12_20261212-0911.*`,
committed ff70c83). Built after the DED 12/11 chart load. Model on HOLD
(HOLD_STATUS unchanged). **Shadow forward test card #5. Short-price test card
#4. Random control card #4.**

Scored 2026-12-12 night. Read-only on the live model. **Track sloppy all
night**, all races on dirt.

## Side-by-side (part C)

* Run 12/12 09:13 after the card: clean, **streak 3 of 14** (ff70c83).

## Pre-race

* **Model:** logged 09:11 CST. Reranker #1 changes **R3 (#1 → #2), R6 (#1 →
  #3), R8 (#2 → #1)**. High-confidence #1s **R1 #1, R2 #2, R4 #2, R7 #2 =
  post-test #26–29**.
* **R1 race type (ROC):** the loader left R1's race type blank (first ROC race
  in the PP data). **Not relabelled** (Doug 12/12); the 09:11 picks stand.
  Logged in `chart_archive/known_gaps.csv` as "first ROC race; loader leaves
  race type blank" (ced5de8). A loader fix will be proposed, with a scratch
  proof first, only if more ROC races appear.
* **Doug:** sent by text, logged 12/12 evening before the results (ced5de8).
  Send times (CT) against the chart's off times: R1 4:24 / 4:42, R2 4:25 /
  5:09, R3 5:29 / 5:39, R4 5:38 / 6:08, R5 5:40 / 6:36, R6 5:42 / 7:02, R7
  5:43 / 7:37, R8 5:44 / 8:06, R9 5:44 / 8:36: **all 9 races valid**.
  * **R2:** sent 4:25 PM as 7-3-4-3; the duplicate 3 was corrected to 2 at
    5:38 PM, after R2. **Doug's ruling (close-out): an obvious typo, so 7-3-4-2
    counts for all grading, four-horse lines included.** The correction note
    stays in `doug_picks.csv`. (Post-scratch it changes nothing at the top:
    #7 ran 5th; the R2 superfecta was 3-2-4-6, so the box misses either way.)
  * **R9:** sent 5:44 PM as 1-3-4-9, but R9 had only 8 horses (no #9). A
    phone typo for 8, corrected at 9:30 PM, after R9. **Doug's ruling (12/12):
    1-3-4-8 counts for all grading, four-horse lines included**; the
    correction note stays in `doug_picks.csv`. Top pick #1 unchanged. (The
    R9 superfecta was 7-8-1-6, so the box misses.)
* **Don:** received 4:24 PM CT (before R1). PODs R2 #7 Contrabandist and R8
  #5 The Boss Soss; EP4 and LP4. No alts.
* **Random:** made **09:12:00 CST** (abaad34), before R1.
* Post times (CT, chart): R1 4:42, R2 5:09, R3 5:39, R4 6:08, R5 6:36, R6
  7:02, R7 7:37, R8 8:06, R9 8:36.
* **Scratches (chart), 6, all vet:** R1 #6 Adelyn's Rocking (the model's 7th);
  **R2 #8 Blondate (the model's 2nd, Don's 3rd) and #1 Red Barron**; R5 #2
  FJ's Flaco; R8 #6 Alvarado Cat; **R9 #5 Fund Lavender (the model's 3rd,
  Don's 4th, key-race STRONG)**. **No source's #1 scratched**, so nothing was
  promoted.
* **Late jockey changes: 1.** **R8 #8 G'wildcat** (PP Casey Fusilier, rode
  Alex Birzer; Fusilier rode no race on the card): 2.5-1 favourite, 5th,
  "speed, faded"; the model's 5th of 8 runners, Don's 2nd pick. Row added to
  `late_jockey_changes.csv`. Every other chart rider matches
  `pp_entries_raw.pp_jockey`.

## Load (2026-12-12)

* `load_chart.py` on `DED121226USA.pdf`: `backup verified:
  racing_full.db.pre-ded1212res.bak`; `+9r 65e (purged 71 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-12 9 races, 65
  entries, 64 with a finish`. 71 − 65 = the 6 scratches.
* **One DNF: R6 #5 Be Back Again** (10.5-1): "pressed the pace, pulled up
  around the turn, lost rider and was transported by equine ambulance".
  Stored as `DNF`, no position; scoring counts it as a starter off the board.
  (R6 #4 Welcometomyholiday's rider lost his irons at the start; 5th.)
* **No DQs, no dead heats.**
* `score_predictions.py`: 9 races, 65 rows (3,826 total), 6 scratched, 1 DNF.
* Pick 4 (per $0.50): early (R2–R5) **1/3/8-1-6-2/7 $442.55**; late (R6–R9)
  **3-6-5-7 $426.45** (no substitutes listed: the R8 and R9 scratches came
  before that pool). Pick 5 (R1–R5) 1/6-1/3/8-1-6-2/7 $720.65; (R5–R9)
  2/7-3-6-5-7 $2,234.50.

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #1 Lucky Romance | 0.5 (fav) | 3.00 |
| 2 | #3 Mr. Goodtime | 1.3 (fav) | 4.60 |
| 3 | #1 Heatof Battle | 1.4 (fav) | 4.80 |
| 4 | #6 Topofthe Rock | 23.7 | 49.40 |
| 5 | #7 Sir Tristan | 2.5 (fav) | 7.00 |
| 6 | #3 Sassi Idol | 3.0 | 8.00 |
| 7 | #6 Lost Hero | 2.1 | 6.20 |
| 8 | #5 The Boss Soss | 4.9 | 11.80 |
| 9 | #7 Nayakim | 9.4 | 20.80 |

Four favourites won. R4 #6 Topofthe Rock at 23.7-1 beat the 0.4-1 favourite
#8 Echo Down (exacta $46.00).

## Shadow forward test, card #5 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 65 | **0.6452** | 3 / 6 (of 9) |
| shadow | all | 65 | 0.6630 | **4 / 7** (of 9) |
| live | shippers | 4 | 0.5299 | |
| shadow | shippers | 4 | **0.4429** | |
| live | non-shippers | 61 | **0.6527** | |
| shadow | non-shippers | 61 | 0.6775 | |

Different #1s: **R3 shadow #1 Heatof Battle WON** (live #2 Unbridled Wind
4th); **R4 shadow #8 Echo Down 2nd** (live #2 Flotation Station 6th); R8
shadow #2 Stovall 6th (live #1 Prado's Priority 3rd); R9 shadow #1 Mama Glows
3rd (live #8 Proneto Greatness 2nd). Live had the better log loss tonight.

**Running, 5 of 20 cards:** all (330 starters) **live 0.6372** vs shadow
0.6390; shippers (13) live 0.7371 vs **shadow 0.7097**; non-shippers (317)
**live 0.6331** vs shadow 0.6362. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 1-5-2-8 (#6 scr) | 1-8-3-4 | **1st** (0.5 fav) | 1 of 7 | 1/3 | miss | miss | miss |
| 2 | 2-7-4-3 (#8, #1 scr) | 3-2-4-6 | **2nd** (2.0) | 4 of 6 | 2/3 | miss | miss | miss |
| 3 | 2-1-8-5 | 1-4-6-2 | 4th (3.4) | 2 of 8 | 1/3 | miss | miss | miss |
| 4 | 2-8-4-3 | 6-8-4-7 | 6th (6.3) | 6 of 8 | 2/3 | miss | miss | miss |
| 5 | 7-8-3-6 (#2 scr) | 7-8-4-3 | **1st** (2.5 fav) | 1 of 8 | 2/3 | **hit** $25.80 | miss | miss |
| 6 | 3-1-7-2 | 3-1-7-2 | **1st** (3.0) | 1 of 7 | 3/3 | **hit** $19.30 | **hit** $41.10 | **hit** $18.01 |
| 7 | 2-6-3-1 | 6-5-4-1 | 6th (0.9 fav) | 2 of 6 | 1/3 | miss | miss | miss |
| 8 | 1-2-3-5 (#6 scr) | 5-9-1-3 | **3rd** (6.0) | 4 of 8 | 1/3 | miss | miss | miss |
| 9 | 8-7-3-4 (#5 scr) | 7-8-1-6 | **2nd** (2.7) | 2 of 7 | 2/3 | **hit** $28.70 | miss | miss |

**Model:** post-scratch #1 won **3** (R1, R5, R6), ITM **6 of 9**. $2 win
**$18.00 on $18 (0.0%)**. Top-3 overlap 15 of 27. **R6: the model's top four
were the exact order of finish (3-1-7-2).** **Card log loss 0.6452 per starter
(base 0.6544), Brier 0.226**; 65 starters, sum P(ITM) 25.18 vs 27 ITM.

### Reranker (`reranker_changes.csv`), review races 36–38

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 3 | #1 Heatof Battle (1.4 fav) | **1st** | #2 Unbridled Wind (3.4) | 4th | 5.297 → 5.309 (worse) |
| 6 | #1 Hintof Promise (5.5) | **2nd** | #3 Sassi Idol (3.0) | **1st** | 3.926 → 3.858 (better) |
| 8 | #2 Stovall (4.0) | 6th | #1 Prado's Priority (6.0) | **3rd** | 5.109 → 5.340 (worse) |

Scratch rule: no scratch touched either #1 in these races (R8 #6 scratched,
not a #1), so all three qualify (`both_ran` 1). R6's DNF #5 counts as off the
board.

**Reranker review: 38 of 40.**

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–38 (fixed reader, 12/03–12/12) | 11 | 3 / 6 | 2 / 6 | 56.73 → 56.43 |
| **pooled** | **38** | **9 / 23** | **10 / 19** | **194.10 → 192.88** |

Tonight: both sides 1 W / 2 ITM; the reranked side lost 0.18 of summed log
loss. The reranked #1 still leads by 4 ITM with 2 races left, so "clearly
behind" (6 or more) cannot be met. Still logged to 40.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 26 | 1 | #1 Lucky Romance | 74.1 | 9/5 | 0.5 (fav) | **1st** | 3.00 | 2.10 |
| 27 | 2 | #2 Takethe Hint | 67.7 | 7/2 | 2.0 | **2nd** | – | 3.00 |
| 28 | 4 | #2 Flotation Station | 62.6 | 8/1 | **6.3** | 6th | – | – |
| 29 | 7 | #2 Perfect Saint | 64.6 | 5/2 | 0.9 (fav) | 6th | – | – |

Tonight 1 W, 2 ITM (2.69 expected); place $5.10 on $8 (−36.3%), win $3.00 on
$8 (−62.5%). #28 was over 4-1 at final odds (lost). **Post-test #1–29: 11 W,
21 ITM (19.52 expected); $2 place return −11.2%; $2 win −3.6%. Over 4-1: 5
races, 1 W.** Not evidence of anything (Test 1 failed 11/29; the OOS check
found no edge).

## Consensus (`consensus_top1.csv`)

* **R1 #1 Lucky Romance: WON** at 0.5-1 (fav), $3.00 / $2.10 / $2.10, "wide
  bid, going away". Model, Doug and Don #1; R1 #6 scratched (not a #1).
  Also post-test #26.
* **R5 #7 Sir Tristan: WON** at 2.5-1 (fav), $7.00 / $4.40 / $2.80,
  "pressed, clear, urging". R5 #2 scratched (not a #1).
* Matches Doug's count; no other race had all three #1s the same.
* Doug's bets in these races: none in R1; R5 $1 exacta box 1,7 (lost).
* File now **46 graded, 19 W, 34 ITM** ($2 win −8.6%).

## Doug short-price test (paper; card #4)

`short_price_test.py add --date 2026-12-12` (no `--late` races: every send
time was before post).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 1 | #1 Lucky Romance | 0.5 (fav) | **1st** | 3.00 |
| 4 | #8 Echo Down | 0.4 (fav) | 2nd | – |
| 9 | #1 Mama Glows | 1.5 (fav) | 3rd | – |

Not under 2-1 at final odds: R2 #7 2.1, R6 #2 2.1, **R7 #6 Lost Hero 2.1 (won,
$6.20)**; they do not count. **Running: 11 of 100, 5 W (45.5%), implied 45.0%,
actual − implied +0.5% (90%: −21.5% to +22.7%), $2 win ROI −24.1%.** Pass
mark not met so far (running, not a verdict).

**Model #1s over 5-1 (information only): R4 #2 Flotation Station 6.3 (6th),
R8 #1 Prado's Priority 6.0 (3rd). Total 3 races, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #1 | **1st** | #1 | **1st** | #1 | **1st** | #4 | 4th |
| 2 | #2 | **2nd** | #7 | 5th | #7 | 5th | #5 | 6th |
| 3 | #2 | 4th | #1 | **1st** | #8 | 7th | #4 | **2nd** |
| 4 | #2 | 6th | #8 | **2nd** | #8 | **2nd** | #7 | 4th |
| 5 | #7 | **1st** | #7 | **1st** | #7 | **1st** | #5 | 7th |
| 6 | #3 | **1st** | #2 | 4th | #2 | 4th | #2 | 4th |
| 7 | #2 | 6th | #6 | **1st** | #6 | **1st** | #1 | 4th |
| 8 | #1 | **3rd** | #5 | **1st** | #5 | **1st** | #9 | **2nd** |
| 9 | #8 | **2nd** | #1 | **3rd** | #1 | **3rd** | #3 | 5th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 3 | 6 | $18.00 (0.0%) | 15/27 | 3 ($73.80) / 1 ($41.10) / 1 ($18.01) |
| **Don** | **5** | **7** | **$32.80 (+82.2%)** | 16/27 | 2 ($54.90) / 1 ($62.60) / 0 (2 races skipped: a scratched pick) |
| Doug | 4 | 6 | $28.00 (+55.6%) | 14/27 | 1 ($46.00) / 1 ($62.60) / 1 ($18.01) |
| Random (control) | 0 | 2 | $0.00 (−100%) | 10/27 | 0 / 0 / 0 |

Winners' prices on the #1s: Model R1 $3.00, R5 $7.00, R6 $8.00; Don R1 $3.00,
R3 $4.80, R5 $7.00, R7 $6.20, R8 $11.80; Doug R1 $3.00, R5 $7.00, R7 $6.20, R8
$11.80. Don's and Doug's #1s matched in 7 of 9 races.

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/12)

The replay added **34 rows (model 12, Don 11, Doug 11)**; all 1,088 earlier
rows unchanged (scratch run first). Rerun after Doug's R9 correction: one row
changed, Doug's 12/12 superfecta box (8 → 9 races, still 1 hit).

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 60 | 15 | −34.6% |
| | Don | 68 | 26 | **+17.1%** |
| | Doug | 60 | 20 | **+21.1%** |
| Meet (36 cards) | Model | 300 | 86 | −20.2% |
| | Don | 299 | 102 | −1.5% |
| | Doug | 242 | 73 | −9.2% |

Random: see the bet-type section below.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R2 #7 Contrabandist (3-1) | – | lost, 5th at 2.1-1 |
| POD | R8 #5 The Boss Soss (5-1) | – | **WON** at 4.9-1, **$11.80** |
| EP4 R2–R5 | 2,3,7,8 / 1,2,4 / 4,6,8 / 6,7 (72) | $36 | **HIT** 3-1-6-7: **2 × $442.55 = $885.10** (+$849.10) |
| LP4 R6–R9 | 2,3,7 / 2,3,6 / 3,5,8 / 1,3 (54) | $27 | missed: 3-6-5-7 (R9 #7 at 9.4-1 not on the ticket) |

* **EP4, two combinations.** R2 #8 Blondate (on the ticket) scratched and runs
  as the post-time favourite #3 Mr. Goodtime, the winner, who was already on
  the ticket, so the R2 leg holds #3 twice. The chart's Pick 4 line lists the
  R2 leg as **1/3/8**, so the substitution is confirmed. R2 #1 and R5 #2 also
  scratched; neither was on the ticket. Legs: R3 #1 (1.4 fav), R4 **#6
  Topofthe Rock (23.7-1)**, R5 #7 (2.5 fav).
* **LP4** had the first three legs (R6 #3, R7 #6, R8 #5) and missed R9 (1, 3:
  3rd and 5th). No scratch touched the ticket. The R6–R8 Pick 3 (3-6-5) paid
  $48.55; not bet.
* Don 12/12: $63 on Pick 4s, $885.10 back; PODs 1 of 2.

### Doug's bets and bankroll

| track | R | bet | cost | result |
|---|---|---|---|---|
| DED | 5 | $1 exacta box 1,7 (2), 6:26 PM | $2.00 | lost (7-8; #1 5th) |

* **12/11 PP refund received, +$3.85** (by 9:17 PM 12/12; in the balance,
  not yet in the TwinSpires history view).
* 12/12 8:54 AM: 12/12 PP charge (−$3.85, already logged) **posted**.
* Bankroll: 38.01 + 3.85 − 2.00 = **$39.86** = TwinSpires at 9:17 PM 12/12:
  **RECONCILED**.
* $2.00 on the DED card meets the $2 minimum, so the **12/12 PP refund
  (+$3.85) is PENDING** (amount 0 until it posts).
* **Update 12/13:** 12/12 PP refund **received** (+$3.85, by 11:03 AM 12/13).
  Bankroll 39.86 + 3.85 = **$43.71** = TwinSpires at 11:03 AM 12/13:
  **RECONCILED**, nothing pending.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

No stale last race, and jockey/trainer history for all nine post-scratch #1s
(PP days off = DB days since wherever there is a last race). **R3 #2
Unbridled Wind was a first-time starter** carrying the wrong shipper flag (the
input warning said so); reranked to #1, ran 4th.

## Input warnings (saved picks file, 6)

* **Stale last race (2):** R1 **#5 It's Notmyproblem** (the model's 2nd; PP 83
  days off, DB 378): 6th at 22.7. R4 #5 Superhero (PP 56, DB 364): 7th at 65.5.
* **First-time starter, shipper flag wrong (4), all R3:** #2 Unbridled Wind
  (the model's #1, 4th), #5 Unbridled Kid (8th), #6 Rough Diamond (**3rd** at
  11.2), #7 Acadian Skies (6th).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-12`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 1 | #5 It's Notmyproblem | SWF 09-20 | no data for track | 0.469 | 22.7 | 6 |
| 1 | #7 Helado | EUR 11-01 | no data for track | 0.282 | 11.4 | 5 |
| 4 | #5 Superhero | EUR 10-17 | no data for track | 0.110 | 65.5 | 7 |
| 9 | #1 Mama Glows | PRM 09-07 | no data for track | 0.353 | 1.5 (fav) | **3** |

12/12: data tracks 0; no-data tracks 4 starters, 1 ITM vs 1.2 expected, 0 W
vs 0.4. The `cards:` line includes 12-12. (R1 #5 and R4 #5 are the two
stale-last-race input warnings.)

| group (11/04–12/12) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 90 | **37** | **28.7** | 8 | 9.2 |
| both | 123 | 48 | 38.7 | 11 | 12.5 |
| all other starters | 1,498 | 567 | 527.1 | 194 | 176.4 |

## Key-race STRONG horses (12/12 report)

| R | horse | finished | odds |
|---|---|---|---|
| 1 | #3 Forsaken | **3rd** | 44.6 |
| 2 | #5 Mr. Texas Charm | 6th | 49.4 |
| 2 | #6 Lovea Fighter | 4th | 35.6 |
| 4 | #1 Castille | 8th | 25.0 |
| 5 | #6 Last Attack | 6th | 2.9 |
| 8 | #8 G'wildcat | 5th | 2.5 (fav) |
| 9 | #5 Fund Lavender | scratched (vet) | – |
| 9 | #7 Nayakim | **1st** | 9.4 |

2 of 7 starters in the money, 1 winner (#7 Nayakim, $20.80).

## Watch list

None on the card (12/12 check). Meet tally (`watch_people_tally.csv`)
unchanged: T W.B. Calhoun 24 starts, 6 W, 14 ITM vs 8.63 (+5.37).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/12)

36 cards (model's 12/02 excluded; `PYTHONHASHSEED=0`), rerun after Doug's R9
correction (the first rerun was stopped: it had read the old R9 list).

| source | races | win | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|
| Model | 296 | 29%, −22% | 66%, −6% | 12%, −35% | −39% | 3 of 68, −64% |
| Doug | 242 | 30%, −9% | 58%, −19% | 16%, −5% | −53% | 3 of 56, −78% |
| Don | 298 | 34%, −2% | 63%, −10% | 20%, **+11%** | **+19%** | 8 of 69, **+12%** |
| Random (4 cards) | 34 | 15%, −59% | 44%, −25% | 3%, −92% | 0 of 26 | 0 of 8 |

Head to head (241 races): show hits model 161, Doug 140, Don 155. No line is
evidence of an edge.

## Don's 12/11 LP4 (confirmed)

The DED 12/11 chart's Pick 4 line lists the late Pick 4 as **2/6-4-6-5/7/11,
$48.25 per $0.50**; the R9 leg includes the scratched #5, so Don's ticket
holds the winner twice: **2 × $48.25 = $96.50 on $27**. Recorded in
`don_bets.csv` and the 12/11 review (ced5de8).

## Random --verify fix (approved 12/12, not done tonight)

Approved by Doug: make `random_picks.py --verify` check against the pre-chart
backup (`pre-ded<MMDD>res.bak`) so it stops reporting MISMATCH after a chart
load. **Waiting for a non-card day**, with a scratch proof first, as asked.
The committed picks stay as they are.

## Notes for information (Doug)

* **a.** R4 #6 **Topofthe Rock won at 23.7-1** over the 0.4-1 favourite Echo
  Down (Doug's and Don's #1). The model had him 6th of 8. He was on Don's EP4
  ticket, the leg that made the $442.55 payout.
* **b.** R6: the model's top four ran 1-2-3-4 in order (superfecta $18.01 per
  $0.10).
* **c.** R7 favourite **#2 Perfect Saint (0.9-1)**, the model's #1 and post-test
  #29, ran last of 6, "never close".
* **d.** R9 #7 **Nayakim** (key-race STRONG, the model's 2nd) won at 9.4-1.
