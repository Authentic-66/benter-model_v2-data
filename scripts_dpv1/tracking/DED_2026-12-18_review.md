# DED 2026-12-18 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-18T14:20:45`,
pre-race, bridged (`ded1218y.pdf`), 72 rows (`picks/DED_2026-12-18_20261218-1420.*`,
committed 1a5be96). Model on HOLD (HOLD_STATUS unchanged). **Shadow forward
test card #8. Short-price test card #7. Random control card #7.** The
reranker review closed at 40 on 12/17; tonight's R4 change is for the record
only.

Scored 2026-12-18 night. Read-only on the live model. **Track fast all
night**, all races on dirt.

## Side-by-side (part C)

* Run 12/18 after the card: **clean, streak 2 of 14** (1a5be96).

## Pre-race

* **Model:** logged 14:20 CST. Reranker #1 change **R4 only (base #1 Im
  Singled Up → #8 Watering)**, record only. High-confidence #1s **R1 #6, R2
  #6, R3 #1 and R7 #1 = post-test #37–40**.
* **R4 inputs (known gap):** the PP loader did not read "1m70yds", so R4 ran
  with `distance_yards` NULL (`known_gaps.csv`). The **14:20 picks are the
  record**; the 1,830-yard scratch run (same order 8-1-4-5-6-2-7-3) is
  information only. The chart has the distance right (1,830 yd now in the
  DB). **New tonight:** the chart calls R4 a **starter optional claiming**
  race; the PP load resolved it as **allowance optional claiming** (see
  open question 1).
* **Doug:** sent 3:23 PM CT, before R1 (off 4:42 PM): **all 9 races valid**.
* **Don:** received 3:23 PM CT. POD R7 #3 Rockaway Beach (8-1); EP4 R2–R5 and
  LP4 R6–R9. No alts.
* **Random:** made **14:20:51 CST** (8724fd1), before R1.
* Post times (CT, chart off times): R1 4:42, R2 5:10, R3 5:40, R4 6:07, R5
  6:37, R6 7:05, R7 7:33, R8 8:03, R9 8:30.
* **Scratches (chart), 4 — matches Doug's count exactly:** R1 **#1 C. F.
  Gold On Gold** (vet; the model's 6th), R5 **#7 Toomush** (vet; the model's
  last), R9 **#8 Butwaitthere'smore** (vet; the model's 9th, key-race STRONG)
  and **#11 Lil J. Henry** (also-eligible, did not draw in; the model's 7th).
  No source's #1 scratched; no Doug or Don top 4 held a scratched horse.
  Random's R1 #2 pick (#1) scratched, so its order moved up.
* **Late jockey changes: 1.** R9 **#2 Billy's Got Issues**: PP rider Paulina
  Ramirez, rode **Junior Inirio** (the PP rider on the scratched #8 and #11).
  The model's 8th of 9 runners; 8th at 14.9, "showed little". Logged in
  `late_jockey_changes.csv`. Every other chart rider matches
  `pp_entries_raw.pp_jockey`.

## Load (2026-12-18 night)

* `load_chart.py` on `DED121826USA.pdf`: `backup verified:
  racing_full.db.pre-ded1218res.bak`; `+9r 68e (purged 72 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-18 9 races, 68
  entries, 67 with a finish`. 72 − 68 = the 4 scratches.
* **No DQs, no dead heats. One DNF: R3 #7 G. C. Wave** (62.3-1, the model's
  6th of 7) "showed early speed, ... blew the turn, dropped back and was
  distanced to the wire"; no finish position in the chart; scored as a
  starter off the board. Four claims: R2 #3 Track Ranger and #6 Izzy's Baby
  Boy, R5 #1 Be Nice, R7 #6 Romantic Rumor.
