# DED 2026-12-23 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. The record: `generated_at = 2026-12-22T18:30`, built the evening before
(after the 12/22 chart load), 81 rows (`picks/DED_2026-12-23_20261222-1830.*`).
Model on HOLD (HOLD_STATUS unchanged). **Shadow forward test card #11. Random
control card #10.**

Scored 2026-12-24 from `DED122326USA.pdf`. **Track fast all day**, all races on
dirt, clear, 63°F falling to 54°F.

## Pre-race

* **First post 1:15 PM CT** (PP file; early holiday card).
* Side-by-side: clean, streak **5 of 14**.
* High-confidence #1s, 6: R1 #1 Hedge (75.7), R2 #4 Robbiesstormangel (61.3),
  R3 #3 Iron Cutter (66.7), R4 #2 D'busker (65.6), R7 #3 C Note Gia (63.4), R9
  #1 Little Miss Jess (61.0) = post-test #45–50, appended at scoring (the
  scratch rule applies).
* Reranker #1 change (record only): R8 #10 Moonie Pie → #5 Jojo Bean.
* Random: made 6:30 PM CT 12/22 (c5eaa42).
* Watch list: R4 #5 Lassie Bee (T Ward), R7 #5 Cincy's Player, R8 #8 Della Do
  and #11 Inawinner (T Ward).
* **Real no-data shipper, 1:** R3 #1 Itty Bitty Kitty (RP 12/02; 0 DB starts,
  3 in the PP). The model has no race form for her.
* **First-time starters flagged as shippers (the flag is wrong):** R3 #2
  Bossier City Run, R9 #6 Get My Money, R9 #10 Miss Genevieve.
* Race types and distances: all 9 match the PP headers; no OClm race, no
  mile-and-yards distance.
* Other input notes: R1 #1 Hedge, R5 #7 North Lake Kate and R6 #3 Runhappy
  d'Oro have 3-4 starts in the live DB but at least 10 in the PP; R9 #12 Fully
  Blessed has a 28.5-length DB margin (last race, likely an eased horse behind).
* **Shadow card #11:** #1 differs in **R7** only: live #3 C Note Gia (63.4; #5
  55.9), shadow #5 Cincy's Player (62.0; #3 60.0).
* **Key-race STRONG, 26:** R1 #1; R2 #2; R3 #3; R4 #1, #2, #4, #7, #8; R5 #1,
  #2, #3, #5, #8, #9; R6 #2, #3, #9; R7 #6, #8, #9; R8 #3, #10; R9 #3, #5, #9,
  #12. (R3 #1's last race is not on file.)
* **Doug** (sent 10:42 AM CT, before post): R1 6-1-5-3, R2 5-4-7-2, R3 5-3-7-2,
  R4 2-5-1-6, R5 7-3-9-5, R6 5-1-4-7, R7 5-3-9-8, R8 5-10-6-2, R9 1-4-3-10.
* **Don** (received 10:42 AM CT, before post): R1 1-5-6-3, R2 2-4-3-5, R3
  5-3-7-1, R4 5-1-2-3, R5 9-7-3-5, R6 5-1-7-8, R7 3-5-6-8, R8 10-2-5-6, R9
  1-4-9-3. POD R8 #10 Moonie Pie (8-1). EP4 R2-R5 2,4 / 1,3,5,7 / 1,2,5 / 7,9
  (48 combos, $24). LP4 R6-R9 1,5 / 3,5 / 2,5,10 / 1,4,9 (36 combos, $18).
