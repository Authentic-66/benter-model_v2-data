# Overlay test: does the live model find overlays? (read-only, 2026-11-20)

Doug's decision test. No change to the live model, the live DB or any live
code. Everything ran on a byte copy of `scripts/racing_full.db` (sha256
`e49cb1bd…`, identical to live when copied) in the scratchpad. Scripts and
the full numbers: `tracking/overlay_test/` (`oos.py`, `rerun.py`,
`analyse.py`, `results.json`).

**Short answer: no edge.** Both rules lose more than betting every horse.
The horses the model likes more than the tote finish in the money at about
the tote's rate, not the model's. Details below; plain reading at the end.

## 1. Scope and fairness checks

### The live model

| | |
|---|---|
| version | `dpv1.3.2-5track-stretch` (`dpv1.pkl`), plus `pp-reranker-1.0` (Config Y, as live) |
| trained | 2026-10-21 20:24 CDT, on `_stretch/racing_s.db`, a copy of the live DB taken that day |
| fitted tracks | GP, CT, MNR, ELP, DED, races from 2022-01-01 on (179,126 starters, 23,787 races) |
| last race in the training copy | GP 10/18, CT 10/17, DED 10/17 (DED 10/21 was not yet run and was dropped), ELP 8/23, MNR 7/29 |
| in the DB but never fitted | EVD (to 6/25), LAD (to 9/16), FG (to 3/22). These were history for the features only |
| probability used | the **fundamental** P(ITM) after the PP reranker, the same number `card_picks` prints. It has no odds input. The shipped blend (β 0.77 on the tote) was **not** used, because it is mostly the tote |

### Out-of-sample races

These are races with a chart in the live DB that were **not in the training
copy**, so the model was never fitted on any of them: **1,055 races, 7,958
starters.**

| track | races | days | dates |
|---|---|---|---|
| DED | 153 | 18 | 10/21–11/19 (this meet from the first card after training) |
| MNR | 399 | 51 | 2026-08-02 – 11-04 (loaded 11/07) |
| EVD | 322 | 38 | mostly Jun–Sep 2026 (also 9 from Jul 2025 and 17 from Apr–May 2026, all late loads) |
| CT | 66 | 9 | 2026-10-22 – 10-31 (and 2 from May 2026) |
| LAD | 51 | 7 | 2026-09-19 – 09-30 |
| GP | 50 | 5 | 2026-10-23 – 10-31 |
| FG | 14 | 1 | 2025-02-15 (a late-loaded day) |
| ELP | 0 | | nothing new since training |

* **347 races are dated after the training data ends (10/17).** The other 708
  are earlier-dated charts loaded after 10/21. The model never saw their
  results, but they fall inside the period it was trained on. Both groups
  are reported in section 2; they agree.
* **387 races are at EVD, LAD and FG, tracks the model has never been fitted
  on.** The other 668 are at its own tracks. These two groups also agree.

### Point-in-time features

* **Fixed in the scratch rerun:** `days_since_jockey_last_win` and
  `days_since_trainer_last_win` were recomputed as of the **start of the
  race day**, counting only wins on earlier dates (1.4 item 5).
  * In the stored table, these features read same-day results on 1,331
    jockey rows and 716 trainer rows of the 7,958.
  * **146 trainer rows carried the same-race stablemate leak**: a NULL caused
    by a stablemate winning that very race. After the fix, no feature depends
    on a same-day result.
* **Already start-of-day, so no change:** every other jockey and trainer
  feature. The 11/09 audit recomputed them all and found 0 differing rows.
  Horse features cannot leak, because a horse runs once a day. Track bias
  uses earlier dates only.
* **Not fixed, a mild look-ahead that favours the model:**
  * Speed-figure pars are the frozen `pars-v1-20261108`, medians over every
    race through 11/07. That includes most of these races, so earlier figures
    were scaled with a little later data.
  * Fixing it means pars as of each date, which is the open par-policy
    decision (PHASE_7). It was left alone because the error can only flatter
    the model, and the model still loses.
