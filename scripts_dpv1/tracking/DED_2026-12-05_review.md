# DED 2026-12-05 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-05T07:19:03`,
pre-race, bridged (`ded1205y.pdf`), 80 rows (`picks/DED_2026-12-05_20261205-0719.*`,
committed with this review). Built by Doug at 07:18 before the 12/04 chart was
loaded (stats one card behind). Model on HOLD (HOLD_STATUS unchanged).
**Shadow forward test card #1.**

Scored 2026-12-06. Read-only on the live model. **Track wet fast R1–R2,
sloppy R3–R9.**

## Side-by-side (part C)

* **12/05 build: not run on 12/05; run 12/06 before any chart load**
  (runbook step 0): `0 differing cells, 0 type diffs, ids only main/side 0/0,
  hash equal True`; `picks: 80 rows, 0 diffs`; **result: clean; streak 2 of
  14**.
* The streak then restarts with the 12/06 live gap load (PHASE_6E entry of
  12/06): the next card is 1 of 14 again.

## Pre-race

* **Model:** logged 07:18 CST. One reranker #1 change: **R3** (base #5 →
  #6), qualifying. Four high-confidence #1s: **R1 #6, R6 #2, R8 #5, R9 #6 =
  post-test #12–15**.
* **Shadow** (built 09:30, before first post): #1 differs from live in **R3
  (#8)** and **R4 (#3)**; top 4 also reordered in R5, R7, R8 (R8 shipper #4
  enters).
* **Don:** picks, two PODs (R3 #7 Cousin Michael 5-1; R5 #3 Be Nice 12-1), EP4
  and LP4. **Taken 12/06 from `DED_2026-12-05_picks.html`.** No alts.
* **Doug:** sent **2:22 PM CT**; R1 off **4:46 PM**: **all 9 races valid**.
  Also taken 12/06 from the picks HTML.
* **Scratches (from the chart), 8:** R1 #1 Custom Value (vet), #3 Regal Time
  (gate), #11 Talkabout (also-eligible); R2 #1 Tonteria (vet), #2 The Boss
  Soss (re-entered); R4 #4 Bearcat (gate; Don's #2), #5 Angelic Knight
  (stewards); R8 #2 Forever Chapin (stewards; Don's #1).
* **Late jockey changes, 5: all Casey Fusilier's mounts** (he rode nothing
  again): R1 #7 Mo Pumpkin → Jansen Melancon; R3 #7 Cousin Michael (Don's
  POD) → Elio Barrera; R5 #5 Voodoo Lady (Doug's #1) → Jansen Melancon; R7 #5
  Due We Dare → Kelvin Arana; R8 #3 Wave Maker → Juan Vargas (**won**).

## Load (2026-12-06)

* `load_chart.py` on `DED120526USA.pdf`: `backup verified:
  racing_full.db.pre-ded1205res.bak`; `+9r 72e (purged 80 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-05 9 races, 72
  entries, 72 with a finish`. 80 − 72 = the 8 scratches.
* No DQs, DNFs, dead heats or non-betting starters.
* `score_predictions.py`: 9 races, 72 rows (3,568 total), 8 scratched. Top
  pick ITM 3 of 9, WIN 1 of 9.
* Pick payouts (per $0.50): Pick 4 (early, R2–R5) 9-8-7-8 **$5,017.90**; Pick
  4 (late, R6–R9) 4-10-3-3 **$320.00**; Pick 5 (R1–R5) $9,199.20; Pick 5
  (R5–R9) $4,725.30.

## Shadow forward test, card #1 (`shadow_forward_test.csv`)

`shadow_card.py chart`: chart loaded into `shadow.db` (same counts), both runs
scored on the same results. Live logs unchanged (hash before/after).

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 72 | **0.6716** | 1 / 3 |
| live | non-shippers | 70 | 0.6722 | |
| live | shippers | 2 | 0.6521 | |
| shadow | all | 72 | 0.6772 | **2 / 4** |
| shadow | non-shippers | 70 | 0.6819 | |
| shadow | shippers | 2 | **0.5123** | |

