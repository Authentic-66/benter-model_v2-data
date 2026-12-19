# DED 2026-12-17 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-17T14:53:54`,
pre-race, bridged (`ded1217y.pdf`), 64 rows (`picks/DED_2026-12-17_20261217-1453.*`,
committed 1a5a1ef). Model on HOLD (HOLD_STATUS unchanged). **Shadow forward
test card #7. Short-price test card #6. Random control card #6. Reranker
review race 40, the last: the review is closed (verdict below).**

Scored 2026-12-18 afternoon. Read-only on the live model. **Track fast all
night**, all races on dirt.

## Side-by-side (part C)

* Run 12/17 after the card: **clean, streak 1 of 14** (1a5a1ef).

## Pre-race

* **Model:** logged 14:53 CST. Reranker #1 change **R4 only (base #4 One
  Sweet Deal → #1 Your Ladyship)** = review race 40. High-confidence #1s
  **R2 #1 and R7 #3 = post-test #35–36**.
* **Doug:** sent 3:21 PM CT, before R1 (off 4:41 PM): **all 8 races valid**.
* **Don:** received 2:46 PM CT. POD R8 #5 Seasonal Love (9-2); EP4 R2–R5 and
  LP4 R5–R8. No alts.
* **Random:** made **14:53:58 CST** (6a61d24), before R1.
* Post times (CT, chart off times): R1 4:41, R2 5:10, R3 5:46, R4 6:14, R5
  6:40, R6 7:11, R7 7:39, R8 8:08.
* **Scratches (chart), 4 — matches Doug's count exactly:** R5 **#6 Island
  Gold** (vet; the model's 3rd), R7 **#5 Charbon** (vet; the model's 5th,
  key-race STRONG), R8 **#1 Secrecy Is Evil** (vet; the model's 6th) and
  **#6 Baby's Last Dance** (vet; the model's 8th, key-race STRONG). No
  source's #1 scratched. Don's R5 list (3-7-4-6) held the scratched #6.
* **Late jockey changes: 0.** Every chart rider matches
  `pp_entries_raw.pp_jockey` (only the four scratched horses have no chart
  rider). Nothing added to `late_jockey_changes.csv`.

## Load (2026-12-18)

* `load_chart.py` on `DED121726USA.pdf`: `backup verified:
  racing_full.db.pre-ded1217res.bak`; `+8r 60e (purged 64 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-17 8 races, 60
  entries, 59 with a finish`. 64 − 60 = the 4 scratches.
* **No DQs, no dead heats. One DNF: R8 #8 Ripple's Rocket** (4.3-1, the
  model's 3rd) **pulled up, equine ambulance** ("pulledup, EQAMB"); scored as
  a starter off the board. One claim: R7 #3 Wannabeeloved (new trainer and
  owner Juan Munoz Cano).
