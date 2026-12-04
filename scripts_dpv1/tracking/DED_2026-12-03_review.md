# DED 2026-12-03 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. **First pre-race card on the fixed PP speed reader** (after the
2026-12-01 release; 12/02 was built after post). One logged run, the record:
`generated_at = 2026-12-03T10:00:09`, pre-race, bridged (`ded1203y.pdf`),
67 rows, committed in 22b855c (`picks/DED_2026-12-03_20261203-1000.*`).
Built by Doug before the 12/02 chart was loaded (charts not yet on disk), so
jockey and trainer stats were one card behind (12/02's mounts counted as
starts with no result). Model on HOLD (HOLD_STATUS unchanged): no real-money
bets on model signals.

Scored 2026-12-04 from the chart Doug downloaded that morning. Read-only on
the live model. **Track sloppy (sealed) all night**, cloudy 72–76°.

## Side-by-side (part C)

* **12/03 build: not run**, and it can't be checked now (the 12/04 full build
  replaced it).
* **12/04 build (Doug, 10:17): run 12/04 before the chart loads**, per the
  runbook: `0 differing cells, 0 type diffs, ids only main/side 0/0, hash
  equal True`; `picks: 84 rows, 0 diffs`; **result: clean; streak 1 of 14**
  (the streak restarted at 0 with the 12/01 release).
* The 12/04 picks (built 10:17, before these charts were loaded) stand; the
  card was not rebuilt.

## Pre-race

* **Model:** logged 10:00 CST. Reranker #1 changes in R1, R6 and R8 (R8's base
  #1 scratched, so R1 and R6 qualify). Three high-confidence #1s (P(ITM) >
  0.60): **R3 #2, R5 #5, R7 #2 = post-test #6–8**.
* **Don:** picks, POD (R4 #7 Beamer, 7-2), EP4 and LP4 (given by Doug at
  scoring).
* **Doug:** R1–R3 sent **3:34 PM CT**, R4–R8 **3:40 PM CT**. The chart's first
  off time is R1 at **4:44 PM**, so **all 8 races are valid**; none is "Doug:
  not before post".
* **Scratches (from the chart), 8:** R2 #4 Queen in the Deck (vet); R3 #5
  Gaming Girl (vet), #11 Charming Gail and #12 Fast Money Diva (also-eligibles);
  R4 #2 D'busker and #5 Yuma's Shadow (vet); R8 #2 RT's Cajun Star (the
  model's BASE #1, reranked 2nd) and #7 Frisee (both gate).
* **Late jockey change, 1:** R1 #7 Rescue Squad, PP Chris R. Rosier → rode
  Jansen Melancon (model 4th of 9; 2nd at 1.6-1). Every other chart rider
  matched `pp_entries_raw.pp_jockey`. Logged in `late_jockey_changes.csv`.

## Load (2026-12-04)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED120326USA.pdf`:
  `backup verified: racing_full.db.pre-ded1203res.bak`;
  `+8r 59e (purged 67 first) [replaced a pre-race card]`, `"errors": 0`;
  `loaded: DED 2026-12-03 8 races, 59 entries, 59 with a finish; replaced a
  pre-race card of 67 entries`. 67 − 59 = the 8 scratches.
* No DQs, DNFs, dead heats or non-betting starters.
* `score_predictions.py --track DED --date 2026-12-03`: 8 races, 59 rows
  scored (3,418 total), 8 scratched. Top pick ITM 6 of 8, WIN 0 of 8.
* Pick payouts (per $0.50):

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 2-5/7/11/12-1-2 | 631.95 |
  | Pick 5 (early) | R1–R5 | 5-2-5/7/11/12-1-2 | 7,176.30 |
  | Pick 4 (late) | R5–R8 | 2-7-3-1 | 1,150.45 |
  | Pick 5 (late) | R4–R8 | 1-2-7-3-1 (4 of 5 consolation) | 221.90 |

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | exacta box | trifecta box | super box | superfecta |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-5-4-7 | 5-7-2-6 | 4th (10.5) | 2 of 9 (6.2-1) | 1/3 | miss | miss | miss | 27.63 |
| 2 | 8-5-1-3 | 2-1-6-3 | 6th (3.3) | 6 of 7 (4.5-1) | 1/3 | miss | miss | miss | 79.78 |
| 3 | 2-1-3-7 | 7-2-3-4 | **2nd** (2.0) | 4 of 9 (1.9 fav) | 2/3 | miss | miss | miss | 14.24 |
| 4 | 7-1-3-4 | 1-7-6-3 | **2nd** (0.5 fav) | 2 of 6 (3.0-1) | 2/3 | **7-1 hit** $6.10 | miss | miss | 10.70 |
| 5 | 5-7-3-1 | 2-6-5-1 | **3rd** (4.7) | **7 of 7** (6.6-1) | 1/3 | miss | miss | miss | 151.47 |
| 6 | 6-7-5-4 | 7-6-9-3 | **2nd** (6.9) | 2 of 9 (7.2-1) | 2/3 | **6-7 hit** $31.90 | miss | miss | 87.72 |
| 7 | 2-3-4-5 | 3-2-4-5 | **2nd** (2.3) | 2 of 6 | 3/3 | **2-3 hit** $13.00 | **hit** $24.90 | **hit** $12.58 | 12.58 |
| 8 | 3-8-1-4 | 1-3-8-5 | **2nd** (1.0 fav) | 3 of 6 (2.5-1) | 3/3 | miss | **hit** $2.85 | miss | 12.20 |

