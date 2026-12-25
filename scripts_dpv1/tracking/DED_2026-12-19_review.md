# DED 2026-12-19 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. One logged run, the record: `generated_at = 2026-12-19T14:01:49`,
pre-race, bridged (`ded1219y.pdf`), 79 rows (`picks/DED_2026-12-19_20261219-1401.*`,
committed bc26654). Model on HOLD (HOLD_STATUS unchanged). **Shadow forward
test card #9. Short-price test card #8. Random control card #8.** No
reranker #1 changes tonight.

Scored 2026-12-19 night. Read-only on the live model. **Track fast all
night**, all races on dirt, cloudy 58°F falling to 45°F.

## Side-by-side (part C)

* Run 12/19 after the card: **clean, streak 3 of 14** (bc26654).

## Pre-race

* **Model:** logged 14:01 CST. No reranker #1 changes. High-confidence #1s
  **R4 #4 and R6 #4 = post-test #41–42**.
* **R2 race type (known gap):** the PP line "OClm 5000" was read as
  allowance optional claiming. **The chart confirms R2 as STARTER OPTIONAL
  CLAIMING** (now in the DB), the same as every "OClm" race since 10/10 —
  consistent with the "OClm" finding. Doug decided 12/19: the loader will
  map "OClm" itself to starter optional claiming (non-card day, scratch
  proof first). The 14:01 picks are the record.
* **Doug:** sent 2:08 PM CT, before R1 (off 4:43 PM): **all 9 races valid**.
* **Don:** received 2:08 PM CT. POD R5 #7 Friendly Hint (10-1); EP4 R2–R5
  and LP4 R6–R9. No alts.
* **Random:** made **14:01:54 CST** (ecd5815), before R1.
* Post times (CT, chart off times): R1 4:43, R2 5:12, R3 5:42, R4 6:11, R5
  6:38, R6 7:05, R7 7:39, R8 8:07, R9 8:38.
* **Scratches (chart), 2 — matches Doug's count exactly:** R3 **#11 Daat**
  and **#12 Straight Dropbilly**, both also-eligibles that did not draw in
  (the model's 12th and 3rd). No other scratches. No model #1 scratched.
  Doug's R3 #1 (#12) scratched, so his top pick was **#9 Bennie Bee**; Don's
  R3 #2 (#12) and Random's R3 #2 (#11) moved up.
* **Late jockey changes: none.** Every chart rider matches
  `pp_entries_raw.pp_jockey` (the only differences are middle initials in
  the PP names).

## Load (2026-12-19 night)

* `load_chart.py` on `DED121926USA.pdf`: `backup verified:
  racing_full.db.pre-ded1219res.bak`; `+9r 77e (purged 79 first) [replaced a
  pre-race card]`, `"errors": 0`; `loaded: DED 2026-12-19 9 races, 77
  entries, 76 with a finish`. 79 − 77 = the 2 scratches.
* **DQ: R6 #4 Pride of Heaven** (0.4-1 fav, the model's #1, post-test #42
  and the consensus #1) crossed the line first by a head but was
  **disqualified to 2nd** for bumping #5 My Sweet Caroline in the stretch
  (her jockey's claim of foul upheld). #5 (2.4-1, the model's 2nd) is the
  official winner. The parser flagged it (`disqualified:pgm=4`); the DB
  stores official finish 2 for #4 and 1 for #5, and all scoring uses the
  official finish.
* **One DNF: R2 #6 Simplexity** (3.2-1 fav, **the model's #1**) "pressed
  the early pace, dropped back, trailed late and was eased"; no finish
  position; scored as a starter off the board.
* No dead heats. R8 start: "Good for all except 2" (#2 Periphery, awkward
  start, 7th).
* Claims: R5 #7 Friendly Hint (Don's POD) and #8 Gomarkgo (both to Abel
  Ramirez-Rodriguez), R9 #2 Blue Mist (to Juan Munoz Cano).
