# DED 2026-12-09 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-09T15:16:25`,
pre-race, bridged (`ded1209y.pdf`), 70 rows (`picks/DED_2026-12-09_20261209-1516.*`,
committed 209aec6). Model on HOLD (HOLD_STATUS unchanged).
**Shadow forward test card #2. First card of the Doug short-price test. First
card with Random picks (control).**

Scored 2026-12-10. Read-only on the live model. **Track fast all night.**

## Side-by-side (part C)

* Run 12/09 (209aec6): identical, but a **FALLBACK** (full closure after the
  12/06 gap load), so it does not count: **streak 0 of 14**; the next clean
  night is 1 of 14.

## Pre-race

* **Model:** logged 15:16 CST. One reranker #1 change: **R4** (base #1 #1
  Mark's Diva → #7 My Happy Dance), review race 33. Three high-confidence
  #1s: **R5 #2, R6 #2, R7 #2 = post-test #16–18**.
* **Doug:** sent **3:44 PM CT**; R1 off **4:42 PM**: **all 8 races valid**.
  Taken 12/10 from `DED_2026-12-09_picks.html` (not logged before scoring).
* **Don:** picks, POD R3 #1 Truvy's T Rex (10-1), EP4 and LP4. Taken 12/10
  from the same page. No alts.
* **Random:** made **15:49 CST** (9fcd5f7), before R1. Seed recorded.
* Post times from the chart (CT): R1 4:42, R2 5:13, R3 5:42, R4 6:12, R5
  6:41, R6 7:07, R7 7:36, R8 8:05. Every source's picks came before R1.