* **Consensus before scratches, 2:** R6 #5 Sand Street and R9 #1 Little Miss
  Jess (also a high-confidence #1). Rows go in `consensus_top1.csv` at scoring,
  after scratches.

## Load (2026-12-24)

* `load_chart.py`: `backup verified: racing_full.db.pre-ded1223res.bak`
  (integrity ok); `+9r 69e (purged 81 first) [replaced a pre-race card]`,
  `"errors": 0`; `loaded: DED 2026-12-23 9 races, 69 entries, 67 with a finish`.
  81 − 69 = the 12 scratches.
* **Scratches (chart), 12:** R2 #4 Robbiesstormangel (vet; **the model's #1**);
  R4 #5 Lassie Bee and #7 Takeittothehouse (vet); R7 #1 Way of Love and #6
  Cat's Custom (vet); R8 #11 Inawinner and #12 Lil Chilly (also-eligibles); R9
  #1 Little Miss Jess (vet; **everyone's #1 but Random's**), #5 Ruler's Princess
  (vet), #7 Into Everything (stewards), #11 Spooky Guitar and #12 Fully Blessed
  (also-eligibles). Doug's three (R2 #4, R4 #5, #7) are confirmed; the chart has
  nine more.
* **Two DNFs, both eased:** R1 #4 FJ's Flaco (64.7-1) and R7 #4 Louie Vee
  (25.2-1). Scored as starters off the board.
* **No DQs, no dead heats. Late jockey changes: none** (every chart rider
  matches `pp_entries_raw.pp_jockey`).
* Claims: R6 #1 Brahms Boy ($4,000, to Isai Gonzalez), R9 #4 Flora Bound
  ($5,000, to Cedric Carmouche Jr).
* Off times (CT): R1 1:16, R2 1:43, R3 2:13, R4 2:40, R5 3:10, R6 3:40, R7
  4:05, R8 4:34, R9 5:06.
* Post-scratch top picks that moved up: model R2 #4→**#5**, R9 #1→**#4**; Don
  R4 #5→**#1**, R9 #1→**#4**; Doug R9 #1→**#4**.
* `score_predictions.py`: 69 rows (4,229 total), 12 scratched, 2 DNF.
* Pick 4 (per $0.50): early (R2–R5) **2-8-3-7 $25.80**; late (R6–R9) **5-9-2-4
  $62.20**. Pick 5: R1–R5 $205.90, R5–R9 $192.75.

### Winners' win prices ($2)

| R | winner | odds | $2 win | top pick of |
|---|---|---|---|---|
| 1 | #3 First Class Harlow | 6.5 | 15.00 | nobody |
| 2 | #2 CF Spunie Style (key-race STRONG) | 0.6 (fav) | 3.20 | Don |
| 3 | #8 Perfect Tempo | 1.6 (fav) | 5.20 | Random |
| 4 | #3 Kara Flash | 1.7 (fav) | 5.40 | nobody |
| 5 | #7 North Lake Kate | 2.3 (fav) | 6.60 | Model, Doug |
| 6 | #5 Sand Street | 2.0 | 6.00 | Model, Don, Doug, Random |
| 7 | #9 Whiskey Chasin (key-race STRONG) | 4.8 | 11.60 | nobody |
| 8 | #2 Serious Rock | 2.1 | 6.20 | nobody |
| 9 | #4 Flora Bound | 0.9 (fav) | 3.80 | Model, Don, Doug |

Five favourites won (R2, R3, R4, R5, R9).

## Shadow forward test, card #11 (`shadow_forward_test.csv`)

| side | group | starters | ITM log loss | #1 W / ITM (of 7; R2 and R9 #1s scratched) |
|---|---|---|---|---|
| live | all | 69 | **0.6208** | 2 / 3 |
| shadow | all | 69 | 0.6218 | 2 / 4 |
| live | shippers | 1 | **1.2174** | |
| shadow | shippers | 1 | 1.3779 | |
| live | non-shippers | 68 | 0.6120 | |
| shadow | non-shippers | 68 | **0.6107** | |

**Running, 11 of 20 cards:** all (733 starters) **live 0.6172** vs shadow
0.6186; shippers (25) live 0.7056 vs **shadow 0.6992**; non-shippers (708)
**live 0.6141** vs shadow 0.6158. Nothing concluded before 20.

* **R7, the one race where the #1s differed:** live #3 C Note Gia 4th, shadow
  #5 Cincy's Player 3rd.
* **The real no-data shipper, R3 #1 Itty Bitty Kitty (RP): 2nd at 9.0-1**, place
  $7.80, show $4.20; "5 wide, willingly". The model had her 5th of 8 (29.6%).

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | box hits |
|---|---|---|---|---|---|---|
| 1 | 1-3-2-7 | 3-5-6-1 | 4th (1.0 fav) | 2 of 7 | 1/3 | – |
| 2 | 5-2-7-3 (#4 scr) | 2-1-7-6 | 5th (3.6) | 2 of 6 | 2/3 | – |
| 3 | 3-8-5-7 | 8-1-5-3 | 4th (2.7) | 2 of 8 | 2/3 | – |
| 4 | 2-1-3-6 (#5, #7 scr) | 3-1-2-8 | 3rd (2.0) | 3 of 6 | 3/3 | **trifecta** $13.65 |
| 5 | 7-9-5-3 | 7-8-9-1 | **1st** (2.3 fav) | 1 of 9 | 2/3 | – |
| 6 | 5-1-6-8 | 5-7-6-9 | **1st** (2.0) | 1 of 9 | 2/3 | – |
| 7 | 3-5-7-8 (#6, #1 scr) | 9-8-5-3 | 4th (1.4 fav) | 5 of 7 | 1/3 | – |
| 8 | 5-10-2-6 (#12, #11 scr) | 2-10-4-8 | 7th (6.0) | 3 of 10 | 2/3 | – |
| 9 | 4-2-3-6 (#1 + 4 scr) | 4-3-8-9 | **1st** (0.9 fav) | 1 of 7 | 2/3 | – |

**Card log loss 0.6208 per starter (base 0.6253), Brier 0.217**; sum P(ITM)
23.58 vs 27 ITM. The reranker's log loss was better in 5 of 9 races (R2, R3, R4,
R5, R7; R3 and R4 barely).

### Reranker (`reranker_changes.csv`; record only, the review is closed)

R8: base #1 #10 Moonie Pie **2nd** (1.0 fav), reranked #1 #5 Jojo Bean **7th**
(6.0). Race log loss 5.522 → 5.619 (worse).

## Post-test high-confidence log, for the record only

| post # | R | horse | P(ITM) | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 45 | 1 | #1 Hedge | 75.7 | 1.0 (fav) | 4th | – | – |
| 46 | 3 | #3 Iron Cutter | 66.7 | 2.7 | 4th | – | – |
| 47 | 4 | #2 D'busker | 65.6 | 2.0 | 3rd | – | – |
| 48 | 7 | #3 C Note Gia | 63.4 | 1.4 (fav) | 4th | – | – |

* **The scratch rule (roadmap, 2026-11-06), used twice:** R2 #4 (61.3)
  scratched → the next horse #5 Quikonthetrigger is 54.8, not over 60: **R2 does
  not count.** R9 #1 (61.0) scratched → the next horse #4 Flora Bound is 42.0:
  **R9 does not count** (she won). So the card gives four races, not six, and
  they take #45–48; the next qualifier is #49.
* **0 for 4 on win and place.** None was over 4-1.
* **Post-test #1–48: 14 W, 30 ITM (32.49 expected); $2 place return −28.2%
  ($68.90 on $96); $2 win −29.5% ($67.70 on $96).** Over 4-1: 7 races, 1 W
  (unchanged). Not evidence of anything (Test 1 failed 11/29).

## Consensus (`consensus_top1.csv`): 2 for 2

* **R6 #5 Sand Street: WON at 2.0-1**, $6.00 / $3.40 / $2.80.
* **R9 #4 Flora Bound: WON at 0.9-1 (fav)**, $3.80 / $2.20 / $2.10. The
  logged consensus #1 Little Miss Jess was scratched, and all three had #4 next,
  so R9 stayed consensus with a new horse.
* **No race became consensus after scratches.** R1: model and Don #1, Doug #6.
  R2: model and Doug #5, Don #2. R3: Don and Doug #5, model #3. R4: model and
  Doug #2, Don #1. R5: model and Doug #7, Don #9. R7: model and Don #3, Doug #5.
  R8: model and Doug #5, Don #10.
* File now **55 graded, 22 W, 41 ITM** ($2 win −12.1%).

## Doug short-price test (paper)

One race: **R9 #4 Flora Bound (0.9 fav): WON**, $3.80. R4 #2 D'busker (3rd) and
R6 #5 Sand Street (won) both went off at exactly 2.0, not under 2-1, so they do
not count.

**Running: 26 of 100, 10 W (38.5%), implied 41.9%, actual − implied −3.4% (90%:
−17.8% to +12.1%), $2 win ROI −27.1%.** Pass mark not met so far (running, not a
verdict).

**Model #1s over 5-1 (information only):** R8 #5 Jojo Bean (6.0) 7th. Total 12
races, 0 W.

## Benchmarks (post-scratch; a scratched #1 promotes the next pick)

| R | Model #1 | fin | Don #1 | fin | Doug #1 | fin | Random #1 | fin |
|---|---|---|---|---|---|---|---|---|
| 1 | #1 | 4th | #1 | 4th | #6 | 3rd | #6 | 3rd |
| 2 | #5 (#4 scr) | 5th | #2 | **1st** | #5 | 5th | #3 | 6th |
| 3 | #3 | 4th | #5 | 3rd | #5 | 3rd | #8 | **1st** |
| 4 | #2 | 3rd | #1 (#5 scr) | 2nd | #2 | 3rd | #1 | 2nd |
| 5 | #7 | **1st** | #9 | 3rd | #7 | **1st** | #5 | 5th |
| 6 | #5 | **1st** | #5 | **1st** | #5 | **1st** | #5 | **1st** |
| 7 | #3 | 4th | #3 | 4th | #5 | 3rd | #3 | 4th |
| 8 | #5 | 7th | #10 | 2nd | #5 | 7th | #6 | 6th |
| 9 | #4 (#1 scr) | **1st** | #4 (#1 scr) | **1st** | #4 (#1 scr) | **1st** | #10 | 6th |

| | #1 wins | #1 ITM | $2 win on #1 | top-3 overlap | exacta / tri / super box hits |
|---|---|---|---|---|---|
| Model | 3 | 4 | $16.40 (−8.9%) | 17/27 | 0 / 1 ($13.65) / 0 |
| Don | 3 | **7** | $13.00 (−27.8%) | 17/27 | 1 ($8.20) / 1 ($13.65) / 1 ($46.33) |
| Doug | 3 | **7** | $16.40 (−8.9%) | 15/27 | 1 ($3.60) / 0 / 2 ($46.33, $5.80) |
| Random (control) | 2 | 4 | $11.20 (−37.8%) | 15/27 | 1 ($23.50) / 1 ($13.65) / 1 ($6.05) |

Winners' prices on the #1s: Model and Doug R5 $6.60, R6 $6.00, R9 $3.80; Don R2
$3.20, R6 $6.00, R9 $3.80; Random R3 $5.20, R6 $6.00.

**The model's top-2 multi-race lines had a good card (replay):** early Pick 5
$205.90 on $32 for the card's two Pick 5s, early Pick 4 $25.80 on $16, and four
of seven Pick 3s ($61.20 on $28). Paper only.

### Meet to date ($2 win on #1, `ticket_replay.csv` re-run 12/24)

34 rows added (model 12, Don 11, Doug 11); all 1,292 earlier rows unchanged.

| span | source | races | #1 W | $2 win ROI |
|---|---|---|---|---|
| after the 12/01 release | Model | 112 | 26 | −41.7% |
| | Don | 120 | 42 | **+1.3%** |
| | Doug | 112 | 33 | **+9.3%** |
| Meet (model 41 cards) | Model | 352 | 97 | −24.6% |
| | Don | 351 | 118 | −4.2% |
| | Doug | 294 | 86 | −8.3% |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #10 Moonie Pie (8-1) | – | lost: 2nd at 1.0-1 (fav), place $2.80 |
| EP4 R2–R5 | 2,4 / 1,3,5,7 / 1,2,5 / 7,9 (48) | $24 | **missed by one leg:** 2-8-3-7 (R3) |
| LP4 R6–R9 | 1,5 / 3,5 / 2,5,10 / 1,4,9 (36) | $18 | **missed by one leg:** 5-9-2-4 (R7) |

* **EP4:** R2 #4 runs as the favourite #2 (won; already on the ticket, so a
  double). R4 #5 runs as the favourite #3 Kara Flash, who won and was not on the
  ticket, so the substitution won that leg. R3 #8 Perfect Tempo (1.6 fav) beat
  him. With #8, two combos would have paid $51.60.
* **LP4:** R9 #1 runs as the favourite #4 (won; already on the ticket, a double).
  R7 #9 Whiskey Chasin (4.8) beat him. With #9, two combos would have paid
  $124.40.
* Don 12/23: $42 on Pick 4s, $0 back; POD 0 of 1.

### Doug's bets and bankroll

| R | bet | cost | result |
|---|---|---|---|
| 2 | $0.10 super part-wheel 2,5/2,5/1,3,7/1-3,5-7 (18), 1:29 PM (off 1:43) | $1.80 | lost (2-1-7-6; #5 5th) |
| 2 | $0.50 trifecta 5/2/1-3,5-7 (4), 1:30 PM | $0 | CANCELLED, no charge |
| 2 | $0.50 trifecta 2/5/1-3,5-7 (4), 1:31 PM (off 1:43) | $2.00 | lost (2-1-7) |

* DED: $3.80 wagered, $0 back. Meets the $2 minimum for the 12/23 refund.
* Bankroll: $6.73 (10:44 AM 12/23, reconciled) − 3.80 = $2.93; 12/23 refund
  received (+3.85) → **$6.78 = TwinSpires at 2:30 PM 12/24: RECONCILED. Nothing
  pending.**

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

None: no stale last race, jockey and trainer history for all nine, PP days off =
DB days on every one. Notes: R1 #1 Hedge and R5 #7 North Lake Kate have only 4
starts in the DB against at least 10 in the PP (Hedge 4th as the favourite;
North Lake Kate won).

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-23`)

12/23: data tracks 0; no-data tracks 1, the real shipper R3 #1 Itty Bitty Kitty
(RP 12/02, **2nd** at 9.0). The `cards:` line includes 12-23.

| group (11/04–12/23) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 33 | 11 | 10.0 | 3 | 3.3 |
| no-data tracks | 102 | **42** | **32.9** | 9 | 10.6 |
| both | 135 | 53 | 42.9 | 12 | 13.8 |
| all other starters | 1,889 | 718 | 668.8 | 245 | 223.7 |

## Key-race STRONG horses (12/23 report)

| R | horse | model rank (runners) | finished | odds |
|---|---|---|---|---|
| 1 | #1 Hedge | 1st of 7 | 4th | 1.0 |
| 2 | #2 CF Spunie Style | 2nd of 6 | **1st** ($3.20) | 0.6 |
| 3 | #3 Iron Cutter | 1st of 8 | 4th | 2.7 |
| 4 | #1 Marina's Gold | 2nd of 6 | **2nd** | 3.4 |
| 4 | #2 D'busker | 1st | **3rd** | 2.0 |
| 4 | #4 World of Hurt | 6th | 5th | 26.5 |
| 4 | #8 Molto Vino | 5th | 4th | 4.3 |
| 5 | #1 A Bit of Sass | 7th of 9 | 4th | 28.2 |
| 5 | #2 Meaner Than Mean | 5th | 9th | 56.9 |
| 5 | #3 Awesugarsugar | 4th | 6th | 3.0 |
| 5 | #5 Global Dawn | 3rd | 5th | 6.7 |
| 5 | #8 Hello Flash | 8th | **2nd** | 6.3 |
| 5 | #9 Lady Ella | 2nd | **3rd** | 2.4 |
| 6 | #2 Maximus Freedom | 5th of 9 | 7th | 52.6 |
| 6 | #3 Runhappy d'Oro | 9th | 5th | 17.7 |
| 6 | #9 Trabr's Creed | 8th | 4th | 134.0 |
| 7 | #8 Woodall Pass | 4th of 7 | **2nd** | 1.8 |
| 7 | #9 Whiskey Chasin | 5th | **1st** ($11.60) | 4.8 |
| 8 | #3 Becky'sgottahaveit | 10th of 10 | 5th | 94.9 |
| 8 | #10 Moonie Pie | 2nd | **2nd** | 1.0 |
| 9 | #3 Run the Street | 3rd of 7 | **2nd** | 2.7 |
| 9 | #9 Saucy Diem | 5th | 4th | 10.1 |

22 starters: **2 winners, 9 in the money.** Scratched: R4 #7, R7 #6, R9 #5, #12.

## Watch list

R7 #5 **Cincy's Player**: 3rd at 4.2. R8 #8 **Della Do** (T Ward): 4th at 15.9,
caught late for 3rd. R4 #5 Lassie Bee and R8 #11 Inawinner (T Ward): scratched.
Meet tally: Ward 68 starts, 8 W, 25 ITM vs 21.14 (+3.86); the others are
unchanged.

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/23)

Re-run 12/24 **on its own** (`PYTHONHASHSEED=0`), 42 cards, after the
missing-last-race tally had finished.

| source | races | win | place | show | top-2 exacta box | top-1 Pick 3 | top-2 Pick 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model | 348 | 28%, −26% | 47%, −16% | 62%, −11% | 11%, −41% | 3%, −48% | 4 of 80, −65% |
| Doug | 294 | 29%, −8% | 45%, −24% | 57%, −18% | 15%, −17% | 2%, −56% | 4 of 68, −78% |
| Don | 350 | 33%, −5% | 52%, −13% | 64%, −9% | 19%, **+1%** | 4%, **+6%** | 9 of 81, −2% |
| Random (10 cards) | 86 | 14%, −52% | 33%, −30% | 45%, −24% | 5%, −63% | 0 of 66 | 0 of 20 |

12/23 changes: model +3 W, a trifecta box, four top-2 Pick 3s, the early top-2
Pick 4 and the early top-2 Pick 5 ($205.90; that line −63%, from −78%); Doug +3
W, two superfecta boxes, an exacta box and a top-2 Pick 3; Don +3 W, one box of
each kind and a top-2 Pick 3; Random +2 W and one box of each kind. Only three
of Don's lines are above break-even (exacta box +1%, top-1 Pick 3 +6%, top-2 Pick
5 +1%), all lower than on 12/22. Small samples; no edge claimed.

## Schedule

* Next card **12/28**. January dates were not posted as of 12/21; no 1/06 restart
  until Doug confirms.