* **PDF text check:** the plain text extract (`pdftotext -layout`) shifted
  two columns: the R2 odds (one row) and the R9 payoffs (one row). The PDF
  word positions agree with the DB in both places, so the load is right.
  R9 payoffs: superfecta 4-9-2-3 **$144.02**, double 8-4 $10.20, Pick 3
  4-8-4 $38.30, **Pick 4 5-4-8-4 $98.45**, Pick 5 10-5-4-8-4 **$2,524.35**.
* `score_predictions.py`: 9 races, 77 rows (4,090 total), 2 scratched, 1 DNF.
* Pick 4 (per $0.50): early (R2–R5) **7-4-3-10 $610.70**; late (R6–R9)
  **5-4-8-4 $98.45**. Pick 5 (R1–R5) 4-7-4-3-10 $1,437.90 and (R5–R9)
  10-5-4-8-4 $2,524.35.

### Winners' win prices ($2)

| R | winner | odds | $2 win |
|---|---|---|---|
| 1 | #4 Spicy Mustard | 1.3 | 4.60 |
| 2 | #7 Barricade | 7.3 | 16.60 |
| 3 | #4 Making Noise (key-race STRONG) | 2.4 | 6.80 |
| 4 | #3 Jabran | 1.2 (fav) | 4.40 |
| 5 | #10 Cash Holiday | 16.5 | 35.00 |
| 6 | #5 My Sweet Caroline (on the DQ) | 2.4 | 6.80 |
| 7 | #4 Doss | 4.6 | 11.20 |
| 8 | #8 Majestic Rags | 3.1 | 8.20 |
| 9 | #4 Redriver Storm | 1.0 (fav) | 4.00 |

**Two favourites won (R4, R9).** The others: R1 #3 (1.2) 3rd, R2 #6 (3.2)
DNF eased, R3 #10 (2.1) 2nd, R5 #8 (1.4) 6th, R6 #4 (0.4) 1st past the post,
DQ to 2nd, R7 #6 (0.7) 2nd, R8 #7 (2.4) 3rd.

## Shadow forward test, card #9 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM |
|---|---|---|---|---|
| live | all | 77 | **0.5586** | **2** / 3 (of 9) |
| shadow | all | 77 | 0.5611 | 1 / **5** (of 9) |
| live / shadow | shippers | 0 | – | |
| live | non-shippers | 77 | **0.5586** | |
| shadow | non-shippers | 77 | 0.5611 | |

