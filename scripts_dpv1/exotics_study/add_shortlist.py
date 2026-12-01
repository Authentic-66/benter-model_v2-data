"""One-off: explore results and proposed shortlist into the roadmap (12/01), before any holdout ticket."""
p = 'PHASE_6D_ROADMAP.md'
s = open(p, 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip('\n')
s += '''

**Explore results (2022-2024, written 2026-12-01).** 77,552 exactas, 54,878 Pick 3
and 16,916 Pick 4 sequences. Full tables: `exotics_study/results/`. ROI with own
money in the pool:
* Exacta: every rule loses, -16% (E3, favourite over 2-4) to -28% (E8, favourite
  out). None of the 408 exacta cells with 300+ races is above 0%.
* Pick 3: -10% (c) to -32% (d). Pick 4: -11% (a) to -30% (d). No rule's overall 95%
  interval reaches 0%.
* 838 cells have 300+ races; 36 are above 0% (about 30 expected from noise if every
  segment had its rule's overall ROI), 7 have a lower bound above -10% (about 4
  expected), 1 above 0%. All 7 are single tracks; no field-size, odds or pool
  segment qualifies. Carryover Pick 4 sequences: 14, too few.

**PROPOSED SHORTLIST (waiting for Doug; the holdout has not been run).** By the
written rule: highest lower bound, at most 2 per rule, at most 5.

| # | Rule | Segment | Explore n | ROI | 95% interval | Holdout n (count only) |
|---|---|---|---|---|---|---|
| 1 | Pick 4 c: single favourite under 2-1, else top 3 | SA | 604 | +66% | +2 to +135 | 443 |
| 2 | Pick 3 a: top 2 every leg | FON | 351 | +41% | -0 to +88 | 142 |
| 3 | Pick 3 a: top 2 every leg | MVR | 1,766 | +15% | -1 to +35 | 417 |
| 4 | Pick 3 c: single favourite under 2-1, else top 3 | CNL | 406 | +61% | -4 to +127 | 455 |
| 5 | Pick 3 c: single favourite under 2-1, else top 3 | BTP | 1,473 | +24% | -5 to +55 | 713 |

Left out by the 2-per-rule cap: Pick 3 a at KEE (+16%, lower bound -9%) and GP (-0%,
-10%).

* **Pass mark, each pair on its own:** holdout ROI above 0% AND the lower end of the
  90% bootstrap interval (5th percentile) above -5%, with own money in the pool.
* **Stated before the run:** these are the best 5 of 838 looks, so regression is
  expected. If a pair's true ROI is only its rule's average, it passes by luck about
  2-4% of the time (about 14% that at least one of 5 does). With these holdout sizes a
  pair needs about +27% (MVR) to +60% (SA) to pass, so a true +20% edge would usually
  fail: a FAIL does not prove there is nothing, and a PASS is only worth a morning-line
  check and a forward test. Not a betting go-ahead. HOLD_STATUS is unchanged.
* Final-odds look-ahead favours the Pick tickets (see the known bias).
'''
open(p, 'wb').write(s.replace('\n', '\r\n').encode('utf-8'))