Shadow's two different #1s: R3 #8 Cheers to Standard **won** (6.6-1; live #2,
Doug's #1); R4 #3 Leobobanna **3rd** (live #1 #1 Imperial Cruiser 2nd). One
card of 20; the test reads at 20 and nothing is concluded from one card.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box | superfecta |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-4-7-5 | 6-10-9-2 | **1st** (0.4 fav) | 1 of 8 | 1/3 | miss | miss | miss | 102.03 |
| 2 | 6-7-3-4 | 9-4-7-3 | 5th (3.8) | 5 of 7 (12.2-1) | 1/3 | miss | miss | miss | 58.62 |
| 3 | 6-8-5-7 | 8-2-7-6 | 4th (5.8) | 2 of 10 (6.6-1) | 1/3 | miss | miss | miss | 186.27 |
| 4 | 1-3-6-7 | 7-1-3-6 | **2nd** (1.6 fav) | 4 of 5 (9.7-1) | 2/3 | miss | miss | **hit** $15.76 | 15.76 |
| 5 | 2-1-7-8 | 8-3-9-2 | 4th (6.2) | 4 of 9 (7.0-1) | 0/3 | miss | miss | miss | 155.45 |
| 6 | 2-4-3-6 | 4-8-1-2 | 4th (0.5 fav) | 2 of 8 (4.9-1) | 1/3 | miss | miss | miss | 90.36 |
| 7 | 4-6-5-10 | 10-9-6-1 | 8th (9.4) | 4 of 10 (0.9 fav) | 1/3 | miss | miss | miss | 644.45 |
| 8 | 5-3-6-4 | 3-5-4-7 | **2nd** (1.2) | 2 of 6 (2.0-1) | 2/3 | **hit** $6.90 | miss | miss | 7.65 |
| 9 | 6-1-7-5 | 3-1-5-6 | 4th (4.8) | 7 of 9 (13.3-1) | 1/3 | miss | miss | miss | 65.14 |

**Model:** the #1 won **1** (R1) and was ITM in **3 of 9**, its weakest card
since 12/01. $2 win on the #1: **$2.80 on $18 (−84.4%)**. Top-3 overlap 10 of
27. Exacta box R8 ($6.90); superfecta box R4 ($15.76).
**Card log loss 0.6716 per starter (base 0.6703), Brier 0.235**; 72 starters,
sum P(ITM) 24.60 vs 27 ITM.

* **R6:** #2 Promise Me Money (0.5-1, P(ITM) 69%) "speed, weakened", 4th.
* **R9:** winner #3 Lil J.Henry (13.3-1) was the model's 7th of 9.
* Sloppy from R3 on; no adjustment in the model for it.

### Reranker

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 3 | #5 King Gabes Money (4.8-1) | 5th | #6 Unosailor (5.8-1) | 4th | 5.699 → 6.006 (worse) |

**Reranker review rule: 32 of 40** (was 29; races 30–31 on 12/04, 32 here).

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader, 11/05–11/28) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–32 (fixed reader, 12/03–12/05) | 5 | 1 / 3 | 0 / 1 | 26.02 → 25.25 |
| **pooled** | **32** | **7 / 20** | **8 / 14** | **163.39 → 161.69** |

In the money: reranked only 12, base only 6, both 8, neither 6. "Clearly
behind" needs the reranked #1 at least 6 ITM behind at 40; it is 6 ahead, and
its log loss is lower. 8 races to go.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 12 | 1 | #6 Miss Landlock | 61.7 | 5/2 | 0.4 | **1st** | 2.80 | 2.20 |
| 13 | 6 | #2 Promise Me Money | 69.1 | 2/1 | 0.5 | 4th | – | – |
| 14 | 8 | #5 Luau Larry's | 66.1 | 3/1 | 1.2 | **2nd** | – | 2.80 |
| 15 | 9 | #6 Youcandoitboy | 64.8 | 4/1 | **4.8** | 4th | – | – |

Tonight: 1 W, 2 ITM (2.62 expected); $2 place $5.00 on $8. **Post-test #1–15:
4 W, 10 ITM (9.97 expected), $2 place $25.60 on $30, $2 win $22.00 on $30.**
Not evidence of anything.

## Consensus (`consensus_top1.csv`)

* **R1 #6 Miss Landlock: CONFIRMED.** Three-way #1; R1's three scratches
  touched no #1. **WON at 0.4-1**, $2.80 / $2.20 / $2.10.
* **R8 #5 Luau Larry's: CONFIRMED (post-scratch).** Don's #1 #2 Forever Chapin
  scratched (stewards), so Don's list is 5-3-6 and #5 is the three-way #1.
  **2nd at 1.2-1**, $2.80 place, "no match late"; #3 Wave Maker (2.0-1) won.
* No Doug bet in either race. File now **40 graded, 14 W, 29 ITM**.

