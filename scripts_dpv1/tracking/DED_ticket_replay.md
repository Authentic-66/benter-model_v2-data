# DED meet ticket replay — model, Don, Doug (through 2026-11-28)

> **⚠ Read this before choosing a bet from these tables.** Every number
> here is in-sample: the results were known when the bets were compared.
> Any strategy picked *because* it looks good below (for example "box Don's
> top two" or "the model's top-two Pick 3") has to be tested on **future
> cards, decided in advance**, before it is trusted with money. With 139–197
> races per source, one ticket can swing an ROI by tens of points, and
> picking the best of 11 bet types × 3 sources after the fact will find a
> "winner" by chance alone.

`tracking/ticket_replay.py` → `tracking/ticket_replay.csv` (one row per
source × card × bet). Re-run it after each card; it picks up every logged
DED card with results. Re-run 2026-10-22 (evening) after the corpus Pick backfill:
identical (the meet cards had been backfilled earlier the same day).
Re-run 2026-10-23 with a new model line, **Win (top P(win))**: all 165 earlier
rows unchanged. **Re-run 2026-10-23 (evening) with the 10/23 card: 32 rows
added, all earlier rows unchanged.** Re-run 2026-10-24 (evening) with the
10/24 card: 34 rows added, all 204 earlier rows unchanged. Re-run 2026-10-29
with the 10/28 card: 34 rows added, all 238 earlier rows unchanged. Re-run
2026-10-29 (evening) with the 10/29 card: **34 rows added, all 272 earlier rows
unchanged.** Re-run 2026-10-30 (night) with the 10/30 card: **34 rows added,
all 306 earlier rows unchanged.** Re-run 2026-11-04 (night) with the 11/04
card: **34 rows added, all 340 earlier rows unchanged.** Re-run 2026-11-06 with
the 11/05 card: **34 rows added, all 374 earlier rows unchanged.** Re-run
2026-11-06 (night) with the 11/06 card: **34 rows added, all 408 earlier rows
unchanged.** Re-run 2026-11-07 (night) with the 11/07 card: **34 rows added, all
443 earlier rows unchanged.** Re-run 2026-11-12 (morning) with the 11/11 card:
**34 rows added, all 476 earlier rows unchanged.** Re-run 2026-11-13 (morning)
with the 11/12 card: **34 rows added, all 510 earlier rows unchanged.** (The
11/07 and 11/11 notes said 443 and 477 earlier rows; the true counts were 442
and 476, off by one.) Re-run 2026-11-14 (morning) with the 11/13 card: **23
rows added (model 12, Doug 11; Don sent no picks for 11/13, logged as missing
and skipped), all 544 earlier rows unchanged.** Re-run 2026-11-14 with **Don's 11/13
picks** (posted on X after the results, counted as pre-race on Doug's
confirmation): **11 Don rows added, all 567 earlier rows unchanged.** Re-run
2026-11-15 with the 11/14 card: **34 rows added (model 12, Don 11, Doug 11),
all 578 earlier rows unchanged.** Re-run 2026-11-19 with the 11/18 card: **23
rows added (model 12, Don 11; Doug did not handicap 11/18, logged as missing
and skipped), all 612 earlier rows unchanged.** 11/18 R6 was cancelled, so
the card has 7 races, and the Pick 3/4/5 pools with an `ALL` R6 leg are not
graded. Re-run 2026-11-20 with the 11/19 card: **34 rows added (model 12, Don
11, Doug 11), all 635 earlier rows unchanged.** Doug's 11/19 R1 picks were
sent after the post: logged as reference only (blank pick columns), so his
R1 and every Pick pool starting in R1 are skipped. Re-run 2026-11-20 (night)
with the 11/20 card: **34 rows added (model 12, Don 11, Doug 11), all 669
earlier rows unchanged.** Doug did not handicap 11/20 R1–R4 (logged as
missing and skipped); his R5–R9 are graded, so his Pick pools starting
before R5 are skipped. 11/20 R7 had the meet's first dead heat (4th, #3 and
#5): superfecta tickets are graded against both payout rows (checked: a
9-2-6-3 box collects $134.32, a 9-2-6-5 box $113.43, a box with both
collects both). Re-run 2026-11-21 (night) with the 11/21 card: **34 rows
added (model 12, Don 11, Doug 11), all 703 earlier rows unchanged.** Doug's
11/21 picks were sent at 8:22 AM, before post: all 9 races graded. Re-run
2026-11-27 with the 11/24 and 11/25 cards (both charts loaded 11/27): **68
rows added (34 per card: model 12, Don 11, Doug 11), all 737 earlier rows
unchanged.** Every source sent picks before post on both cards. Re-run
2026-11-28 with the 11/27 card: **34 rows added (model 12, Don 11, Doug 11),
all 805 earlier rows unchanged.** Doug's 11/27 picks were sent at 2:56 PM,
before the 4:43 PM first post: all 9 races graded. Re-run 2026-11-29 with
the 11/28 card: **34 rows added (model 12, Don 11, Doug 11), all 839 earlier
rows unchanged.** Doug's 11/28 picks were sent at 4:23 PM (R1–R2) and 4:41 PM
(R3–R9), before the 4:43 PM first post: all 9 races graded. Sample now: 28
cards / 240 races for the model, 27 / 231 for Don, 22 / 182 for Doug. (Don's 11/04
picks arrived after R1 had run; R1 is graded for him anyway.)

**Re-run 2026-11-21 (late night): Pick tickets now follow the track's
scratch rule (Doug).** In Pick 3/4/5 a scratched horse runs as the post-time
favourite. So each leg holds the source's picks as made, before scratches:
the model's logged order, Don's and Doug's lists, and no alt. A scratched pick
becomes the favourite, and a ticket holding both pays twice. Straight bets and
the one-race exotics keep the old rule (re-ranked among runners, Don's alt).
**All 737 rows re-graded: 19 Pick rows changed (30 tickets), no other row
changed.** The per-ticket list is in "Pick scratch rule: changed tickets"
below. The tables are current. Card notes written before this re-run keep
their wording, except where a note named a changed ticket (10/28, 11/11,
11/21, marked *re-graded 11/21*).

Pick 3/4/5 tickets use the pools each card actually ran: a Pick N is
graded only where the chart has a Pick N ending in that race (DED: Pick 3
from R3 on; Pick 4 and Pick 5 ending in R5 and the last race).

## How it is scored

* **Picks.** Model = the record run per race (latest logged run), ranked by
  final P(ITM) (Config Y). Don = his four picks with the alt promoted over a
  scratch. Doug = his picks, scratched picks dropped, no alt. For win and the
  one-race exotics, everything is re-ranked among horses that ran;
  non-betting starters are left out.
* **Pick 3/4/5: the track's scratch rule** (from 2026-11-21, Doug). Each leg
  uses the source's top one or two as made, before scratches, with no alt and
  no move-up. A scratched pick runs as the post-time favourite: the chart's
  `*`, which every graded race has exactly once. Two picks that end up on the
  same horse (a scratched pick plus the favourite itself, or two scratched
  picks) are two combinations, and both pay.
  * The chart prints this in **Pick 4/5 rows only** (e.g. `1/5`: #5
    scratched, the favourite #1 won). It never prints it in Pick 3 (or Daily
    Double) rows, so the replay substitutes the favourite itself rather than
    reading the notation.
  * Check against the meet's Pick 4/5 rows: 380 of 396 legs agree. In the
    other 16, the favourite won, but horses scratched from the card are not
    listed, probably scratched before wagering opened. 22 tickets hold one of
    those horses, and every one loses either way, so no result depends on
    them. Pick 3 has no notation to check against.
* **Grading.** Win on official finish (`win_payout`, so dead heats pay the
  dead-heat price). Exotics and Picks on the chart's payout rows, combo by
  combo: a row's `/` or `ALL` counts any of those horses, and a Pick paid on
  fewer legs (10/22's early Pick 5, 4 of 5; 10/30's early Pick 4, 3 of 4,
  and early Pick 5, 4 of 5) pays any combo with that many right.
* **Bases** (the chart minimum): $2 win, $1 exacta, $0.50 trifecta, $0.10
  superfecta, $0.50 Pick 3/4/5. Boxes of 2/3/4 cost 2/6/24 combos; the
  wheel costs 6 × (starters − 3); a Pick's (b) ticket costs 2 per leg
  multiplied out (fewer where a source had only one pick left in a leg).
* **Not placed:** a box when the source had fewer picks than it needs (Don
  three times, after scratches took his alt too; Doug on "Pick 'em" blanks
  and scratches). Doug's **PASS races (10/23 R3 and R5)** place nothing, and
  any Pick 3/4/5 with a PASS leg is not placed for him. On 10/24 R1 Doug's
  #3 was scratched, leaving him 3 picks (no super box there). On 10/28 his
  R3 and R5 #1/#4 picks were scratched (#5 and #10), leaving 3 picks in each.
  On 10/29 his R1 #1 (#10 Creole Lady, vet) was scratched, leaving 2 picks
  (7-9), and he gave 3 picks in R7. On 10/30 he gave 3 picks in R6, and his
  R7 #4 pick (#9 Fiesty Fist, late vet scratch) left him 3 there.
* **Doug's best guesses** (`doug_picks.csv` `best_guess = 1`: 10/24 R3, R5,
  R9, maiden races picked from breeding and jockey) are placed like any
  other race. The 10/24 review gives his record with and without them.

## Caveats

* **Small samples.** 240 races for the model, 231 for Don, 182 for Doug. One
  ticket moves the ROI by tens of points: Don's Pick 4 (b) and Pick 5 (b)
  return is eight tickets ($141.00 on 10/23, $178.60 on 11/11; on 11/12 both
  Pick 4s, $27.15 + $15.45, and both Pick 5s, $51.90 + $68.10; on 11/21 the
  late Pick 4 $61.30 and Pick 5 $207.00, each two combinations). His 10/22
  Pick 4 ($205.15) and Pick 5 ($328.80) hits were move-ups past a scratch and
  no longer count under the track rule. Without those two lines Don's total
  is $3,108.62 back on $3,655.70 (−15.0%).
  (Don's own LP4 ticket hit on 10/29 for $150.15, and both his 11/19 Pick 4s hit, EP4 $39.30 and LP4 $104.00, his 11/20 LP4 for $75.60 and his 11/21 LP4 for $61.30, two combinations; his real tickets are graded
  in the card reviews, not here.)