* **Scratches (from the chart), 3:** R2 #11 Righteous Star and R3 #11
  Letmethinkaboutit (also-eligibles, not drawn in); **R6 #6 Olympiad's
  Choice (vet; Doug's and the model's 2nd, Don's 3rd)**.
* **Late jockey change, 1:** R1 #1 Unlawful, PP Casey Fusilier → Erick Del
  Cid (Fusilier's only mount; he rode nothing again). 4th at 3.4-1; the
  model's 3rd.

## Load (2026-12-10)

* `load_chart.py` on `DED120926USA.pdf`: `backup verified:
  racing_full.db.pre-ded1209res.bak`; `+8r 67e (purged 70 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-09 8 races, 67
  entries, 64 with a finish`. 70 − 67 = the 3 scratches.
* **Dead heat for 5th in R7: #1 Matinee Idol and #2 Hegs (the model's #1).**
  Both stored at 5; nothing to fix.
* **3 DNFs** (counted as starters off the board): R4 #2, R6 #3 and R6 #7.
* No DQs, no non-betting starters.
* `score_predictions.py`: 8 races, 67 rows (3,635 total), 3 scratched, 3 DNF.
  Top pick ITM 4 of 8, WIN 2 of 8.
* Pick payouts (per $0.50): Pick 4 (early, R2–R5) 5-1-4-7 **$292.70**; Pick 4
  (late, R5–R8) 7-2-4-4 **$299.90**; Pick 5 (R1–R5) $1,915.20; Pick 5 (R4–R8)
  $2,569.90.

## Shadow forward test, card #2 (`shadow_forward_test.csv`)

`shadow_card.py chart`: chart loaded into `shadow.db` (same counts, 0
errors), both runs scored on the same results. Live name-match log unchanged
(3,016 lines before and after).

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 67 | **0.6261** | 2 / 4 |
| live | non-shippers | 64 | 0.6196 | |
| live | shippers | 3 | **0.7637** | |
| shadow | all | 67 | 0.6325 | **3 / 5** |
| shadow | non-shippers | 64 | **0.6113** | |
| shadow | shippers | 3 | 1.0851 | |

Shadow's three different #1s: R2 #10 Seeking Aces **2nd** (12.3-1; live #1
#3 10th); **R4 #4 Griolet WON** (8.7-1; live 5th, Don's #1); R8 #2
Runninginthemoney 9th (live #1 #6 Mo Hope 2nd).

**Running totals, 2 of 20 cards:** all 139 starters live 0.6497 vs shadow
0.6556; shippers (5) live 0.7191 vs shadow 0.8560; non-shippers (134) live
0.6471 vs shadow 0.6482. The test reads at 20; nothing is concluded now.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | trifecta box | super box | superfecta |
|---|---|---|---|---|---|---|---|---|
| 1 | 9-5-1-8 | 3-10-2-1 | 6th (3.0) | 6 of 10 (8.8-1) | 0/3 | miss | miss | 1,534.68 |
| 2 | 3-5-10-8 | 5-10-7-2 | 10th (4.3) | 2 of 10 (0.6 fav) | 2/3 | miss | miss | 148.62 |
| 3 | 1-3-2-6 | 1-9-4-5 | **1st** (1.9 fav) | 1 of 10 | 1/3 | miss | miss | 16.97 |
| 4 | 7-1-6-5 | 4-5-1-7 | 4th (0.9 fav) | 5 of 8 (8.7-1) | 1/3 | miss | miss | 56.46 |
| 5 | 2-1-7-4 | 7-2-1-4 | **2nd** (0.6 fav) | 3 of 7 (8.2-1) | 3/3 | **hit** $26.65 | **hit** $17.63 | 17.63 |
| 6 | 2-4-1-7 | 2-1-4-5 | **1st** (0.05 fav) | 1 of 6 | 3/3 | **hit** $2.60 | miss | 1.76 |
| 7 | 2-6-1-4 | 4-6-5-3 | 5th, dead heat (3.7) | 4 of 7 (7.9-1) | 1/3 | miss | miss | 237.33 |
| 8 | 6-2-3-1 | 4-6-9-7 | **2nd** (2.3 fav) | 5 of 9 (2.5-1) | 1/3 | miss | miss | 29.30 |

**Model:** #1 won **2** (R3, R6), ITM **4 of 8**. $2 win on the #1: **$7.90
on $16 (−50.6%)**. Top-3 overlap 12 of 24. No exacta box; trifecta box R5
and R6 ($29.25); superfecta box R5 ($17.63).
**Card log loss 0.6261 per starter (base 0.6081), Brier 0.217**; 67
starters, sum P(ITM) 23.11 vs 24 ITM.

* **R2:** #3 Ambiguous (4.3-1; Doug's #1 too) "always near back", 10th.
* **R4:** the reranker's change cost the board: base #1 Mark's Diva was 3rd
  at 11.4-1. **Mark's Diva was a first-time starter** (chart Last Raced
  "---"), so the live shipper flag on her at the card build was wrong
  (question from the pre-race notes: answered).
* **R7:** #5 Black Iron, the model's last, was **3rd at 9.6-1** (see the
  Black Iron check below).

### Reranker

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 4 | #1 Mark's Diva (11.4-1) | **3rd** | #7 My Happy Dance (0.9-1 fav) | 4th | 4.396 → 4.587 (worse) |

**Reranker review rule: 33 of 40.**

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader, 11/05–11/28) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–33 (fixed reader, 12/03–12/09) | 6 | 1 / 3 | 0 / 2 | 30.42 → 29.83 |
| **pooled** | **33** | **7 / 20** | **8 / 15** | **167.79 → 166.28** |

"Clearly behind" needs the reranked #1 at least 6 ITM behind at 40; it is 5
ahead, and its log loss is lower. 7 races to go. **With a 5-ITM lead and 7
races left (one race moves the gap by at most 1), the "clearly behind"
condition can no longer be met** (noted 12/10 on Doug's word; roadmap
review rule). The remaining races are still logged and the review closes at
40 as registered.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 16 | 5 | #2 Sand Street | 68.6 | 6/5 | 0.6 | **2nd** | – | 2.40 |
| 17 | 6 | #2 Lets Get the Muney | 76.7 | 9/5 | 0.05 | **1st** | 2.10 | 2.10 |
| 18 | 7 | #2 Hegs | 66.5 | 5/1 | 3.7 | 5th (dead heat) | – | – |