**Model:** the #1 won **0** and was ITM in 6 of 8 (five 2nds). $2 win on the
#1: **$0 on $16**. Top-3 overlap 15 of 24. Exacta boxes R4, R6, R7
($51.00); trifecta boxes R7, R8; superfecta box R7.
**Card log loss 0.5959 per starter (base 0.6154), Brier 0.206**; 59 starters,
sum P(ITM) 21.53 vs 24 ITM.

* **R5:** the winner #2 Gone Elvis (6.6-1) was the model's last of 7, and #6
  Pea Eye (26.1-1) was 2nd: $107.70 exacta, $151.47 superfecta.
* **R2:** #8 Same Play (3.3-1) "never close", 6th.
* Sloppy track all night; no adjustment in the model for it.

### Reranker

Two qualifying #1 changes tonight (`reranker_changes.csv`); R8's change does not
qualify (base #1 #2 scratched, so both #1s among the runners are #3).

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 1 | #4 (12.9-1) | 5th | #6 Fulton (10.5-1) | 4th | 5.207 → 5.139 (better) |
| 6 | #5 (2.4-1) | 6th | #6 Daryl's Bolt (6.9-1) | **2nd** | 5.263 → 4.779 (better) |

**Reranker review rule: 29 of 40** (was 27). These are races 28 and 29, the
first on the fixed speed reader.

| part | races | reranked #1 W / ITM | base #1 W / ITM | summed P(ITM) LL base → reranked |
|---|---|---|---|---|
| 1–27 (old reader, 11/05–11/28) | 27 | 6 / 17 | 8 / 13 | 137.37 → 136.44 |
| 28–29 (fixed reader, 12/03) | 2 | 0 / 1 | 0 / 0 | 10.47 → 9.92 |
| **pooled** | **29** | **6 / 18** | **8 / 13** | **147.84 → 146.36** |

In the money: reranked only 11, base only 6, both 7, neither 5. "Clearly
behind" needs the reranked #1 at least 6 ITM behind at 40; it is 5 ahead,
and its log loss is lower. Over the whole card the reranker improved log loss
in six races (R1, R2, R3, R6, R7, R8).

## Post-test high-confidence log, for the record only (`high_conf_post_test.csv`)

Not part of Test 1 (which ended 11/28, failed) and not evidence of anything.

| post # | R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|---|
| 6 | 3 | #2 Ericka's Ocean | 69.1 | 7/2 | 2.0 | **2nd** | – | 3.60 |
| 7 | 5 | #5 Big Country Boy | 60.6 | 6/1 | **4.7** | **3rd** | – | – |
| 8 | 7 | #2 Forty Three Cents | 74.0 | 7/2 | 2.3 | **2nd** | – | 3.80 |

Tonight: 0 W, 3 ITM (2.04 expected); $2 place **$7.40 on $6**. Post-test #1–8:
3 W, 6 ITM (5.41 expected), $2 place $17.60 on $16, $2 win $19.20 on $16.

## Consensus (`consensus_top1.csv`)

**R4 #7 Beamer: CONFIRMED.** Everyone had #7 as #1 before scratches; after #2
D'busker and #5 Yuma's Shadow scratched (vet) it is still the three-way #1
(model 7-1-3-4, Don 7-1-6, Doug 7-1-8). **2nd at 0.5-1 (fav)**, $2.10 place
/ $2.10 show, "wide bid, outfinished"; #1 Knocked Out (3.0-1, everyone's #2)
won. Also Don's POD. No other three-way #1 (R7 and R8: model and Don agreed,
Doug did not). No Doug bet in R4. File now **36 graded, 12 W, 25 ITM**.

