# DED 2026-11-25 — card review

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y). Twentieth
card on 1.3.2, **thirteenth with name matching ON**. One logged run, the
record: `generated_at = 2026-11-25T11:37:33`, pre-race, bridged, 67 rows
(full fields). **Doug ran runbook B himself** (11:17–11:37 CST); verified
2026-11-27 and committed in `2705bad` (`picks/DED_2026-11-25_20261125-1137.*`).
Side-by-side, run 11/27 before any chart load: clean, **streak 8 of 14**.

Scored 2026-11-27, after the 11/24 chart. Read-only on the live model.

## Build check (Doug's run, verified 11/27)

Same checks as for 11/14:
* **Order of the B steps, from their timestamps (CST):** `pre_race_backup`
  11:17:53 (`racing_full.db.ded1125-run.bak`, sha256 in the `.json`,
  integrity ok, 0 card rows in the backup) → PP load 11:27:35 (name-match
  log; pdfplumber; 67 entries, `pending_prediction_card`) → watch check
  11:28:43 → features 11:32:43 (build log, full mode, 167.8 s) →
  `card_picks` 11:37:33 (picks + snapshot).
* **Frozen pars:** `pars-v1-20261108`, 0 timed cells not in it. The stored
  speed figures equal a frozen-par recompute: 326,960 rows, 0 differing
  (`speed_figure`, `par_time_sec`, `horse_time_sec`, `par_cell_used`).
* **Rows:** features 326,960 = 326,893 (11/24 build) + 67. Every card entry
  has a features row and a speed row.
* **Snapshot:** `DED_2026-11-25_20261125-113733.json.gz` (format 1, 8 races).
* **Header:** `DPv1 dpv1.3.2-5track-stretch`, `name matching: ON` (alias 0,
  new-person 0), PP reader pdfplumber, no WARNING.
* **The 11/24 chart was not loaded before this build** (Doug built at 11:17
  on 11/25; the chart came 11/27). The backup's `.json` says so
  (`previous_card ... results_loaded: false`).
  * **No 11/25 horse ran on 11/24**, so no horse's own record was missing.
  * The people features were one card short: 61 of 67 starters had a jockey,
    and 29 a trainer, who had 11/24 mounts or starters.
  * **Measured 11/27** (read-only): the 11/25 build's feature rows (in
    `pre-ded1125res.bak`) against the 11/27 full build, which had the 11/24
    chart. The 11/24 results changed the **jockey stats for 23 of the 61
    starters** and the **trainer stats for 3**. The 11/24 card had been in
    the DB as a pre-race card with no finishes, so its mounts counted as
    starts with no wins.
    * Jockey win rates rose: 30-day shrunk rate +0.014 on average (max
      +0.029, against a mean of 0.117); 90-day +0.009; 365-day, track,
      surface and distance +0.004 to +0.005. `days_since_jockey_last_win`
      fell by 4.1 days on average on 15 starters.
    * By rider: Roman, Harry Hernandez and Fusilier 4 starters each, Julio
      Ramirez Jr. and Jose Rodriguez 3, Spann and Fernando Del Cid 2, Rosier
      1. Most won on 11/24 (Harry Hernandez won three).
    * Trainers: 30-day rate +0.022 on 3 starters.
    * The race-level columns (odds, weights, field size, race type, pace in
      the race) also differ, but only because the chart replaced the PP card.
      That is not the 11/24 effect.
    * Not re-scored. The changes are small and all one way (11/24 winners'
      riders were slightly underrated). Harry Hernandez's mounts (R1 #3,
      R4 #1, R6 #1, R7 #4) were on the low side, and he won three of four.

## Pre-race