Tonight: 1 W, 2 ITM (2.12 expected); $2 place $4.50 on $6. **Post-test
#1–18: 5 W, 13 ITM (12.08 expected), $2 place $30.10 on $36, $2 win $24.10
on $36.** Correction: the 12/05 review gave 10 ITM through #15; the file has
**11** (#1, 3–10, 12, 14), so that line was a counting slip. Not evidence of
anything.

## Consensus (`consensus_top1.csv`)

* **R6 #2 Lets Get the Muney: CONFIRMED.** Three-way #1 before and after the
  R6 scratch (#6, the 2nd on two lists). **WON at 0.05-1**, $2.10 / $2.10 /
  $2.10, "pressed, clear, best".
* No other three-way #1 (R1, R7 three different; R3, R4, R5, R8 two of three).
* No DED bets on 12/09. File now **41 graded, 15 W, 30 ITM**.

## Doug short-price test (paper; registered 12/08, c7ebff0)

`short_price_test.py add --date 2026-12-09`: no `--late` races (picks 3:44
PM, R1 4:42 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 4 | #7 My Happy Dance | 0.9 | 4th | – |
| 6 | #2 Lets Get the Muney | 0.05 | **1st** | 2.10 |
| 7 | #7 Did It Dialed | 1.4 (fav) | 7th (last) | – |

R8 #7 Cloudy Past went off 10.5-1 (not under 2-1). Chart odds: R4 0.9-1 (Doug
expected 4/5), R6 0.05-1 (paid $2.10; Doug expected 1/9).
**Running: 3 of 100 races, 1 W (33.3%), implied 52.4%, actual − implied
−19.0% (90%: −40.3% to +2.2%), $2 win ROI −65.0%.** Pass mark not met so far
(running, not a verdict).
**Model over-5-1 #1s (information only): 0 tonight, 0 total.**

## Benchmarks: model, Don, Doug and Random (post-scratch)

| R | Don | #1 fin | ov | Doug | #1 fin | ov | Random | #1 fin | ov | model | #1 fin | ov |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3-8-9-4 | **1st** (8.8) | 1/3 | 5-9-3-8 | 9th | 1/3 | 7-8-2-10 | 7th | 1/3 | 9-5-1-8 | 6th | 0/3 |
| 2 | 5-10-3-6 | **1st** | 2/3 | 3-5-6-8 | 10th | 1/3 | 3-8-6-1 | 10th | 0/3 | 3-5-10-8 | 10th | 2/3 |
| 3 | 1-9-6-2 | **1st** | 2/3 | 9-6-5-3 | **2nd** | 1/3 | 4-9-7-5 | **3rd** | 2/3 | 1-3-2-6 | **1st** | 1/3 |
| 4 | 4-7-8-6 | **1st** (8.7) | 1/3 | 7-5-6-1 | 4th | 1/3 | 8-6-1-2 | 5th | 1/3 | 7-1-6-5 | 4th | 1/3 |
| 5 | 2-5-1-4 | **2nd** | 2/3 | 5-2-1-4 | 6th | 2/3 | 1-2-6-5 | **3rd** | 2/3 | 2-1-7-4 | **2nd** | 3/3 |
| 6 | 2-1-4 | **1st** | 3/3 | 2-1-5 | **1st** | 2/3 | 1-3-4-2 | **2nd** | 2/3 | 2-4-1-7 | **1st** | 3/3 |
| 7 | 6-7-5-4 | **2nd** | 2/3 | 7-2-6-5 | 7th | 1/3 | 1-6-3-7 | 5th (DH) | 1/3 | 2-6-1-4 | 5th (DH) | 1/3 |
| 8 | 6-2-3-9 | **2nd** | 1/3 | 7-9-6-3 | 4th | 2/3 | 6-9-4-7 | **2nd** | 3/3 | 6-2-3-1 | **2nd** | 1/3 |

R6 lists lose the scratched #6, so Don and Doug have three horses there;
Random's #1 was #6, so its next horse (#1) moves up.

| | races | #1 wins | #1 ITM | top-3 overlap | exacta box | trifecta box | super box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 8 | 2 (R3, R6) | 4 | 12/24 | 0 | 2 ($29.25) | 1 ($17.63) | $7.90 (−50.6%) |
| Don | 8 | **5** (R1, R2, R3, R4, R6) | **8** | **14/24** | **3 ($27.70)** | 1 ($2.60) | 0 | **$50.10 (+213.1%)** |
| Doug | 8 | 1 (R6) | 2 | 11/24 | 1 ($1.90) | 0 | 0 | $2.10 (−86.9%) |
| Random (control) | 8 | 0 | 4 | 12/24 | 0 | 1 ($37.65) | 1 ($29.30) | $0 (−100%) |

Don's #1 was in the money in all 8 races, his best card of the meet. Random's
R8 list hit the trifecta and superfecta boxes. One card; Random is the
control line and is in no test.

### Meet to date ($2 win on #1 from `ticket_replay.csv`, re-run 12/10)

The replay added 34 rows (model 12, Don 11, Doug 11; Random is not in the
replay); all 986 earlier rows unchanged (checked on a scratch run first).

| span | source | races | #1 W | #1 ITM | $2 win ROI |
|---|---|---|---|---|---|
| **after the 12/01 release** | Model | 34 (12/03–12/09) | 5 | 19 | −68.7% |
| | Don | 42 (12/02–12/09) | 12 | 30 | **+0.4%** |
| | Doug | 34 (12/03–12/09) | 9 | 18 | +11.6% |
| **Meet** (33 cards) | Model | 274 | 76 | 178 (65%) | −23.0% ($421.70 on $548) |
| | Don | 273 | 88 | 173 (63%) | −5.9% ($513.90 on $546) |
| | Doug | 216 | 62 | 124 (57%) | −14.3% ($370.30 on $432) |
| | Random | 8 (12/09) | 0 | 4 | −100% |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R3 #1 Truvy's T Rex (10-1 ML) | – | **WON** at 1.9-1 (fav), $5.80 |
| EP4 R2–R5 | 3,5,10 / 1,6,9 / 4,7 / 1,2,5 | $27 | lost in R5 only (#7 Born Flawless, 8.2-1); R2, R3, R4 right. Paid $292.70 |
| LP4 R5–R8 | 1,2,5 / 1,2 / 5,6,7 / 2,3,6 | $27 | lost in R5, R7 (#4 Field Study, 7.9-1) and R8 (#4 Track Ranger); R6 right. Paid $299.90 |

No ticket horse scratched. $54 on the two Pick 4s, $0 back. POD 1 of 1.

### Doug's bets and bankroll (TwinSpires' actual payouts)

**No DED bet on 12/09**, so **no PP refund will come** for the 12/09 file
(rule: the $3.85 refund needs a minimum $2 bet on that DED card; written into
the bankroll row). Personal bets:

| date | track | R | bet | cost | result |
|---|---|---|---|---|---|
| 12/06 | TP | 5 | Jackpot 8 quick pick | $1.00 | lost |
| 12/06 | TP | 6 | $0.10 super 5 / 3 / 1-7 / 1-7 (20) | $2.00 | lost |
| 12/06 | Woodbine Mohawk | 10 | $0.20 trifecta box 1,4,8 (6) | $1.20 | lost |
| 12/06 | Woodbine Mohawk | 11 | $0.20 Super Hi-5 3 / 2,8 / 2,8,10 / 1,2,8,10 / 1,2,8,10 (8) | $1.60 | lost |
| 12/09 | CT | 4 | $0.10 super box 1,2,4,6 (24) | $2.40 | **WON $12.75** (+$10.35) |

Bankroll (`bankroll.csv`): 12/06 morning **$39.81** (reconciled) − 12/06
evening stakes $5.80 = $34.01; **Doug's balance after 12/06 is $45.28, so
+$11.27 is unexplained (OPEN: ask Doug: an unreported win or a deposit?)**;
logged as its own row so the balance follows TwinSpires. 12/09 PP −3.85
(2:55 PM) = $41.43; CT R4 +10.35 = **$51.78 = TwinSpires this morning,
RECONCILED.** Pending: nothing except the +$11.27 explanation.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None: all 8 post-scratch #1s had PP days off = DB days and jockey/trainer
history. (Black Iron was not a #1; his stale last race is below.)

## Black Iron check (R7 #5; read-only; PHASE_6E entry 2026-12-10)

* The model saw **speed figure 19.35** and **margin 55.25**: both **from the
  live DB, not bridged from the PP**. His only DB start is ELP 7/14/24 R9
  (MSW, 6th of 7). 55.25 is his margin **over the 7th horse, who was eased**;
  the speed-figure formula adds a horse's own margin to the winner's time as
  if it were lengths behind the winner (horse time 98.49 + 55.25 x 0.2 =
  109.54 s against a 97.41 s par → 19.35). Summing the margins of the five
  horses ahead of him puts him about 8.6 lengths behind the winner, a figure
  of about 66. This is the known 1.4 item 3 issue.
* Stale last race too: the PP shows CD 11/28/24 (741 days, Brisnet speed 76);
  CD is not a DB track, so the DB's 878-day-old race was used and the bridge
  did not step in (the DB always wins). On the bridge's scale
  (58.36 + 0.28 x Brisnet) that race would be about 79.6.
* **This meet's cards (31 record runs, 2,439 horse rows): 0 bridged values
  outside the normal range; 27 DB rows** (figure under 45.8 or over 95, or
  margin 22+). The Black Iron pattern (very low figure, mostly with a 22+
  margin) is **8 rows / 7 horses**: First Class Harlow, Voodoo Lady (won at
  2.9-1 on 10/15), Whatdidwedo (twice), Cat's Custom, Gab, Wordsof Wisdom,
  Black Iron.
* Proposed fix (nothing changed): the proper fix is 1.4 item 3 in a new
  model version; interim, a display-only warning in `card_picks` for extreme
  last-race inputs and for a PP last race newer than the DB's (needs Doug's
  OK and a byte-identical proof of the picks output).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-09`)

Run after the card was scored; its `cards:` line includes 12-09.

| R | horse | last race | why | group | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|---|
| 4 | #4 Griolet | **FG 11/28** | chart not loaded | data | 0.334 | 8.7 | **1st** |
| 7 | #5 Black Iron | CD 11/28/24 | no data for track | no-data | 0.204 | 9.6 | **3rd** |
| 7 | #7 Did It Dialed | CD 11/16/25 | no data for track | no-data | 0.320 | 1.4 | 7th |
| 8 | #7 Cloudy Past | EUR 10/24 | no data for track | no-data | 0.272 | 10.5 | 4th |

* **New live-DB gap: FG 11/28** (FG is a live-DB track). Griolet, the R4
  winner (live 5th, shadow's #1, Don's #1), last ran there. The chart is not
  on disk; Doug downloads it, then it loads live with `load_chart.py`.
* 12/09: data 1 starter (1 ITM vs 0.3), no-data 3 (1 ITM vs 0.8).

| group (11/04–12/09) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 26 | 9 | 8.4 | 2 | 2.8 |
| no-data tracks | 82 | **33** | **26.0** | 7 | 8.4 |
| both | 108 | 42 | 34.5 | 9 | 11.1 |
| all other starters | 1,322 | 495 | 461.8 | 170 | 154.5 |

The no-data group stays above its P(ITM) (33 vs 26.0, +7.0; was +6.8).

## Watch list

| R | horse | watch | model rank (logged) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 3 | #9 Catalina Classic | J Devin H. Magnon | 6 | 27.4 | **2nd** | 3.0 |

Meet tally after 12/09 (`watch_people_tally.csv`): J Devin H. Magnon 35
starts (+1), 4 W, 11 ITM vs 11.10 summed P(ITM) (−0.10); T Ronnie P. Ward 57,
22 ITM vs 18.12 (+3.88), T W.B. Calhoun 23, 13 ITM vs 8.35 (+4.65), T Rylee
Magnon 11, 2 ITM vs 3.67 (no new starters for those three).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/09)

Re-run 12/10 with the 12/09 chart (33 cards; the model's 12/02 card
excluded; `PYTHONHASHSEED=0`); summary updated by hand. Random is graded
from 12/09.
* Model: show still its best line (65%, −6%, was −5%); win −25%; top-2
  exacta 11% (−46%). Head to head on 215 races: show 143 vs Doug 123, Don 138.
* Don: win −6% (was −13%); top-2 exacta box **+5%** (53 of 272; was +3%).
* Doug: win −14% (was −11%); top-2 exacta −15%.
* Random (1 card): 0 W, 4 ITM; trifecta and superfecta box hits in R8.
* No line is evidence of an edge.

## Things that look off

* The +$11.27 bankroll difference on 12/06 (above), open for Doug.
* The 12/05 review's post-test ITM count (10, should be 11), corrected above.
* Mark's Diva (R4) carried the live shipper flag as a first-time starter.
* Black Iron's extreme inputs (logged in PHASE_6E, nothing changed).