* **Rerun vs what was logged live (DED):**
  * The rerun scores charted rows: the actual starters, and no PP bridge for
    horses with no DB history. The live run scored the full field from the
    PP, with the bridge.
  * The two differ: correlation of P(ITM) 0.83 over 1,130 starters, same #1
    in 76% of races.
  * So both versions are reported for DED. The logged predictions are
    genuinely pre-race (136 races on 1.3.2, 10/22–11/19).
* **Reranker:** it fired in 162 races, the DED cards plus some EVD days that
  have PP files. Everywhere else the base model ran alone, as it would live
  with no PP.

### PP files on disk (reference)

| track | files | dates (2026) | in `pp_entries_raw` |
|---|---|---|---|
| DED | 23 | 10/10 – 11/20, every card this meet | 23 dates |
| GP | 27 | 5/08 – 6/26, 9/04, 10/02 | 18 dates |
| CT | 18 | 5/07 – 6/25, 8/28, 8/29, 10/01 | 16 dates |
| FP (Fairmount) | 12 | 5/05 – 6/23 | 12 (no charts in the DB) |
| EVD | 11 | 5/09 – 6/25 | 11 |
| ELP | 2 | 8/22, 8/23 | 2 |
| MNR | 1 | 8/03 | 1 |
| KEE | 1 | 10/31 | not loaded |

## 2. The test

* **Inputs:** final tote odds and chart payouts only. Every bet is $2.
* **Market probabilities:**
  * Market P(win) is 1/(odds+1) for each betting starter, normalised so the
    field sums to 1. This removes the takeout.
  * Market P(ITM) is that win vector through the existing Harville layer
    (`dpv1_runtime.market_itm_from_odds`).
* **Model probabilities:**
  * Model P(ITM) is the reranked fundamental P(ITM).
  * Model P(win) is that P(ITM), rescaled so the field sums to 3, then
    inverted through Harville (`normalise_itm` → `invert_harville`, as in
    `predict_card`).
* **Bets left out (refunded):**
  * 119 races had no show bet: 78 had no show wagering (fields of 2–5, mostly
    MNR), and in 41 the DB is missing an in-the-money show payout. Show bets
    and the show baseline cover the remaining **936 races**.
  * 4 races (MNR fields of 2–3) have no win payout. Win bets and the win
    baseline cover **1,051 races**.
* **Rules and thresholds:** exactly as written, nothing tuned.
  * Rule A, as Doug stated it, has no rank condition.
  * The July v2a version (PHASE_3G) also required the horse to be outside the
    model's top three. That version is shown as a second line for reference.
* **Intervals:** 90% bootstrap, 5,000 resamples **by race**, because bets in
  the same race are not independent.

### Rule A: $2 show, model P(ITM) > 25% and market P(ITM) < 20%

| | bets | hits | hit rate | staked | returned | ROI | 90% interval |
|---|---|---|---|---|---|---|---|
| **Rule A** | 1,171 | 181 | 15.5% | $2,342 | $1,427.20 | **−39.1%** | −46.3% to −31.4% |
| Rule A + outside model top 3 (v2a) | 1,006 | 148 | 14.7% | $2,012 | $1,199.00 | −40.4% | −48.3% to −32.3% |
| *Baseline: show on every horse* | 7,279 | 2,813 | 38.6% | $14,558 | $11,114.70 | *−23.7%* | −25.4% to −21.8% |

* **Hits were 181 against 387 expected by the model and 150 by the market.**
  The model's average P(ITM) on these horses was 33%; they hit 15.5%. The
  tote's average was 13%.
* So the horses do hit a little more often than Harville says. That is the
  known Harville bias on longshots, not a model edge, and show pools pay
  little on it.
* The typical qualifier went off at **25-1** (median; quartiles 19-1 to 38-1).