* `score_predictions.py`: 8 races, 60 rows (3,945 total), 4 scratched, 1 DNF.
* R8 show prices are above the win price (#5 $7.40 / $3.00 / **$9.40**, #3
  $3.00 / $7.00, #2 $12.80): the pulled-up #8 took show money out of the
  pool. The chart prints them that way; the DB matches the chart.
* Pick 4 (per $0.50): early (R2–R5) **3-6-3-1 $3,011.25**; late (R5–R8)
  **1-6-2-5 $415.40**. Pick 5 (R1–R5) 8-3-6-3-1 $472.80 and (R4–R8)
  3-1-6-2-5 $447.45, both "(4 correct)" consolations (no 5-of-5 ticket). The
  chart prints the Pick 4 figure one line below its label; the loader
  assigned all payoffs correctly (checked against the text).

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #8 Little Millie (watch list, T Ward) | 3.8 | 9.60 |
| 2 | #3 Tasteof Freedom | 9.9 | 21.80 |
| 3 | #6 Louie Le Coeur | 2.2 (fav) | 6.40 |
| 4 | #3 Our Indian Girl | 15.6 | 33.20 |
| 5 | #1 Brisa Veloz | 5.3 | 12.60 |
| 6 | #6 Dynamite Tonight | 2.1 | 6.20 |
| 7 | #2 Pitchand Run | 11.6 | 25.20 |
| 8 | #5 Seasonal Love | 2.7 | 7.40 |

**One favourite won (R3).** Six of the eight favourites ran 2nd–3rd or worse
(R6 fav #4 Star Strummer, 1.4, broke slow and veered out, 6th).

## Shadow forward test, card #7 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 60 | 0.5871 | 0 / 4 (of 8) |
| shadow | all | 60 | **0.5866** | 0 / **5** (of 8) |
| live | shippers | 2 | 0.5493 | |
| shadow | shippers | 2 | **0.3885** | |
| live | non-shippers | 58 | **0.5885** | |
| shadow | non-shippers | 58 | 0.5934 | |

Different #1s: **R8 only** (shadow #3 Purse Thief **2nd**; live #7 Key Man
4th). Near tie overall tonight; shadow better on the two shippers, live
better on non-shippers.

**Running, 7 of 20 cards:** all (449 starters) **live 0.6313** vs shadow
0.6324; shippers (20) live 0.7320 vs **shadow 0.6881**; non-shippers (429)
**live 0.6266** vs shadow 0.6298. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 7-4-8-9 | 8-7-3-5 | **2nd** (1.0 fav) | 3 of 9 | 2/3 | miss | miss | miss |
| 2 | 1-2-3-5 | 3-2-1-5 | **3rd** (0.6 fav) | 3 of 8 | 3/3 | miss | **hit** $30.70 | **hit** $25.60 |
| 3 | 5-9-7-3 | 6-1-9-5 | 4th (11.0) | 5 of 9 | 1/3 | miss | miss | miss |
| 4 | 1-4-5-7 | 3-1-4-6 | **2nd** (3.1) | 5 of 8 | 2/3 | miss | miss | miss |
| 5 | 4-1-3-7 (#6 scr) | 1-8-3-2 | 5th (5.1) | 2 of 7 | 2/3 | miss | miss | miss |
| 6 | 4-6-5-1 | 6-3-5-7 | 6th (1.4 fav) | 2 of 7 | 2/3 | miss | miss | miss |
| 7 | 3-6-4-7 (#5 scr) | 2-7-3-6 | **3rd** (1.3 fav) | 5 of 6 | 1/3 | miss | miss | miss |
| 8 | 7-5-8-3 (#1, #6 scr) | 5-3-2-7 | 4th (2.7) | 2 of 6 | 1/3 | miss | miss | miss |

**Model:** post-scratch #1 won **0**, ITM **4 of 8**. $2 win **$0 on $16
(−100%)**. Top-3 overlap 14 of 24. **Card log loss 0.5871 per starter (base
0.5830), Brier 0.201**; 60 starters (DNF counted), sum P(ITM) 22.96 vs 24
ITM. Best calibrated card in a while; the reranker made the card log loss
slightly worse (0.5830 → 0.5871). R2 #8 Bella Blu Moon carried the
stale-last-race input warning (8th, last, at 13.3).

### Reranker (`reranker_changes.csv`), review race 40 — the last

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 4 | #4 One Sweet Deal (2.2 fav) | **3rd** | #1 Your Ladyship (3.1) | **2nd** | 4.461 → 4.255 (better) |

No scratches in R4, so both ran (`both_ran` 1). Winner #3 Our Indian Girl
(15.6-1, the model's 5th).

**Final review, 40 of 40 qualifying races (as logged, `both_ran` = 1):**

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader, 11/05–11/28) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–40 (fixed reader, 12/03–12/17) | 13 | 3 / 8 | 2 / 7 | 66.74 → 66.36 |
| **pooled** | **40** | **9 / 25** | **10 / 20** | **204.11 → 202.81** |

**Verdict against the registered rule (6D roadmap, "clearly behind" set
2026-12-01):** the reranker is turned off only if **both** hold over the 40:
(1) the reranked #1 has at least 6 fewer ITM than the base #1, and (2) the
summed P(ITM) log loss is equal or higher under reranked. **Neither holds:**
the reranked #1 has **5 more** ITM (25 vs 20), and the log loss is **1.30
lower** under reranked (also lower in each part). **The reranker stays on.**
As registered, this reads **"not clearly worse", not "better"**: wins 9 vs
10, and a +5 ITM gap in 40 races is within chance (the roadmap's own
calibration: 18% for a gap of 5 the other way). The review is closed; later
reranker changes are still logged in `reranker_changes.csv` for the record
(12/18 R4 logged pre-race), not as review races.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 35 | 2 | #1 No Map Needed | 69.9 | 2/1 | 0.6 (fav) | **3rd** | – | – |
| 36 | 7 | #3 Wannabeeloved | 74.8 | 9/5 | 1.3 (fav) | **3rd** | – | – |

Tonight 0 W, 2 ITM (1.45 expected); place $0 on $4, win $0 on $4. Neither
was over 4-1. **Post-test #1–36: 12 W, 25 ITM (24.36 expected); $2 place
return −19.4% ($58.00 on $72); $2 win −18.5% ($58.70 on $72). Over 4-1: 6
races, 1 W.** Not evidence of anything (Test 1 failed 11/29; the OOS check
found no edge).

## Consensus (`consensus_top1.csv`)

* **R2 #1 No Map Needed: 3rd** at 0.6-1 (fav), show $2.10, "4 wide, up for
  third". Model, Doug and Don #1; no scratches. Also post-test #35. Winner #3
  Tasteof Freedom (9.9-1, the model's 3rd). No Doug bet in R2.
* **R7 #3 Wannabeeloved: 3rd** at 1.3-1 (fav), show $2.10, "speed, clear, no
  kick" (claimed). Scratch #5 Charbon was not a #1. Also post-test #36.
  Winner #2 Pitchand Run (11.6-1, key-race STRONG). No Doug bet in R7.
* Matches Doug's count; no other race had all three post-scratch #1s the
  same.
* File now **50 graded, 20 W, 37 ITM** ($2 win −13.1%).

## Doug short-price test (paper; card #6)

`short_price_test.py add --date 2026-12-17` (no `--late` races: Doug's picks
were sent at 3:21 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 2 | #1 No Map Needed | 0.6 (fav) | 3rd | – |
| 7 | #3 Wannabeeloved | 1.3 (fav) | 3rd | – |

Not under 2-1: R1 #8 3.8 (**won**), R3 #1 6.4, R4 #8 5.8, R5 #7 3.2, R6 #1
8.9, R8 #3 2.1 (just over). **Running: 18 of 100, 8 W (44.4%), implied
42.9%, actual − implied +1.5% (90%: −16.2% to +19.6%), $2 win ROI −17.5%.**
Pass mark not met so far (running, not a verdict).

**Model #1s over 5-1 (information only): R3 #5 One Grand Slam 11.0 (4th), R5
#4 Levigata 5.1 (5th). Total 8 races, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #7 | **2nd** | #8 | **1st** | #8 | **1st** | #2 | 8th |
| 2 | #1 | **3rd** | #1 | **3rd** | #1 | **3rd** | #6 | 6th |
| 3 | #5 | 4th | #6 | **1st** | #1 | **2nd** | #6 | **1st** |
| 4 | #1 | **2nd** | #1 | **2nd** | #8 | 6th | #1 | **2nd** |
| 5 | #4 | 5th | #3 | **3rd** | #7 | 7th | #7 | 7th |
| 6 | #4 | 6th | #4 | 6th | #1 | 5th | #7 | 4th |
| 7 | #3 | **3rd** | #3 | **3rd** | #3 | **3rd** | #7 | **2nd** |
| 8 | #7 | 4th | #5 | **1st** | #3 | **2nd** | #4 | 5th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 0 | 4 | $0.00 (−100%) | 14/24 | 0 / 1 ($30.70) / 1 ($25.60) |
| **Don** | **3** | **7** | **$23.40 (+46.3%)** | 14/24 | 0 / 0 / 1 ($25.60) (R5 skipped: a scratched pick) |
| Doug | 1 | 5 | $9.60 (−40.0%) | 15/24 | 1 ($12.40) / 1 ($12.00) / 0 |
| Random (control) | 1 | 3 | $6.40 (−60.0%) | 10/24 | 1 ($20.20) / 0 / 0 |

Winners' prices on the #1s: Don R1 $9.60, R3 $6.40, R8 $7.40; Doug R1 $9.60;
Random R3 $6.40. The model's #1 did not win a race; four of the eight
winners (R2 $21.80, R4 $33.20, R5 $12.60, R7 $25.20) were nobody's #1 (the
model had them 3rd, 5th, 2nd and 5th).

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/18)

The replay added **34 rows (model 12, Don 11, Doug 11)**; all 1,156 earlier
rows unchanged (scratch run first, compared on source/date/bet).

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 76 | 16 | −46.5% |
| | Don | 84 | 32 | **+16.5%** |
| | Doug | 76 | 24 | **+10.5%** |
| Meet (model 37 cards) | Model | 316 | 87 | −23.8% |
| | Don | 315 | 108 | −0.7% |
| | Doug | 258 | 77 | −10.4% |

Random: see the bet-type section below.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #5 Seasonal Love (9-2) | – | **WON** at 2.7-1, **$7.40** |
| EP4 R2–R5 | 1,5 / 3,6,7,9 / 1,4,8 / 3,7 (48) | $24 | missed: 3-6-3-1 |
| LP4 R5–R8 | 3,7 / 4,6 / 3,6,7 / 3,5,7 (36) | $18 | missed: 1-6-2-5 |

* **EP4** had only R3 #6 right. R2 #3 Tasteof Freedom (9.9), R4 #3 Our
  Indian Girl (15.6) and R5 #1 Brisa Veloz (5.3) were not on the ticket. No
  scratch touched it (R5 #6 Island Gold was not on it), so no favourite
  substitution. Chart $3,011.25.
* **LP4** had R6 #6 and R8 #5 right; R5 #1 and R7 #2 Pitchand Run (11.6)
  were not on it. No scratch touched it (R5 #6, R7 #5, R8 #1 and #6 were not
  on it). Chart $415.40.
* Don 12/17: $42 on Pick 4s, $0 back; POD 1 of 1.

### Doug's bets and bankroll

DED bet (lost):

| R | bet | cost | result |
|---|---|---|---|
| 6 | $0.10 superfecta box 1,4,5,6 (24), 7:07 PM | $2.40 | lost (6-3-5-7: #3 Shred It Up 2nd, #4 Star Strummer 6th) |

* $2.40 on the DED card meets the $2 minimum: the **12/17 PP refund (+$3.85)
  is PENDING** (not posted by 2:10 PM 12/18).
* Other track (personal, out of DED scoring and the replay): 12/17 CT R3
  $0.10 superfecta part-wheel 7 / 6 / 2,4 / 1-10 (14 combos), $1.40, lost.
* Bankroll: 23.31 (12/17 reconcile) − 3.85 (12/17 PP, **posted 2:43 PM
  12/17**, before the 2:45 PM check but not reflected in it) = 19.46; − 1.40
  (CT R3) = 18.06; − 2.40 (DED R6) = **$15.66 = TwinSpires at 2:10 PM 12/18:
  RECONCILED**.
* 12/17 refund +3.85 PENDING (amount-0 row). 12/18 PP charge −3.85 logged as
  expected → **$11.81** once it posts. The 12/18 refund needs at least $2 on
  tonight's DED card.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None: no stale last race, jockey and trainer history for all eight
post-scratch #1s, and PP days off = DB days since on every one.

## Input warnings (saved picks file, 2)

* **Stale last race:** R2 #8 Bella Blu Moon (PP 167 days off, DB 309): 8th
  (last) at 13.3; last raced at LS, a no-data track.
* **Shipper:** R5 #3 Long Ago (GB) (coverage 61%). See note a.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-17`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 2 | #8 Bella Blu Moon | LS 07-03 | no data for track | 0.258 | 13.3 | 8 |
| 5 | #3 Long Ago (GB) | RP 09-27 | no data for track | 0.449 | 1.2 | **3** |

12/17: data tracks 0; no-data tracks 2 starters, 1 ITM vs 0.7 expected, 0 W
vs 0.2. The `cards:` line includes 12-17. (Bella Blu Moon is the
stale-last-race input warning; Long Ago is the shipper warning.)

| group (11/04–12/17) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 97 | **40** | **31.1** | 9 | 10.0 |
| both | 130 | 51 | 41.1 | 12 | 13.2 |
| all other starters | 1,610 | 612 | 570.5 | 209 | 190.9 |

## Key-race STRONG horses (12/17 report)

| R | horse | finished | odds |
|---|---|---|---|
| 1 | #1 Talkabout | 9th | 88.0 |
| 1 | #5 Miss Makeithappen | 4th | 15.4 |
| 3 | #6 Louie Le Coeur | **1st** ($6.40) | 2.2 (fav) |
| 4 | #4 One Sweet Deal | **3rd** | 2.2 (fav) |
| 4 | #8 Sid's Chica | 6th | 5.8 |
| 5 | #7 Nodah | 7th | 3.2 |
| 7 | #2 Pitchand Run | **1st** ($25.20) | 11.6 |
| 7 | #5 Charbon | scratched (vet) | – |
| 7 | #6 Tango Mike Mike | 4th | 3.1 |
| 8 | #6 Baby's Last Dance | scratched (vet) | – |

8 starters: **2 winners** (R3 fav, R7 at 11.6-1) and 3 in the money.

## Watch list

R1 #8 **Little Millie** (trainer Ronnie P. Ward) **WON** at 3.8-1, $9.60
(the model's 3rd). Meet tally (`watch_people_tally.csv`) after 12/17: T Ronnie
P. Ward 62 starts, 8 W, 25 ITM vs 19.53 (+5.47); J Devin H. Magnon 35, 4 W,
11 ITM (−0.10); T Rylee Magnon 11, 1 W, 2 ITM (−1.67); T W.B. Calhoun 24, 6
W, 14 ITM (+5.37). (12/18 card: R4 #3 Girl Thirsty, trainer Ward.)

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/18)

The 12/17 rerun was stopped for low memory (see the 12/17 afternoon note in
git); it was re-run **on its own on 12/18 night** after the 12/18 close-out
(`PYTHONHASHSEED=0`), 39 cards, so the table includes 12/18 (see the 12/18
review for that card).

| source | races | win | place | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model | 321 | 28%, −26% | 48%, −14% | 64%, −8% | 12%, −37% | 3%, −44% | 3 of 74, −67% |
| Doug | 267 | 30%, −9% | 46%, −22% | 57%, −18% | 15%, −11% | 2%, −52% | 4 of 62, −76% |
| Don | 323 | 34%, −3% | 52%, −12% | 63%, −9% | 19%, +5% | 4%, +15% | 9 of 75, +6% |
| Random (7 cards) | 59 | 10%, −71% | 32%, −26% | 41%, −30% | 3%, −78% | 0 of 45 | 0 of 14 |

12/17 changes: model 0 W of 8, trifecta and superfecta box R2 ($30.70,
$25.60); **Doug** +1 W (R1 $9.60), exacta box $12.40 and trifecta box
$12.00; **Don** +3 W, superfecta box $25.60 (R5 skipped: a scratched pick);
**Random** +1 W (R3), exacta box $20.20. No Pick 3/4/5 hit for any source on
12/17 (early Pick 4 $3,011.25, late $415.40).

## Notes for information (Doug)

* **a.** R5 **#3 Long Ago (GB)**, a real shipper from RP (last raced 27Sep26
  RP, 4th), was the live model's **4th before the scratch** (3rd among the
  runners after #6 Island Gold scratched; P(ITM) 0.449, coverage 61%) and the
  **shadow's 2nd**. She went off the **1.2-1 favourite and ran 3rd**,
  "outfinished for second", behind #1 Brisa Veloz (5.3-1, the live model's
  2nd) and #8 Miss Priority (20.8-1, the live model's last). In the money for
  both models' top three; the shadow ranked her closer to the crowd.
* **b.** The reranker review closes in its favour on both measures (+5 ITM,
  −1.30 log loss) but the margin is not evidence of a better #1; no change
  follows (model on HOLD).
* **c.** Tonight the model's best race was R2 (trifecta and superfecta box
  hits, top three = the first three).

## Doug's answers (12/18 afternoon, before the 12/18 card)

1. **Bet-type rerun:** yes, on its own, after the 12/18 card is closed out,
   with nothing else running. From now on the heavy jobs (bet-type rerun,
   missing-last-race tally, side-by-side, shadow) run **one at a time**.
2. **12/18 R4 at 1m70yds:** (a) the 14:20 saved picks stay the record; not
   rebuilt or re-saved. Logged in `chart_archive/known_gaps.csv`. (b)
   Information-only scratch check, **not the record**: on a copy of the live
   DB (taken 15:27, live sha256 unchanged after) with R4 set to 1,830 yards and
   R4's features rebuilt, `card_picks --race 4` without `--save` gave the
   **same order, 8-1-4-5-6-2-7-3**. P(ITM) went from 56.2 / 54.4 / 49.3 /
   38.2 / 35.8 / 32.0 / 22.5 / 11.6 to 57.2 / 53.8 / 51.8 / 38.9 / 34.7 /
   30.8 / 21.8 / 11.0, and coverage from 89% to 92%. The note is in
   `D:/Benter Model_v2 Data/scratch_r4_1m70_1218/`; the scratch DB copy was
   deleted. (c) Next non-card day: fix the PP loader's distance parser for
   mile-plus-yards forms ("1m70yds", "1m40yds"), prove it on a scratch copy,
   check earlier PP and chart distances for the same mis-parse, and report
   before applying it live.
3. **The 12/17 questions are closed:** the 12/16 PP row amended to 35.46 and
   marked POSTED is OK, and the 12/12 R5 consensus quoting fix was right.
4. **Next non-card day:** propose (don't build yet) a display-only change so
   that a horse whose newer race is at a no-data track (e.g. 12/18 R6 #9
   Champagne On Ice, last raced BTP) gets the shipper warning, not only the
   stale-last-race warning.