* **Not like for like on timing.** Doug picks on race day with scratches and
  odds known. Don's and the model's picks are made before scratches, and the
  re-rank here then gives them the benefit of knowing the scratches too.
* **Model record runs:** 10/10 and 10/14 were logged before the 10/15 PP
  fixes; 10/14 R1–R4 were logged after post. 1.3.0 ran 10/10–10/17, 1.3.1
  10/21, 1.3.2 10/22–11/28 (name matching ON from 11/05).
* Rankings are by P(ITM), not P(win): the win bet is the P(ITM) #1. Since
  2026-10-23 the model also has a **Win (top P(win))** line (see below). It is
  an alternative to the Win line, not an extra bet, so it is left out of the
  model's "all" totals.
* The 10/22 late Pick 4/5 rows exist only since the parser fix (`1c9fe65`).
* 10/23 Pick 4 (R2–R5) paid through a scratch substitute: the R4 leg is
  `1/3` (#3 D'busker scratched, the substitute #1 won). A ticket with #3 in
  R4 counts as hitting that leg.

## By source (each over its own cards)

### Model (28 cards: 10/10, 10/14, 10/15, 10/16, 10/17, 10/21, 10/22, 10/23, 10/24, 10/28, 10/29, 10/30, 11/4, 11/5, 11/6, 11/7, 11/11, 11/12, 11/13, 11/14, 11/18, 11/19, 11/20, 11/21, 11/24, 11/25, 11/27, 11/28)

| bet | tickets | hits | cost | return | ROI |
|---|---|---|---|---|---|
| Win | 240 | 71 | $480.00 | $400.40 | -16.6% |
| Win (top P(win)) *alt* | 240 | 71 | $480.00 | $397.00 | -17.3% |
| Exacta box 2 | 240 | 26 | $480.00 | $231.30 | -51.8% |
| Trifecta box 3 | 240 | 22 | $720.00 | $355.10 | -50.7% |
| Superfecta box 4 | 240 | 23 | $576.00 | $327.80 | -43.1% |
| Super wheel 3/3/3/ALL | 240 | 22 | $757.80 | $282.05 | -62.8% |
| Pick 3 (a) top 1 | 182 | 4 | $91.00 | $38.00 | -58.2% |
| Pick 3 (b) top 2 | 182 | 22 | $728.00 | $642.60 | -11.7% |
| Pick 4 (a) top 1 | 55 | 0 | $27.50 | $0.00 | -100.0% |
| Pick 4 (b) top 2 | 55 | 2 | $440.00 | $135.25 | -69.3% |
| Pick 5 (a) top 1 | 55 | 0 | $27.50 | $0.00 | -100.0% |
| Pick 5 (b) top 2 | 55 | 2 | $880.00 | $267.75 | -69.6% |
| **all** | 1784 | 194 | $5,207.80 | $2,680.25 | -48.5% |

### Don (27 cards: 10/14, 10/15, 10/16, 10/17, 10/21, 10/22, 10/23, 10/24, 10/28, 10/29, 10/30, 11/4, 11/5, 11/6, 11/7, 11/11, 11/12, 11/13, 11/14, 11/18, 11/19, 11/20, 11/21, 11/24, 11/25, 11/27, 11/28)

| bet | tickets | hits | cost | return | ROI |
|---|---|---|---|---|---|
| Win | 231 | 76 | $462.00 | $429.60 | -7.0% |
| Exacta box 2 | 231 | 45 | $462.00 | $495.20 | **+7.2%** |
| Trifecta box 3 | 229 | 27 | $687.00 | $544.90 | -20.7% |
| Superfecta box 4 | 200 | 23 | $480.00 | $414.55 | -13.6% |
| Super wheel 3/3/3/ALL | 229 | 27 | $724.20 | $643.47 | -11.1% |
| Pick 3 (a) top 1 | 175 | 5 | $87.50 | $51.80 | -40.8% |
| Pick 3 (b) top 2 | 175 | 23 | $700.00 | $529.10 | -24.4% |
| Pick 4 (a) top 1 | 53 | 0 | $26.50 | $0.00 | -100.0% |
| Pick 4 (b) top 2 | 53 | 5 | $424.00 | $423.50 | -0.1% |
| Pick 5 (a) top 1 | 53 | 0 | $26.50 | $0.00 | -100.0% |
| Pick 5 (b) top 2 | 53 | 3 | $848.00 | $327.00 | -61.4% |
| **all** | 1682 | 234 | $4,927.70 | $3,859.12 | -21.7% |

### Doug (22 cards: 10/21, 10/22, 10/23, 10/24, 10/28, 10/29, 10/30, 11/4, 11/5, 11/6, 11/7, 11/11, 11/12, 11/13, 11/14, 11/19, 11/20, 11/21, 11/24, 11/25, 11/27, 11/28)

| bet | tickets | hits | cost | return | ROI |
|---|---|---|---|---|---|
| Win | 182 | 53 | $364.00 | $294.40 | -19.1% |
| Exacta box 2 | 181 | 29 | $362.00 | $339.60 | -6.2% |
| Trifecta box 3 | 177 | 14 | $531.00 | $277.65 | -47.7% |
| Superfecta box 4 | 150 | 15 | $360.00 | $291.52 | -19.0% |
| Super wheel 3/3/3/ALL | 177 | 14 | $550.20 | $230.20 | -58.2% |
| Pick 3 (a) top 1 | 135 | 3 | $67.50 | $25.90 | -61.6% |
| Pick 3 (b) top 2 | 135 | 15 | $540.00 | $411.40 | -23.8% |
| Pick 4 (a) top 1 | 42 | 0 | $21.00 | $0.00 | -100.0% |
| Pick 4 (b) top 2 | 42 | 1 | $336.00 | $30.65 | -90.9% |
| Pick 5 (a) top 1 | 40 | 0 | $20.00 | $0.00 | -100.0% |
| Pick 5 (b) top 2 | 40 | 0 | $640.00 | $0.00 | -100.0% |
| **all** | 1301 | 144 | $3,791.70 | $1,901.32 | -49.9% |

## Win bet: top P(ITM) vs top P(win) (model, added 2026-10-23)

The model's top P(win) horse was the same as its top P(ITM) horse in **234 of
240 races** (11/24, 11/25 and 11/27: all 25 the same; 11/28: 8 of 9). The six differences:

* 10/15 R4: #3 Piastri P(ITM) 45.5% / P(win) 15.8% vs #6 Easy Like Breezy
  45.2% / 15.9%. Easy Like Breezy won ($6.00), Piastri ran 2nd.
* 10/28 R4 (after the model's #1, #4 Clearly Colossal, was scratched): #3
  Z's Guitar P(ITM) 44.4% / P(win) 15.0% vs #9 All West 44.3% / 15.4%.
  All West ran 5th, Z's Guitar 7th; neither won.
* 11/11 R1: #7 Severus Squall P(ITM) 58.4% / P(win) 21.8% vs #1 Daat 58.3% /
  22.2%. Severus Squall ran 2nd, Daat 9th; neither won.

* 11/21 R3: #6 Jamesy's Empire P(ITM) 50.2% / P(win) 17.8% vs #4 V Cut
  49.1% / 18.1%. Jamesy's Empire ran 2nd, V Cut 7th; neither won.
* 11/21 R5 (after #11 Louisiana Native, the top P(win), was scratched): #3
  Ole Mister P(ITM) 44.5% / P(win) 15.0% vs #2 That's Apriority 43.2% /
  15.4%. **Ole Mister won ($9.40)**, That's Apriority ran 4th.
* 11/28 R6: #3 Ahooga P(ITM) 55.2% / P(win) 19.2% vs #7 He's Readyto Win
  54.3% / 19.3%. Ahooga ran 4th, He's Readyto Win 7th; neither won.

The two lines are now 71 hits each: top P(win) gains 10/15 R4 (+$6.00) and
loses 11/21 R5 (−$9.40). $2 win: top P(ITM) $400.40 vs top P(win) $397.00
on $480 (−16.6% vs −17.3%).

So the replay does **not** show that betting the most likely winner beats
betting the top P(ITM): the two are nearly always the same horse, because
P(win) and P(ITM) come out of the same model and rank almost identically. A
race separated by 0.1–0.4pp of P(win) is a coin flip, not evidence.

## Head to head on the same cards

### Model vs Don, 10/14–11/28 (27 cards)

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 67/231 | -17.6% | 76/231 | -7.0% |
| Exacta box 2 | 24/231 | -57.1% | 45/231 | **+7.2%** |
| Trifecta box 3 | 22/231 | -48.8% | 27/229 | -20.7% |
| Superfecta box 4 | 22/231 | -42.6% | 23/200 | -13.6% |
| Super wheel 3/3/3/ALL | 22/231 | -61.3% | 27/229 | -11.1% |
| Pick 3 (a) top 1 | 4/175 | -56.6% | 5/175 | -40.8% |
| Pick 3 (b) top 2 | 22/175 | -8.2% | 23/175 | -24.4% |
| Pick 4 (a) top 1 | 0/53 | -100.0% | 0/53 | -100.0% |
| Pick 4 (b) top 2 | 2/53 | -68.1% | 5/53 | -0.1% |
| Pick 5 (a) top 1 | 0/53 | -100.0% | 0/53 | -100.0% |
| Pick 5 (b) top 2 | 2/53 | -68.4% | 3/53 | -61.4% |
| **all** | $5,012 → $2,618 | -47.8% | $4,928 → $3,859 | -21.7% |

### All three, 10/21–11/28 (22 cards)

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 55/189 | -21.9% | 62/189 | -6.5% | 53/182 | -19.1% |
| Exacta box 2 | 20/189 | -58.3% | 37/189 | **+5.6%** | 29/181 | -6.2% |
| Trifecta box 3 | 21/189 | -40.8% | 25/187 | -7.1% | 14/177 | -47.7% |
| Superfecta box 4 | 20/189 | -31.2% | 21/161 | **+4.1%** | 15/150 | -19.0% |
| Super wheel 3/3/3/ALL | 21/189 | -53.1% | 25/187 | **+9.2%** | 14/177 | -58.2% |
| Pick 3 (a) top 1 | 4/145 | -47.6% | 4/145 | -37.3% | 3/135 | -61.6% |
| Pick 3 (b) top 2 | 19/145 | -11.6% | 22/145 | -9.9% | 15/135 | -23.8% |
| Pick 4 (a) top 1 | 0/44 | -100.0% | 0/44 | -100.0% | 0/42 | -100.0% |
| Pick 4 (b) top 2 | 2/44 | -61.6% | 5/44 | **+20.3%** | 1/42 | -90.9% |
| Pick 5 (a) top 1 | 0/44 | -100.0% | 0/44 | -100.0% | 0/40 | -100.0% |
| Pick 5 (b) top 2 | 2/44 | -62.0% | 3/44 | -53.6% | 0/40 | -100.0% |
| **all** | $4,110 → $2,327 | -43.4% | $4,032 → $3,625 | -10.1% | $3,792 → $1,901 | -49.9% |

## Pick scratch rule: changed tickets (re-graded 2026-11-21)

Every Pick ticket whose result, payout or cost changed when the replay moved
from "drop the scratch and move up" (Don's alt promoted) to the track's rule
(a scratched pick runs as the post-time favourite). **30 tickets in 19 rows.**
"Before" is the old leg list, re-ranked among runners; "now" is the list as
made → as run. The winning numbers are the chart's: slashes appear only in
Pick 4/5 rows. Cost is in brackets.

| card | source | ticket | legs | before | now (as made → as run) | winning | before | now |
|---|---|---|---|---|---|---|---|---|
| 10/17 | Don | Pick 3 (b) top 2 | R7-R9 | 7,5 / 3,7 / 8,7 | 7,5 / 3,7 / 8,5 → 7,5 / 3,7 / 8,8 | 7-3-7 | 1 hit, $18.50 ($4.00) | 0 hit, $0.00 ($4.00) |
| 10/21 | Doug | Pick 3 (b) top 2 | R3-R5 | 5,3 / 5,7 / 8 | 5,3 / 5,7 / 4,8 → 5,3 / 5,7 / 8,8 | 5-1-8 | 0 hit, $0.00 ($2.00) | 0 hit, $0.00 ($4.00) |
| 10/21 | Doug | Pick 4 (b) top 2 | R2-R5 | 2,3 / 5,3 / 5,7 / 8 | 2,3 / 5,3 / 5,7 / 4,8 → 2,3 / 5,3 / 5,7 / 8,8 | 5-5/6-1-2/4/8 | 0 hit, $0.00 ($4.00) | 0 hit, $0.00 ($8.00) |
| 10/21 | Doug | Pick 5 (b) top 2 | R1-R5 | 6,7 / 2,3 / 5,3 / 5,7 / 8 | 6,7 / 2,3 / 5,3 / 5,7 / 4,8 → 6,7 / 2,3 / 5,3 / 5,7 / 8,8 | 6-5-5/6-1-2/4/8 | 0 hit, $0.00 ($8.00) | 0 hit, $0.00 ($16.00) |
| 10/21 | Doug | Pick 3 (b) top 2 | R4-R6 | 5,7 / 8 / 11,7 | 5,7 / 4,8 / 11,7 → 5,7 / 8,8 / 11,7 | 1-8-7 | 0 hit, $0.00 ($2.00) | 0 hit, $0.00 ($4.00) |
| 10/21 | Doug | Pick 3 (b) top 2 | R5-R7 | 8 / 11,7 / 3,1 | 4,8 / 11,7 / 3,1 → 8,8 / 11,7 / 3,1 | 8-7-1 | 1 hit, $17.50 ($2.00) | 2 hit, $35.00 ($4.00) |
| 10/21 | Doug | Pick 4 (b) top 2 | R5-R8 | 8 / 11,7 / 3,1 / 9,8 | 4,8 / 11,7 / 3,1 / 9,8 → 8,8 / 11,7 / 3,1 / 9,8 | 2/4/8-7-1-1 | 0 hit, $0.00 ($4.00) | 0 hit, $0.00 ($8.00) |
| 10/21 | Doug | Pick 5 (b) top 2 | R4-R8 | 5,7 / 8 / 11,7 / 3,1 / 9,8 | 5,7 / 4,8 / 11,7 / 3,1 / 9,8 → 5,7 / 8,8 / 11,7 / 3,1 / 9,8 | 1-2/4/8-7-1-1 | 0 hit, $0.00 ($8.00) | 0 hit, $0.00 ($16.00) |
| 10/22 | Don | Pick 3 (b) top 2 | R4-R6 | 6,9 / 3,2 / 3,9 | 11,6 / 3,2 / 4,3 → 9,6 / 3,2 / 3,3 | 6-2-9 | 1 hit, $24.55 ($4.00) | 0 hit, $0.00 ($4.00) |
| 10/22 | Don | Pick 3 (b) top 2 | R5-R7 | 3,2 / 3,9 / 5,2 | 3,2 / 4,3 / 5,2 → 3,2 / 3,3 / 5,2 | 2-9-5 | 1 hit, $28.25 ($4.00) | 0 hit, $0.00 ($4.00) |
| 10/22 | Don | Pick 3 (b) top 2 | R6-R8 | 3,9 / 5,2 / 7,9 | 4,3 / 5,2 / 7,9 → 3,3 / 5,2 / 7,9 | 9-5-9 | 1 hit, $39.65 ($4.00) | 0 hit, $0.00 ($4.00) |
| 10/22 | Don | Pick 4 (b) top 2 | R5-R8 | 3,2 / 3,9 / 5,2 / 7,9 | 3,2 / 4,3 / 5,2 / 7,9 → 3,2 / 3,3 / 5,2 / 7,9 | 2-9-5/7-9 | 1 hit, $205.15 ($8.00) | 0 hit, $0.00 ($8.00) |
| 10/22 | Don | Pick 5 (b) top 2 | R4-R8 | 6,9 / 3,2 / 3,9 / 5,2 / 7,9 | 11,6 / 3,2 / 4,3 / 5,2 / 7,9 → 9,6 / 3,2 / 3,3 / 5,2 / 7,9 | 6-2-9-5/7-9 | 1 hit, $328.80 ($16.00) | 0 hit, $0.00 ($16.00) |
| 10/23 | Model | Pick 3 (b) top 2 | R4-R6 | 2,9 / 2,5 / 8,7 | 2,3 / 2,1 / 8,7 → 2,1 / 2,8 / 8,7 | 1-8-7 | 0 hit, $0.00 ($4.00) | 1 hit, $18.65 ($4.00) |
| 10/23 | Don | Pick 3 (a) top 1 | R3-R5 | 4 / 2 / 8 | 4 / 3 / 8 → 4 / 1 / 8 | 4-1-8 | 0 hit, $0.00 ($0.50) | 1 hit, $24.55 ($0.50) |
| 10/24 | Model | Pick 3 (b) top 2 | R4-R6 | 10,5 / 5,1 / 9,2 | 10,5 / 5,1 / 12,11 → 10,5 / 5,1 / 4,4 | 5-5-4 | 0 hit, $0.00 ($4.00) | 2 hit, $69.60 ($4.00) |
| 10/28 | Model | Pick 3 (a) top 1 | R2-R4 | 3 / 9 / 3 | 3 / 9 / 4 → 3 / 9 / 7 | 3-9-7 | 0 hit, $0.00 ($0.50) | 1 hit, $7.65 ($0.50) |
| 10/28 | Model | Pick 3 (b) top 2 | R2-R4 | 3,5 / 9,3 / 3,9 | 3,5 / 9,3 / 4,3 → 3,5 / 9,3 / 7,3 | 3-9-7 | 0 hit, $0.00 ($4.00) | 1 hit, $7.65 ($4.00) |
| 10/28 | Don | Pick 3 (b) top 2 | R1-R3 | 7,10 / 3,5 / 9,10 | 7,10 / 3,5 / 5,9 → 7,10 / 3,5 / 9,9 | 7-3-9 | 1 hit, $7.05 ($4.00) | 2 hit, $14.10 ($4.00) |
| 10/28 | Don | Pick 3 (b) top 2 | R2-R4 | 3,5 / 9,10 / 7,6 | 3,5 / 5,9 / 7,6 → 3,5 / 9,9 / 7,6 | 3-9-7 | 1 hit, $7.65 ($4.00) | 2 hit, $15.30 ($4.00) |
| 10/28 | Doug | Pick 3 (b) top 2 | R1-R3 | 7,9 / 3,10 / 9,10 | 7,9 / 3,10 / 5,9 → 7,9 / 3,10 / 9,9 | 7-3-9 | 1 hit, $7.05 ($4.00) | 2 hit, $14.10 ($4.00) |
| 10/28 | Doug | Pick 3 (b) top 2 | R2-R4 | 3,10 / 9,10 / 7,6 | 3,10 / 5,9 / 7,6 → 3,10 / 9,9 / 7,6 | 3-9-7 | 1 hit, $7.65 ($4.00) | 2 hit, $15.30 ($4.00) |
| 11/11 | Doug | Pick 3 (b) top 2 | R4-R6 | 8,2 / 6,5 / 5,6 | 8,2 / 6,5 / 5,2 → 8,2 / 6,5 / 5,5 | 2-5-5 | 1 hit, $41.15 ($4.00) | 2 hit, $82.30 ($4.00) |
| 11/21 | Model | Pick 3 (b) top 2 | R5-R7 | 3,2 / 1,4 / 9,5 | 3,11 / 1,4 / 11,9 → 3,2 / 1,4 / 9,9 | 3-1-9 | 1 hit, $13.25 ($4.00) | 2 hit, $26.50 ($4.00) |
| 11/21 | Model | Pick 3 (b) top 2 | R6-R8 | 1,4 / 9,5 / 4,2 | 1,4 / 11,9 / 4,5 → 1,4 / 9,9 / 4,2 | 1-9-2 | 1 hit, $11.50 ($4.00) | 2 hit, $23.00 ($4.00) |
| 11/21 | Don | Pick 3 (b) top 2 | R4-R6 | 5,9 / 2,3 / 1,3 | 5,9 / 2,3 / 1,5 → 5,9 / 2,3 / 1,1 | 5-3-1 | 1 hit, $9.00 ($4.00) | 2 hit, $18.00 ($4.00) |
| 11/21 | Don | Pick 3 (b) top 2 | R5-R7 | 2,3 / 1,3 / 1,9 | 2,3 / 1,5 / 1,9 → 2,3 / 1,1 / 1,9 | 3-1-9 | 1 hit, $13.25 ($4.00) | 2 hit, $26.50 ($4.00) |
| 11/21 | Don | Pick 3 (b) top 2 | R6-R8 | 1,3 / 1,9 / 4,2 | 1,5 / 1,9 / 4,2 → 1,1 / 1,9 / 4,2 | 1-9-2 | 1 hit, $11.50 ($4.00) | 2 hit, $23.00 ($4.00) |
| 11/21 | Don | Pick 4 (b) top 2 | R6-R9 | 1,3 / 1,9 / 4,2 / 2,10 | 1,5 / 1,9 / 4,2 / 2,10 → 1,1 / 1,9 / 4,2 / 2,10 | 1/5-7/9/11/12-2/5-5/10 | 1 hit, $30.65 ($8.00) | 2 hit, $61.30 ($8.00) |
| 11/21 | Don | Pick 5 (b) top 2 | R5-R9 | 2,3 / 1,3 / 1,9 / 4,2 / 2,10 | 2,3 / 1,5 / 1,9 / 4,2 / 2,10 → 2,3 / 1,1 / 1,9 / 4,2 / 2,10 | 3-1/5-7/9/11/12-2/5-5/10 | 1 hit, $103.50 ($16.00) | 2 hit, $207.00 ($16.00) |

Net change in return: model +$128.30 (Pick 3 (a) +$7.65, Pick 3 (b)
+$120.65), Don −$437.75, Doug +$73.35 (with +$30.00 in cost: Doug's 10/21 lists had one pick left
in a leg after a scratch, and now both count).

* **Lost under the track rule:** Don's 10/22 Pick 3s, Pick 4 ($205.15) and
  Pick 5 ($328.80), and his 10/17 R7–R9 Pick 3 (b).
  Each had hit only because a 3rd pick moved up past a scratched top-two
  pick. Under the track rule that slot ran as the favourite, and the
  favourite lost.
* **Gained:** tickets whose scratched pick ran as a winning favourite. They
  either hit for the first time (model 10/23, 10/24, 10/28; Don 10/23 (a)) or
  now pay twice (10/21 Doug, 10/28 Don and Doug, 11/11 Doug, 11/21 Don and
  model).

## By card

### 2026-10-10

| bet | Model hits | Model ROI |
|---|---|---|
| Win | 4/9 | +10.0% |
| Exacta box 2 | 2/9 | +83.9% |
| Trifecta box 3 | 0/9 | -100.0% |
| Superfecta box 4 | 1/9 | -56.8% |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% |
| Pick 3 (a) top 1 | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% |
| **all** | $196 → $62 | -68.2% |

### 2026-10-14

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 1/8 | +13.7% | 1/8 | -52.5% |
| Exacta box 2 | 0/8 | -100.0% | 1/8 | +63.7% |
| Trifecta box 3 | 0/8 | -100.0% | 0/8 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 0/8 | -100.0% |
| Super wheel 3/3/3/ALL | 0/8 | -100.0% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $180 → $18 | -89.9% | $180 → $34 | -81.3% |

### 2026-10-15

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 3/8 | +42.5% | 3/8 | +40.0% |
| Exacta box 2 | 2/8 | +53.1% | 1/8 | -46.9% |
| Trifecta box 3 | 0/8 | -100.0% | 0/8 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 0/8 | -100.0% |
| Super wheel 3/3/3/ALL | 0/8 | -100.0% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $183 → $47 | -74.2% | $183 → $31 | -83.2% |

### 2026-10-16

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 2/9 | -43.3% | 4/9 | +10.0% |
| Exacta box 2 | 0/9 | -100.0% | 2/9 | +58.3% |
| Trifecta box 3 | 0/9 | -100.0% | 1/9 | -38.1% |
| Superfecta box 4 | 0/9 | -100.0% | 1/8 | -41.2% |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% | 1/9 | -73.7% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $199 → $10 | -94.9% | $197 → $85 | -56.8% |

### 2026-10-17

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 5/10 | +51.0% | 4/10 | -7.0% |
| Exacta box 2 | 1/10 | -40.0% | 3/10 | +44.0% |
| Trifecta box 3 | 1/10 | -35.8% | 0/10 | -100.0% |
| Superfecta box 4 | 1/10 | -96.1% | 1/10 | -96.1% |
| Super wheel 3/3/3/ALL | 1/10 | -69.6% | 0/10 | -100.0% |
| Pick 3 (a) top 1 | 0/8 | -100.0% | 1/8 | +58.7% |
| Pick 3 (b) top 2 | 3/8 | +306.1% | 1/8 | -80.2% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $212 → $202 | -4.8% | $212 → $61 | -71.3% |

### 2026-10-21

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/8 | -40.0% | 3/8 | +13.7% | 3/8 | +18.8% |
| Exacta box 2 | 1/8 | -55.6% | 3/8 | +228.8% | 1/7 | -14.3% |
| Trifecta box 3 | 1/8 | -15.0% | 0/8 | -100.0% | 0/7 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 2/7 | +53.5% | 0/5 | -100.0% |
| Super wheel 3/3/3/ALL | 1/8 | +106.7% | 0/8 | -100.0% | 0/7 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% | 1/6 | +45.8% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $175 → $84 | -51.9% | $173 → $97 | -44.0% | $161 → $66 | -59.0% |

### 2026-10-22

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 1/8 | -67.5% | 2/8 | -43.8% | 2/8 | -43.8% |
| Exacta box 2 | 0/8 | -100.0% | 2/8 | +33.7% | 0/8 | -100.0% |
| Trifecta box 3 | 1/8 | -44.0% | 0/8 | -100.0% | 0/8 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 1/8 | +64.3% | 1/7 | +7.6% |
| Super wheel 3/3/3/ALL | 1/8 | -80.0% | 0/8 | -100.0% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $177 → $24 | -86.6% | $177 → $62 | -65.1% | $175 → $27 | -84.5% |

### 2026-10-23

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 0/9 | -100.0% | 2/9 | -27.8% | 2/7 | -15.7% |
| Exacta box 2 | 0/9 | -100.0% | 2/9 | **+17.8%** | 1/7 | -22.1% |
| Trifecta box 3 | 1/9 | -53.9% | 1/9 | -58.0% | 0/7 | -100.0% |
| Superfecta box 4 | 1/9 | -69.2% | 2/8 | -26.9% | 1/6 | **+25.8%** |
| Super wheel 3/3/3/ALL | 1/9 | -74.4% | 1/9 | -76.9% | 0/7 | -100.0% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 1/7 | **+601.4%** | 0/2 | -100.0% |
| Pick 3 (b) top 2 | 1/7 | -33.4% | 2/7 | **+176.1%** | 0/2 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 1/2 | **+781.2%** | 0/1 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | — | — |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | — | — |
| **all** | $195 → $45 | -76.8% | $192 → $309 | **+60.6%** | $105 → $41 | -61.1% |

### 2026-10-24

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 1/9 | -74.4% | 1/9 | -74.4% | 3/9 | **+22.2%** |
| Exacta box 2 | 1/9 | **+23.3%** | 0/9 | -100.0% | 1/9 | **+6.1%** |
| Trifecta box 3 | 1/9 | -6.7% | 0/9 | -100.0% | 2/9 | **+105.4%** |
| Superfecta box 4 | 2/9 | **+140.6%** | 0/9 | -100.0% | 1/8 | -36.8% |
| Super wheel 3/3/3/ALL | 1/9 | -54.0% | 0/9 | -100.0% | 2/9 | **+28.5%** |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 1/7 | **+148.6%** | 0/7 | -100.0% | 1/7 | **+44.5%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $192 → $186 | -3.5% | $192 → $5 | -97.6% | $190 → $183 | -3.7% |

### 2026-10-28

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/8 | -8.8% | 6/8 | **+71.2%** | 5/8 | **+28.8%** |
| Exacta box 2 | 1/8 | -58.1% | 3/8 | **+34.4%** | 1/8 | -50.6% |
| Trifecta box 3 | 1/8 | -49.6% | 1/8 | -44.0% | 0/8 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 0/7 | -100.0% | 0/6 | -100.0% |
| Super wheel 3/3/3/ALL | 1/8 | **+4.6%** | 1/8 | -69.3% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 1/6 | **+155.0%** | 2/6 | **+390.0%** | 2/6 | **+390.0%** |
| Pick 3 (b) top 2 | 1/6 | -68.1% | 2/6 | **+22.5%** | 2/6 | **+22.5%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $180 → $78 | -56.6% | $178 → $115 | -35.3% | $176 → $73 | -58.7% |

* Don's and Doug's Pick 3 (a) hits were the same two tickets: their #1s were
  the same horses in R1–R4 (7, 3, 9, 7), so R1–R3 7-3-9 ($7.05) and R2–R4
  3-9-7 ($7.65) hit for both. Doug's real R2–R4 Pick 3 bet (3 / 9 / 3,7,9)
  cashed the same $7.65. *Re-graded 11/21:* the (a) tickets still hit. Their
  R3 #1 as made was #5 (scratched), who runs as the favourite #9, the winner.
  Their R1–R3 and R2–R4 (b) tickets now pay twice ($14.10, $15.30), because
  they held both #5 and #9 in R3. The model's R2–R4 Pick 3
  tickets now hit ($7.65 each): its scratched R4 #1 #4 Clearly Colossal runs
  as the favourite #7.
* Both late Pick 4s died in R5 for everyone: #5 Tarkington Girl won at
  45.2-1 (model 7th of 9, Don and Doug did not have her).
* Model super wheel hit R2 (3-5-2-8, $29.51 on a $4.20 wheel). The model's
  R4 pick list lost its #1 (#4 Clearly Colossal, vet scratch) and its
  new #1 #3 Z's Guitar ran last.

### 2026-10-29

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 1/8 | -27.5% | 2/8 | -42.5% | 2/8 | -2.5% |
| Exacta box 2 | 0/8 | -100.0% | 0/8 | -100.0% | 1/8 | **+16.9%** |
| Trifecta box 3 | 0/8 | -100.0% | 1/8 | **+0.2%** | 1/7 | **+14.5%** |
| Superfecta box 4 | 1/8 | **+153.5%** | 0/8 | -100.0% | 0/6 | -100.0% |
| Super wheel 3/3/3/ALL | 0/8 | -100.0% | 1/8 | -64.6% | 1/7 | -58.9% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $178 → $60 | -66.1% | $178 → $42 | -76.2% | $167 → $67 | -59.5% |

* Model super box hit R3 (8-10-2-3 → 10-3-8-2, $48.68 on $2.40). It only
  hit because the reranker lifted #3 Bandit's Escape (2nd at 21.1-1) from
  7th to 4th; the base-only top four would have missed R3 but hit R7
  (4-7-6-5 → 5-4-7-6, $9.13), where the reranked top four (7-4-6-3) missed.
* Don's and Doug's R7 picks (7-4-5 and 4-5-7) both hit the trifecta box
  (5-4-7, $24.05) and the super wheel ($9.13). Doug's R7 top two 4-5 hit the
  exacta box ($18.70).
* All three missed R1 (#8 Sunnyday Lightning, 4.3-1) and R4 (#2 Jailhouse
  Religion, 30.1-1). The consensus #1s R1 #7 Gently (5th, 1.7-1 fav) and R6
  #4 Takethe Hint (3rd, 1.5-1 fav) both lost.
* Don's real LP4 ticket (R5–R8, 48 combos, $24) hit 7-2-5-5 for $150.15;
  the replay's Pick 4 (b) uses his top two per leg and missed R5 (2-3).

### 2026-10-30

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/9 | -40.0% | 3/9 | **+14.4%** | 2/9 | -40.0% |
| Exacta box 2 | 0/9 | -100.0% | 1/9 | **+8.3%** | 1/9 | **+8.3%** |
| Trifecta box 3 | 0/9 | -100.0% | 2/9 | **+161.9%** | 0/9 | -100.0% |
| Superfecta box 4 | 0/9 | -100.0% | 0/9 | -100.0% | 0/7 | -100.0% |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% | 2/9 | **+193.8%** | 0/9 | -100.0% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $202 → $11 | -94.6% | $202 → $215 | **+6.6%** | $197 → $30 | -84.6% |

* **The model's top two missed the exacta in all 9 races**, R9 included:
  its R9 top two were 5-2 (#2 Kama Can 37.9 vs #10 Captain Junuh 37.7, 0.2pp
  apart). Don's and Doug's R9 top two 5-10 hit ($19.50).
* Don's top three hit the trifecta box and the super wheel in R1 (1-9-6,
  $12.20 / $6.58) and R5 (3-10-1, $58.50 / $97.42); those two races carry his
  +6.6% night.
* The early Pick 4 (R2–R5) and early Pick 5 (R1–R5) paid only to 3 of 4 and
  4 of 5; no source's top two reached that many (Don's had 2 of 4). R2 (#6
  at 27.7-1, model last) and R4 (#5 at 17.4-1) broke them. The R2–R4 Pick 3
  paid only `ALL`-leg two-of-three combos, which no source's top two hit.
* The model's R8 top two (5-4) died at the start: #4 Copy This lost the
  rider.

### 2026-11-04

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 4/8 | **+31.2%** | 3/8 | **+10.0%** | 3/8 | -30.0% |
| Exacta box 2 | 1/8 | -45.6% | 2/8 | **+103.8%** | 0/8 | -100.0% |
| Trifecta box 3 | 1/8 | -34.6% | 3/8 | **+166.9%** | 1/8 | -34.6% |
| Superfecta box 4 | 0/8 | -100.0% | 0/6 | -100.0% | 0/5 | -100.0% |
| Super wheel 3/3/3/ALL | 1/8 | -39.8% | 3/8 | **+151.7%** | 1/8 | -39.8% |
| Pick 3 (a) top 1 | 1/6 | **+61.7%** | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 3/6 | **+279.0%** | 1/6 | -79.8% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 1/2 | **+631.6%** | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 1/2 | **+541.9%** | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $179 → $480 | **+167.8%** | $174 → $187 | **+7.3%** | $172 → $43 | -74.9% |

* **The model's best replay night of the meet** (+167.8%), carried by its
  top two per leg hitting the early Pick 4 (8-4 / 1-9 / 6-3 / 5-1 →
  8-1/2-3-5, $117.05 on $16) and early Pick 5 (with R1 7-1, $205.40 on
  $32), plus 4 #1 winners. Don's real EP4 ticket hit the same $117.05.
* Don's top three hit the trifecta box and super wheel in R1, R2 and R5
  (R1 is after the race; his R5 trio 5-9-1 only formed because his #1 #2
  Grazed was scratched). His top two hit the exacta in R2 (8-5, $10.10)
  and R5 (5-9, $22.50).
* The late Pick 4 ($8,068.25) and late Pick 5 (paid to 4 of 5) died for
  everyone in R7 (#7 at 17.8-1) and R8 (#9 at 24.1-1, the model's last).

### 2026-11-05

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/8 | **+20.0%** | 3/8 | **+20.0%** | 1/8 | -28.7% |
| Exacta box 2 | 2/8 | **+83.7%** | 1/8 | -73.1% | 3/8 | **+231.9%** |
| Trifecta box 3 | 0/8 | -100.0% | 1/8 | **+235.0%** | 1/7 | -7.6% |
| Superfecta box 4 | 1/8 | -35.8% | 1/7 | **+283.0%** | 0/6 | -100.0% |
| Super wheel 3/3/3/ALL | 0/8 | -100.0% | 1/8 | **+290.7%** | 1/7 | **+215.4%** |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 0/6 | -100.0% | 1/6 | -7.5% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $174 → $61 | -65.1% | $172 → $255 | **+48.3%** | $165 → $170 | **+3.4%** |

* **First card with name matching ON** (one card; see the 11/05 review).
* The model's top two hit the exacta in **R5** (2-3, $4.30) and **R7** (1-6
  → 6-1, $25.10), and its top four hit the R8 superfecta box (2-3-6-5 →
  2-5-3-6, $12.32). Its top three missed every trifecta: in R1 its #2 #2
  Josan (bled, pulled up) took a spot, and R7's #3 was #7 I Forgot the Time
  (5th), not #2 Wave Maker (3rd).
* **Don +48.3% on the night**: his top three were the R1 trifecta
  (3-1-4 → 1-4-3, $80.40 tri / $86.74 super wheel) and his top four the R7
  superfecta (1-2-8-6 → 6-1-2-8, $64.35). His real EP4 and LP4 tickets both
  missed (see the review).
* Doug's top two hit the exacta in R2 (2-10 → 10-2, $23.70), R5 (3-2 → 2-3,
  $4.30, after #6 scratched) and R7 (6-1, $25.10); his R7 top three made the
  super wheel ($64.35), and his top two per leg hit the R5–R7 Pick 3 (3-2 /
  2-5 / 6-1 → 2-5-6, $22.20).
* Every early Pick 4/5 (b) ticket died by R3: the model's Pick 5 in R1 (#1
  Zippy Toga at 5.3-1, its 6th), the model's and Don's in R2 (#10
  Quikonthetrigger at 6.3-1; Doug had him 2nd), Doug's in R3 (#5 First Flame
  at 5.8-1). The late Pick 4 (b) died in R6 for the model and Don (#5
  Eskenforaveand Ak at 7.5-1); Doug's (3-2 / 2-5 / 6-1 / 5-1) got through
  three legs and died in R8 (#2 Cassy Cassy). His late Pick 5 died in R4.

### 2026-11-06

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/9 | -52.2% | 4/9 | **+6.7%** | 3/9 | -27.8% |
| Exacta box 2 | 1/9 | -59.4% | 1/9 | -49.4% | 0/9 | -100.0% |
| Trifecta box 3 | 2/9 | **+125.7%** | 2/9 | **+43.1%** | 1/9 | **+8.5%** |
| Superfecta box 4 | 1/9 | -70.3% | 3/7 | **+535.5%** | 2/9 | **+32.1%** |
| Super wheel 3/3/3/ALL | 2/9 | **+39.9%** | 2/9 | -28.2% | 1/9 | -49.5% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $196 → $125 | -36.1% | $191 → $195 | **+2.1%** | $196 → $86 | -56.2% |

* Second card with name matching ON (see the 11/06 review).
* The model's top three hit the trifecta in **R1** (8-7-6 → 6-7-8, $51.60;
  top-3 wheel $35.56) and **R2** (4-5-1 in order, $9.35), and its top two and
  top four were the R2 exacta ($7.30) and superfecta ($6.41). R2 was the
  only race where all four of its top four ran 1-2-3-4.
* **Don's top four hit the superfecta box three times**: R7 (4-5-8-1 in
  order, $15.14), R8 (5-8-9-1 → 1-8-5-9, $78.24; his 4th pick #1 Heavenly
  Dream won at 16.2-1) and R9 (2-1-7-10 → 1-7-10-2, $13.39). R2 and R4 had
  three picks left after scratches (his R2 #1 #6 late, his R4 #3 in the
  morning), so his super box ran in 7 races.