| split | Rule A bets | hits | ROI | 90% interval | baseline show ROI |
|---|---|---|---|---|---|
| DED | 177 | 24 | −46.0% | −63.1% to −27.6% | −23.2% |
| MNR | 377 | 56 | −40.1% | −52.5% to −26.9% | −25.1% |
| EVD | 398 | 67 | −29.8% | −44.0% to −14.9% | −22.5% |
| CT | 82 | 18 | −33.5% | −56.1% to −8.5% | −25.9% |
| LAD | 56 | 6 | −65.2% | −89.2% to −36.2% | −28.9% |
| GP | 52 | 8 | −37.3% | −72.0% to +0.4% | −15.5% |
| FG | 29 | 2 | −79.3% | −100% to −41.9% | −26.9% |
| maidens | 320 | 41 | −45.1% | −58.9% to −30.6% | −23.8% |
| non-maidens | 851 | 140 | −36.8% | −45.3% to −28.1% | −23.6% |
| no-data shippers | 113 | 17 | −32.3% | −58.2% to −4.5% | −23.0% |
| the rest | 1,058 | 164 | −39.8% | −47.5% to −31.8% | −23.7% |
| dated after 10/17 | 403 | 65 | −36.9% | | −22.7% |
| earlier-dated, loaded later | 768 | 116 | −40.2% | | −24.2% |
| model's own tracks | 688 | 106 | −40.6% | | −23.8% |
| EVD / LAD / FG | 483 | 75 | −36.9% | | −23.4% |

### Rule B: $2 win, model P(win) ≥ 1.2 × market P(win) and model P(win) ≥ 10%

| | bets | wins | hit rate | staked | returned | ROI | 90% interval |
|---|---|---|---|---|---|---|---|
| **Rule B** | 2,462 | 166 | 6.7% | $4,924 | $3,287.60 | **−33.2%** | −42.6% to −23.4% |
| *Baseline: win on every horse* | 7,948 | 1,054 | 13.3% | $15,896 | $11,922.90 | *−25.0%* | −29.7% to −19.8% |

* **Wins were 166 against 385 expected by the model and 195 by the market.**
  The model's average P(win) on these horses was 15.6%; they won 6.7%. The
  tote's average was 7.9%.
* The typical qualifier went off at **10-1** (median; quartiles 7-1 to 17-1).

| split | Rule B bets | wins | ROI | 90% interval | baseline win ROI |
|---|---|---|---|---|---|
| DED | 341 | 21 | −34.3% | −59.8% to −6.1% | −23.5% |
| MNR | 983 | 58 | −43.0% | −56.7% to −29.6% | −29.9% |
| EVD | 755 | 55 | −27.5% | −43.8% to −10.1% | −23.7% |
| CT | 146 | 10 | −32.5% | −71.9% to +17.0% | −31.7% |
| LAD | 106 | 12 | −5.1% | −46.6% to +43.6% | −21.7% |
| GP | 102 | 8 | −37.6% | −70.6% to −3.3% | −0.1% |
| FG | 29 | 2 | +71.0% | −100% to +342% | −18.2% |
| maidens | 539 | 23 | −54.6% | −71.3% to −35.9% | −29.2% |
| non-maidens | 1,923 | 143 | −27.2% | −38.1% to −15.8% | −23.6% |
| no-data shippers | 204 | 12 | −38.2% | −69.2% to −1.4% | −33.6% |
| the rest | 2,258 | 154 | −32.8% | −42.5% to −22.3% | −24.1% |
| dated after 10/17 | 775 | 50 | −35.8% | | −20.3% |
| earlier-dated, loaded later | 1,687 | 116 | −32.1% | | −27.4% |
| model's own tracks | 1,572 | 97 | −39.8% | | −26.1% |
| EVD / LAD / FG | 890 | 69 | −21.7% | | −23.2% |

FG's +71% is two winners from one day (29 bets) and means nothing.

### The pattern behind both rules

All bettable starters are split into fifths by how much more the model likes
each horse than the tote does (model ÷ market):