Different #1s: **R3** (live #3 Skyrocketinflight 9th; shadow #5 Playboy
Rocket **3rd**), **R8** (live #6 Prytania 5th; shadow #7 Classic Embrace
**3rd**), **R9** (live #4 Redriver Storm **won**; shadow #2 Blue Mist 3rd).
Live a little better on log loss; shadow had more #1s in the money.

**Running, 9 of 20 cards:** all (594 starters) **live 0.6225** vs shadow
0.6238; shippers (22) live 0.7100 vs **shadow 0.6701** (no shippers
tonight); non-shippers (572) **live 0.6191** vs shadow 0.6220. Nothing
concluded before 20.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box |
|---|---|---|---|---|---|---|---|---|
| 1 | 4-3-7-6 | 4-6-3-7 | **1st** (1.3) | 1 of 8 | 2/3 | miss | miss | **hit** $7.43 |
| 2 | 6-10-4-7 | 7-9-10-5 | DNF (3.2 fav, eased) | 4 of 10 | 1/3 | miss | miss | miss |
| 3 | 3-5-9-10 (#12 scr) | 4-10-5-1 | 9th (4.8) | 5 of 10 | 1/3 | miss | miss | miss |
| 4 | 4-7-3-5 | 3-7-5-1 | 5th (3.2) | 3 of 7 | 2/3 | miss | miss | miss |
| 5 | 8-9-10-7 | 10-6-9-4 | 6th (1.4 fav) | 3 of 10 | 2/3 | miss | miss | miss |
| 6 | 4-5-1-6 | 5-4-2-1 | **2nd** (0.4 fav, DQ from 1st) | 2 of 6 | 2/3 | **hit** $5.00 | miss | miss |
| 7 | 5-6-4-9 | 4-6-2-3 | 8th (6.5) | 3 of 9 | 2/3 | miss | miss | miss |
| 8 | 6-7-8-1 | 8-3-7-5 | 5th (5.0) | 3 of 8 | 2/3 | miss | miss | miss |
| 9 | 4-2-8-9 | 4-9-2-3 | **1st** (1.0 fav) | 1 of 9 | 2/3 | miss | miss | miss |

**Model:** post-scratch #1 won **2**, ITM **3 of 9**. $2 win **$8.60 on $18
(−52.2%)**. Top-3 overlap **16 of 27**.
**Card log loss 0.5586 per starter (base 0.5739), Brier 0.190**; 77
starters (DNF counted), sum P(ITM) 26.53 vs 27 ITM. The reranker improved
the card log loss (better in 8 of 9 races; R6 slightly worse). Every winner
was in the model's top 5, and six of nine in its top 3; but its #1s missed
in R2 (eased), R3, R4, R5, R7 and R8.

### Reranker (`reranker_changes.csv`)

No #1 changes tonight; nothing to grade.

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 41 | 4 | #4 Timeto Party | 65.6 | 2/1 | 3.2 | 5th | – | – |
| 42 | 6 | #4 Pride of Heaven | 79.0 | 9/5 | 0.4 (fav) | **2nd** (1st past the post, DQ) | – | 2.10 |

Tonight 0 W, 1 ITM (1.45 expected); place $2.10 on $4. Neither was over 4-1.
**Post-test #1–42: 13 W, 27 ITM (28.43 expected); $2 place return −25.1%
($62.90 on $84); $2 win −23.9% ($63.90 on $84). Over 4-1: 7 races, 1 W.**
Not evidence of anything (Test 1 failed 11/29; the OOS check found no edge).
Without the DQ, #42 would have won (win price not paid, since the official
order is the record).

## Consensus (`consensus_top1.csv`)

* **R6 #4 Pride of Heaven: official 2nd** at 0.4-1 (fav), first past the
  post and disqualified for bumping the winner. Model, Doug and Don #1; no
  scratches in R6. Also post-test #42. Place $2.10, show $2.10.
* Matches Doug's note; no other race had all three post-scratch #1s the
  same (R1: model and Don #4, Doug #7).
* File now **52 graded, 20 W, 38 ITM** ($2 win −16.4%).

## Doug short-price test (paper; card #8)

`short_price_test.py add --date 2026-12-19` (no `--late` races: Doug's picks
were sent at 2:08 PM).

| R | Doug's #1 | final odds | finished | $2 win |
|---|---|---|---|---|
| 4 | #3 Jabran | 1.2 (fav) | **1st** | 4.40 |
| 6 | #4 Pride of Heaven | 0.4 (fav) | 2nd (DQ from 1st) | – |

Not under 2-1: R1 #7 7.9, R2 #2 10.4, R3 #9 17.5 (post-scratch; #12
scratched), R5 #9 5.2, R7 #5 6.5, R8 #7 2.4, R9 #5 9.2. **Running: 21 of
100, 9 W (42.9%), implied 42.6%, actual − implied +0.2% (90%: −16.4% to
+17.8%), $2 win ROI −18.8%.** Pass mark not met so far (running, not a
verdict).

**Model #1s over 5-1 (information only): R7 #5 Running Production 6.5
(8th). (R8 #6 Prytania went off at exactly 5.0, not over.) Total 11 races,
0 W.**

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #4 | **1st** | #4 | **1st** | #7 | 4th | #1 | 6th |
| 2 | #6 | DNF | #5 | 4th | #2 | 6th | #4 | 5th |
| 3 | #3 | 9th | #7 | 10th | #9 (#12 scr) | 7th | #9 | 7th |
| 4 | #4 | 5th | #5 | **3rd** | #3 | **1st** | #6 | 7th |
| 5 | #8 | 6th | #7 | 5th | #9 | **3rd** | #9 | **3rd** |
| 6 | #4 | **2nd** | #4 | **2nd** | #4 | **2nd** | #4 | **2nd** |
| 7 | #5 | 8th | #6 | **2nd** | #5 | 8th | #4 | **1st** |
| 8 | #6 | 5th | #7 | **3rd** | #7 | **3rd** | #7 | **3rd** |
| 9 | #4 | **1st** | #2 | **3rd** | #5 | 5th | #8 | 8th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | **2** | 3 | $8.60 (−52.2%) | **16/27** | 1 ($5.00) / 0 / 1 ($7.43) |
| Don | 1 | **6** | $4.60 (−74.4%) | 15/27 | 1 ($15.50) / 2 ($28.75, $14.95) / 0 |
| Doug | 1 | 4 | $4.40 (−75.6%) | 14/27 | 1 ($5.00) / 0 / 1 ($7.43) |
| Random (control) | 1 | 4 | **$11.20 (−37.8%)** | 10/27 | 0 / 0 / 0 |

Winners' prices on the #1s: Model R1 $4.60, R9 $4.00; Don R1 $4.60; Doug R4
$4.40; Random R7 $11.20. Nobody's #1: R2 $16.60 (the model's 4th), R3 $6.80
(the model's 5th, Doug's 2nd, key-race STRONG), R5 $35.00 (the model's 3rd), R6 $6.80 (on the DQ; everyone's 2nd
or lower), R8 $8.20 (the model's 3rd). Box hits: R1 superfecta (Model and
Doug: both had 3-4-6-7), R6 exacta (Model and Doug, 4-5), R7 exacta and R8,
R9 trifecta (Don). Random's best night so far on win ROI: one #1 won at
4.6-1.

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/19)