* Doug's top four hit the R7 and R9 superfecta boxes ($15.14, $13.39) and
  his top three the R7 trifecta ($29.30).
* Every Pick 4/5 (b) ticket missed. Early Pick 5: all three died in R1 (#6
  Sue's Little Zing, 5.2-1). Early Pick 4: the model and Doug died in R3 (#1
  Essential George, the 1.4-1 favourite: the model's 3rd, not on Doug's
  list); Don's got to R4 (#11 Jabran, 12.8-1). Late Pick 4 and Pick 5: all
  three died in R6 (#5 Loudermilk, 3.8-1), except Doug's late Pick 5, which
  died in R5 (#1 Wild Bert).

### 2026-11-07

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 1/9 | -71.1% | 2/9 | -21.1% | 2/9 | +0.0% |
| Exacta box 2 | 0/9 | -100.0% | 0/9 | -100.0% | 2/9 | **+107.2%** |
| Trifecta box 3 | 0/9 | -100.0% | 1/9 | **+87.0%** | 0/8 | -100.0% |
| Superfecta box 4 | 0/9 | -100.0% | 1/6 | **+152.8%** | 1/6 | **+620.5%** |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% | 1/9 | **+26.4%** | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% | 0/7 | -100.0% | 1/7 | **+10.5%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $195 → $5 | -97.3% | $188 → $138 | -26.7% | $182 → $190 | **+4.2%** |

* Third card with name matching ON (see the 11/07 review). Seven of nine favourites
  lost; the model's only #1 winner was R6 #5 Highland Creek ($5.20).
* **The model hit nothing beyond that win**: no exacta, trifecta, super box
  or wheel. Its top four had three of the first four in R1, R2, R6 and R7,
  but never the top three.
* **Don's top four hit R8** (3-9-1-10 → 1-3-9-10): trifecta box $50.50,
  super box and wheel $36.41. Three races had three picks left after
  scratches (R6 #1, R7 #6, R9 #9), so his super box ran in 6.
* **Doug's top four hit the R1 superfecta box** (5-2-6-10 → 10-5-2-6,
  $103.75), his top two the R2 (8-1, $9.30) and R8 (1-3, $28.00) exactas,
  and his top two the R6–R8 Pick 3 (5-7-1, $30.95). His R2 #1 (#9) and 4th
  (#7) both scratched, leaving two picks there.
* Every Pick 4/5 ticket missed. Early Pick 5 (10-8-8-8-1, $9,595.25): all
  three died in R1 (#10 Midnight Breeze, 4.8-1). Early Pick 4 (8-8-8-1,
  $1,945.35): the model and Don died in R2 (#8 Beamer, the 1.5-1 favourite,
  was neither's top two); Doug's got to R3 (#8 Roadster Runner, 14.4-1).
  Late Pick 4 (5-7-1-2, $638.20): the model and Don died in R7 (#7 Red
  Roadster); Doug's got to R9 (#2 Karsyn's Ocean, 9.0-1). Late Pick 5
  (1-5-7-1-2, $2,817.35): the model and Doug died in R5, Don in R7.

### 2026-11-11

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 4/8 | **+50.0%** | 3/8 | **+65.0%** | 2/8 | -16.2% |
| Exacta box 2 | 0/8 | -100.0% | 3/8 | **+159.4%** | 3/8 | **+63.1%** |
| Trifecta box 3 | 0/8 | -100.0% | 1/8 | -74.8% | 0/8 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 2/8 | -30.5% | 0/6 | -100.0% |
| Super wheel 3/3/3/ALL | 0/8 | -100.0% | 1/8 | -83.8% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 0/6 | -100.0% | 3/6 | **+724.4%** | 2/6 | **+533.5%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 1/2 | **+1016.2%** | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $179 → $24 | -86.6% | $179 → $468 | **+162.1%** | $174 → $192 | **+10.2%** |

* Fifth card with name matching ON. The model's #1 won 4 of 8 ($24.00 on $16)
  but **its top two, three and four missed every exotic**: in every race at
  least one of its top three ran out of the money.
* **Don's late Pick 4 (b) ticket hit: $178.60** (R5 9-5, R6 5-6, R7 2-1, R8
  6-4 → 5-5-1-6). His real LP4 ticket (5-6-9 / 1-5-6 / 1-2-3 / 4-6) hit the
  same pool ($178.60 on $27, see the 11/11 review). His R7 second pick #1
  Yockey's Drivethru (5.1-1) carried both; the model had that horse last of
  7.
* Don's top two hit the R1 ($8.00), R2 ($22.00) and R3 ($11.50) exactas, his
  top four the R6 ($9.06) and R8 ($4.29) superfectas, and his top three the
  R8 trifecta ($6.05). Three Pick 3 (b) hits: R1–R3 $64.30, R5–R7 $64.70,
  R6–R8 $68.85.
* Doug's top two hit the R1, R3 and R8 exactas; his Pick 3 (b) hit R3–R5
  ($69.75) and R4–R6 ($41.15; *re-graded 11/21:* $82.30, two combinations,
  because his scratched R6 #2 runs as the favourite #5, who won). His super box ran in 6 races (R4 #9 and R6 #2
  scratched).
* Every model Pick ticket missed: early Pick 5 died in R1 (#4 He's Readyto
  Win, the model's 3rd), early Pick 4 in R2 (#8 Traitour, 7.1-1, the model's
  9th of 10), late Pick 5 in R4 (#2 Field Study, 3rd) and late Pick 4 in R7
  (#1 Yockey's Drivethru, last of 7).

### 2026-11-12

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/8 | -23.8% | 3/8 | -20.0% | 5/8 | **+43.8%** |
| Exacta box 2 | 2/8 | -35.0% | 3/8 | **+50.0%** | 2/8 | -26.2% |
| Trifecta box 3 | 2/8 | -59.6% | 3/8 | **+24.2%** | 0/8 | -100.0% |
| Superfecta box 4 | 2/8 | -46.4% | 1/7 | -57.8% | 1/8 | -97.0% |
| Super wheel 3/3/3/ALL | 2/8 | -71.5% | 3/8 | -28.7% | 0/8 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 1/6 | **+273.3%** |
| Pick 3 (b) top 2 | 1/6 | -72.3% | 6/6 | **+137.3%** | 3/6 | **+34.2%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 2/2 | **+166.2%** | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 2/2 | **+275.0%** | 0/2 | -100.0% |
| **all** | $174 → $55 | -68.1% | $171 → $309 | **+80.1%** | $174 → $79 | -54.7% |

* Sixth card with name matching ON. The model's #1 won 3 of 8 ($12.20 on
  $16) and hit the board in 7. Its top three hit the R3 and R8 trifectas
  ($2.25, $7.45; the same races as its two super-wheel hits), its top four
  the R3 ($0.57) and R4 ($9.72) superfectas, and its top two the R3 ($2.60)
  and R6 ($7.80) exactas. In R2 and R5 the reranker took the #1 off the
  eventual winner (see the 11/12 review).
* **Don's top two hit every Pick (b) ticket**: all six Pick 3s, both Pick 4s
  (early $27.15, late $15.45) and both Pick 5s (early $51.90, late $68.10).
  His real EP4 and LP4 tickets hit the same two Pick 4 pools. His top two
  hit the R2, R3 and R4 exactas and his top three the R2, R6 and R8
  trifectas.
* Doug's #1 won 5 of 8 ($23.00 on $16). His top two hit the R3 and R4
  exactas; his Pick 3 (a) hit R3–R5 ($11.20) and his Pick 3 (b) hit R3–R5,
  R4–R6 ($11.85) and R5–R7 ($9.15).
* The model's Pick 3 (b) hit R1–R3 ($6.65). Every other model Pick ticket
  died in R4 (#2 Luvto Win, 1.6-1 fav, the model's 3rd), R5 (#4 Shred It Up,
  0.9-1 fav, the base #1 that the reranker dropped to 3rd) or R7 (#8 Timeto
  Party, 1.9-1 fav, 4th).

### 2026-11-13

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/9 | -45.6% | 2/9 | -35.6% | 4/9 | **+18.9%** |
| Exacta box 2 | 1/9 | -65.6% | 1/9 | -65.6% | 1/9 | -65.6% |
| Trifecta box 3 | 1/9 | -76.3% | 0/9 | -100.0% | 2/9 | **+3.9%** |
| Superfecta box 4 | 0/9 | -100.0% | 0/7 | -100.0% | 0/8 | -100.0% |
| Super wheel 3/3/3/ALL | 1/9 | -70.9% | 0/9 | -100.0% | 2/9 | -15.1% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 1/7 | **+342.5%** | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $193 → $154 | -20.2% | $188 → $18 | -90.5% | $191 → $79 | -58.8% |

* Seventh card with name matching ON. **Don's picks were posted after the
  results** and added 11/14 on Doug's confirmation (first logged as missing).
  The model's #1 won 2 of 9 ($9.80 on $18) and hit
  the board in 7. Its top two hit the R6 exacta ($6.20) and the R5–R7 Pick 3
  ($123.90: R5 #1 Asaasy, its 2nd at 24.4-1, then R6 and R7); its top three
  hit the R9 trifecta ($6.40). Its early Pick 4 and Pick 5 tickets died in R3
  or earlier (R1 winner #2 Lady Calypso was its 5th, R3 winner #2 Brother Ron
  its 6th); the late ones in R8 (#5 Miss Metoyer, its 7th).
* Doug's #1 won 4 of 9 ($21.40 on $18). His top two hit the R6 exacta
  ($6.20); his top three the R1 ($21.65) and R9 ($6.40) trifectas. He had no
  Pick hits.
* Don's #1 won 2 of 9 (R4 #7 Sounds Like Power $8.00, R9 #9 Vekowin $3.60;
  $11.60 on $18). His top two hit the R6 exacta ($6.20); nothing else. His
  early Pick tickets died in R1 (#2 Lady Calypso, not in his four) or R3 (his
  #1 #6 Heat of Battle unseated his rider), the late ones in R8 (#5 Miss
  Metoyer). R3 and R9 had three picks after the #11 scratches, so no super
  box there.

### 2026-11-14

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/11 | -46.4% | 1/11 | -64.5% | 0/11 | -100.0% |
| Exacta box 2 | 0/11 | -100.0% | 1/11 | **+41.8%** | 2/11 | **+63.2%** |
| Trifecta box 3 | 0/11 | -100.0% | 0/11 | -100.0% | 0/11 | -100.0% |
| Superfecta box 4 | 1/11 | **+284.2%** | 0/10 | -100.0% | 0/11 | -100.0% |
| Super wheel 3/3/3/ALL | 0/11 | -100.0% | 0/11 | -100.0% | 0/11 | -100.0% |
| Pick 3 (a) top 1 | 0/9 | -100.0% | 0/9 | -100.0% | 0/9 | -100.0% |
| Pick 3 (b) top 2 | 0/9 | -100.0% | 0/9 | -100.0% | 0/9 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $228 → $113 | -50.2% | $225 → $39 | -82.7% | $228 → $36 | -84.2% |

* Eighth card with name matching ON. All three sources sent picks before
  post. Scratches R2 #3, R7 #1 Watering (the model's base #1 and Don's #1;
  Don's R7 has three picks, so no super box there) and R9 #2.
* **The model's top four hit the R1 superfecta box ($101.43 for $0.10):**
  1-4-3-6 against 3-4-6-1, with its #1 Footprint (1.3-1 fav) 4th. Its #1 won
  2 of 11 (R4 Bearcat $4.00, R10 Dromas $7.80; $11.80 on $22). No exacta,
  trifecta or wheel hits. Its Pick 4 and Pick 5 tickets died in R1 (#3 Brock's Boy, its
  3rd), R2 (#4 Creole Lady, its 4th) or R9 (#1 Mr. Brad's Cowboy, its 4th at
  13.7-1); the top two held the winner in R4, R7, R8 and R10 only.
* Don's #1 won 1 of 11 (R7 #6 Madison Rae, $7.80, after his #1 Watering
  scratched). His top two hit the R11 exacta ($31.20).
* Doug's #1 won none of 11. His top two hit the R7 ($9.80) and R8 ($26.10)
  exactas.
* R5 (#3 First Class Harlow, 26.4-1) and R9 (#1 Mr. Brad's Cowboy, 13.7-1,
  over the 0.5-1 favourite Romeo Spikes, everyone's #1) beat all three.

### 2026-11-18

| bet | Model hits | Model ROI | Don hits | Don ROI |
|---|---|---|---|---|
| Win | 1/7 | -72.9% | 2/7 | -45.7% |
| Exacta box 2 | 1/7 | -71.4% | 1/7 | -71.4% |
| Trifecta box 3 | 0/7 | -100.0% | 1/7 | -66.9% |
| Superfecta box 4 | 1/7 | -68.2% | 0/5 | -100.0% |
| Super wheel 3/3/3/ALL | 0/7 | -100.0% | 1/7 | -76.6% |
| Pick 3 (a) top 1 | 0/3 | -100.0% | 0/3 | -100.0% |
| Pick 3 (b) top 2 | 0/3 | -100.0% | 0/3 | -100.0% |
| Pick 4 (a) top 1 | 0/1 | -100.0% | 0/1 | -100.0% |
| Pick 4 (b) top 2 | 0/1 | -100.0% | 0/1 | -100.0% |
| Pick 5 (a) top 1 | 0/1 | -100.0% | 0/1 | -100.0% |
| Pick 5 (b) top 2 | 0/1 | -100.0% | 0/1 | -100.0% |
| **all** | $127 → $13 | -89.7% | $122 → $24 | -80.5% |

* Ninth card with name matching ON. **Doug did not handicap 11/18** (logged as
  missing, no consensus races). Don's picks arrived 4:38 PM, before the
  4:42 first post. **R6 was cancelled** (management decision), so the card
  has 7 graded races; the Pick 3 R5–R7 / R6–R8, the Pick 4 R5–R8 and the
  Pick 5 R4–R8 ran with an `ALL` R6 leg and are left out.
* Scratches R1 #8 Adieu Aces (Don's #3), R2 #10, #11 Seeking Aces (the
  model's #1 and Don's #2, also-eligible), #12, R3 #5, R4 #11, #12, R5 #4,
  R7 #6, R8 #11.
* **The model's top four hit the R1 superfecta box ($5.34 for $0.10)** and its
  top two the R1 exacta ($4.00): 1-9-4-5 against 9-1-5-4. Its #1 won 1 of 7
  (R7 Rhone Valley, $3.80), placed 2nd in R1, R2 and R5.
* Don's #1 won 2 of 7 (R1 #9 Rocketeightyeight $3.80, R7 #2 Rhone Valley
  $3.80). His top three hit the R1 trifecta ($6.95) and wheel ($5.34).
* Long shots beat both sources in R3 (#10 Secret Hint 12.1-1, the model's
  last of 9), R4 (#4 Tiffany's Ferrari 12.2-1) and R5 (#6 Kissesfor Cooper
  23.0-1).

### 2026-11-19

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 5/8 | **+71.2%** | 3/8 | **+63.7%** | 1/7 | -72.9% |
| Exacta box 2 | 0/8 | -100.0% | 1/8 | **+27.5%** | 1/7 | -67.9% |
| Trifecta box 3 | 2/8 | **+253.5%** | 1/8 | **+47.1%** | 0/7 | -100.0% |
| Superfecta box 4 | 0/8 | -100.0% | 1/7 | -7.3% | 1/7 | **+67.4%** |
| Super wheel 3/3/3/ALL | 2/8 | **+82.1%** | 1/8 | **+739.1%** | 0/7 | -100.0% |
| Pick 3 (a) top 1 | 1/6 | **+308.3%** | 0/6 | -100.0% | 0/5 | -100.0% |
| Pick 3 (b) top 2 | 1/6 | -49.0% | 0/6 | -100.0% | 0/5 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| **all** | $176 → $180 | **+2.4%** | $174 → $299 | **+72.0%** | $143 → $36 | -74.5% |

* Tenth card with name matching ON. Doug's R1 picks (8-5-6-7) were sent at
  4:56 PM, after the 4:40 post: reference only, not graded (R1 would have
  been a three-way consensus on #8 All Star Tout, who won). His R2 picks were
  sent about 9 minutes before post and R3–R8 at 5:05: graded.
* Scratches R3 #1 Uncle Eugene, R4 #7 Highstakes Hustler, R7 #3 Same Play
  (the model's 2nd), R8 #1 Izzy's Baby Boy, #6 Beach Blanket (Don's 4th).
  R2 #1 Don'tstopthaspirit pulled up (DNF).
* **The model's #1 won 5 of 8** (R1, R3, R4, R5, R7; $27.40 on $16) and was
  ITM in 7. Its top three hit the R4 and R7 trifectas ($53.10, $31.75) and
  wheels. No exacta, no superfecta box.
* **Don's top three hit the R8 wheel ($201.39 for $0.10, the 9-5-4-10
  superfecta) and trifecta ($35.30)**, his top four the R7 superfecta box
  ($15.57), his top two the R8 exacta ($20.40). Both his real Pick 4 tickets
  hit too (graded in the card review, not here).
* Doug's top four hit the R4 superfecta box ($28.13) and his top two the R5
  exacta ($4.50); his #1 won 1 of 7 (R3 Debriseason).

### 2026-11-20

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 2/9 | -36.7% | 1/9 | -76.7% | 2/5 | **+46.0%** |
| Exacta box 2 | 1/9 | -50.0% | 2/9 | -56.7% | 0/5 | -100.0% |
| Trifecta box 3 | 2/9 | -65.4% | 2/8 | **+16.7%** | 0/5 | -100.0% |
| Superfecta box 4 | 1/9 | -72.5% | 1/7 | -26.3% | 1/5 | -35.2% |
| Super wheel 3/3/3/ALL | 2/9 | -72.7% | 2/8 | -43.3% | 0/5 | -100.0% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/3 | -100.0% |
| Pick 3 (b) top 2 | 0/7 | -100.0% | 0/7 | -100.0% | 0/3 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/1 | -100.0% |
| **all** | $194 → $43 | -77.7% | $183 → $66 | -63.7% | $101 → $22 | -77.9% |

* Tenth card with name matching ON (the 11/19 note above says tenth; it was
  the ninth). Doug did not handicap R1–R4 (missing, skipped); his R5–R9
  picks were sent at 6:21 PM, before the 6:43 R5 post: graded.
* Scratches R2 #2 Tough Love Torres and #9 Welcometomyholiday (Don's 4th and
  3rd), R6 #6 Flashy Lover (Don's 2nd), R7 #11/#12 and R9 #11 (also-eligibles).
  R3 #4 Gallabye refused and walked off (DNF). **R7: dead heat for 4th**
  (#3 Go Easy, #5 Life's Ride); no source's superfecta ticket had 9-2-6.
* **The model's #1 was ITM in all 9 races** but won only 2 (R6 Time to Tell,
  R7 Seeking Aces; $11.40 on $18). Its top three hit the R1 ($5.95) and R8
  ($3.40) trifectas and wheels, its top four the R1 superfecta box ($5.95),
  its top two the R4 exacta ($9.00).
* **Don's top three hit the R8 and R9 trifectas ($3.40, $24.60) and wheels**,
  his top four the R9 superfecta box ($12.38), his top two the R1 and R8
  exactas ($4.00, $3.80). His real LP4 ticket hit for $75.60 (graded in the
  card review, not here).
* Doug's #1 won R8 (#6 Lady Orient, $4.20) and R9 (#10 Be Back Again,
  $10.40): +46.0% on 5 win bets. His top four hit the R6 superfecta box
  ($7.77).

### 2026-11-21

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/9 | **+3.3%** | 3/9 | -35.6% | 1/9 | -67.8% |
| Exacta box 2 | 3/9 | -20.0% | 4/9 | **+42.2%** | 3/9 | **+120.0%** |
| Trifecta box 3 | 1/9 | -70.9% | 2/9 | -27.2% | 2/9 | -27.2% |
| Superfecta box 4 | 3/9 | -49.0% | 1/5 | -58.5% | 1/3 | -30.8% |
| Super wheel 3/3/3/ALL | 1/9 | -82.0% | 2/9 | -78.1% | 2/9 | -78.1% |
| Pick 3 (a) top 1 | 1/7 | **+278.6%** | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 3/7 | **+108.9%** | 4/7 | **+215.7%** | 2/7 | **+15.7%** |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 1/2 | **+283.1%** | 1/2 | **+91.6%** |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 1/2 | **+546.9%** | 0/2 | -100.0% |
| **all** | $194 → $129 | -33.6% | $184 → $425 | **+130.6%** | $179 → $139 | -22.4% |

* Eleventh card with name matching ON. Doug's picks were sent at 8:22 AM,
  before post: all 9 graded.
* 14 scratches: R1 #6 Flashy Rich Deal (re-entered; Don's and Doug's #1),
  R2 #7, R3 #9, R4 #1 Ry Ry (vet; the model's 2nd), #11 and #12 (AEs), R5 #11
  Louisiana Native (the model's 2nd) and #12 (AEs), R6 #5, R7 #7, #11 Uxmal
  (AE; the model's #1) and #12, R8 #5 Double Salty (vet; the model's 2nd),
  R9 #5. Lists re-ranked among runners.
* **The model's #1 won 3 (R5 Ole Mister, R6 Miss River Rat, R7 Simplexity:
  $18.60 on $18, +3.3%) and was ITM in 7 of 9.** Its top two hit the R2, R4
  and R8 exactas ($4.90, $5.10, $4.40), its top three the R2 trifecta and
  wheel, its top four the R2, R8 and R9 superfecta boxes.
* **Don's and Doug's top-two Pick 4 (b) tickets both hit the late Pick 4
  ($30.65)**, and Don's the late Pick 5 ($103.50). *Re-graded 11/21:* Don's
  R6 top two as made were #1 and #5. #5 Beulah K scratched and runs as the
  favourite #1, so his late Pick 4 pays $61.30 and his late Pick 5 $207.00
  (two combinations each), and his R4–R6, R5–R7 and R6–R8 Pick 3s pay double.
  Uxmal (R7 #11, scratched) runs as the favourite #9, so the model's R5–R7
  and R6–R8 Pick 3 (b) tickets pay double ($26.50, $23.00). Doug's top two hit the R7
  exacta ($30.30). Don's real LP4 ticket hit too (graded in the card review).
* The late Pick 4 R6 leg was `1/5` (#5 Beulah K scratched; the post-time
  favourite #1 won). *Re-graded 11/21:* under the track rule a list holding #5
  doubles (above).

### 2026-11-24

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/8 | **+10.0%** | 3/8 | -2.5% | 4/8 | **+35.0%** |
| Exacta box 2 | 0/8 | -100.0% | 0/8 | -100.0% | 1/8 | -43.1% |
| Trifecta box 3 | 1/8 | -44.8% | 2/8 | -5.0% | 1/8 | -71.5% |
| Superfecta box 4 | 2/8 | -2.8% | 2/8 | **+3.9%** | 0/8 | -100.0% |
| Super wheel 3/3/3/ALL | 1/8 | -73.8% | 2/8 | -12.5% | 1/8 | -80.3% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 0/6 | -100.0% | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 1/6 | -21.7% | 1/6 | -21.7% | 0/6 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $175 → $74 | -57.5% | $175 → $97 | -44.5% | $175 → $42 | -76.0% |

* Twelfth card with name matching ON. All three sources sent picks before
  post (Doug 8:08 AM). Three scratches (R3 #7, R4 #5, R6 #6), none on any
  list.
* The model's #1 won 3 (R1 Ripple's Rocket, R7 Brisa Veloz, R8 Piastri:
  $17.60 on $16, +10.0%) and was ITM in 5 of 8. Its top four hit the R2 and
  R3 superfecta boxes ($12.69, $5.98) and its top three the R3 trifecta
  ($13.25) and wheel. Its top-two R1–R3 Pick 3 hit ($18.80).
* R6 was won by #4 Husker Butch at 37.1-1 (model 6th of 8; trifecta
  $575.00): no list had him, so every R6 Pick ticket lost.

### 2026-11-25

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 4/8 | **+2.5%** | 5/8 | **+53.8%** | 2/8 | -58.8% |
| Exacta box 2 | 3/8 | **+15.0%** | 2/8 | -9.4% | 2/8 | -37.5% |
| Trifecta box 3 | 4/8 | **+84.2%** | 0/7 | -100.0% | 0/7 | -100.0% |
| Superfecta box 4 | 2/8 | -63.3% | 0/4 | -100.0% | 1/5 | -49.2% |
| Super wheel 3/3/3/ALL | 4/8 | **+64.6%** | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (a) top 1 | 0/6 | -100.0% | 1/6 | **+106.7%** | 0/6 | -100.0% |
| Pick 3 (b) top 2 | 3/6 | **+27.7%** | 2/6 | -2.1% | 1/6 | -48.3% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 1/2 | **+13.7%** | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 1/2 | **+94.8%** | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $174 → $234 | **+34.1%** | $161 → $69 | -57.2% | $163 → $35 | -78.5% |

* Thirteenth card with name matching ON. All three sources sent picks before
  post (Don 11:39 AM, Doug 11:48 AM; model run 11:37). Six scratches: R2 #3
  Wewela (Doug's #1, the model's 3rd) and #7, R4 #6, R6 #4, R8 #11 and #12
  (AEs).
* **The model's #1 won 4 (R2, R3, R5, R7) and was ITM in 7 of 8.** Its top
  three hit four trifectas (R1 $10.75, R2 $3.95, R6 $18.10, R7 $11.40) and
  four wheels; its top two the R2, R3 and R7 exactas.
* **The model's top-two early Pick 4 ($18.20) and early Pick 5 ($62.35)
  both hit**: the R2 leg was `3/6/7` (#3 and #7 scratched; the post-time
  favourite #6 won), and the model's top two as made were #6 and #1.
* Don's #1 won 5 ($24.60 on $16, +53.8%). Doug's top four hit the R7
  superfecta box ($6.10).

### 2026-11-27

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 4/9 | -7.8% | 4/9 | **+42.2%** | 2/9 | -31.1% |
| Exacta box 2 | 1/9 | -60.0% | 2/9 | **+1.1%** | 1/9 | -60.0% |
| Trifecta box 3 | 0/9 | -100.0% | 1/9 | -57.0% | 2/9 | **+129.6%** |
| Superfecta box 4 | 1/9 | -71.1% | 2/7 | **+125.3%** | 2/9 | **+75.2%** |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% | 1/9 | -44.1% | 2/9 | **+81.3%** |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 2/7 | **+81.1%** | 1/7 | -8.2% | 0/7 | -100.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $191 → $81 | -57.8% | $186 → $133 | -28.7% | $191 → $165 | -13.7% |

* Fourteenth card with name matching ON. All three sources sent picks before
  post (Don morning, Doug 2:56 PM; model run 09:23). Seven scratches: R2 #1
  (the model's 4th), R5 #7 (Don's 4th), R6 #9, R8 #8, R9 #4, #11 (Don's 3rd,
  the model's 3rd; AE) and #12 (AE). R4: #1 Izzy's Baby Boy was disqualified
  from 1st to 2nd; the tote paid #2 Kingscote (the model's #1) as the winner.
* The model's #1 won 4 (R2, R4, R6, R9: $16.60 on $18, −7.8%) and was ITM
  in 8 of 9. Its top two hit the R5 exacta ($7.20) and the R4–R6 and R5–R7
  Pick 3s ($25.00, $25.70); its top four the R7 superfecta box ($6.24).
  Reranker R1: base #1 #2 Goldie's Moon won ($11.60), reranked #1 #4 KG's
  Magic 4th.
* Don's #1 won 4 ($25.60 on $18, +42.2%); his top four hit the R7 and R8
  superfecta boxes ($6.24, $31.61). Doug's top three hit the R5 and R8
  trifectas ($11.60, $50.40) and wheels.

### 2026-11-28

| bet | Model hits | Model ROI | Don hits | Don ROI | Doug hits | Doug ROI |
|---|---|---|---|---|---|---|
| Win | 3/9 | **+6.7%** | 3/9 | -16.7% | 2/9 | -47.8% |
| Exacta box 2 | 2/9 | -40.6% | 3/9 | **+53.3%** | 2/9 | -40.6% |
| Trifecta box 3 | 0/9 | -100.0% | 1/9 | -44.8% | 1/9 | -36.3% |
| Superfecta box 4 | 2/9 | **+18.1%** | 1/9 | -43.3% | 2/9 | **+18.1%** |
| Super wheel 3/3/3/ALL | 0/9 | -100.0% | 1/9 | -40.3% | 1/9 | -44.8% |
| Pick 3 (a) top 1 | 0/7 | -100.0% | 0/7 | -100.0% | 0/7 | -100.0% |
| Pick 3 (b) top 2 | 1/7 | -13.0% | 0/7 | -100.0% | 1/7 | -13.0% |
| Pick 4 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 4 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (a) top 1 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| Pick 5 (b) top 2 | 0/2 | -100.0% | 0/2 | -100.0% | 0/2 | -100.0% |
| **all** | $188 → $80 | -57.6% | $188 → $83 | -55.9% | $188 → $99 | -47.2% |

* Fifteenth card with name matching ON. All three sources sent picks before
  post (Don morning, Doug 4:23 / 4:41 PM; model run 08:50). Two scratches,
  both R9 (vet): #1 Lucky Bead Lady (the model's 5th) and #8 Glistening Gal
  (the model's 7th); on no other list.
* The model's #1 won 3 (R3, R7, R8: $19.20 on $18, +6.7%) and was ITM in 6
  of 9. Its top two hit the R8 and R9 exactas ($4.80, $5.90) and the R7–R9
  Pick 3 ($24.35); its top four the R1 and R5 superfecta boxes ($13.25,
  $12.25). Reranker R3 (won), R4 (base #1 won,
  reranked #1 5th) and R6 (both lost).
* Four consensus races (R1, R2, R4, R8): 1 W (R8), 2 ITM. Don's top three hit
  the R1 trifecta ($14.90) and wheel; Doug's the R5 trifecta ($17.20).