| fifth | median model ÷ market | model P(ITM) | market P(ITM) | **actual ITM** | $2 show ROI |
|---|---|---|---|---|---|
| 1 (model likes less) | 0.61 | 39.8% | 67.5% | **62.8%** | −11.8% |
| 2 | 0.84 | 47.3% | 56.9% | **55.0%** | −13.9% |
| 3 | 1.11 | 41.9% | 37.8% | **39.9%** | −20.0% |
| 4 | 1.65 | 34.8% | 21.2% | **23.6%** | −31.7% |
| 5 (model likes most) | 3.06 | 29.0% | 9.5% | **11.8%** | −40.9% |

| fifth | median model ÷ market | model P(win) | market P(win) | **actual win** | $2 win ROI |
|---|---|---|---|---|---|
| 1 | 0.53 | 15.2% | 30.5% | **33.0%** | −7.9% |
| 2 | 0.91 | 15.4% | 17.4% | **18.3%** | −13.6% |
| 3 | 1.36 | 14.0% | 10.4% | **8.7%** | −29.0% |
| 4 | 2.16 | 11.5% | 5.4% | **4.7%** | −36.6% |
| 5 | 4.11 | 10.0% | 2.4% | **1.7%** | −37.8% |

* In every fifth, the actual rate sits next to the tote's number, not the
  model's. **The more the model disagrees with the tote, the worse the
  return.**