## Benchmarks: model, Don and Doug (post-scratch)

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2-7-5-6 | **3rd** | 3/3 | 5-2-7-3 | **1st** | 3/3 | 6-5-4-7 | 4th | 1/3 |
| 2 | 5-1-2-8 | 5th | 2/3 | 5-6-3-8 | 5th | 1/3 | 8-5-1-3 | 6th | 1/3 |
| 3 | 3-2-7-1 | **3rd** | 3/3 | 2-3-10-1 | **2nd** | 2/3 | 2-1-3-7 | **2nd** | 2/3 |
| 4 | 7-1-6 | **2nd** | 3/3 | 7-1-8 | **2nd** | 2/3 | 7-1-3-4 | **2nd** | 2/3 |
| 5 | 7-4-3-5 | 7th | 0/3 | 3-7-1-4 | 5th | 0/3 | 5-7-3-1 | **3rd** | 1/3 |
| 6 | 5-9-6-4 | 6th | 2/3 | 9-5-1-4 | **3rd** | 1/3 | 6-7-5-4 | **2nd** | 2/3 |
| 7 | 2-4-3-5 | **2nd** | 3/3 | 3-2-4-5 | **1st** | 3/3 | 2-3-4-5 | **2nd** | 3/3 |
| 8 | 3-8-1 | **2nd** | 3/3 | 8-3-1 | **3rd** | 3/3 | 3-8-1-4 | **2nd** | 3/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | exacta box | trifecta box | super box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 8 | 0 | **6** | 15/24 | **3** ($51.00) | 2 ($27.75) | 1 ($12.58) | $0.00 (−100%) |
| Don | 8 | 0 | 5 | **19/24** | 1 ($6.10) | **5** ($80.50) | **2** ($40.21) | $0.00 (−100%) |
| Doug | 8 | **2** (R1, R7) | **6** | 15/24 | 2 ($19.10) | 3 ($56.50) | 1 ($12.58) | **$21.00 (+31.2%)** |

### Meet to date ($2 win on #1 from `ticket_replay.csv`, re-run 12/04)

The replay added 45 rows (model 12 for 12/03 only, Don 11 + 11, Doug 11); all
873 earlier rows unchanged. The model's 12/02 card is left out (built after
post).

| span | source | races | #1 W | #1 ITM | $2 win ROI |
|---|---|---|---|---|---|
| **after the 12/01 release** | Model | 8 (12/03) | 0 | 6 | −100.0% |
| | Don | 16 (12/02–12/03) | 2 | 10 | −63.1% |
| | Doug | 8 (12/03) | 2 | 6 | +31.2% |
| **Meet** (30 cards) | Model | 248 | 71 | 165 (67%) | −19.3% ($400.40 on $496) |
| | Don | 247 | 78 | 153 (62%) | −10.6% ($441.40 on $494) |
| | Doug | 190 | 55 | 112 (59%) | −17.0% ($315.40 on $380) |

