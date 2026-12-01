# State of the model, 2026-11-30

Facts only. Meet figures cover DED 10/10–11/28 (28 cards). ROI is on chart payouts.

## What the model is now

* **Live:** `dpv1.3.2-5track-stretch` (since 10/21 night) plus `pp-reranker-1.0`. It gives each horse a chance of finishing in the top three, without using the odds.
* **Base model:** trained on 179,126 starters (23,787 races, 2022 on) at GP, CT, MNR, ELP and DED. EVD, LAD and FG are history only.
* **Reranker:** 12 PP inputs, trained on 1,910 starters in 259 races at CT, GP and ELP.
* **A separate odds blend** exists for testing: weight 0.11 on the model, 0.77 on the tote.
* **Status: ON HOLD since 11/29** (`HOLD_STATUS.md`): no real-money bets on model signals. Bankroll $42.19.

## Test results

* **Test 1 (model's #1 with P(ITM) over 60%, $2 place, 40 bets): FAILED.** $79.50 back on $80 (−0.6%; needed above 0%). The same rule out of sample: −17.1% on 625 bets.
* **1.4 (bundle items 1–5, with 10 feeder tracks' history): FAILED** on 105,444 starts in 14,027 races. All four conditions were needed.

| Condition (A = 1.3.2 control, B = 1.4) | A | B | Met |
|---|---|---|---|
| Overall log loss lower | 0.55416 | 0.55414 | yes |
| Shipper log loss lower | 0.55912 | 0.55924 | NO |
| Shipper calibration gap smaller | 0.01305 | 0.01387 | NO |
| Other starters not significantly worse | 0.55325 | 0.55320 | yes |

* The three log-loss differences all have 95% intervals that include zero. The calibration gap has no interval. Without feeder history (arm D): overall 0.55414, shipper 0.55915. Arm C was not run (dropped).

## Against the odds alone

* **Log loss, same 105,444 starts:** odds-only 0.55444, A 0.55416. A is better by 0.00029 (95% interval 0.00016 to 0.00043).
* **Top pick in the money:** tote 75.3%, A 74.9%.
* **11/20 test (1,055 races not in training), model without odds:** the tote has the lower log loss on win (0.320 vs 0.363) and on ITM (0.550 vs 0.599).

## Overlay rules (horses the model likes more than the tote does), $2 ROI

| | Rule A, show | Rule B, win | Every horse, show | Every horse, win |
|---|---|---|---|---|
| 11/20 test, live model without odds | −39.1% | −33.2% | −23.7% | −25.0% |
| 1.4 test, A | −31.7% | −24.7% | −22.5% | −25.4% |

## The meet: model, Don and Doug (top pick; 181 races all three picked)

| Hits (ROI) | Model | Doug | Don |
|---|---|---|---|
| Win | 53 (−21%) | 52 (−20%) | 58 (−9%) |
| Place | 90 (−14%) | 81 (−25%) | 91 (−16%) |
| Show | 124 (−4%) | 105 (−17%) | 113 (−14%) |
| $1 exacta box, top 2 | 18 (−61%) | 29 of 180 (−6%) | 36 (+9%) |
| $0.50 trifecta box, top 3 | 19 (−42%) | 13 of 176 (−50%) | 24 of 180 (−6%) |
| $0.10 superfecta box, top 4 | 19 (−30%) | 15 of 150 (−19%) | 21 of 154 (+9%) |

All races each picked: Doug 182 (win −19%, place −24%, show −17%, exacta box −6%); Don 230 (win −8%, place −16%, show −14%, exacta box +8%, top-2 Pick 4 about even on 53). Model 236 (win −19%, place −11%, show −4%, exacta box −51%).

## Open live bugs

* **PP speed misread.** Best speed (a reranker input) is above the PP's printed lifetime best on 481 of 1,926 live DED rows (10/15 on); last speed differs from the corrected reading on 257 of 2,070 (it reaches the base model for horses with no DB history; wrong on 63 of 449). Also on older cards: 773 of 4,321. A scratch fix passes its proof (0 above); not live. On the 240 logged races it changes 14 reranked #1s: 159 in the money both ways, 71 wins as logged, 67 corrected.
* **62 PP cards (4,631 rows)** were stored before parser fix 87ee6fa; every row differs from a re-read. All 1,910 reranker training rows are on them.
* **Chart parser:** 580 final times and 36 distances missing; 81 races with a payout in the wrong column; EVD 2022-07-14 R5–R8 loaded with no horses; 6 races with results but no recorded winner.
* **Horse identity:** 19 horse ids are two horses each (46 entries on the wrong horse).
* **Speed figures:** pars use later races; horse times use the margin to the next horse, not to the winner. **Days off** comes from the DB even when the PP shows a newer race.
* **Training only:** jockey/trainer days-since-win read same-day results (35,192 and 15,323 rows blank); 2,690 rows leak that race's own result.
* **Missing charts:** DED 2022-10-05 to 10-08, MNR 2026-10-05 (damaged at Equibase), MNR 2026-04-26, three GP days.
* **Not handled:** late jockey changes; the `purse_change_from_last` calibration error. DED runs above prediction: 720 in the money vs 654.8 expected on 1,983 starts.

## Running nightly

* Chart load and scoring, card build and picks, then the incremental side-by-side (**10 of 14** clean).
* Reranker review **27 of 40**: reranked #1 6 W / 17 ITM, base #1 8 W / 13 ITM. The rule's "clearly behind" number is not set.
* Consensus, bet-type, watch-list, late-jockey and missing-last-race tracking; bankroll log.
* Chart downloader retired 11/29; charts come by hand (693 on the list). 10,786 archive charts sit in a scratch DB, not live.
