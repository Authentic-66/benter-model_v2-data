# DED 2026-12-23 — card review (pre-race log; not scored yet)

Model `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` (Config Y), name matching
ON. The record: `generated_at = 2026-12-22T18:30`, built the evening before
(after the 12/22 chart load), 81 rows (`picks/DED_2026-12-23_20261222-1830.*`).
Model on HOLD.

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

## Bankroll

* The 12/22 refund (+$3.85) and the 12/23 PP charge (-$3.85) have both posted.
  TwinSpires 10:44 AM 12/23 = **$6.73** = books, **RECONCILED**. Nothing pending.
* The 12/23 refund needs at least $2 wagered on the 12/23 DED card.

## To do after the races (handoff, written before scoring)

1. **Picks:** Doug's, Don's and Random's are all logged before post (65e4746,
   c5eaa42). If Doug changes one, score the change only if it was made before
   that race's chart off time.
2. **Chart:** RUNBOOK section A with the 12/23 chart, then `shadow_card.py
   chart` (card #11), score, and the usual checklist (scratches against Doug's
   list, DNFs, DQs, dead heats, late jockey changes).
3. **Grade:** post-test #45-50 (R1 #1, R2 #4, R3 #3, R4 #2, R7 #3, R9 #1; if a
   #1 is scratched, the next horse takes its place only if its own logged
   P(ITM) is over 60); consensus after scratches (R6 #5 and R9 #1 before
   scratches); the short-price test; Random; the reranker row (R8, record
   only); watch list; the 26 STRONG horses; the real shipper R3 #1.
4. **Don's tickets:** POD R8 #10, EP4 and LP4 are in `don_bets.csv` as "Not
   graded yet"; replace that note. A scratched pick runs as the post-time
   favourite.
5. **Look at:** R7, the only race where the shadow #1 differs (live #3, shadow
   #5; Don has #3, Doug #5).
6. **Bankroll:** from $6.73: Doug's 12/23 bets, and whether they reach $2 on
   DED for the 12/23 refund.
7. **One at a time, after scoring:** missing-last-race tally (about 25 min),
   then the bet-type rerun (about 35 min, run alone).
8. **Next card 12/28:** load the 12/23 chart before building; check the PP's
   first-post time (side-by-side 6 of 14 if clean; shadow card #12). January
   dates were not posted as of 12/21.
