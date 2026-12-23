# DED 2026-12-22 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. The record: `generated_at = 2026-12-21T18:25:23`, built the evening
before, bridged (`ded1222y.pdf`), 80 rows (`picks/DED_2026-12-22_20261221-1825.*`,
committed 3ed6627). Model on HOLD (HOLD_STATUS unchanged). **Shadow forward
test card #10. Random control card #9.**

Scored 2026-12-22 night. Read-only on the live model. **Track wet fast all
day** (sealed for R9), all races on dirt, cloudy 72°F, showery from R8.

## Side-by-side (part C)

* Run 12/21 after the card: clean, streak 4 of 14.

## Pre-race

* **Model:** logged 18:25 CST 12/21. High-confidence #1s R3 #1 and R8 #8.
  Reranker #1 changes (record only): R1 #7→#3, R2 #7→#2, R9 #9→#5.
* **Doug:** from `DED_Picks.xlsx`, saved 9:27 AM CT, logged before R1
  (0942db6): all 9 races valid. **R2 changed:** first sent as 3-1-2-7, changed
  to **4-1-2-7 at 1:41 PM CT** with 2 minutes to post. The chart has R2 off at
  **1:44 PM**, after the change, so R2 is scored as 4-1-2-7. #4 won; as first
  sent, R2 would have been a loss (#3 5th).
* **Don:** received 9:06 AM CT (Doug), before R1. The repo log at 9:32 AM said
  "not received yet"; his picks were given to the log at the close-out, so the
  receipt time rests on Doug's word. POD, EP4 and LP4 below. No alts.
* **Random:** made 6:25 PM CT 12/21 (5c83133).
* Off times (CT): R1 1:17, R2 1:44, R3 2:13, R4 2:41, R5 3:10, R6 3:38, R7
  4:04, R8 4:31, R9 4:55.
* **Scratches (chart), 10 — matches Doug's count exactly:** R1 #4 Basile and
  #7 Ex Gonna (vet), R3 #1 Fear the Wicked (vet; **the model's #1**), R6 #2
  The Monopoly Man (vet), R7 #2 Bind Faith and #10
  Runninginthemoney (vet), #11 Backfire and #12 Red Road (also-eligibles), R8 #6
  Chad's Flashy Ways (stewards), R9 #10 Ready to Ride (vet).
* Post-scratch top picks that moved up: model R3 #1→**#5**; Don R3 #1→**#4**;
  Doug R9 #10→**#9**.
* **Late jockey changes: none.** Every chart rider matches
  `pp_entries_raw.pp_jockey` (only middle initials differ).

## Load (2026-12-22 night)

* `load_chart.py` on `DED122226USA.pdf`: `backup verified:
  racing_full.db.pre-ded1222res.bak` (integrity ok); `+9r 70e (purged 80
  first) [replaced a pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-22
  9 races, 70 entries, 68 with a finish`. 80 − 70 = the 10 scratches.
* **Two DNFs, both R5, both eased:** #1 Get the Gate (56.4-1, the model's 2nd)
  and #6 Stormcatholic Spot (66.0-1). Scored as starters off the board.
* No DQs, no dead heats, no claims reported. R4 #9 Starscape: claim voided
  (vet).
* Starts: R1 "good for all except 6"; R7 "good for all except 5" (#5 Julia's
  Warrior, the favourite and the model's #1, hopped).
* `score_predictions.py`: 70 rows (4,160 total), 10 scratched, 2 DNF.
* Pick 4 (per $0.50): early (R2–R5) **4-3-4-7 $204.75**; late (R6–R9)
  **9-4-8-3 $1,334.15**. Pick 5: R1–R5 $646.80, R5–R9 $6,136.10. (The PDF text
  extract shifts the R9 payoff column by a row; the DB has the right rows.)

### Winners' win prices ($2)

| R | winner | odds | $2 win | top pick of |
|---|---|---|---|---|
| 1 | #3 Dolly's Guitar | 2.2 (fav) | 6.40 | Model, Don |
| 2 | #4 Black Iron | 3.4 | 8.80 | Don, Doug |
| 3 | #3 First Samaritan (key-race STRONG) | 3.2 | 8.40 | Random |
| 4 | #4 Mr. Sensei | 1.1 (fav) | 4.20 | Don |
| 5 | #7 Two Weeks Notice | 4.3 | 10.60 | nobody |
| 6 | #9 Gypsy Squall | 9.9 | 21.80 | Doug |
| 7 | #4 Baron of the Nile (key-race STRONG) | 5.8 | 13.60 | Random |
| 8 | #8 Kenmore West | 0.9 (fav) | 3.80 | Model, Don, Random |
| 9 | #3 Make Me a Deal | 4.6 | 11.20 | nobody |

Three favourites won (R1, R4, R8).

## Shadow forward test, card #10 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM (of 8, R3 #1 scratched) |
|---|---|---|---|---|
| live | all | 70 | **0.5686** | 2 / 4 |
| shadow | all | 70 | 0.5715 | 2 / 4 |
| live | shippers | 2 | **0.4005** | |
| shadow | shippers | 2 | 0.6796 | |
| live | non-shippers | 68 | 0.5735 | |
| shadow | non-shippers | 68 | **0.5683** | |

**Running, 10 of 20 cards:** all (664 starters) **live 0.6168** vs shadow
0.6183; shippers (24) live 0.6842 vs **shadow 0.6709**; non-shippers (640)
**live 0.6143** vs shadow 0.6163. Nothing concluded before 20.

**The two real shippers (no-data tracks):**

* **R2 #7 Spamalot (CNL):** 3rd at 16.3-1, show $5.40; "pressed, dueled 2nd,
  led, empty". Live had 55.0% (2nd), shadow 33.5% (5th): live was closer.
* **R6 #8 Pollito Tito (RP):** 4th at 15.2-1, "passed tiring rivals"; the
  model's last of 8 runners (18.4%).

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | super box |
|---|---|---|---|---|---|---|
| 1 | 3-8-2-9 (#7 scr) | 3-1-8-2 | **1st** (2.2 fav) | 1 of 7 | 2/3 | miss |
| 2 | 2-7-4-6 | 4-6-7-2 | 4th (0.9 fav) | 3 of 7 | 2/3 | **hit** $37.48 |
| 3 | 5-4-2-6 (#1 scr) | 3-5-4-2 | 2nd (2.0 fav) | 5 of 6 | 2/3 | miss |
| 4 | 9-4-8-7 | 4-3-8-9 | 4th (1.6) | 2 of 9 | 2/3 | miss |
| 5 | 2-1-9-7 | 7-2-9-8 | 2nd (0.5 fav) | 4 of 9 | 2/3 | miss |
| 6 | 1-9-6-4 (#2 scr) | 9-6-5-8 | 5th (3.5) | 2 of 8 | 2/3 | miss |
| 7 | 5-7-4-6 | 4-7-9-3 | 6th (1.3 fav, hopped) | 3 of 8 | 2/3 | miss |
| 8 | 8-1-3-7 | 8-5-7-1 | **1st** (0.9 fav) | 1 of 7 | 1/3 | miss |
| 9 | 5-9-3-2 (#10 scr) | 3-2-5-9 | 3rd (4.0) | 3 of 9 | 2/3 | **hit** $18.68 |

No exacta or trifecta box hits for the model. **Card log loss 0.5686 per
starter (base 0.5940), Brier 0.197**; sum P(ITM) 23.83 vs 27 ITM. The
reranker's log loss was better in 8 of 9 races (worse in R1).

### Reranker (`reranker_changes.csv`; record only, the review is closed)

| R | base #1 | fin | reranked #1 | fin | race log loss base → reranked |
|---|---|---|---|---|---|
| 1 | #7 Ex Gonna | scratched | #3 Dolly's Guitar | **1st** | 4.119 → 4.264 (worse) |
| 2 | #7 Spamalot | 3rd | #2 Range Goat | 4th | 4.375 → 3.977 (better) |
| 9 | #9 Straight Dropbilly | 4th | #5 Youcandoitboy | 3rd | 3.912 → 3.768 (better) |

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 43 | 3 | #5 He's Wicked (for scratched #1) | 61.9 | 2.0 (fav) | 2nd | – | 3.20 |
| 44 | 8 | #8 Kenmore West | 72.6 | 0.9 (fav) | **1st** | 3.80 | 2.80 |

* **#43, the scratch rule:** the logged #1, #1 Fear the Wicked (77.7), was
  scratched. The registered rule (roadmap, 2026-11-06) passes the race to the
  next horse, which qualifies only on its own logged P(ITM). #5 He's Wicked had
  61.9, over 60, so he qualifies and takes #43.
* Neither was over 4-1. Tonight's place: $6.00 on $4.
* **Post-test #1–44: 14 W, 29 ITM (29.77 expected); $2 place return −21.7%
  ($68.90 on $88); $2 win −23.1% ($67.70 on $88).** Over 4-1: 7 races, 1 W
  (unchanged). Not evidence of anything (Test 1 failed 11/29).

## Consensus (`consensus_top1.csv`)

* **R5 #2 My Leo: 2nd at 0.5-1 (fav)**, caught late, beaten 1/2; place $2.20,
  show $2.10.
* **No other race became consensus after scratches.** R3: model and Doug #5,
  Don #4. R8: model and Don #8, Doug #7. R9: Doug and Don #9, model #5. R1:
  model and Don #3, Doug #2.
* File now **53 graded, 20 W, 39 ITM** ($2 win −18.0%).

## Doug short-price test (paper)

| R | Doug's #1 | final odds | finished |
|---|---|---|---|
| 4 | #9 Starscape | 1.6 | 4th |
| 5 | #2 My Leo | 0.5 (fav) | 2nd |
| 7 | #5 Julia's Warrior | 1.3 (fav) | 6th |
| 9 | #9 Straight Dropbilly (#10 scratched) | 1.8 (fav) | 4th |

R3 #5 He's Wicked went off at exactly 2.0, not under 2-1, so it does not
count. **Running: 25 of 100, 9 W (36.0%), implied 41.8%, actual − implied
−5.8% (90%: −20.6% to +9.4%), $2 win ROI −31.8%.** Pass mark not met so far
(running, not a verdict).

**Model #1s over 5-1 (information only): none on 12/22.** Total 11 races, 0 W.

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #3 | **1st** | #3 | **1st** | #2 | 4th | #8 (#7 scr) | 3rd |
| 2 | #2 | 4th | #4 | **1st** | #4 | **1st** | #7 | 3rd |
| 3 | #5 (#1 scr) | 2nd | #4 (#1 scr) | 3rd | #5 | 2nd | #3 | **1st** |
| 4 | #9 | 4th | #4 | **1st** | #9 | 4th | #7 | 6th |
| 5 | #2 | 2nd | #2 | 2nd | #2 | 2nd | #9 | 3rd |
| 6 | #1 | 5th | #6 | 2nd | #9 | **1st** | #6 | 2nd |
| 7 | #5 | 6th | #6 | 7th | #5 | 6th | #4 | **1st** |
| 8 | #8 | **1st** | #8 | **1st** | #7 | 3rd | #8 | **1st** |
| 9 | #5 | 3rd | #9 | 4th | #9 (#10 scr) | 4th | #7 | 6th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 2 | 5 | $10.20 (−43.3%) | 17/27 | 0 / 0 / 2 ($37.48, $18.68) |
| Don | **4** | **7** | $23.20 (+28.9%) | 17/27 | 1 ($11.10) / 1 ($8.80) / 1 ($7.40) |
| Doug | 2 | 5 | **$30.60 (+70.0%)** | 17/27 | 0 / 1 ($8.80) / 0 |
| Random (control) | 3 | **7** | $25.80 (+43.3%) | 13/27 | 1 ($14.20) / 0 / 0 |

Winners' prices on the #1s: Model R1 $6.40, R8 $3.80; Don R1 $6.40, R2 $8.80,
R4 $4.20, R8 $3.80; Doug R2 $8.80, R6 $21.80; Random R3 $8.40, R7 $13.60, R8
$3.80. **Random beat the model on wins, ITM and ROI tonight.** Doug's total
without the 1:41 PM R2 change would have been 1 W, $21.80 (+21.1%).

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/22)

34 rows added (model 12, Don 11, Doug 11); all 1,258 earlier rows unchanged.

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 103 | 23 | −44.5% |
| | Don | 111 | 39 | **+3.6%** |
| | Doug | 103 | 30 | **+10.9%** |
| Meet (model 40 cards) | Model | 343 | 94 | −25.0% |
| | Don | 342 | 115 | −3.6% |
| | Doug | 285 | 83 | −8.3% |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R6 #6 After Party (9-2) | – | lost: 2nd at 0.5-1 (fav), beaten 1/2 |
| EP4 R2–R5 | 2,4 / 1,4,5 / 3,4,9 / 2,7,9 (54) | $27 | **missed by one leg:** 4-3-4-7 (R3) |
| LP4 R6–R9 | 1,2,6 / 5,6,7,10 / 7,8 / 2,9,10 (72) | $36 | missed: 9-4-8-3 (only R8 right) |

* **EP4:** R3 #1 scratched, so it runs as the favourite #5 He's Wicked (2.0),
  already on the ticket. #5 lost by half a length to #3 First Samaritan. Had #5
  won, two combos would have paid. Chart $204.75. $0 on $27.
* **LP4:** R6 #2 runs as #6 (0.5), R7 #10 as #5 (1.3), R9 #10 as #9 (1.8), all
  already on the ticket; none won. $0 on $36.
* Don 12/22: $63 on Pick 4s, $0 back; POD 0 of 1.

### Doug's bets and bankroll

| R | bet | cost | result |
|---|---|---|---|
| 5 | $0.10 super part-wheel 2,7,9/2,7,9/2,7,9/1-9 (36), 3:06 PM (off 3:10) | $3.60 | **won $9.20** (7-2-9-8; chart $9.24), +$5.60 |
| 8 | $0.10 super box 1,2,7,8 (24), 4:27 PM (off 4:31) | $2.40 | lost (8-5-7-1) |
| 9 | $0.10 super part-wheel 5,9/5,9/2-4,9/1-4,6-9 (36), 4:54 PM (off 4:55) | $3.60 | lost (3-2-5-9) |

* DED: $9.60 wagered, $9.20 back (−$0.40). Meets the $2 minimum: the **12/22
  refund (+$3.85) is pending**.
* Bankroll: $3.68 − 0.40 (two WBM R6 Pick 5s, 12/21, personal) = $3.28; 12/21
  refund received overnight → $7.13; R5 +5.60 → $12.73; R8 → $10.33; R9 →
  **$6.73 = TwinSpires at 5:18 PM 12/22: RECONCILED.**

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None: no stale last race, jockey and trainer history for all nine, PP days off
= DB days on every one. Notes: R4 #9 Starscape had been off 587 days; R5 #2 My
Leo's trainer has only 1 start in the last 30 days.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-22`)

12/22: data tracks 0; no-data tracks 2, the two real shippers: R2 #7 Spamalot
(CNL 7/23, 3rd at 16.3) and R6 #8 Pollito Tito (RP 11/11, 4th at 15.2). The
`cards:` line includes 12-22.

| group (11/04–12/22) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 101 | **41** | **32.6** | 9 | 10.5 |
| both | 134 | 52 | 42.6 | 12 | 13.7 |
| all other starters | 1,821 | 692 | 645.5 | 236 | 215.9 |

## Key-race STRONG horses (12/22 report)

| R | horse | model rank (runners) | finished | odds |
|---|---|---|---|---|
| 1 | #2 Cajun Catalina | 3rd of 7 | 4th | 2.3 |
| 2 | #2 Range Goat | 1st of 7 | 4th | 0.9 |
| 2 | #3 Unbridled's Heir | 7th | 5th | 62.8 |
| 3 | #3 First Samaritan | 5th of 6 | **1st** ($8.40) | 3.2 |
| 4 | #6 Miracle On Central | 8th of 9 | 8th | 34.6 |
| 5 | #6 Stormcatholic Spot | 9th of 9 | DNF (eased) | 66.0 |
| 5 | #8 Waiting On Lon | 5th | 4th | 22.8 |
| 5 | #9 Justice for Johnny | 3rd | **3rd** | 4.0 |
| 6 | #5 Ambrose | 5th of 8 | **3rd** | 16.7 |
| 6 | #6 After Party | 3rd | **2nd** | 0.5 |
| 6 | #7 Garnet Jubilee | 6th | 7th | 30.1 |
| 7 | #1 Luni Sima | 8th of 8 | 5th | 7.4 |
| 7 | #4 Baron of the Nile | 3rd | **1st** ($13.60) | 5.8 |
| 7 | #6 Playing Hardball | 4th | 7th | 6.5 |
| 9 | #8 Stanley Little Boy | 7th of 9 | 8th | 41.7 |

15 starters: **2 winners, 5 in the money** (R6 #2 The Monopoly Man, also
STRONG, was scratched).

## Watch list (all R8)

#8 **Kenmore West** (T Calhoun): **won** at 0.9. #3 **Lee Street** (T Ward):
7th (last) at 25.8 (the model's 3rd). #6 Chad's Flashy Ways (T Ward):
scratched. Meet tally: Ward 67 starts, 8 W, 25 ITM vs 20.85 (+4.15); Calhoun
25, 7 W, 15 ITM (+5.64); D. Magnon 35, 4 W, 11 ITM (−0.10); R. Magnon 11, 1 W,
2 ITM (−1.67).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/22)

Re-run 12/22 night **on its own** (`PYTHONHASHSEED=0`), 41 cards, after the
missing-last-race tally had finished.

| source | races | win | place | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model | 339 | 27%, −27% | 48%, −15% | 63%, −10% | 12%, −40% | 3%, −47% | 3 of 78, −69% |
| Doug | 285 | 29%, −8% | 45%, −23% | 57%, −19% | 15%, −15% | 2%, −55% | 4 of 66, −78% |
| Don | 341 | 33%, −4% | 52%, −13% | 64%, −9% | 19%, **+3%** | 4%, **+8%** | 9 of 79, **+1%** |
| Random (9 cards) | 77 | 13%, −54% | 32%, −29% | 45%, −23% | 4%, −74% | 0 of 59 | 0 of 18 |

12/22 changes: model +2 W and two superfecta boxes (that line −30%, from −35%);
Doug +2 W and a trifecta box; Don +4 W, exacta, trifecta and superfecta boxes;
Random +3 W and an exacta box. No Pick 3, 4 or 5 hit for anyone. Only Don's
lines are still at or above break-even (exacta box +3%, top-1 Pick 3 +8%, top-2 Pick 4 +1%,
top-2 Pick 5 +3%), all lower than on 12/19. Small samples; no edge claimed.

## Schedule

* Next card **12/23** (built the evening of 12/22), then 12/28. January dates
  are not posted; no 1/06 restart until Doug confirms.