### Don's bets (`don_bets.csv`), pick scratch rule

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R4 #7 Beamer (7-2) | – | lost, 2nd at 0.5-1 |
| EP4 R2–R5 | 1,2,5 / 2,3,7 / 1,7 / 3,4,7 | $27 | lost in R5 (#2 Gone Elvis, 6.6-1); R2, R3, R4 legs right. Paid $631.95 |
| LP4 R5–R8 | 3,4,7 / 5,6,9 / 2,3,4 / 2,3 | $27 | lost in R5, R6 (#7 Uxmal, 7.2-1) and R8 (#1 Jetties); R8 #2 scratched → fav #3 (2nd). Paid $1,150.45 |

$54 on the two Pick 4s, $0 back. **Don's two days: $117 on Pick 4s, $265.70
back** (the 12/02 EP4).

### Doug's bets and bankroll

| R | bet | cost | result |
|---|---|---|---|
| 3 | $2 win #3 | $2.00 | lost (3rd) |
| 5 | $0.10 super 7 / 3 / 1-7 / 1-7 (20) | $2.00 | lost (2-6-5-1) |
| 6 | $1 show #8 | $1.00 | lost (8th) |
| 6 | $0.10 super 9/5/1/4 | $0.10 | lost |
| 6 | $0.50 trifecta 9 / 5 / 1,4 | $1.00 | lost |
| 6 | $1 exacta box 5,9 | $2.00 | lost (7-6) |
| 7 | $0.10 super box 2,3,4,5 (24) | $2.40 | **WON $12.58** (chart $12.58) |

$10.50 wagered on DED (qualifies for the PP rebate), $12.58 back.

Bankroll (`bankroll.csv`):
* 11/29 $42.19 → 12/03 PP −3.85 → R3/R5/R6 bets −8.10 = **$30.24 = TwinSpires
  at 7:07 PM** (matches).
* R7 −2.40 + 12.58; 12/03 refund +3.85 (overnight); 12/04 PP −3.85:
  **calculated $40.42**.
* **TwinSpires actual $40.37** (Doug, 12/04 after the PP file): **OPEN
  difference −$0.05**, not adjusted. Doug sends the history lines.
* The 12/02 PP file was never charged (noted). 12/04 rebate pending.

## Data issues on the model's top picks (`top_pick_data_issues.csv`)

One: **R6 #6 Daryl's Bolt** (reranked #1), stale last race: PP days off 40,
DB last race FG 2/28 (278 days); his last start was EUR 10/24, a no-data track. 2nd at
6.9-1. The other seven #1s had PP days off = DB days (13–47) and jockey and
trainer history.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-12-03`)

Run after scoring finished; its `cards:` line includes 12-02 (on the 09:27
run) and 12-03.

| card | R | horse | last race | why | group | model P(ITM) | odds | fin |
|---|---|---|---|---|---|---|---|---|
| 12/02 | 1 | #2 Golden Beauty | ARP 8/15 | no data for track | no-data | 0.318 | 11.3 | **2** |
| 12/02 | 4 | #4 Spun Up | KEE 10/18 | no data for track | no-data | 0.257 | 9.8 | **1** |
| 12/02 | 6 | #5 Aunt Alex | ARP 8/16 | no data for track | no-data | 0.204 | 34.8 | 5 |
| 12/02 | 7 | #4 My Hintof Platinum | **FG 11/20** | chart not loaded | data | 0.497 | 7.7 | 5 |
| 12/02 | 8 | #9 Highly Flammable | **FG 11/19** | chart not loaded | data | 0.288 | 1.3 | 5 |
| 12/03 | 1 | #2 My Leo | **FG 11/20** | chart not loaded | data | 0.322 | 1.5 | **3** |
| 12/03 | 2 | #7 Title Contender | EUR 11/01 | no data for track | no-data | 0.166 | 44.5 | 7 |
| 12/03 | 6 | #6 Daryl's Bolt | EUR 10/24 | no data for track | no-data | 0.457 | 6.9 | **2** |
| 12/03 | 6 | #7 Uxmal | EUR 10/31 | no data for track | no-data | 0.438 | 7.2 | **1** |

* **New data-track gap: FG 11/19 and 11/20 charts are not in the DB**
  (Fair Grounds is a data track). Three DED starters came from them; none
  won. Not fixed here (no loads beyond the two DED charts tonight).
* 12/03: no-data 3 starters, ITM 2 vs 1.1 expected, W 1 vs 0.4 (Uxmal won,
  the model's 2nd); data 1, ITM 1 vs 0.3.

| group (11/04–12/03) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 24 | 8 | 7.6 | 1 | 2.5 |
| no-data tracks | 75 | **31** | **24.1** | 7 | 7.8 |
| both | 99 | 39 | 31.7 | 8 | 10.3 |
| all other starters | 1,114 | 420 | 391.7 | 145 | 131.0 |

The no-data group is still above its P(ITM) (31 vs 24.1; the gap widened from
+4.7 to +6.9 over the two cards).

## Watch list

| R | horse | watch | model rank (logged) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 2 | #2 Chad's Flashy Ways | T Ronnie P. Ward | 7 | 25.0 | **1st** | 4.5 |
| 7 | #3 Della Do | T Ronnie P. Ward | 2 | 62.1 | **1st** | 2.3 |

Meet tally after 12/03 (`watch_people_tally.csv`, record runs; 12/02 on its
09:27 run): T Ronnie P. Ward 53 starts (+4 over 12/02–12/03), 6 W, 20 ITM vs
17.23 summed P(ITM) (+2.77); T W.B. Calhoun 22 (+1), 6 W, 12 ITM vs 7.80
(+4.20); J Devin H. Magnon and T Rylee Magnon no starters.

## Bet-type hits (`DED_bet_type_hits.md`, re-run through 12/03)

Re-run 12/04 with the 12/02 and 12/03 charts (30 cards; the model's 12/02 card
excluded as built after post; summary updated by hand).
* Model: show still its best line (67%, −4%); win −22%; top-2 exacta 12%
  (−42%). Head to head on 189 races: show 130 vs Doug 111, Don 118.
* Don: top-2 exacta box still **+8%** (48 of 246); top-2 Pick 4 now −7% (5 of
  57; no new top-two hit).
* Doug: win −17%, top-2 exacta −5% (31 of 189).
* No line is evidence of an edge.

## Things that look off

1. **The 12/02 card has a second run (09:45) built with the 12/03 PP file.**
   It is in `predictions.jsonl` and `scored_predictions.jsonl`; any script
   that takes "the latest run" would score it. Four tracking scripts now pin
   12/02 (see the 12/02 review). `score_predictions.py` and `model_health`
   were not changed (pipeline).
2. **No side-by-side runs for 12/02 or 12/03**; only 12/04 was checkable
   (clean, streak 1).
3. **Model 0 for 8 on wins** (five 2nds), on a sloppy track.

## Queued (not started)

* Reranker review: 29 of 40.
* Bankroll −$0.05 open (Doug's history lines).
* Score 12/04 when the chart lands.