## Benchmarks: model, Don and Doug (post-scratch)

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-4-7-8 | **1st** | 1/3 | 6-7-5-4 | **1st** | 1/3 | 6-4-7-5 | **1st** | 1/3 |
| 2 | 4-7-3-6 | **2nd** | 2/3 | 7-4-6 | **3rd** | 2/3 | 6-7-3-4 | 5th | 1/3 |
| 3 | 7-8-6-5 | **3rd** | 2/3 | 8-6-5-7 | **1st** (6.6) | 1/3 | 6-8-5-7 | 4th | 1/3 |
| 4 | 6-2-1 | 4th | 1/3 | 7-6-3 | **1st** (9.7) | 2/3 | 1-3-6-7 | **2nd** | 2/3 |
| 5 | 3-7-9-2 | **2nd** | 2/3 | 5-2-4-1 | 8th | 0/3 | 2-1-7-8 | 4th | 0/3 |
| 6 | 2-4-1-7 | 4th | 2/3 | 6-2-4-3 | 7th | 1/3 | 2-4-3-6 | 4th | 1/3 |
| 7 | 10-7-3-6 | **1st** | 1/3 | 10-7-3-6 | **1st** | 1/3 | 4-6-5-10 | 8th | 1/3 |
| 8 | 5-3-6 | **2nd** | 2/3 | 5-4-3 | **2nd** | 3/3 | 5-3-6-4 | **2nd** | 2/3 |
| 9 | 7-1-6-5 | 9th | 1/3 | 7-1-6-5 | 9th | 1/3 | 6-1-7-5 | 4th | 1/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | exacta box | trifecta box | super box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 9 | 1 | 3 | 10/27 | 1 ($6.90) | 0 | 1 ($15.76) | $2.80 (−84.4%) |
| Don | 9 | 2 (R1, R7) | **6** | **14/27** | 1 ($6.90) | 0 | 0 | $6.60 (−63.3%) |
| Doug | 9 | **4** (R1, R3, R4, R7) | **6** | 12/27 | 0 | 1 ($6.10) | 0 | **$43.20 (+140.0%)** |

### Meet to date ($2 win on #1 from `ticket_replay.csv`, re-run 12/06)

The replay added 68 rows (34 per card: model 12, Don 11, Doug 11); all 918
earlier rows unchanged (checked on a scratch run first).