* Log loss over the same starters: the tote is better on win (0.320 vs the
  model's 0.363) and on ITM (0.550 vs 0.599).
* Where the model and the tote disagree, the tote has been right.

### DED cross-check on the logged pre-race predictions

136 races on 1.3.2, 10/22–11/19. These are the predictions actually made
before post, with the PP bridge and the full field.

| | bets | hits | ROI | 90% interval | baseline |
|---|---|---|---|---|---|
| Rule A | 139 | 23 | −24.0% | −49.6% to +3.4% | −22.9% (show, every horse) |
| Rule A + outside top 3 | 110 | 16 | −27.0% | −55.7% to +5.0% | |
| Rule B | 300 | 21 | −22.8% | −52.6% to +10.6% | −21.5% (win, every horse) |

* **Expected vs actual:** Rule A hit 23 against 49.5 expected by the model
  and 18.2 by the tote. Rule B won 21 against 45.0 and 23.1.
* **Same picture as the rerun:** about the baseline, no better.
* **Maidens:** Rule A was +21.4% on 44 bets (11 hits; interval −34% to
  +89%). That is a split of a split, it was not pre-registered, and the
  rerun's maiden line is −45%. It is not evidence.

## 3. Tracks only in the archive (not run)

**What it would take:**
* **The charts.** The archive holds about **10,900 charts at 36 tracks**
  that are not in the live DB (2022: 2,333; 2023: 2,289; 2024: 2,287; 2025:
  2,150; 2026: 1,857). At roughly 8–9 races a chart, that is about 90,000
  races, about 15,000 of them from 2026.
* **A scratch DB load.** Load every archive chart into a copy of the DB
  (`db_loader.py` against the copy, or `retrain_pipeline.py --load-archive`
  pointed at a copy, never live). Purge non-Thoroughbred races
  (breed-filter rule). Check parse quality track by track; Canadian and
  small-meet charts are unproven in the parser.
* **Pars.** The new tracks have no par cells, so they get no speed figures,
  and with no figures the model's speed, track-bias and class terms are
  blank. A test needs pars for each new (track, surface, distance) cell.
  To be clean, those should be built only from races before the test
  window. This runs into the par-policy decision.
* **A feature build** over the whole scratch DB: a few minutes at today's
  size, plausibly 15–20 at 3–4 times the rows. Then the same rerun and
  analysis.
* **What to score.** Only races with enough earlier history at the same
  track, e.g. 2025–26, using 2022–24 as history. That is roughly 30,000–35,000
  races.

**Caveats:**
* The model has never been fitted on any of these tracks. It would score
  them through its "other track" terms, with no track or home-trainer
  coefficient.
* EVD/LAD/FG above are the nearest thing to that today, and they look no
  better or worse than its own tracks.
* So a bigger sample at new tracks would mostly tighten the intervals
  around the same answer. It cannot turn the result around unless those
  tracks behave very differently.

## 4. Plain reading

**There is no evidence the model finds overlays.**
* Over 1,055 races it never saw, betting the horses it likes more than the
  tote lost more than betting every horse: −39% vs −24% for the show rule,
  −33% vs −25% for the win rule.
* The 90% intervals of both rules sit wholly below zero. For Rule A the
  interval is also wholly below the baseline.
* The same happens at every track, in maidens and non-maidens, for shippers
  and the rest, before and after the training date, and on the live DED
  predictions made before post.
* The reason is plain: where the model and the tote disagree, the horses run
  to the tote's numbers, not the model's. On these horses the model claims
  more than twice the market's chance and gets about the market's.
* So these rules give nothing worth forward testing.

**What survives** is the earlier finding that the model is a reasonable
handicapper of who hits the board. That is ranking within a race. Pricing
against the tote is the separate job these rules test, and it fails that
job.

An edge, if there is one, would need a model that **beats the tote's own
probabilities**. The way to test that is the blend's market-adjusted
probability, or a new fundamental model, compared with the tote out of
sample. These raw fundamental-vs-tote rules cannot show it.

## 5. Follow-up: does the shipped blend beat the tote alone? (2026-11-20)

**Setup.**
* Same scratch copy, same 1,055 races, same 7,958 starters.
* The blend is the shipped one, exactly as `predict_card` builds it:
  * logit P(ITM) = 0.110 × logit(fundamental) + 0.771 × logit(tote P(ITM)) − 0.037;
  * then rescaled so the field sums to 3, and inverted through Harville for
    P(win).
* The fundamental term is the base model **without** the reranker, because
  the blend was fitted on that. The start-of-day feature fix is applied.
* The tote alone is the takeout-normalised win vector and its Harville
  P(ITM), as in section 2.
* Intervals are 90% bootstraps over races (5,000 resamples) on the per-starter
  log-loss difference. A negative difference means the blend is better.
* **This is a best case:** the blend uses final odds, which nobody has when
  the bet goes in.

### Log loss per starter

| | races | win: blend | win: tote | win: difference (90%) | ITM: blend | ITM: tote | ITM: difference (90%) |
|---|---|---|---|---|---|---|---|
| **all** | 1,055 | 0.3244 | 0.3207 | **+0.0037** (+0.0024 to +0.0049) | 0.5450 | 0.5491 | **−0.0041** (−0.0060 to −0.0021) |
| DED | 153 | 0.3152 | 0.3125 | +0.0027 (−0.0001 to +0.0054) | 0.5498 | 0.5539 | −0.0041 (−0.0091 to +0.0008) |
| MNR | 399 | 0.3319 | 0.3254 | +0.0065 (+0.0041 to +0.0088) | 0.5447 | 0.5467 | −0.0020 (−0.0053 to +0.0012) |
| EVD | 322 | 0.3125 | 0.3103 | +0.0022 (+0.0002 to +0.0043) | 0.5418 | 0.5476 | −0.0058 (−0.0093 to −0.0023) |
| CT | 66 | 0.3367 | 0.3340 | +0.0027 (−0.0025 to +0.0075) | 0.5389 | 0.5450 | −0.0061 (−0.0150 to +0.0028) |
| GP | 50 | 0.3538 | 0.3546 | −0.0008 (−0.0061 to +0.0043) | 0.5864 | 0.5948 | −0.0085 (−0.0175 to +0.0006) |
| LAD | 51 | 0.3517 | 0.3517 | −0.0000 (−0.0066 to +0.0059) | 0.5335 | 0.5341 | −0.0006 (−0.0104 to +0.0081) |
| FG | 14 | 0.2862 | 0.2789 | +0.0073 (−0.0040 to +0.0179) | 0.5002 | 0.5046 | −0.0044 (−0.0228 to +0.0126) |

* **On ITM the blend is better than the tote; on win it is worse.**

### Where the ITM gain comes from

The blend does two things at once:
* it reshapes the tote, since a β of 0.77 flattens the tote's ITM numbers;
* it adds the model's opinion.

**Separating the two.** I held the model term at its race average and
renormalised. The model term then has no say within a race, and only the
blend's own reshaping of the tote is left. Nothing was refitted or tuned.

| | ITM: difference (90%) | win: difference (90%) |
|---|---|---|
| reshaped tote vs plain tote | −0.0036 (−0.0058 to −0.0013) | +0.0043 (+0.0029 to +0.0057) |
| **full blend vs reshaped tote (the model's own contribution)** | **−0.0005** (−0.0010 to 0.0000) | **−0.0006** (−0.0009 to −0.0003) |

* **Most of the ITM gain (0.0036 of 0.0041) is the reshaping.** It corrects
  Harville's known habit of under-rating longshots for a place.
* **The model's own contribution is about 0.0005 nats per starter**, roughly
  0.1% of the log loss. On win it is just outside noise; on ITM it is at the
  edge.
* **The win loss is the pipeline's, not the model's.** Going from win odds to
  ITM and back through Harville costs more (0.0043) than the model adds.

### Rules A and B on the blend's probabilities

Same rules and thresholds as section 2, with the blend in place of the raw
model. For Rule A the blend's P(ITM) is taken before it is rescaled to sum
to 3, as in section 2. For Rule B, P(win) comes from the rescaled P(ITM)
through Harville.

| | bets | hits | staked | returned | ROI | 90% interval | expected hits: blend / tote |
|---|---|---|---|---|---|---|---|
| Rule A (show) | 4 | 1 | $8 | $5.00 | −37.5% | −100% to +25% | 1.0 / 0.8 |
| Rule A + outside top 3 | 4 | 1 | $8 | $5.00 | −37.5% | | |
| Rule B (win) | 88 | 7 | $176 | $107.80 | **−38.8%** | −73.6% to +2.4% | 10.2 / 8.2 |

* **Rule A almost never fires.** The blend sits so close to the tote that a
  horse with tote P(ITM) under 20% rarely gets a blend P(ITM) over 25%.
* **Rule B qualifiers go off around 8-1** (4.5-1 to 10-1). They clear the
  1.2× bar only narrowly (median 1.23×; the largest blend/tote win ratio on
  the whole sample is 2.2×).
* **By track (Rule B):**
  * MNR: 44 bets, 2 wins, −62%.
  * EVD: 19 bets, 1 win.
  * CT: 11 bets, 1 win.
  * DED: 6 bets, 0 wins.
  * LAD: 6 bets, 3 wins, +210%.
  * GP: 2 bets, 0 wins.

  None of these means anything at these sizes.

### Plain reading

**No edge.**
* Even with final odds, which is a best case nobody can bet, the blend
  predicts ITM only slightly better than the tote. Almost all of that comes
  from correcting the Harville conversion of the tote's own odds, not from
  the model.
* The model adds about 0.0005 nats per starter. It is real on win, but far
  too small to beat a takeout of roughly 15–20%.
* On win the full blend is worse than the tote, because it loses more
  converting through ITM than the model adds.
* Bet on the blend, the rules either don't fire (A) or lose (B, −39% on 88
  bets).
* Out of sample, the model carries a trace of information the tote lacks, and
  nothing like enough to bet on.
* The one usable lesson is about the Harville conversion: a show or place
  price read off the win odds should be reshaped the way the blend does. That
  is a correction to how the tote is read, not an edge.

## 6. High-confidence #1 place check, out of sample (2026-11-22)

Read-only. Same scratch rerun as sections 1–2 (`rerun_rows.csv`, sha256
`55dc7df2…`: 1,055 races, 7,958 charted starters, start-of-day jockey/trainer
fix, frozen pars). Script `overlay_test/high_conf.py`; numbers in
`overlay_test/high_conf_results.json`; qualifier lists in
`high_conf_rerun_qualifiers.csv` and `high_conf_logged_qualifiers.csv`.

**Rule, as live, nothing tuned:** the model's post-scratch #1 (highest
reranked fundamental P(ITM) among the horses that actually ran) with P(ITM)
**> 0.60**; $2 place and $2 show. A race is refunded when the DB lacks a
payout for a horse that finished in the paying places (place: 6 races; show:
94, mostly MNR short fields with no show pool). Break-even = the hit rate
needed at the average payout these qualifiers actually returned. Intervals:
90% bootstrap, 5,000 resamples (one bet per race, so by race = by bet).

