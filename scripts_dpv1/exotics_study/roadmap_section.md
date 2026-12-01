## Exotics study (2026-12-01): can exacta, Pick 3 or Pick 4 tickets beat the takeout?

Doug's request, read-only. The model stays on HOLD and this study does not touch
it. Data: `scratch_wide/wide.db` (all archive charts). Scripts and output:
`scripts_dpv1/exotics_study/`.

**Split, written 2026-12-01 before any ticket result existed.**
* **EXPLORE = 2022-01-01 to 2024-12-31.** All rules, breakdowns and choices.
* **HOLDOUT = 2025-01-01 onward** (to 2026-11-28). No ticket is graded on it
  until Doug approves the shortlist. The data check counts parsed rows and leg
  matches in all years; it grades nothing.

**Grading, fixed before results.**
* Every ticket is $1 a combination; payoffs are divided by the chart's base
  amount. Perfecta counts as exacta.
* Ranking = final odds, 1 = favourite. Ties: lower program number. Coupled entries
  (1, 1A) are one betting interest. Non-betting starters are out. Quarter Horse
  and Arabian races are out (for Picks, sequences with such a leg).
* A rule uses the choices a race has (a 3-horse box in a 4-horse field is normal;
  with fewer choices than it needs, it plays those there are).
* Exacta: every payout row of a dead heat that the ticket holds is paid.
* Pick 3/4: legs are the 3 or 4 consecutive races ending at the race the payout is
  listed under. A leg's `/` list are all winners (dead heat or scratch
  substitute); each winning combination held is paid. Picks come from starters
  only, so a scratch substitute never enters. Consolation rows (2 of 3 and the
  like) are paid as printed. Sequences whose legs do not match the official
  winners are left out and counted.
* **Known bias, in the tickets' favour:** final odds of legs 2 to 4 (and the last
  flashes of leg 1) are not known when a Pick is bet. The holdout step adds a
  morning-line check where PP cards exist. Breakage, pool impact and rebates are
  ignored.

**Rules.**
* Exacta: E1 box top 2; E2 box top 3; E3 favourite over 2-4; E4 2-4 over
  favourite; E5 box 2-3; E6 favourite over ALL; E7 ALL over favourite; E8 box
  2-5 (favourite out).
* Pick 3 (P3-) and Pick 4 (P4-): a top 2 every leg; b top 3 every leg; c single
  the favourite when its odds are under 2-1, otherwise top 3; d choices 2-4 every
  leg; e ALL in one leg and top 2 in the others, where the ALL leg is the one whose
  favourite has the highest odds.

**Segments** (one at a time, never crossed): track; field size (6 or fewer, 7-8,
9-10, 11+; for Picks the mean over the legs, cut at 6.5, 7.5, 8.5); favourite's
odds (under 1-1, 1-1 to under 2-1, 2-1 to under 3-1, 3-1 and up; for Picks the
number of legs with a favourite under 2-1); pool (exacta: under $10k, 10-25k,
25-50k, 50-100k, 100k+; Picks: under $5k, 5-10k, 10-25k, 25-50k, 50k+). Carryover
sequences are reported separately.

**Interval:** 95% bootstrap by race day (track and date), 2,000 resamples.

**Shortlist rule** (Doug): at most 5 rule-and-segment pairs, each with at least
300 explore races or sequences and a 95% lower bound above -10%. If more than 5
qualify: highest lower bound first, at most 2 per rule. **Pass mark** on the
holdout: ROI above 0% and the lower 90% bound above -5%. The shortlist is written
here before the holdout is run.