The replay added **34 rows (model 12, Don 11, Doug 11)**; all 1,224 earlier
rows unchanged (scratch run first, compared on source/date/bet/tickets).

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 94 | 21 | −44.6% |
| | Don | 102 | 35 | **+1.4%** |
| | Doug | 94 | 28 | **+5.3%** |
| Meet (model 39 cards) | Model | 334 | 92 | −24.5% |
| | Don | 333 | 111 | −4.4% |
| | Doug | 276 | 81 | −10.8% |

Random: see the bet-type section below.

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R5 #7 Friendly Hint (10-1) | – | lost: 5th at 2.3-1 (claimed) |
| EP4 R2–R5 | 2,3,5,6 / 3,4,5,7,12 / 4,5 / 7,8 (80) | $40 | missed: 7-4-3-10 (only R3 right) |
| LP4 R6–R9 | 1,4 / 4,5,6 / 3,7,8 / 2,4 (36) | $18 | **missed on the R6 DQ**: 5-4-8-4 |

* **EP4, favourite substitution:** the R3 leg's #12 Straight Dropbilly
  (also-eligible) did not draw in, so it runs as the post-time favourite
  **#10 Betrbready** (2.1-1, 2nd). The leg was won by #4 Making Noise,
  already on the ticket, so the substitution changes nothing. The ticket
  missed R2 (#7 Barricade, 7.3-1), R4 (#3 Jabran, 1.2-1 fav) and R5 (#10
  Cash Holiday, 16.5-1). Chart $610.70. $0 on $40.