* `score_predictions.py`: 9 races, 68 rows (4,013 total), 4 scratched, 1 DNF.
* Pick 4 (per $0.50): early (R2–R5) **3-4-4-1/7 $19.50**; late (R6–R9)
  **8-1-5-5/8/11 $208.70** (the chart prints scratched numbers in the legs).
  Pick 5 (R1–R5) 2-3-4-4-1/7 $55.65 and (R5–R9) 1/7-8-1-5-5/8/11 $386.35,
  both 5 correct.

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #2 Widdle Man | 2.2 | 6.40 |
| 2 | #3 Track Ranger | 0.4 (fav) | 2.80 |
| 3 | #4 Bear Bear's Luck | 0.8 (fav) | 3.60 |
| 4 | #4 Madison Rae | 3.2 | 8.40 |
| 5 | #1 Be Nice | 0.9 (fav) | 3.80 |
| 6 | #8 Rusty's Sunrise (key-race STRONG) | 5.7 | 13.40 |
| 7 | #1 Epic Stolen Kiss | 1.6 (fav) | 5.20 |
| 8 | #5 Guidon | 4.4 | 10.80 |
| 9 | #5 Vekowin | 1.6 (fav) | 5.20 |

**Five favourites won (R2, R3, R5, R7, R9).** The other four ran 4th (R1 #6,
1.0), 5th (R4 #8, 0.6), 2nd (R6 #7, 1.9) and 3rd (R8 #9, 0.7).

## Shadow forward test, card #8 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 68 | **0.6369** | **3** / 3 (of 9) |
| shadow | all | 68 | 0.6382 | 2 / 3 (of 9) |
| live | shippers | 2 | 0.4909 | |
| shadow | shippers | 2 | **0.4903** | |
| live | non-shippers | 66 | **0.6413** | |
| shadow | non-shippers | 66 | 0.6427 | |

Different #1s: **R5 only** (live #1 Be Nice **won**; shadow #4 Cookie
Brookie 3rd). Near tie overall; live a hair better.