**631 qualifiers in 1,055 races** (60% of races; no ties at the top, no
non-betting #1s). Median final odds 1.9-1; mean model P(ITM) 0.70.

### $2 place

| | bets | hits | hit rate | break-even | staked | returned | ROI | 90% interval |
|---|---|---|---|---|---|---|---|---|
| **all** | 625 | 326 | 52.2% | 62.9% | $1,250 | $1,036.20 | **−17.1%** | −23.0% to −11.2% |
| DED | 72 | 39 | 54.2% | 57.1% | $144 | $136.70 | −5.1% | −24.9% to +14.9% |
| CT | 46 | 33 | 71.7% | 71.6% | $92 | $92.20 | +0.2% | −16.7% to +17.4% |
| GP | 28 | 14 | 50.0% | 62.8% | $56 | $44.60 | −20.4% | −46.4% to +5.7% |
| MNR | 250 | 125 | 50.0% | 65.1% | $500 | $384.00 | −23.2% | −32.2% to −14.4% |
| EVD | 182 | 92 | 50.5% | 61.5% | $364 | $299.40 | −17.7% | −29.5% to −6.3% |
| LAD | 35 | 16 | 45.7% | 61.5% | $70 | $52.00 | −25.7% | −49.4% to −0.4% |
| FG | 12 | 7 | 58.3% | 51.3% | $24 | $27.30 | +13.7% | −37.9% to +67.1% |
| without the Test 1 races | 607 | 315 | 51.9% | 63.0% | $1,214 | $999.30 | **−17.7%** | −23.7% to −11.7% |
| the Test 1 races only | 18 | 11 | 61.1% | 59.6% | $36 | $36.90 | +2.5% | −34.4% to +40.6% |
| without Test 1 races or any Test 1 horse | 597 | 313 | 52.4% | 63.0% | $1,194 | $994.30 | −16.7% | −22.9% to −10.5% |
| dated after training (after 10/17) | 185 | 100 | 54.1% | 64.1% | $370 | $311.90 | −15.7% | −26.5% to −4.9% |
| earlier-dated, loaded later | 440 | 226 | 51.4% | 62.4% | $880 | $724.30 | −17.7% | −24.6% to −10.4% |

### $2 show

| | bets | hits | hit rate | break-even | staked | returned | ROI | 90% interval |
|---|---|---|---|---|---|---|---|---|
| **all** | 537 | 367 | 68.3% | 76.2% | $1,074 | $963.60 | **−10.3%** | −15.5% to −5.1% |
| DED | 72 | 48 | 66.7% | 73.1% | $144 | $131.30 | −8.8% | −23.0% to +5.5% |
| CT | 42 | 32 | 76.2% | 85.6% | $84 | $74.80 | −11.0% | −24.3% to +1.9% |
| GP | 27 | 17 | 63.0% | 84.8% | $54 | $40.10 | −25.7% | −44.6% to −7.0% |
| MNR | 174 | 114 | 65.5% | 72.4% | $348 | $314.80 | −9.5% | −19.4% to +1.2% |
| EVD | 177 | 124 | 70.1% | 78.5% | $354 | $316.00 | −10.7% | −19.0% to −2.7% |
| LAD | 35 | 25 | 71.4% | 79.4% | $70 | $63.00 | −10.0% | −27.7% to +7.1% |
| FG | 10 | 7 | 70.0% | 59.3% | $20 | $23.60 | +18.0% | −29.0% to +61.0% |
| without the Test 1 races | 519 | 355 | 68.4% | 76.2% | $1,038 | $931.30 | −10.3% | −15.6% to −5.2% |
| the Test 1 races only | 18 | 12 | 66.7% | 74.3% | $36 | $32.30 | −10.3% | −38.3% to +16.9% |

### Context (not part of the rule)

* **Calibration is fine; price is the problem.** The qualifiers' mean model
  P(ITM) was 0.694 and they finished in the money 68.3% of the time. They are
  not over-rated. They are short-priced horses, and short-priced place and
  show bets pay too little to clear the takeout.
* **Same as the tote favourite.** $2 place on the tote favourite in the same
  625 races: −14.7%. In all races: −14.9% (place on every horse: −26.3%). The
  qualifier is the tote favourite in 293 of 625 races (−16.2%); in the other
  332 it is not, and it hits place 41% of the time for −17.9%.

### Overlap with Test 1

* The rerun covers DED 10/21–11/19. **21 of Test 1's 28 graded races** fall in
  it, and in all 21 the rerun's #1 is the same horse as the logged #1. **18**
  of them qualify in the rerun; the other 3 fall below 0.60 there (The Red
  Wicked One 0.518, Bearcat 0.565, Rhone Valley 0.595). The 11/18 R6 race was
  cancelled. The 7 races from 11/20 and 11/21 are after the sample ends.
* 10 more qualifiers are Test 1 horses running in a different race (by name).
* **Taking them out changes nothing:** −17.1% → −17.7% (Test 1 races out) →
  −16.7% (horses out too).
* **Why the rerun gives the Test 1 races +2.5% and not Test 1's own numbers:**
  the rerun scores the charted starters with no PP bridge, while Test 1 uses
  the logged pre-race P(ITM) on the full field. So its qualifier set differs
  by three horses.

### Cross-check: the logged pre-race DED predictions

These are the 136 DED races on 1.3.2 from 10/22 to 11/19, using the
predictions as logged before post. The post-scratch #1 is the highest logged
P(ITM) among the horses that ran.

| | bets | hits | ROI place | 90% interval | ROI show |
|---|---|---|---|---|---|
| all | 35 | 23 place | +15.3% | −11.3% to +42.6% | −5.0% |
| Test 1 races (11/06–11/19) | 21 | 13 | +4.5% | −28.8% to +38.3% | −11.7% |
| before Test 1 (10/22–11/05, not pre-registered) | 14 | 10 | +31.4% | −10.7% to +76.4% | +5.0% |

The live DED record is positive. That holds both before and during Test 1,
but on 35 bets the interval spans zero. The rerun puts DED at −5.1% on 72.

### Plain reading

**This undercuts Test 1's +12.7%.** It does not refute it.

* **The overall result.** On 625 out-of-sample races the same rule lost
  **17% at place**. The 90% interval is −23% to −11%, wholly below zero.
* **By track and period.**
  * The loss shows at every track with more than 35 bets: MNR −23%, EVD
    −18%, LAD −26%, GP −20%.
  * It shows both before and after the training date.
  * Removing the Test 1 races and horses leaves it unchanged.
  * Only CT (+0.2%) and FG (+14% on 12 bets) are not negative, and neither
    is distinguishable from the rest.
* **What the rule is.** It picks the board's shortest-priced horses. The model
  is well calibrated on them: 69% predicted, 68% in the money. The tote prices
  them the same way, so place pays about what the tote favourite pays: around
  −15% to −17%.
* **DED.** In the rerun DED is −5% on 72 bets. The logged pre-race DED record
  is +15% on 35. Test 1 is +12.7% on 28.
* **So:**
  * The DED positive is most likely one meet's favourable variance on a small
    sample. It is not the rule's expected return.
  * Test 1 can still pass its "ROI > 0 at 40" mark. That mark only shows the
    result hasn't collapsed.
  * Test 2's +5% bar is about 22 points above this sample's −17%. A pass at
    60 would need DED to really behave differently from every other track
    here.
  * The 90% interval on 60 bets is roughly ±25 points, so Test 2 can pass by
    luck alone.