* **LP4:** R7 #4, R8 #8 and R9 #4 right. In R6, #4 Pride of Heaven (on the
  ticket) crossed the line first but was disqualified; the official winner
  #5 My Sweet Caroline was not on the R6 leg (1, 4). Without the DQ the
  ticket would have hit (the chart's official Pick 4 is 5-4-8-4, $98.45).
  No scratches in R6–R9. $0 on $18.
* **POD** R5 #7 Friendly Hint: bet down from 10-1 to 2.3-1; 5th, "pressed,
  weakened"; claimed.
* Don 12/19: $58 on Pick 4s, $0 back; POD 0 of 1.

### Doug's bets and bankroll

DED bets (reported by Doug 12/20):

| R | bet | cost | result |
|---|---|---|---|
| 4 | $0.10 superfecta box 3,4,5,7 (24), 5:47 PM (off 6:11) | $2.40 | lost (3-7-5-1; #4 Timeto Party 5th) |

* DED: $2.40 wagered, $0 back. $2.40 meets the $2 minimum: the **12/19 PP
  refund (+$3.85) qualified and was received 5:43 AM 12/20**.
* Other track (personal, out of DED scoring and the replay): RP R2 $2 win
  #1, 5:29 PM, **won, paid $5.00** (+$3.00).
* Bankroll: $8.28 (12/19 PP charge posted 1:52 PM; reconciled 1:53 PM) +
  3.00 (RP R2) − 2.40 (DED R4) = **$8.88 = TwinSpires at 9:39 PM 12/19:
  RECONCILED**. The 12/18 refund had not posted by then.
* 12/20: **12/18 refund +3.85 received 5:39 AM** (overdue flag cleared) →
  $12.73; **12/19 refund +3.85 received 5:43 AM** → **$16.58 = TwinSpires at
  10:08 AM 12/20: RECONCILED. Nothing pending.**

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None at the horse level: no stale last race, jockey and trainer history for
all nine #1s, and PP days off = DB days since on every one. Notes: R3 #3
Skyrocketinflight's trainer has only 4 earlier starts in the DB (thin, not
missing); R4 #4 Timeto Party carried the display-only speed figure warning
(95.1); R2 #6 Simplexity DNF (eased).

## Input warnings (saved picks file)

* **R2 race type:** "OClm" read as allowance optional claiming; the chart
  says starter optional claiming (see Pre-race). Winner #7 Barricade was
  the model's 4th.
* Speed figures just over the normal range: R4 #4 Timeto Party (95.1, 5th)
  and R4 #5 Essay (95.2, 3rd at 14.2).
* No shippers, no stale last races, no distance misreads.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-19`)

None on 12/19: data tracks 0, no-data tracks 0 (every horse's last race
is in the DB; no shippers). The `cards:` line includes 12-19.

| group (11/04–12/19) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 99 | **40** | **31.9** | 9 | 10.2 |
| both | 132 | 51 | 41.8 | 12 | 13.5 |
| all other starters | 1,753 | 666 | 622.4 | 227 | 208.3 |

The meet groups are unchanged from 12/18; only "all other starters" grew
(+77 starters, +27 ITM vs +26.5 expected).

## Key-race STRONG horses (12/19 report)

| R | horse | model rank (runners) | finished | odds |
|---|---|---|---|---|
| 1 | #1 She's by My Side | 7th of 8 | 6th | 15.1 |
| 1 | #8 True Blonde Barbee | 5th | 8th (last) | 14.2 |
| 2 | #9 Huey Duey | 9th of 10 | **2nd** | 19.2 |
| 3 | #1 Auston Got Even | 9th of 10 | 4th | 29.4 |
| 3 | #4 Making Noise | 5th | **1st** ($6.80) | 2.4 |
| 3 | #8 Iron Fortune | 8th | 6th | 52.1 |
| 6 | #3 Eme's Party Gal | 6th of 6 | 6th (last) | 65.2 |
| 6 | #6 Peppermint Stripe | 4th | 5th | 19.9 |
| 8 | #2 Periphery | 5th of 8 | 7th (awkward start) | 11.6 |
| 9 | #3 Great Fortune | 8th of 9 | 4th | 113.5 |
| 9 | #7 Obsidian Storm | 6th | 6th | 28.4 |

11 starters: **1 winner** (R3 #4 at 2.4-1, nobody's #1; Doug's 2nd pick)
and **2 in the money** (plus R2 #9 Huey Duey 2nd at 19.2-1, the model's
9th).

## Watch list

R7 #7 **Native Requite**: 5th at 47.4, "contention, faded" (the model's
8th). R8 #5 **Pot's Paycheck**: 4th at 10.9, "pressed, no kick" (the model's
7th). R8 #1 **Walksonwater**: 6th at 13.6, "evenly near back" (the model's
4th). All trainer Ronnie P. Ward. Meet tally (`watch_people_tally.csv`)
after 12/19: T Ronnie P. Ward 66 starts, 8 W, 25 ITM vs 20.47 (+4.53); J
Devin H. Magnon 35, 4 W, 11 ITM (−0.10); T Rylee Magnon 11, 1 W, 2 ITM
(−1.67); T W.B. Calhoun 24, 6 W, 14 ITM (+5.37).

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/19)

Re-run 12/19 night **on its own** (`PYTHONHASHSEED=0`), 40 cards, after the
missing-last-race tally had finished.

| source | races | win | place | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model | 330 | 28%, −26% | 48%, −15% | 63%, −10% | 12%, −38% | 3%, −46% | 3 of 76, −68% |
| Doug | 276 | 29%, −11% | 45%, −23% | 57%, −19% | 15%, −13% | 2%, −53% | 4 of 64, −77% |
| Don | 332 | 33%, −5% | 51%, −14% | 64%, −9% | 19%, +4% | 4%, +11% | 9 of 77, +4% |
| Random (8 cards) | 68 | 10%, −66% | 31%, −31% | 41%, −29% | 3%, −81% | 0 of 52 | 0 of 16 |

12/19 changes: model +2 W, exacta box R6, superfecta box R1; **Doug** +1 W,
exacta box R6, superfecta box R1; **Don** +1 W, exacta box R7, trifecta box
R8 and R9, top-2 Pick 3 R7–R9 ($38.30); **Random** +1 W ($11.20), no box
hits. No top-2 Pick 4 or Pick 5 hit for anyone (the R6 DQ). Don's lines
still lead (exacta box +4%, top-1 Pick 3 +11%, top-2 Pick 4 +4%, top-2 Pick
5 +6%); everything else loses. Small samples; no edge claimed.

## Notes for information (Doug)

* **a.** The R6 DQ took the win from the night's strongest pick (model
  P(ITM) 79.0%, consensus #1, post-test #42) and cost Don's late Pick 4.
* **b.** The model ranked the field well (top-3 overlap 16 of 27; log
  loss 0.5586, its lowest of the 9 shadow-test cards), but its #1s won
  only 2.
* **c.** R2: the model's #1 and the favourite (Simplexity, 3.2) was eased.
  The race was the "OClm" race type misread; the winner (7.3-1) was the
  model's 4th.

## Schedule (Doug, 2026-12-20)

> **SUPERSEDED 2026-12-21 (Doug):** ~~the DED calendar flyer was wrong~~ (CORRECTED 2026-12-25: this schedule note was wrong, not the flyer; see `DED_2026-12-28_review.md`). Equibase
> shows 12/21, 12/22, 12/23 and 12/28; January dates are not posted, so the
> 1/06 restart is dropped until Doug confirms. See `DED_2026-12-22_review.md`.

* Break until the next card. **DED races Wed 12/23 and Thu 12/24**, then
  stops for the holidays and **resumes Wed 2027-01-06**.
* State going in: everything for 12/19 scored and committed; bankroll
  **$16.58 RECONCILED** (10:08 AM 12/20), nothing pending; side-by-side
  streak **3 of 14** (12/23 would be 4 if clean); shadow forward test **9 of
  20** cards; post-test high-confidence log at #42; short-price test 21 of
  100; Random control 8 cards. Model on HOLD.
* Non-card-day work still queued (report before anything goes live): PP
  loader mile-plus-yards parsing and the "OClm" = starter optional claiming
  rule (scratch copy, earlier-card check); propose (not build) a
  no-data-track shipper warning.
* At 12/23: the card's PP charge and refund rules as usual; the 12/23 chart
  is scored at the 12/24 build; 12/24 is scored on or after its chart
  (there is no next-day card until 1/06).