**Running, 8 of 20 cards:** all (517 starters) **live 0.6320** vs shadow
0.6331; shippers (22) live 0.7100 vs **shadow 0.6701**; non-shippers (495)
**live 0.6285** vs shadow 0.6315. Nothing concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 6-2-3-5 (#1 scr) | 2-5-3-6 | 4th (1.0 fav) | 2 of 6 | 2/3 | miss | miss | **hit** $9.11 |
| 2 | 6-3-1-4 | 3-2-5-7 | 6th (11.9) | 2 of 7 | 1/3 | miss | miss | miss |
| 3 | 1-4-5-2 | 4-3-5-1 | 4th (1.9) | 2 of 7 | 2/3 | miss | miss | miss |
| 4 | 8-1-4-5 | 4-5-2-6 | 5th (0.6 fav) | 3 of 8 | 1/3 | miss | miss | miss |
| 5 | 1-4-3-2 (#7 scr) | 1-2-4-5 | **1st** (0.9 fav) | 1 of 6 | 2/3 | miss | miss | miss |
| 6 | 1-9-3-8 | 8-7-6-2 | 5th (2.6) | 4 of 9 | 0/3 | miss | miss | miss |
| 7 | 1-6-2-7 | 1-6-2-5 | **1st** (1.6 fav) | 1 of 7 | 3/3 | **hit** $8.80 | **hit** $25.80 | miss |
| 8 | 2-5-8-9 | 5-7-9-1 | 6th (12.4) | 2 of 9 | 1/3 | miss | miss | miss |
| 9 | 5-4-3-10 (#8, #11 scr) | 5-6-7-9 | **1st** (1.6 fav) | 1 of 9 | 1/3 | miss | miss | miss |

**Model:** post-scratch #1 won **3** (all favourites), ITM **3 of 9**: every
#1 either won or ran 4th or worse. $2 win **$14.20 on $18 (−21.1%)**. Top-3
overlap 13 of 27. **Card log loss 0.6369 per starter (base 0.6518), Brier
0.225**; 68 starters (DNF counted), sum P(ITM) 26.15 vs 27 ITM. The reranker
improved the card log loss tonight (0.6518 → 0.6369; better in 7 of 9
races). Every winner was the model's 1st–4th; seven of nine were its 1st
or 2nd.

### Reranker (`reranker_changes.csv`), for the record only

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 4 | #1 Im Singled Up (6.5) | 7th | #8 Watering (0.6 fav) | 5th | 5.485 → 5.243 (better) |

No scratches in R4, so both ran. Winner #4 Madison Rae (3.2-1, the model's
3rd), gate to wire. Not a review race (the review closed at 40 on 12/17).

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 37 | 1 | #6 Our Friend Armando | 72.3 | 2/1 | 1.0 (fav) | 4th | – | – |
| 38 | 2 | #6 Izzy's Baby Boy | 60.7 | 3/1 | 11.9 | 6th | – | – |
| 39 | 3 | #1 Early Flight | 64.8 | 4/1 | 1.9 | 4th | – | – |
| 40 | 7 | #1 Epic Stolen Kiss | 64.7 | 7/2 | 1.6 (fav) | **1st** | 5.20 | 2.80 |

Tonight 1 W, 1 ITM (2.63 expected); place $2.80 on $8, win $5.20 on $8. #38
was over 4-1 (11.9, 6th). **Post-test #1–40: 13 W, 26 ITM (26.98 expected);
$2 place return −24.0% ($60.80 on $80); $2 win −20.1% ($63.90 on $80). Over
4-1: 7 races, 1 W.** Not evidence of anything (Test 1 failed 11/29; the OOS
check found no edge).

## Consensus (`consensus_top1.csv`)

* **R3 #1 Early Flight: 4th** at 1.9-1, "moved up, no factor". Model, Doug
  and Don #1; no scratches in R3. Also post-test #39. Winner #4 Bear Bear's
  Luck (0.8-1 fav, the model's 2nd). No Doug bet in R3.
* Matches Doug's count; no other race had all three post-scratch #1s the
  same.
* File now **51 graded, 20 W, 37 ITM** ($2 win −14.8%).

## Doug short-price test (paper; card #7)

`short_price_test.py add --date 2026-12-18` (no `--late` races: Doug's picks
were sent at 3:23 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 3 | #1 Early Flight | 1.9 | 4th | – |

**R1 #2 Widdle Man went off at 2.2-1, not under 2-1** ($6.40 won), so it is
not in the test. Not under 2-1 either: R2 #1 5.4, R4 #4 3.2 (**won**), R5 #5
2.4, R6 #1 2.6, R7 #7 9.9, R8 #5 4.4 (**won**), R9 #10 9.9. **Running: 19 of
100, 8 W (42.1%), implied 42.1%, actual − implied −0.0% (90%: −16.8% to
+17.2%), $2 win ROI −21.8%.** Pass mark not met so far (running, not a
verdict).

**Model #1s over 5-1 (information only): R2 #6 Izzy's Baby Boy 11.9 (6th),
R8 #2 Weekendsandwhiskey 12.4 (6th). Total 10 races, 0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #6 | 4th | #6 | 4th | #2 | **1st** | #5 | **2nd** |
| 2 | #6 | 6th | #3 | **1st** | #1 | 5th | #7 | 4th |
| 3 | #1 | 4th | #1 | 4th | #1 | 4th | #6 | 6th |
| 4 | #8 | 5th | #8 | 5th | #4 | **1st** | #1 | 7th |
| 5 | #1 | **1st** | #1 | **1st** | #5 | 4th | #2 | **2nd** |
| 6 | #1 | 5th | #7 | **2nd** | #1 | 5th | #6 | **3rd** |
| 7 | #1 | **1st** | #3 | 5th | #7 | 7th | #6 | **2nd** |
| 8 | #2 | 6th | #9 | **3rd** | #5 | **1st** | #6 | 9th |
| 9 | #5 | **1st** | #9 | 4th | #10 | 6th | #2 | 8th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 3 | 3 | $14.20 (−21.1%) | 13/27 | 1 ($8.80) / 1 ($25.80) / 1 ($9.11) |
| Don | 2 | 4 | $6.60 (−63.3%) | 14/27 | 0 / 0 / 1 ($9.11) |
| **Doug** | **3** | 3 | **$25.60 (+42.2%)** | 13/27 | 0 / 0 / 3 ($9.11, $5.96, $3.98) |
| Random (control) | 0 | 4 | $0.00 (−100%) | 11/27 | 0 / 0 / 1 ($14.60) |

Winners' prices on the #1s: Model R5 $3.80, R7 $5.20, R9 $5.20; Don R2
$2.80, R5 $3.80; Doug R1 $6.40, R4 $8.40, R8 $10.80. R3 $3.60 and R6 $13.40
were nobody's #1 (the model had them 2nd and 4th). Super box hits: R1 (Model,
Don, Doug: all three had 2-3-5-6 as their top four), R3 and R5 (Doug), R2
(Random).

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/18)

The replay added **34 rows (model 12, Don 11, Doug 11)**; all 1,190 earlier
rows unchanged (scratch run first, compared on source/date/bet/tickets).

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 85 | 19 | −43.8% |
| | Don | 93 | 34 | **+8.8%** |
| | Doug | 85 | 27 | **+13.8%** |
| Meet (model 38 cards) | Model | 325 | 90 | −23.7% |
| | Don | 324 | 110 | −2.5% |
| | Doug | 267 | 80 | −8.6% |

Random: see the bet-type section below.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R7 #3 Rockaway Beach (8-1) | – | lost: 5th at 3.5-1 |
| EP4 R2–R5 | 1,3,7 / 1,2,4,5 / 4,8 / 1,5 (48) | $24 | **HIT 3-4-4-1, $19.50** |
| LP4 R6–R9 | 1,3,7 / 1,3,6 / 5,9 / 5,9 (36) | $18 | missed: 8-1-5-5 |

* **EP4 hit**: R2 #3 Track Ranger (0.4 fav), R3 #4 Bear Bear's Luck (0.8
  fav), R4 #4 Madison Rae (3.2), R5 #1 Be Nice (0.9 fav). Three favourites,
  so a small price: **$19.50 back on $24 (−$4.50)**. No scratch touched it
  (R5 #7 Toomush was not on it), so no favourite substitution.
* **LP4** had R7 #1, R8 #5 and R9 #5 right; R6 #8 Rusty's Sunrise (5.7-1)
  was not on it (#7 Moenchanted 2nd, #1 5th, #3 8th). No scratch touched it
  (R9 #8 and #11 were not on it). Chart $208.70.
* **POD** R7 #3 Rockaway Beach (BTP shipper, also Don's #1): 5th, "never a
  threat".
* Don 12/18: $42 on Pick 4s, $19.50 back; POD 0 of 1.

### Doug's bets and bankroll

DED bets:

| R | bet | cost | result |
|---|---|---|---|
| 1 | $0.10 superfecta box 2,3,5,6 (24), placed 4:40:45 PM (TwinSpires; settled 4:45:26 PM, per Doug 12/19) | $2.40 | **WON** 2-5-3-6: TwinSpires **$9.07** (chart $9.11) |
| 2 | $0.10 superfecta key 1 / 3,6 / 3,6 / 2-7 (8), 5:06 PM | $0.80 | lost (3-2-5-7; #1 West Island 5th) |
| 9 | $1 exacta box 9,10 (2), 8:30 PM | $2.00 | lost (5-6; #9 4th, #10 6th) |

* DED: $5.20 wagered, $9.07 back. $5.20 meets the $2 minimum: the **12/18
  PP refund (+$3.85) is PENDING**.
* Other track (personal, out of DED scoring and the replay): 12/18 RP R6
  $0.10 superfecta part-wheel 7 / 1,2 / 1,2,4,5,7 / 1-7 (24 combos), $2.40,
  lost.
* Bankroll: 11.81 (12/18 PP charge, **posted 2:08 PM 12/18**) + 3.85 (**12/17
  refund received**, by 9:01 PM 12/18; in the balance, not in the TwinSpires
  history view) = 15.66; − 2.40 + 9.07 (R1) = 22.33; − 0.80 (R2) = 21.53; −
  2.00 (R9) = 19.53; − 2.40 (RP R6) = **$17.13 = TwinSpires at 9:01 PM 12/18:
  RECONCILED**.
* 12/18 refund +3.85 PENDING (amount-0 row).
* After the 9:01 PM reconcile (reported 12/19, personal, all lost): WBM R11
  $0.20 Super High Five 4/7/5/8/1 ($0.20), CT R8 $0.10 superfecta box
  1,5,6,7 ($2.40), RP R8 $0.10 superfecta box 2,3,4,6 ($2.40): −$5.00 →
  $12.13. 12/19 PP −3.85 → **$8.28 = TwinSpires 1:53 PM 12/19, RECONCILED**;
  the 12/18 refund was still pending then.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None at the horse level: no stale last race, jockey and trainer history for
all nine post-scratch #1s, and PP days off = DB days since on every one. R4
#8 Watering's race carried the unresolved-distance gap (race level, noted in
the row).

## Input warnings (saved picks file)

* **Stale last race:** R6 #9 Champagne On Ice (PP 76 days off, DB 653; newer
  race at BTP, a no-data track): the model's **2nd** (P(ITM) 0.449), 6th at
  4.4. No shipper warning (Doug's answer 4: proposal on a non-card day).
* **Shipper:** R7 #3 Rockaway Beach (coverage 67%).
* The first-time-starter "shipper flag is wrong" warnings in R1 and R3 are
  the usual maiden wrong-flag lines, not real shippers.

## The two real BTP shippers

| R | horse | live rank | shadow rank | P(ITM) live | odds | finished |
|---|---|---|---|---|---|---|
| 6 | #9 Champagne On Ice | 2nd of 9 | 3rd | 0.449 | 4.4 | 6th, "near back, bid, faded" |
| 7 | #3 Rockaway Beach | 7th of 7 (last) | (not top 4) | 0.320 | 3.5 | 5th, "never a threat" |

Neither hit the board. Rockaway Beach was Don's #1 and POD (bet down from
8-1 ML to 3.5-1); the live model had her last. Champagne On Ice was the
live model's 2nd with only the stale-last-race warning. Shippers' log loss
tonight: live 0.4909, shadow 0.4903 (tie).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-18`)

| R | horse | last race | why (tally) | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|
| 6 | #9 Champagne On Ice | BTP 10-03 | no data for track | 0.449 | 4.4 | 6 |
| 7 | #3 Rockaway Beach | BTP 10-03 | no data for track | 0.320 | 3.5 | 5 |

12/18: data tracks 0; no-data tracks 2 starters, 0 ITM vs 0.8 expected, 0 W
vs 0.3. The `cards:` line includes 12-18. (The two real BTP shippers above.)

| group (11/04–12/18) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 99 | **40** | **31.9** | 9 | 10.2 |
| both | 132 | 51 | 41.8 | 12 | 13.5 |
| all other starters | 1,676 | 639 | 595.9 | 218 | 199.4 |

## Key-race STRONG horses (12/18 report)

| R | horse | model rank (runners) | finished | odds |
|---|---|---|---|---|
| 3 | #1 Early Flight | 1st | 4th | 1.9 |
| 3 | #5 Salty Strike | 3rd | **3rd** | 4.1 |
| 4 | #6 Megans Millions | 5th | 4th | 27.6 |
| 6 | #8 Rusty's Sunrise | 4th | **1st** ($13.40) | 5.7 |
| 8 | #7 Footprint | 7th | **2nd** | 12.1 |
| 9 | #1 All Saints | 9th (last) | 9th | 51.5 |
| 9 | #8 Butwaitthere'smore | – | scratched (vet) | – |

6 starters: **1 winner** (R6 at 5.7-1, nobody's #1) and 3 in the money.

## Watch list

R4 #3 **Girl Thirsty** (trainer Ronnie P. Ward): 6th at 48.4, "never close"
(the model's last). Meet tally (`watch_people_tally.csv`) after 12/18: T
Ronnie P. Ward 63 starts, 8 W, 25 ITM vs 19.65 (+5.35); J Devin H. Magnon
35, 4 W, 11 ITM (−0.10); T Rylee Magnon 11, 1 W, 2 ITM (−1.67); T W.B.
Calhoun 24, 6 W, 14 ITM (+5.37).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/18)

Re-run 12/18 night **on its own** (`PYTHONHASHSEED=0`), 39 cards, covering
12/17 and 12/18 (the 12/17 rerun had been stopped for low memory).

| source | races | win | place | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model | 321 | 28%, −26% | 48%, −14% | 64%, −8% | 12%, −37% | 3%, −44% | 3 of 74, −67% |
| Doug | 267 | 30%, −9% | 46%, −22% | 57%, −18% | 15%, −11% | 2%, −52% | 4 of 62, −76% |
| Don | 323 | 34%, −3% | 52%, −12% | 63%, −9% | 19%, +5% | 4%, +15% | 9 of 75, +6% |
| Random (7 cards) | 59 | 10%, −71% | 32%, −26% | 41%, −30% | 3%, −78% | 0 of 45 | 0 of 14 |

12/18 changes: model +3 W (all favourites), exacta and trifecta box R7,
superfecta box R1; **Doug** +3 W, superfecta box R1, R3, R5, and the top-2
Pick 4 (R2–R5, 3-4-4-1, $19.50) and Pick 5 (R1–R5, $55.65); **Don** +2 W,
superfecta box R1, top-2 Pick 4 and Pick 5 (the same sequences); **Random**
0 W, superfecta box R2 ($14.60). Top-2 Pick 3 hits: model 2 ($40.15),
Doug 3 and Don 3 ($29.25 each). Don's lines still lead (exacta box +5%,
top-1 Pick 3 +15%, top-2 Pick 4 +6%, top-2 Pick 5 +9%); everything else
loses. Small samples; no edge claimed.

## Notes for information (Doug)

* **a.** Three model wins ties 12/12 for its most since 12/11 (5), but all
  three were favourites under 2-1; its 1.0 and 0.6 favourites (R1, R4)
  missed the board.
* **b.** R7 was the model's best race: top three = the first three (exacta
  and trifecta box hits).
* **c.** R4 had two PP-side input misreads: distance (known) and race type
  (new; starter optional claiming read as allowance optional claiming). The
  winner was the model's 3rd either way.

## Doug's answer (12/18 night)

* **R4 race type:** yes, add the misread (PP read allowance optional
  claiming; the chart says starter optional claiming) to the non-card-day PP
  loader work, alongside the 1m70yds distance fix. Same rules: prove it on a
  scratch copy, check earlier PP cards for the same misread, and report
  before applying anything live. The 12/18 picks stand as the record. Logged
  as its own row in `chart_archive/known_gaps.csv`.
* **Loader scope (decided):** parse only the clear mile-plus-yards forms
  ("1m70yds" = 1,830 yards, "1m40yds" = 1,800 yards, and any other "Nm##yds"
  form that reads cleanly); leave garbled-character distances blank unless
  they can be proved. Also check the "™OClm" lead for starter optional
  claiming races. Same rules: scratch copy first, check earlier PP cards,
  report before applying anything live.