* **Model:** logged 11:37 CST (Doug's run). **Reranker #1 changes in R2 and
  R4**; high-confidence qualifiers **R1 #3, R5 #5, R6 #5, R7 #4** (Test 1
  #30–33). A hand run writes neither file, so both were logged 11/27 from the
  picks file, before the chart load.
* **Don:** picks, POD (R8 #1 Phila Street), EP4 and LP4, received 11:39 AM,
  before the 1:30 PM post.
* **Doug:** picks sent 11:48 AM, before post: **all 8 races valid** (the same
  as the `DED 11.25.26` sheet in `DED_Picks.xlsx`).
* **Consensus (pre-race): R3 #6 Alajuela.** No R3 scratches.
  * **Post-scratch: R2 #6 Shirley Our Joy too.** Doug's #1 #3 Wewela was a
    vet scratch, so his post-scratch #1 is #6, the same as the model's and
    Don's. Added at scoring under the written rule (11/05), the same case as
    11/06 R2. **Doug confirmed 11/27: it counts.**
* **Scratches (from the chart), 6:**
  * R2 #3 Wewela and #7 She'salonelysailor (vet). Wewela was Doug's #1, Don's
    2nd and the model's 3rd.
  * R4 #6 Safarinfas (vet): Don's and Doug's 4th.
  * R6 #4 Ballinonabudjet (vet): Doug's 3rd, Don's 4th.
  * R8 #11 Big Duck and #12 Analitico (also-eligibles). Big Duck was Don's
    4th.
* **Late jockey changes: none.** Every chart rider matches
  `pp_entries_raw.pp_jockey`. Harry Hernandez rode four of his five PP mounts
  (R2 #7 scratched) and **won three** (R4 Go Get Trae, R6 Pacificislandtime,
  R7 Bet Towinit); R1 #3 Madoria 3rd.

## Load (2026-11-27)

* `load_chart.py` on `Delta Downs/ded-results-2026/DED112526USA.pdf`:
  * `backup verified: racing_full.db.pre-ded1125res.bak`.
  * `+8r 61e (purged 67 first) [replaced a pre-race card]`, `"errors": 0`.
  * `loaded: DED 2026-11-25 8 races, 61 entries, 61 with a finish; replaced a
    pre-race card of 67 entries`. 67 − 61 = the 6 scratches.
* No DNFs, DQs, dead heats or non-betting starters.
* Pick payouts (per $0.50):

  | pool | legs | winning | paid |
  |---|---|---|---|
  | Pick 4 (early) | R2–R5 | 3/6/7-6-1-5 | 18.20 |
  | Pick 5 (early) | R1–R5 | 6-3/6/7-6-1-5 | 62.35 |
  | Pick 4 (late) | R5–R8 | 5-1/4-4-5 | 117.90 |
  | Pick 5 (late) | R4–R8 | 1-5-1/4-4-5 | 310.30 |

  `3/6/7`: R2's two scratched horses with the post-time favourite #6, who
  won. `1/4`: R6's scratched #4 with the favourite #1, who won.
* `score_predictions.py --track DED --date 2026-11-25`: 8 races, 61 rows
  scored (3,110 total), 6 scratched. Top pick ITM 7 of 8, WIN 4 of 8, show
  ROI +18.1%.

## Per race (re-ranked among horses that ran)

| R | model top 4 | actual 1-2-3-4 | model #1 fin | winner's model rank | top-3 overlap | top-3 wheel | super box | exacta box | $0.10 super |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 3-6-7-2 | 6-7-3-1 | **3rd** (0.9 fav) | 2 of 8 (3.1-1) | 3/3 | **hit** | miss (3 of 4) | 3-6 miss | 21.56 |
| 2 | 6-1-4-2 | 6-1-4-2 | **1st** (0.3 fav) | 1 of 5 | 3/3 | **hit** | **hit** | **6-1 hit** | 0.94 |
| 3 | 6-7-1-4 | 6-7-4-2 | **1st** (1.0 fav) | 1 of 10 | 2/3 | miss | miss (3 of 4) | **6-7 hit** | 19.38 |
| 4 | 2-1-8-3 | 1-7-2-4 | **3rd** (0.9 fav) | 2 of 7 (3.3-1) | 2/3 | miss | miss (2 of 4) | 2-1 miss | 20.95 |
| 5 | 5-4-1-3 | 5-3-7-8 | **1st** (2.6) | 1 of 8 | 1/3 | miss | miss (2 of 4) | 5-4 miss | 58.79 |
| 6 | 5-8-1-6 | 1-8-5-7 | **3rd** (2.3) | 3 of 7 (2.1-1 fav) | 3/3 | **hit** | miss (3 of 4) | 5-8 miss | 7.95 |
| 7 | 4-2-3-1 | 4-2-3-1 | **1st** (0.3 fav) | 1 of 6 | 3/3 | **hit** | **hit** | **4-2 hit** | 6.10 |
| 8 | 4-1-6-5 | 5-6-10-1 | 10th (7.1) | 4 of 10 (11.5-1) | 1/3 | miss | miss (3 of 4) | 4-1 miss | 418.92 |

**Model:** the #1 won 4 (R2, R3, R5, R7) and was ITM in 7 of 8. $2 win on
the #1: **$16.40 on $16 (+2.5%)**. **Top-3 overlap 18 of 24.**
* Top two: the R2, R3 and R7 exactas ($2.50, $7.50, $8.40).
* Top three: the R1, R2, R6 and R7 trifectas ($10.75, $3.95, $18.10, $11.40)
  and wheels.
* Top four: the R2 and R7 superfecta boxes ($0.94, $6.10). R7 ran 4-2-3-1,
  exactly the model's order.

* **R1:** high-confidence #3 Madoria (0.9-1 fav) was outfinished for 2nd.
  The reranker had lifted #6 Sugah Gem from 48.2 to 60.4 (3rd → 2nd); she
  won at 3.1-1.
* **R5:** #3 More Wickedly (1.3-1 fav), a first-time starter at 54% coverage
  and the model's 4th, ran 2nd. #4 Gab's Humor (the model's 2nd; last race LS
  6/20, no data) ran 7th.
* **R8:** #4 Miracle On Central (7.1-1) trailed (10th of 10). Don's POD #1
  Phila Street (0.7-1 fav) hung, 4th. #5 EZ Words (11.5-1, model 4th) won;
  superfecta $418.92.
* **Card log loss 0.5281 per starter (Brier 0.173)**, the second best of the
  13 name-matching-ON cards (11/12 0.5275).

### Reranker

Two qualifying #1 changes (`reranker_changes.csv`):

| R | base #1 | finished | reranked #1 | finished | race P(ITM) LL base → reranked |
|---|---|---|---|---|---|
| 2 | #1 Olympiad's Choice (3.2-1) | **2nd** | #6 Shirley Our Joy (0.3-1 fav) | **1st** ($2.60) | 2.486 → 2.464 (better) |
| 4 | #8 Gold Thief (4.1-1) | 5th | #2 Ninth Ward Bobby O (0.9-1 fav) | **3rd** | 4.927 → 4.419 (better) |

**Reranker review rule: 23 of 40** (reranked #1 5 W / 16 ITM, base #1 6 W /
10 ITM).

Card log loss **0.5518 (base) → 0.5281 (reranked) per starter**, better; the
reranker was better in every race but R5. Top-3 overlap 18 reranked vs 17
base-only (R6: the reranked 3rd #1 Pacificislandtime won; base had #6 Home
Visit, 6th).

Moves of more than 5pp:

| R | horse | base → final | rank among runners (base → final) | finished |
|---|---|---|---|---|
| 1 | #6 Sugah Gem | 48.2 → 60.4 (+12.2) | 3 → 2 | **1st** (3.1-1) |
| 1 | #5 Goldenbraids | 26.8 → 21.6 (−5.2) | 7 → 7 | 6th (50.2-1) |
| 3 | #6 Alajuela | 56.3 → 51.1 (−5.2) | 1 → 1 | **1st** (1.0-1 fav) |
| 3 | #4 Betrbready | 19.9 → 34.0 (+14.1) | 9 → 4 | **3rd** (15.2-1) |
| 3 | #10 Juanof Those Days | 27.5 → 21.9 (−5.6) | 5 → 8 | 9th (8.1-1) |
| 3 | #5 Noisemaker | 24.8 → 15.7 (−9.1) | 7 → 9 | 5th (30.6-1) |
| 4 | #4 Leisurely | 31.2 → 25.9 (−5.3) | 5 → 5 | 4th (54.8-1) |
| 6 | #6 Home Visit | 45.1 → 38.1 (−6.9) | 3 → 4 | 6th (5.5-1) |
| 8 | #5 EZ Words | 25.0 → 31.0 (+6.0) | 4 → 4 | **1st** (11.5-1) |

8 of 9 went the right way (Alajuela, cut and still first, is the
exception). Its two big lifts, Sugah Gem and Betrbready, won and ran 3rd.

| span | races | #1 changed | reranked #1 W / ITM / $2 win | base-only #1 W / ITM / $2 win |
|---|---|---|---|---|
| 11/24 | 8 | 3 | 3 / 5 / $17.60 (+10.0%) | 5 / 5 / $27.00 (+68.8%) |
| 11/25 | 8 | 2 | 4 / 7 / $16.40 (+2.5%) | 3 / 6 / $13.80 (−13.7%) |
| 1.3.2 (10/22–11/25) | 170 | 33 | 47 / 116 / $253.80 (−25.4%) | 49 / 110 / $263.60 (−22.5%) |
| **Meet** | 222 | 38 | 64 / 145 / $364.60 (−17.9%) | 66 / 141 / $411.80 (−7.3%) |

`model_health --model dpv1.3.2-5track-stretch` (logged basis, top-pick
scratches excluded):
* **With-reranker 110/159 vs base-only 104/159** (+6; it was +5 after 11/21).
* Top pick ITM 69.2%, win 27.7%; show ROI −4.9%.
* **Alert:** "top pick ITM over last 29 races is 79.3%, above the 68%
  ceiling". Same hot-run check as on earlier cards; out-of-sample logged
  runs, so a hot run, not leakage.

## High-confidence #1 forward test, Test 1 (`tracking/high_conf_top1.csv`)

Four qualifiers, logged from the pre-race record run:

| R | horse | P(ITM) | ML | final odds | finished | $2 win | $2 place |
|---|---|---|---|---|---|---|---|
| 1 | #3 Madoria | 67.7 | 2/1 | 0.9 (fav) | **3rd** | – | – |
| 5 | #5 Bobby's Native One | 60.3 | 7/2 | 2.6 | **1st** | 7.20 | 2.80 |
| 6 | #5 Party At Jays | 66.4 | 5/2 | 2.3 | **3rd** | – | – |
| 7 | #4 Bet Towinit | 84.4 | 2/1 | 0.3 (fav) | **1st** | 2.60 | 2.10 |

None over 4-1 on final odds. On the morning line (reference only), none was
over 4-1 either. All four were ITM.

**Test 1: 33 of 40.**
* 13 W, 24 ITM, 21 in the first two. Expected ITM from the logged P(ITM):
  22.02 (19.23 + 2.79 tonight).
* **$2 place: $68.00 on $66 (+3.0%)**, the deciding line. Two of tonight's
  ITM four ran 3rd and paid nothing to place.
* $2 win: $60.20 on $66 (−8.8%). Reported, not judged.
* Over-4-1 subset (final odds): still 3.
* For a place ROI above 0 at 40, the last 7 qualifiers need more than $12.00
  back on their $14. Test 2 is cancelled (11/22), so this is for the record,
  not edge evidence (`project_high_conf_pass_mark`).

## Consensus (`tracking/consensus_top1.csv`)

| R | horse | how | final odds | finished | win / place / show |
|---|---|---|---|---|---|
| 2 | #6 Shirley Our Joy | **post-scratch** (Doug's #1 scratched) | 0.3 (fav) | **1st** | $2.60 / $2.10 / $2.10 |
| 3 | #6 Alajuela | pre-race | 1.0 (fav) | **1st** | $4.00 / $2.40 / $2.40 |

File: **31 graded, 11 W, 22 ITM** (with 11/24's two and the R2 row, confirmed by
Doug 11/27). Doug's bets on them: not known yet.

## Name matching ON: 11/05–11/25 vs the earlier 1.3.2 cards

| card | name matching | races | starters | #1 W | #1 ITM | sum P(ITM) | ITM | P(ITM) LL | Brier | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.3.2 off (7 cards, 10/22–11/04) | off | 59 | 505 | 12 | 32 (54%) | 158.82 | 177 | 0.609 | 0.210 | $67.80 (−42.5%) |
| 11/24 | on | 8 | 62 | 3 | 5 | 23.26 | 24 | 0.6042 | 0.210 | $17.60 |
| **11/25** | **on** | 8 | 61 | 4 | 7 | 22.25 | 24 | 0.5281 | 0.173 | $16.40 |
| 1.3.2 on (13 cards, 11/05–11/25) | on | 111 | 894 | 35 | 84 (76%) | 307.86 | 333 | **0.5930** | **0.204** | $186.00 (−16.2%) |

ON is still below OFF on log loss (0.5930 vs 0.609) and Brier. The read-only
paired OFF/ON check from the `-run.bak` files still decides it.

## Data issues on the model's top picks (`tracking/top_pick_data_issues.csv`)

None. All eight post-scratch #1s had their last race at DED in the DB (PP
days off = DB days, 14–41) and jockey and trainer history. R2 #6 Shirley Our
Joy had 1 DB start.

## Missing-last-race horses (`missing_last_race_tally.py --to 2026-11-25`)

Five flagged starters, **all from no-data tracks**; no data-track gaps
(the 11/24 chart was not loaded, but no 11/25 starter's last race was
11/24).

| R | horse | last race | model rank | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 5 | #2 Louie Vee | LS 6/26 (no DB history) | 6 of 8 | 29.8 | 8th | 58.8 |
| 5 | #4 Gab's Humor | LS 6/20 | 2 of 8 | 54.6 | 7th | 6.1 |
| 5 | #6 Lucy Pearl | LS 7/10 (no DB history) | 7 of 8 | 16.9 | 5th | 10.4 |
| 7 | #5 Baby Kristen | EUR 10/17 | 5 of 6 | 25.6 | 5th | 17.0 |
| 8 | #9 Ambrose | EUR 11/01 (no DB history) | 10 of 10 | 15.5 | 5th | 5.3 |

Tonight: **no-data tracks 5 starters, ITM 0 vs 1.4 expected, W 0 vs 0.4**;
data tracks 0. Two cards with the no-data group at or below expectation
(2 vs 2.2, 0 vs 1.4).

| group (11/04–11/25) | starters | ITM | exp ITM | W | exp W |
|---|---|---|---|---|---|
| data tracks | 21 | 7 | 6.5 | 1 | 2.1 |
| no-data tracks | 63 | **26** | **20.0** | 4 | 6.4 |
| both | 84 | 33 | 26.5 | 5 | 8.6 |
| all other starters | 879 | 324 | 303.1 | 114 | 101.5 |

The no-data group is still above its P(ITM) over the stretch (26 vs 20.0;
it was 24 vs 16.4 after 11/21, so the gap narrowed by 1.6). The data-track
group is unchanged. The no-data group's last races: LS 8, ARP 6, PRM 5, SWF
5, GIL 5, EUR 5, RP 4, others 1–2.

## First-time starters

| R | first-time starters | finishes | model ranks | winner |
|---|---|---|---|---|
| 1 (MCL 10000) | #4 Sassi Blues, #1 True Blonde Barbee | 8th (5.2-1), 4th (18.2-1) | 5th, 6th of 8 | #6 Sugah Gem |
| 2 (MCL 50000) | #4 Kai Aloha (#7 She'salonelysailor scratched) | **3rd** (5.8-1) | 3rd of 5 | #6 Shirley Our Joy |
| 5 (MCL 10000) | #1 A Bit of Sass, #3 More Wickedly | 6th (4.0-1), **2nd** (1.3-1 fav) | 3rd, 4th of 8 | #5 Bobby's Native One |

Tally: **18 maidens with first-time starters, a first-time starter won 6**
(none of tonight's three). R3 (MCL 10000) had none.

## Low-coverage (<65%) horses

Eight, all first-time starters or no-history shippers: R1 #4 (53%) 8th, #1
(54%) 4th; R2 #4 Kai Aloha (54%) **3rd**; R5 #1 (53%) 6th, #3 More Wickedly
(54%) **2nd**, #2 Louie Vee (60%, LS, no DB history) 8th, #6 Lucy Pearl (62%,
LS, no DB history) 5th; R8 #9 Ambrose (65%, EUR, no DB history) 5th at
5.3-1.

## Benchmarks: Don and Doug

* **Scratches on the lists** (re-ranked among runners):
  * Don lost R2 #3 (2nd) and #7 (4th), R4 #6, R6 #4 and R8 #11 (all his 4th).
  * Doug lost R2 #3 (his #1) and #7, R4 #6 and R6 #4.
* **The model's #1 matched** Don's #1 in R2, R3, R4, R5 and R7, and Doug's in
  R1, R2 (post-scratch), R3 and R6. All three agreed in R2 and R3.

| R | Don | Don #1 fin | Don ov | Doug | Doug #1 fin | Doug ov | model | model #1 fin | model ov |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 6-3-2-7 | **1st** | 2/3 | 3-6-2-1 | **3rd** | 2/3 | 3-6-7-2 | **3rd** | 3/3 |
| 2 | 6-1 | **1st** | 2/3 | 6-1 | **1st** | 2/3 | 6-1-4-2 | **1st** | 3/3 |
| 3 | 6-2-7-5 | **1st** | 2/3 | 6-7-10-2 | **1st** | 2/3 | 6-7-1-4 | **1st** | 2/3 |
| 4 | 2-8-1 | **3rd** | 2/3 | 8-2-1 | 5th | 2/3 | 2-1-8-3 | **3rd** | 2/3 |
| 5 | 5-6-3-4 | **1st** | 2/3 | 4-1-6-3 | 7th | 0/3 | 5-4-1-3 | **1st** | 1/3 |
| 6 | 8-1-6 | **2nd** | 2/3 | 5-8-3 | **3rd** | 2/3 | 5-8-1-6 | **3rd** | 3/3 |
| 7 | 4-1-3-5 | **1st** | 2/3 | 3-4-1-2 | **3rd** | 2/3 | 4-2-3-1 | **1st** | 3/3 |
| 8 | 1-4-9 | 4th | 0/3 | 1-4-9-8 | 4th | 0/3 | 4-1-6-5 | 10th | 1/3 |

| | races | #1 wins | #1 ITM | top-3 overlap | top-3 wheel | super box | exacta box | $2 win on #1 |
|---|---|---|---|---|---|---|---|---|
| Model | 8 | 4 | **7** | **18/24** | **4** (R1, R2, R6, R7) | 2 (R2 $0.94, R7 $6.10) | **3** (R2, R3, R7 $18.40) | $16.40 (+2.5%) |
| Don | 8 | **5** | **7** | 14/24 | 0 | 0 | 2 (R2 $2.50, R6 $12.00) | **$24.60 (+53.8%)** |
| Doug | 8 | 2 | 5 | 12/24 | 0 | 1 (R7 $6.10) | 2 (R2 $2.50, R3 $7.50) | $6.60 (−58.8%) |

### Meet to date, by model version (re-ranked among runners, $2 win on #1)

| span | source | races | #1 W | #1 ITM | overlap | $2 win ROI |
|---|---|---|---|---|---|---|
| **11/05–11/25** (name matching ON) | Model | 111 | 35 | 84 (76%) | 194/333 | −16.2% |
| | Don | 111 | 35 | 70 (63%) | 192/333 | −9.5% |
| | Doug | 99 | 27 | 58 (59%) | 153/297 | −22.9% |
| **1.3.2** (10/22–11/25) | Model | 170 | 47 | 116 (68%) | 284/510 | −25.4% |
| | Don | 170 | 54 | 106 (62%) | 292/510 | −11.1% |
| | Doug | 156 | 46 | 94 (60%) | 243/468 | −18.7% |
| **1.3.1** (10/21) | Model | 8 | 2 | 4 (50%) | 15/24 | −40.0% |
| | Don | 8 | 3 | 5 (62%) | 13/24 | +13.7% |
| | Doug | 8 | 3 | 3 (38%) | 10/24 | +18.8% |
| **1.3.0** (10/10–10/17) | Model | 44 | 15 | 25 (57%) | 62/132 | +15.0% |
| | Don (from 10/14) | 35 | 12 | 21 (60%) | 54/105 | −2.3% |
| **Meet** (26 cards) | Model | 222 | 64 | 145 (65%) | 361/666 | −17.9% |
| | Don | 213 | 69 | 132 (62%) | 359/639 | −8.7% |
| | Doug | 164 | 49 | 97 (59%) | 253/492 | −16.9% |
| | Doug, without best guesses | 161 | 47 | 95 (59%) | 247/483 | −19.6% |

The meet $2 win lines ($364.60 model, $389.00 Don, $272.60 Doug) match the
ticket replay, re-run 11/27 with both cards: 68 rows added, all 737 earlier
rows unchanged.

### Don's bets (`tracking/don_bets.csv`)

| bet | ticket | cost | result |
|---|---|---|---|
| POD | R8 #1 Phila Street (ML 5/2) | – | lost, 4th at 0.7-1 (fav), "pressed, bid, hung" |
| EP4 R2–R5 | 1,3,6 / 2,5,6,7 / 2,8 / 3,5,6 (72 × $0.50) | $36 | lost in R4 (#1 Go Get Trae, 3.3-1); R2, R3 and R5 legs right |
| LP4 R5–R8 | 3,5,6 / 1,6,8 / 1,3,4 / 1 (27 × $0.50) | $13.50 | lost in R8 (his single #1, the POD, 4th); R5–R7 legs right |

$49.50 on the two Pick 4s, $0 back. In the EP4 R2 leg his scratched #3 ran as
the favourite #6, so that leg held the winner twice; it lost in R4 anyway.

### Doug's bets and bankroll

**Open** (see 11/24): logged from Doug's TwinSpires history when it comes.

## Watch list

| R | horse | watch | model rank (runners) | P(ITM) | finished | odds |
|---|---|---|---|---|---|---|
| 4 | #5 The Boyz Priority | T Ronnie P. Ward | 7 of 7 | 13.9 | 7th | 78.0 |

No watch-list horses ran. Devin Magnon, Rylee Magnon and W.B. Calhoun had no
mounts or starters.

Meet tally after 11/25 (`watch_people_tally.csv`; logged record runs only):

| who | starts | W | ITM | logged sum P(ITM) | actual ITM | diff |
|---|---|---|---|---|---|---|
| T Ronnie P. Ward | 46 (+2) | 4 | 17 | 14.29 | 17 | +2.71 |
| J Devin H. Magnon | 34 | 4 | 10 | 10.83 | 10 | −0.83 |
| T Rylee Magnon | 11 | 1 | 2 | 3.67 | 2 | −1.67 |
| T W.B. Calhoun | 20 | 5 | 10 | 6.61 | 10 | +3.39 |

## Stablemate entries (`stablemate_tally.py`)

| R | trainer | runners (ML → final, finish) | backed one ahead? |
|---|---|---|---|
| 3 | Austin Shamsie | #7 One Grand Slam (7/2 → 5.6, **2nd**); #9 Make Mea Deal (6/1 → 23.4, 6th) | yes |
| 6 | Eduardo Ramirez | #1 Pacificislandtime (8/1 → 2.1, **1st**); #8 Cajun Ami (4/1 → 4.2, **2nd**) | yes |
| 6 | Veronica Davis | #5 Party At Jays (5/2 → 2.3, **3rd**); #2 Hustlin'Man (20/1 → 83.7, 7th) | yes |
| 7 | Lee Thomas | #6 Poppy Red (10/1 → 5.5, 6th); #1 Cajun Catalina (5/2 → 11.7, 4th) | no |

**Meet (10/09–11/25): 116 races with a trainer running two or more.**
* In the 114 with different final odds, **the more heavily backed stablemate
  finished ahead in 76 (67%)**. For any two runners in the same race, the
  shorter price finished ahead **68%** of the time (5,112 of 7,473).
* Backed ones: 25 W / 55 ITM ($2 win $213.60 on $228). Others: 8 W / 26 ITM
  ($381.00 on $228; 11/24's Husker Butch $76.20 is in it).
* Still no sign of a stable edge either way.

## Things that look off

1. **A post-scratch consensus (R2) that nobody logged pre-race.** It fits the
   written rule, like 11/06 R2. Doug confirmed 11/27 that it counts.
2. **Two high-confidence 3rds paid nothing to place** (R1 Madoria at 0.9-1,
   R6 Party At Jays). Test 1's place line fell from +8.8% to +3.0% on a night
   all four qualifiers hit the board.
3. **Built before the previous chart was loaded** (see Build check). The
   runbook's order (A before B) was skipped because the chart was not out yet.
   Nothing broke, but the 11/25 features were one card stale for the people
   stats.
4. `scripts/racing_full.db.ded1110-run.bak.partial` and Doug's uncommitted
   `DED_Picks.xlsx` are still left as they were.

## Queued (not started)

* Card 11/27 (B + C), side-by-side streak 8 of 14.
* High-confidence Test 1: 33 of 40.
* Read-only paired name-matching OFF/ON check (now 11/05–11/25).
* PP-date recency fix; first-time-starter maiden check (18 maidens, 6 won).
* Bankroll 11/24–11/27 from Doug's TwinSpires history.