| span | source | races | #1 W | #1 ITM | $2 win ROI |
|---|---|---|---|---|---|
| **after the 12/01 release** | Model | 26 (12/03–12/05) | 3 | 15 | −74.2% |
| | Don | 34 (12/02–12/05) | 7 | 22 | −49.7% |
| | Doug | 26 (12/03–12/05) | **8** | 16 | **+41.9%** |
| **Meet** (32 cards) | Model | 266 | 74 | 174 (65%) | −22.2% ($413.80 on $532) |
| | Don | 265 | 83 | 165 (62%) | −12.5% ($463.80 on $530) |
| | Doug | 208 | 61 | 122 (59%) | −11.5% ($368.20 on $416) |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD 1 | R3 #7 Cousin Michael (5-1) | – | lost, 3rd at 2.8-1 (fav) |
| POD 2 | R5 #3 Be Nice (12-1; the model's last of 9) | – | lost, **2nd** at 3.5-1 (fav), $7.00 place |
| EP4 R2–R5 | 4,7 / 6,7,8 / 2,4,6 / 3,7,9 | $27 | lost in R2 (#9, 12.2-1), R4 (#7, 9.7-1), R5 (#8, 7.0-1); R4 #4 scratched → fav #1. Paid $5,017.90 |
| LP4 R6–R9 | 2,4 / 3,7,10 / 2,5 / 1,6,7 | $18 | lost in R8 (#3) and R9 (#3, 13.3-1); R8 #2 scratched → fav #5 (2nd). Paid $320.00 |

$45 on the two Pick 4s, $0 back. **Don 12/04–12/05: $108 on Pick 4s, $0
back; POD 1 of 3** (12/04 R8 won).

### Doug's bets and bankroll (TwinSpires' actual payouts)

| track | R | bet | cost | result |
|---|---|---|---|---|
| BEL | 9 | $2 win #1 | $2.00 | lost (personal) |
| BEL | 9 | $0.10 super box 1,5,6,8 | $2.40 | lost (personal) |
| DED | 2 | $0.10 super box 3,4,6,7 | $2.40 | lost (9-4-7-3; #9 Helladic 12.2-1) |
| DED | 5 | $0.10 super box 1,2,4,5 | $2.40 | lost (8-3-9-2) |
| DED | 5 | $1 win #5 Voodoo Lady | $1.00 | lost (8th) |
| CT | 3 | $0.10 super box 1,2,4,7 | $2.40 | lost (personal) |
| DED | 6 | $0.10 super 6 / 2,4 / 2,4 / 1-5,7,8 (10) | $1.00 | lost (4-8-1-2) |
| TP | 7 | $0.10 super 4,7 / 4,7 / 1-4,7,8 / 1-4,7,8 | $2.40 | lost (personal) |
| CT | 6 | $0.10 super 2,7 / 2,7 / 4,8,10 / 1-4,7-10 (30) | $3.00 | **WON $9.90** (personal) |

$19.00 wagered, $9.90 back (−$9.10). DED $6.80 (qualified the rebate).

Bankroll (`bankroll.csv`): 12/04 close **$45.06** (reconciled) → 12/04 refund
+3.85 (12/05 3:56 AM) → 12/05 PP −3.85 (7:04 AM) → bets −9.10 = $35.96 →
12/05 refund +3.85 (12/06 morning) = **$39.81 = TwinSpires, RECONCILED.
Nothing pending.**

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

One: **R3 #6 Unosailor** (reranked #1), stale last race: PP days off 16, DB
last race DED 10/24 (42 days): the last start is not in the DB. 4th at
5.8-1. The other eight had PP days off = DB days and jockey/trainer history.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-05`)

Run after both cards were scored; its `cards:` line includes 12-04 and 12-05.

| card | R | horse | last race | why | group | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|---|---|
| 12/04 | 1 | #5 Third Street | RP 11/06 | no data for track | no-data | 0.210 | 59.4 | 5 |
| 12/04 | 4 | #1 Olympic Flame | EUR 10/17 | no data for track | no-data | 0.301 | 6.1 | 5 |
| 12/05 | 3 | #6 Unosailor | **FG 11/19** | chart not loaded | data | 0.484 | 5.8 | 4 |
| 12/05 | 8 | #1 Go Leroy Go | CBY 9/10 | no data for track | no-data | 0.239 | 12.9 | 6 |
| 12/05 | 8 | #4 Trick Shot Tommy | IND 11/13 | no data for track | no-data | 0.357 | 2.7 | **3** |

* **Unosailor (the reranked #1 in R3) last ran in FG 11/19**, one of the two
  FG charts missing from the live DB; it is on the 12/06 gap-load list.
* 12/04: no-data 2 starters, 0 ITM vs 0.5; 12/05: data 1 (0 ITM vs 0.5),
  no-data 2 (1 ITM vs 0.6).

| group (11/04–12/05) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 25 | 8 | 8.1 | 1 | 2.7 |
| no-data tracks | 79 | **32** | **25.2** | 7 | 8.1 |
| both | 104 | 40 | 33.3 | 8 | 10.8 |
| all other starters | 1,259 | 473 | 439.8 | 163 | 147.1 |

The no-data group stays above its P(ITM) (32 vs 25.2, +6.8; was +6.9).

## Watch list

| R | horse | watch | model rank (logged) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 1 | #10 She'sa Target | T Ronnie P. Ward | 9 | 14.8 | **2nd** | 26.5 |
| 4 | #1 Imperial Cruiser | T W.B. Calhoun | 1 | 55.7 | **2nd** | 1.6 |
| 7 | #10 Majestic Palace | T Ronnie P. Ward | 4 | 36.6 | **1st** | 0.9 |

Meet tally after 12/05 (`watch_people_tally.csv`): T Ronnie P. Ward 57 starts
(+4 over 12/04–12/05), 7 W, 22 ITM vs 18.12 summed P(ITM) (+3.88); T W.B.
Calhoun 23 (+1), 6 W, 13 ITM vs 8.35 (+4.65); J Devin H. Magnon 34 starts,
10 ITM vs 10.83; T Rylee Magnon 11, 2 ITM vs 3.67 (no new starters).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/05)

Re-run 12/06 with the 12/04 and 12/05 charts (32 cards; the model's 12/02
card excluded); summary updated by hand.
* Model: show still its best line (66%, −5%, was −4%); win −25%; top-2 exacta
  11% (−45%). Head to head on 207 races: show 139 vs Doug 121, Don 130.
* Don: top-2 exacta box **+3%** (50 of 264; was +8%); top-2 Pick 4 −13%.
* Doug: win −11% (was −17%); top-2 exacta −12% (was −5%).
* No line is evidence of an edge.

## Things that look off

1. **Casey Fusilier off all his mounts two nights running** (9 horses). The
   build used his jockey stats for them.
2. **Doug's and Don's picks for 12/04 and 12/05 were not logged before
   scoring**: taken from the picks HTML files (Doug told).
3. **12/05 side-by-side was not run on the night** (run 12/06 before the chart
   loads, clean).

## Queued (not started)

* Reranker review: 32 of 40.
* Shadow forward test: 1 of 20.
* Side-by-side: restarts after the 12/06 gap load (next card = 1 of 14).
