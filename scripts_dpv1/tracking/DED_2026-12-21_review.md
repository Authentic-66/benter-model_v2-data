# DED 2026-12-21 — no scored card (chart loaded as maintenance)

**Missed card.** First post was early (R1 off 1:16 PM CT) and the card was
into R7 before Doug started, so nothing was built before post. There are
**no model, Random, shadow, Don or Doug picks for 12/21**, and nothing is
scored: no rows in `scored_predictions.jsonl`, `ticket_replay.csv`,
`consensus_top1.csv`, `high_conf_post_test.csv`, `short_price_test.csv`,
`shadow_forward_test.csv` or the pick files. No picks were made after post.
The PP file (`ded1221y.pdf`) was bought but never loaded. The card counts in
no registered test; the side-by-side streak is not affected (no build).

The 12/19 review's schedule note (next card Wed 12/23) was out of date:
DED raced 12/21 and has a card on 12/22.

## Load (2026-12-21 evening, maintenance)

* **Live:** `load_chart.py` on `DED122126USA.pdf`: `backup verified:
  racing_full.db.pre-ded1221res.bak` (integrity ok); `+9r 65e`, 45 exotic
  rows, `"errors": 0`, 0 purged (no pre-race card was in the DB); `loaded:
  DED 2026-12-21 9 races, 65 entries, 64 with a finish`. Quick check of the
  live DB after the load: ok.
* **Shadow:** the same chart into `shadow.db`: 9 races, 65 entries, 0
  errors. Not scored (no shadow card for 12/21).
* **One DNF:** R3 #6 Leslie's Lucky (hit the rail, fell).
* Scratches (chart): R2 four (Breaking Star, Causeway Benny, Highland
  Creek, Misdeal), leaving 4 runners; R3 I Love Roses; R5 Classy Mimi and My
  Sweet Angel (also-eligibles); R6 One Sure Hit; R8 Sayyoulovemebaby.
* No DQ and no dead heat. Track fast, all races on dirt.

## Doug's DED bets (tracking only)

| R | bet | cost | result |
|---|---|---|---|
| 8 | $0.10 superfecta part-wheel 4,6/4,6/1,5,7/1,3-7 (18), 4:24 PM (off 4:27) | $1.80 | lost (7-1-4-5) |
| 8 | $1 exacta box 4,6 (2), 4:25 PM | $2.00 | lost (7-1) |

$3.80 wagered on DED meets the $2 minimum: the **12/21 PP refund (+$3.85)
is pending**.

Bankroll: $16.58 − 1.40 (GP 12/20 R5, two Pick 6 tickets, personal; the OP
R1 superfecta was cancelled, no charge) = $15.18; − 3.85 (12/21 PP, posted
3:44 PM) = $11.33; − 3.80 (DED R8) = **$7.53 = TwinSpires at 6:14 PM 12/21:
RECONCILED**. Then the 12/22 PP (−3.85, posted) → **$3.68 = TwinSpires at
6:53 PM 12/21: RECONCILED**. The 12/21 refund is still pending.
