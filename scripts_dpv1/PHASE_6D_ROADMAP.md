# Phase 6D — model gap roadmap

A running catalog of things DPv1 cannot see, found during live use of the
Phase 6B card runner. Each entry is written when a gap shows up in a real
card, with the observed cases attached, so that the fix is argued from
evidence rather than from intuition.

This is a catalog, not a work plan. Nothing here is scheduled. Documented so
far: **Gap #1 (Shipper Blindness)** and **Gap #6 (Maiden Race Chaos)**, each
with an interim warning shipped in `card_picks.py`, **Gap #7 (Trip
Signal)**, tested and **rejected**, and **Gap #8 (Class Drop Intent)**, where
the stated hypothesis was rejected but a real, stable **calibration** error was
found underneath it. Read both status blocks before re-opening either. Gap #6's recommended fix
was built and measured as main effects (2026-08-31) and again as within-race
interactions (2026-09-01). **Neither worked, and Option C is closed in full** —
see its status block. Gaps #2-#5 are headers only and get filled in as more
races are cataloged.

The two documented gaps overlap: a maiden race full of ship-ins triggers both,
and both trace to the same root cause — history features keyed on `horse_id`
against a corpus that holds four tracks. CT 2026-08-29 R6 is the worked example
of the compound case.

---

## Feature Design Principle

**Any new feature must vary WITHIN a race to affect ranking.**

Constant-per-race features — field averages, race conditions, meet-level bias —
can only affect *calibration* (the absolute level of P(ITM)), never *ranking*
(which horse to bet). Under DPv1's current no-interaction architecture, the
within-race ranking is a monotonic transform of the horse-level linear
predictor, so a term that is identical for every horse in the race shifts all
of them equally and reorders nothing.

Before implementing any candidate feature, classify it:

* **Horse-level** — varies between horses in the same race. Can change
  ranking. Build it.
* **Race-level** — constant across the race. Then either
  **(a)** plan an interaction with a horse-level feature, so the product varies
  within the race and can reorder it;
  **(b)** accept it as a calibration-only addition and measure it as such, with
  a calibration metric rather than top-pick ITM; or
  **(c)** skip it.

This is not theory. Gap #6's field-experience features were implemented as
race-level main effects, verified constant within all 29,285 races, and moved
top-pick ITM by -0.045pp against a corpus-matched control — noise, and
structurally guaranteed to be noise. The full evidence is in the Gap #6 status
block below.

**Necessary, not sufficient.** The same features were then rebuilt on
2026-09-01 as six interaction terms that *do* vary within a race (77.7-98.4% of
races), and they still moved nothing measurable — every subset p > 0.05 on an
exact McNemar test. Passing this principle means a feature *can* affect
ranking, not that it will. The principle rules candidates out cheaply; it never
rules one in.
---

## Representation Principle

**A feature the model cannot resolve is a feature the model does not have.**

Varying within a race (above) is about whether a quantity *can* reorder a
field. This principle is about whether the model can *see* the quantity at all
once it has passed through discretisation and scaling. A feature can be
present in the config, built correctly, non-null, and within-race varying, and
still be invisible — in which case the gap it was meant to close is still open,
and nothing in the feature list will say so.

Two failure modes, both found in the same place on 2026-09-13 (Step 3, below):

* **Deadband.** A categorical built from a continuous quantity with a
  threshold discards everything inside the band. `class_change_from_last`
  labels a move UP or DOWN only at `class_change_threshold = 3.0`, so on a
  ladder where a tier is 10 points, **all 38,707 rows moving 1 or 2 points are
  labelled `SAME`** — indistinguishable from no move at all. The residual
  across that band was a clean monotone gradient from +3.8pp to -5.6pp. The
  model was pricing a real, large, monotone effect as a single flat category.
* **Scale swamping.** A raw signed magnitude is standardised, not winsorised
  (`Preprocessor.fit` takes a median, mean and std and stops). When the
  distribution is heavy-tailed, the std is set by the tail and small values
  collapse toward zero. `class_score_change_from_last` spans -66 to +66 with
  **16% of rows beyond |20|**, so a 1-2 point move arrives at the model as
  about **0.1 sigma**. Its fitted coefficient was rank 136 of 239: the model
  had effectively discarded it.

The two compound. The categorical throws away the small moves; the numeric
that could have rescued them is scaled into irrelevance. Between them the
model had **no usable representation of a 1-2 point class move**, which is the
single most common class move there is.

**Why this matters beyond class.** Nothing here is specific to the class
ladder. Any Phase 3C/DPv1 feature built as *categorical-with-threshold plus
raw-magnitude-numeric* is exposed to the same pair, and the pattern is common
in this codebase — `distance_change_bucket`, the pace and bias shapes, and the
layoff gates all take that shape. The fix in every case is the same shape as
Step 3's: give the model a **bounded, fine-grained** encoding of the quantity
alongside the coarse one.

**How to check a feature for this, before concluding it does not work:**

1. **Plot the residual against the raw quantity**, not against the encoded
   feature. A monotone gradient inside one encoded category is the signature.
2. **Compare the encoding's band to the quantity's real resolution.** Count
   how many rows fall inside the deadband — if it is a large share of the
   corpus, that is the population being priced blind.
3. **Check the standardised scale.** Divide a *typical* (not extreme) value by
   the column's std. If a meaningful move is under ~0.2 sigma, the model
   cannot act on it whatever its coefficient.
4. **Read the coefficient rank.** A rank far down the list on a feature that
   should matter is evidence of a representation failure, not of a dead
   signal.

**The consequence for the gap catalog.** A "we tested it and it did nothing"
verdict is only valid if the feature was *representable*. Any earlier rejection
where the candidate was encoded as a coarse categorical over a heavy-tailed
numeric deserves re-reading against this principle before it is treated as
settled. Step 3 is the worked example: the -4.86pp error attributed to a
missing interaction was mostly a representation failure, and the representation
fix earned coefficient rank 10 of 250 against ranks 193-220 for the interaction
terms.

**A corollary, learned by getting it wrong in the same session.** Coefficient
rank measures a term's **average** contribution over the whole corpus. It is
not evidence that a term is idle in the **cell it was built for**. Step 3's
interaction terms ranked 197 and 220 of 250, were called dead on that basis,
and were trimmed — and the target cell gave back 0.7pp (-1.13 -> -1.84pp),
because that cell is exactly where the interacted variable is large. A term on
a +/-10 scale with a small coefficient still moves the tail of its own
distribution. **Before dropping a term for a low coefficient rank, measure the
subgroup it was built to fix.** The reverse also holds: `_down` really was idle,
and dropping it cost nothing, because it had no such cell.


**Apply this to Gaps #2-#5 before any implementation.** First-pass triage:

| gap | grain | verdict |
|---|---|---|
| #2 Pace Scenario | race-level as stated ("the race's pace shape") | **needs an interaction** — pace shape x *this horse's* running style varies within the race; the shape alone does not |
| #3 Hot Trainer/Jockey Combo | horse-level (each runner has its own J/T pair) | ranking-capable, build directly |
| #4 Declining Speed Trajectory | horse-level (per-horse figure slope) | ranking-capable, build directly |
| #5 Brisnet Angles Ingest | horse-level (per-runner trainer/jockey angles) | ranking-capable, build directly |

A calibration-only feature is not worthless — the Harville inversion, the race
simulator and any ticket EV all consume absolute probabilities, and those are
exactly what calibration governs. It is worthless *when measured by top-pick
ITM*, which is the metric Piece 3 and Piece 4 both report. Measure the thing
the feature can actually move.

---

## Gap #1 — Shipper Blindness

> **STATUS (2026-09-17): `pp-reranker-1.0` WAS FITTED AGAINST A CONTAMINATED
> BASE, ON 100% OF ITS OWN TARGET POPULATION.**
>
> The base model it reranks was trained on a feature table in which
> `last_3_avg_finish` and `gate_break_avg_last_3` — both active, both
> Doug-rank 2 — carried **fabricated values on every first-corpus-start row**
> and contaminated values on ~70% of second starts (34,137 + 33,971 and
> 19,499 + 19,463 rows). First-time starters are precisely the population
> `pp-reranker-1.0` exists to correct, via `is_first_timer` and
> `pp_career_starts`.
>
> Re-evaluated against a corrected base, the reranker's marginal credit falls
> from **+3.4pp (p=0.093) to +2.6pp (p=0.210)** with an unchanged reranked
> ceiling (191/268 both ways), and its mean |logit shift| **on first-timers
> falls 0.308 → 0.253** while staying flat on other horses. Part of what it
> was doing was correcting this bug.
>
> That compounds c68f2c5, which already found the original +3.9pp shipping
> justification did not survive clean re-evaluation (+1.4pp, p=0.648). The two
> findings are independent and point the same way. See the interlude section
> "the trailing-window contamination fix" below for the full evaluation.
>
> `pp-reranker-1.0` remains live and untouched; this is a note about the
> strength of its evidence, not a change to production.

> **STATUS (2026-08-31): Option A is the natural next Phase 6D target.**
>
> It inherited the position from Gap #6 Option C, which was built, tested and
> closed the same day. The reason is the Feature Design Principle above: Option
> C's field aggregates are **race-level** and cannot reorder a race, whereas
> Option A's PP-backed history features — `pp_career_starts`,
> `pp_avg_speed_last3`, `pp_best_speed`, `pp_speed_fig_slope`,
> `pp_surface_winpct` and the rest — are **horse-level**. They differ between
> runners in the same race, so they supply exactly the within-race variation
> the field aggregates could not.
>
> That is not a guarantee they will work. It is the difference between a
> feature that *can* move the ranking metric and one that provably cannot.
>
> **STATUS: SHIPPED — `pp-reranker-1.0`, live in `card_picks.py` (2026-09-01).**
>
> Option A shipped as a **supplementary reranker** rather than as base-model
> features, because joinable coverage is 0.86%. `dpv1.pkl`, `train_dpv1.py`,
> `feature_builder_dpv1.py` and Piece 4 are untouched.
>
> Standalone cross-validated effect **+3.9pp top-pick ITM over 259 races
> (p=0.064)** — suggestive, not established. Positive on every track with
> evaluable data: CT +6.1pp (98 races), ELP +5.6pp (18), GP +2.1pp (143).
> MNR has no evaluable rows.
>
> > **SUPERSEDED 2026-09-13 — DO NOT QUOTE THE FOUR LINES ABOVE.** That
> > evaluation ran on a `pp_entries_raw` table inflated by duplicate rows.
> > Re-run on the de-duplicated table — shipped artifact untouched, same
> > code path, same CV scheme, same base fold file — the effect is
> > **+1.4pp top-pick ITM on 220 races (p = 0.648)**, which is no evidence
> > of an effect. Per track: **GP replicates exactly (+2.1pp)**, **CT
> > collapses from +6.1pp to +0.00pp**, and **ELP is not in the joinable
> > set at all** — its cards postdate the base fold cutoff. The figures
> > above are retained only so the correction stays traceable.
> >
> > This is **not** evidence that `pp-reranker-1.0` hurts — the clean point
> > estimate is still positive. It is evidence that the justification for
> > shipping it was measurement noise. The artifact is byte-identical and
> > **remains live in `card_picks.py`**; nothing was retrained or unshipped.
> > See *Gap #1 re-evaluation on the clean table, 2026-09-13*.
>
> Rankings now use the reranked P(ITM). The picks page shows base P(ITM)
> alongside it with a `+/-` marker at 2pp, and the log carries `base_p_itm`,
> `final_p_itm`, `reranker_delta` and `reranker_version` per horse.
>
> **Live validation is pending.** `model_health.py` has a base-only vs
> with-reranker section that reads 0/0 until reranked cards are scored;
> ~50-100 races are needed before it means anything. The standalone estimate
> is the prior, not the verdict.
>
> **DIAGNOSIS REVERSED.** This entry originally argued that the missing-data
> block pushes a corpus-invisible horse *down*, so the expensive error was
> treating a low-ranked shipper as a throw-out. Measured on 255 such horses,
> the opposite is true: **the base model on aggregate OVER-ranks
> corpus-invisible horses, it does not under-rank them.**
>
> | horse type | n | actual ITM | base predicts | error |
> |---|---|---|---|---|
> | corpus-visible | 1,655 | 0.421 | 0.408 | -1.3pp |
> | shipper | 108 | 0.324 | 0.350 | **+2.6pp too high** |
> | first-timer | 147 | 0.286 | 0.355 | **+6.9pp too high** |
>
> The mechanism is imputation, not suppression. A blank history block is filled
> with column medians and flagged by `__missing` indicators, which together
> pull the estimate toward a population-level prior around 0.35-0.41. These
> horses actually hit at 0.286-0.324, so the prior is too generous and the
> model lands above their true rate.
>
> **Just Deeds and Outdoor Cat were salient exceptions, not the pattern.** Two
> vivid cases drove the original diagnosis; 255 measured cases reverse it.
>
> **The `shipper_flag` warning in `card_picks.py` stays** — a reader should
> still open the PP on a flagged horse — but its justification has changed. Not
> "the model is unfairly burying this horse" but **"the model cannot see this
> horse and is, on average, too kind to it."** Update any reading of the flag
> accordingly.
>
> `load_pp_card.py` now stages every parsed starter into `pp_entries_raw` in
> the same transaction as the entries insert, plus a `stage` subcommand for
> backfilling cards whose results are already loaded. `pp_entries_raw` is
> **4,266 rows across 56 cards**; CT 2026-08-29 went from 0 rows to 71.
>
> **But coverage is the binding constraint, not ingest.** A backfill sweep on
> 2026-09-01 found **nothing left to stage**: all 45 PP files on the four
> corpus tracks were already staged (38) or are unparseable (7). Joinable
> coverage against `entries` is **0.86%**. See "Coverage ceiling" below before
> planning a retrain around this.
>
> The root cause was not missing code but a manual batch job:
> `parse_pp_files.py parse` was the only writer and was last run
> **2026-08-21T23:29:06**, so every card loaded since had no PP history. It is
> also DROP-and-replace, which is why staging now happens at load time instead
> of depending on someone remembering to re-run it.
>
> **The decisive validation:** Outdoor Cat — the Gap #1 case, ranked 9 of 11
> while being bet to 1/9 — has **0 corpus starts and 9 in PP**, with best speed
> 92 and Prime Power 123. Nine of the nineteen thin-corpus horses on that card
> have more starts in PP than the corpus can see. The other ten are 0 in both:
> genuine first-time starters. **PP separates the shipper from the first-timer,
> which is exactly what the corpus cannot do** and what Gap #6 Option C's third
> component needed.

### What the model can't see

A horse whose entire racing history is at a track outside the training corpus.
DPv1 knows CT, ELP, GP and MNR. A horse shipping in from Laurel, Parx,
Churchill Downs, Penn National or anywhere else arrives with no history the
model can read, and the model does not distinguish "this horse has a weak
record" from "this horse has no record here". Both render as the same thing:
a features block full of NaN and a probability that is a field-average prior
wearing the costume of an assessment.

### Root cause

`feature_builder_dpv1.py` builds every history-derived feature by querying
`entries` and `computed_speed_figures_dpv1` keyed on `horse_id`. Both tables
contain rows for the four training tracks and nothing else. A shipper has no
rows, so the whole history block comes back empty.

The PP bridge (`pp_feature_bridge.apply_to_card`) partially covers this at
prediction time, and it is worth being precise about how far it gets. For
Outdoor Cat on CT 2026-08-29 R8:

* **51** of the model's features were missing before the bridge ran.
* The bridge filled **17** — last-race speed figure, beaten lengths, days
  since last race, distance/class change, equipment and blinkers, running
  style, surface specialist.
* **34 stayed missing**, and they are precisely the career-and-form block:
  `career_win_pct_shrunk`, `career_itm_pct_shrunk`, `last_3_avg_finish`,
  `last_race_finish_pos`, `last_race_won`, `speed_trajectory_3_races`,
  `gate_break_avg_last_3`, `second_race_back_pattern`, `track_specialist_flag`,
  the trainer-angle win percentages, and the pace-projection block.

So the bridge lifts a shipper's coverage — 46% to 64% for Outdoor Cat — while
leaving untouched every feature that describes *how the horse has been
running*. The lift is real but it is not the same thing as the model seeing
the horse.

The data to fix this is already parsed. `pp_entries_raw` holds 75 PP-derived
columns including `pp_career_starts`, `pp_avg_speed_last3`,
`pp_speed_fig_slope`, `pp_best_speed`, `pp_dist_starts`/`pp_dist_wins`,
`pp_surface_starts`/`pp_surface_wins`/`pp_surface_winpct`, `pp_jt_winpct` and
the trainer/jockey angle counts, and where a card has been ingested those
columns are well populated — `pp_career_starts` 100%, the speed block 91.5%,
`pp_prime_power` 95.8%. The feature builder never consults any of it.

**Corrected 2026-08-31.** An earlier version of this entry said the data was
"already in the database", which overstated it. The table holds only **4,318
rows across a handful of dates**, because it is populated by `load_pp_card.py`
and that is not being run routinely. CT 2026-08-29 has **zero rows** in it: its
PP file was parsed directly at prediction time by `pp_feature_bridge` and never
ingested. So Option A has an unmet prerequisite — routine PP ingest — without
which it would have nothing to read on precisely the cards that need it. Treat
that ingest as a small separate task that must land first.

#### PP ingest — implementation notes (2026-09-01)

**What changed.** `load_pp_card.py` gained `stage_pp_entries()` and
`ensure_pp_raw_table()`, called from inside `load_card`'s transaction, plus a
`stage` CLI subcommand that writes PP rows *only*:

```
python scripts_dpv1/load_pp_card.py stage <pp.pdf> --track CT
```

`stage` exists because `load` cannot be used to backfill a card whose results
are already loaded — `remove_card` correctly refuses to delete a real result
chart — and there is no reason to touch `entries` merely to capture PP history.

**Idempotency is at card grain.** Every existing row for `(track, race_date)`
is deleted, then the card is written fresh. Row-level upserting on
`(track, race_date, race_num, program_num)` was rejected because a re-parse can
legitimately produce a *different* set of horses — a scratch dropped, a program
number corrected — and upserting would strand the originals. Verified: staging
CT 2026-08-29 twice leaves 71 rows, not 142.

**Scratches are staged.** The PP file is a pre-race document listing everyone
entered. CT 2026-08-29 staged **71** starters against **59** that went to post;
the 12 scratches are kept, which is the point of a staging table.

**Two compatibility rules with `parse_pp_files.py`,** both load-bearing:
the schema is generated from that module's own `_feature_ddl()` rather than a
copy, so the two writers cannot drift; and `horse_norm` uses that module's
`normalize_name`, because the `match` step joins on it and a second
normalisation would silently fail to match.

**A parser trap worth recording.** `brisnet_pp_parser.horse_to_pp_features()`
expects an older horse-dict shape and returns **almost all NULL** against what
`parse_pp_file` produces today — 3 of 57 columns non-null on a live card. The
current parser returns the `pp_*` columns *directly on the horse dict*, so the
correct staging is `h.get(col)`, which is what `parse_pp_files.py` does and
what the new code mirrors. Anything reaching for the mapper will silently
produce an empty table.

**Known interaction, not fixed.** `parse_pp_files.py parse` still does
`DROP TABLE IF EXISTS pp_entries_raw` and rebuilds from its directory walk.
Rows staged at load time survive that only because PP files live under its
`PP_DIRS` in practice. Making that command incremental is a sensible follow-up
but was out of scope here.

#### What is actually in `pp_entries_raw` now

**4,606 rows, 57 cards, 57 PP feature columns.**

| track | cards | rows | span | |
|---|---|---|---|---|
| CT | 15 | 1,094 | 2026-05-07 .. 2026-08-29 | corpus |
| GP | 16 | 1,576 | 2026-05-08 .. 2026-06-26 | corpus |
| ELP | 2 | 206 | 2026-08-22 .. 2026-08-23 | corpus |
| MNR | 1 | 87 | 2026-08-03 | corpus |
| EVD | 11 | 899 | 2026-05-09 .. 2026-06-25 | no result corpus |
| FP | 12 | 744 | 2026-05-05 .. 2026-06-23 | no result corpus |

Backfilled this session: **CT 2026-08-28 (112), CT 2026-08-29 (71), ELP
2026-08-22 (105)** — the three PP files on disk that had never been parsed.

Column coverage across all rows: **14 columns at 100%, 23 at 90-99%, 14 at
50-89%, 5 at 10-49%, 1 at 0%.**

* **Reliable (100%):** `pp_career_starts`, `pp_days_off`, `pp_running_style`,
  `pp_races_in_60d`, `pp_combo_starts`/`pp_combo_wins`, the equipment and
  blinkers flags, `pp_speed_improving`.
* **Sparse, use with care:** `pp_class_delta` and `pp_last_class` (40.9%),
  `pp_distance_delta` (47.3%), `pp_last_dist` (50.0%), `pp_beaten_len_last`
  (54.7%), `pp_class_drop_count` (59.3%), `pp_jt_winpct` (69.9%).
* **Effectively absent:** `pp_best_speed_aw` at **0.0%** — no all-weather
  surface in this corpus. Do not build a feature on it.
* `pp_best_speed_turf` at 32.9% reflects turf being a minority of these cards
  rather than a parser failure.

#### Coverage ceiling (backfill sweep, 2026-09-01)

**There was nothing to backfill.** Every PP file on disk for the four corpus
tracks is already staged or cannot be parsed:

| track | on disk | staged | unparseable | stageable |
|---|---|---|---|---|
| CT | 17 | 15 | 2 | **0** |
| GP | 25 | 20 | 5 | **0** |
| ELP | 2 | 2 | 0 | **0** |
| MNR | 1 | 1 | 0 | **0** |
| **total** | **45** | **38** | **7** | **0** |

(EVD 11 and FP 12 are also fully staged but have no result corpus to join to.)

The ceiling is **data acquisition, not ingest**. There are 45 PP files, full
stop. More coverage requires more PP files.

##### The 7 unparseable files are a different product, not corrupt

All seven are valid PDFs of 0.66-1.5 MB. Their first page identifies them:

| file(s) | product line |
|---|---|
| working files (`*y.pdf`) | `Ultimate PP's w/ QuickPlay Comments` |
| `gpx0509x`, `ctx0508x`, `gpx0508x` | `Condensed Ult. PP's w/Comments` |
| `gpx0509j`, `gpx0509t`, `gpx0509v` | `Condensed PPs` |
| `CT20260618()_4x9PPs.pdf` | a 4-per-page layout; the text begins with a wagering menu, which is why date detection failed |

`brisnet_pp_parser` targets the Ultimate PP layout. Supporting the condensed
variants is a parser project, and a condensed product may not even carry the
career-stat block that makes this data valuable. Not attempted.

##### Joinable coverage is 0.86%, not the ~2% previously stated

The earlier "~2%" compared raw row count to `entries` and was wrong. The number
that matters is how many entries actually join:

| measure | value |
|---|---|
| `pp_entries_raw` rows | 4,266 |
| entries with a matching PP row | **1,910 of 221,399 = 0.86%** |
| races with any PP row | **259 of 29,910 = 0.87%** |

The gap between 4,266 staged rows and 1,910 joinable ones is mostly EVD and FP
(1,643 rows, no result corpus), plus cards whose results were never loaded and
a residue of program-number mismatches.

Distribution, corpus tracks only: CT 15 cards (May 6, Jun 7, Aug 2), GP 16
(May 7, Jun 9), ELP 2 (Aug), MNR 1 (Aug). Nothing between late June and late
August.

##### Data quality found by looking harder

**A five-fold fan-out, now fixed.** GP 2026-05-09 had **five** source PDFs
staged — `gpx0509a/p/u/y/z` — 425 rows for an 85-horse card. `parse_pp_files.py
parse` inserts per file with no per-card dedup, so every Brisnet product for
that date accumulated. Any Session 2 join on
`(track, race_date, race_num, program_num)` would have silently multiplied
those rows fivefold in a training frame.

Worse, the five did not agree: `gpx0509a.pdf` parsed race 1 with **two horses
on program number 1 and two on number 2**, a mis-parse the other four do not
share. Collapsed by re-staging `gpx0509y.pdf` through the new `stage` path,
which deletes by `(track, race_date)` first. The table now has **one source_pdf
per card, zero duplicated keys**, and is safe to join.

Row count fell 4,606 -> 4,266 as a result. That is a correction, not a loss.

**Follow-up, 2026-09-22 — the collapse had a side effect not recorded here.**
The account above is accurate about the mechanism: the fan-out was collapsed by
re-staging through `load_pp_card.stage_pp_entries`, which deletes by
`(track, race_date)` and re-inserts. What went unrecorded is that the re-staged
rows came back with `match_status` NULL and were never re-matched, so
`gpx0509y.pdf`'s 85 rows sat unclassified from the 2026-09-01 collapse until
2026-09-22, and 75 rows in `entry_pp_features` kept pointing at the
pre-collapse `entry_id` values. Those
75 still carried the old constant `pp_figure_high_recent` until the 2026-09-22
parser fix, and were only caught because that fix's first pass missed them.

Commit `3dfb133` described these as "fan-out de-dup residue", attributing the
collapse to a dedup pass in `parse_pp_files`. **That attribution was wrong** —
there is no such pass; the mechanism is the `load_pp_card` delete-and-reinsert
described above, exactly as this section originally said. Both the NULL status
and the stale rows are fixed as of 2026-09-22, and `load_pp_card` now stamps
`match_status = 'pending_prediction_card'` so a re-stage is visible rather than
silently NULL.

##### The shipper/first-timer split replicates

Across all 28 cards where PP and entries both exist, of horses the corpus shows
as having **zero** career starts:

| | horses | share |
|---|---|---|
| have PP history (**shipper** — invisible to the corpus, not inexperienced) | 108 | **42%** |
| zero in PP too (**genuine first-time starter**) | 147 | 58% |
| total zero-corpus horses | 255 | |

CT 2026-08-29's 50/50 was typical. The per-card range is wide — GP 2026-06-13
was 1 shipper in 14, CT 2026-08-28 was 10 of 10 — which is what one would
expect, since a maiden-heavy card is mostly debuts and a stakes card is mostly
ship-ins. **The distinction is real, it generalises, and DPv1 currently scores
both groups identically.**

##### What this means for Session 2

The feature is well-motivated and the signal is real, but at 0.86% joinable
coverage a PP-backed history feature fires on fewer than one training row in a
hundred. Gap #6 established that a corpus-matched control plus a paired
significance test are the minimum bar for believing a sub-1pp movement; a
feature this sparse is very unlikely to clear it in a fold-level ITM
comparison, however sound it is.

Two honest options for Session 2, worth choosing deliberately rather than
discovering afterwards:

1. **Build it as a prediction-time feature and judge it on live cards**, where
   PP coverage is 100% because the runner is handed the PP file. This is where
   the shipper problem actually bites, and `pp_feature_bridge` already operates
   there.
2. **Build it into training anyway**, accept that the fold comparison will be
   underpowered, and treat the retrain as plumbing rather than evidence until
   PP coverage grows.

What would genuinely change the picture is more PP files — the constraint is
upstream of anything code can fix.

#### PP reranker — built and evaluated standalone (2026-09-01)

`dpv1_pp_reranker_train.py` trains a second-stage logistic model over the base
model's logit; artifact is `dpv1_pp_reranker.pkl`. **`dpv1.pkl`,
`train_dpv1.py` and `feature_builder_dpv1.py` are untouched.** Not yet wired
into `card_picks.py` — that is gated on review.

```
python scripts_dpv1/dpv1_pp_reranker_train.py evaluate --base-folds <folds.csv>
python scripts_dpv1/dpv1_pp_reranker_train.py train    --base-folds <folds.csv>
```

##### Why the small sample is honest here

Two properties, both load-bearing:

* The base contribution is its **out-of-sample fold prediction**, not the
  shipped model's in-sample logit. Otherwise the reranker would learn to
  correct memorisation rather than genuine error.
* The reranker is cross-validated by **race group**, not by entry. Top-pick ITM
  is a within-race ranking metric, so leaking one horse of a race into training
  leaks its rivals' relative standing.

Base logits come from `dpv1_fold_predictions_20260831_corpus_only.csv` rather
than the 2.0 fold file. Same feature set, larger corpus — and it covers ELP and
the August CT cards, which the 2.0 file predates. Using 2.0's folds costs 39
races and excludes the very cards that motivated Gap #1 (220 races, CT+GP only,
May-June).

##### Results — 1,910 rows, 259 races, CT/ELP/GP, 2026-05-08 to 2026-08-29

| model | top-pick ITM | delta | discordant | p (exact McNemar) |
|---|---|---|---|---|
| base (DPv1 alone) | 171/259 = 66.0% | — | — | — |
| reranked (`free`) | 180/259 = 69.5% | +3.5pp | 18 gained / 9 lost | 0.122 |
| **reranked (`offset`)** | **181/259 = 69.9%** | **+3.9pp** | **17 gained / 7 lost** | **0.064** |

**Not significant at 0.05, but far the most promising result Phase 6D has
produced.** Gap #6's best was p=0.135 on a negative delta; this is p=0.064 on a
positive one with discordant races running better than 2:1. It is 259 races and
should be treated as suggestive, not established.

`free` mode learns a **base_logit coefficient of +0.896** — it trusts the base
model at about 90% weight and does not want to discard it. That is a useful
independent check that the base opinion is sound and the PP block is an
adjustment, not a replacement.

##### The finding that revises Gap #1's diagnosis

**The base model OVERRATES corpus-invisible horses. It does not underrate
them.** Measured on the 1,910-row set:

| horse type | n | actual ITM | base model's mean P(ITM) | error |
|---|---|---|---|---|
| corpus-visible | 1,655 | 0.421 | 0.408 | -1.3pp (well calibrated) |
| **shipper** (PP history, corpus blank) | 108 | **0.324** | 0.350 | **+2.6pp too high** |
| **first-timer** (blank in both) | 147 | **0.286** | 0.355 | **+6.9pp too high** |

The fitted coefficients follow: `is_first_timer` **-0.501**, `is_shipper`
**-0.174**. The reranker earns its gain by pushing corpus-invisible horses
*down*, not by rescuing them.

The mechanism is visible directly. The base model puts a corpus-invisible horse
in the top-pick slot in **18 of 259 races (6.9%)**; the reranker cuts that to
**9 (3.5%)**. Across the 47 races where the top pick changed, base hit 23 and
reranked hit 33 — **net +10**.

This contradicts what this entry previously argued. Gap #1 said the missing-data
block "pushes the horse *down* rather than toward the field mean" and that
"treating a low-ranked shipper as a throw-out is the expensive error." On this
sample the opposite holds: the base model is too *generous* to horses it cannot
see, and **Just Deeds and Outdoor Cat were salient exceptions rather than the
pattern**. Two vivid cases drove the diagnosis; 255 measured cases reverse it.

The warning shipped in `card_picks.py` remains useful — a reader should still
check the PP directly on a flagged horse — but the reason has changed. It is not
"the model is unfairly burying this horse". It is "the model cannot see this
horse, and on average it is too kind to it."

##### Final specification (2026-09-01, cleanup pass)

The `pp_running_style` caveat was investigated by refitting three ways. All
figures are cross-validated by race group, offset mode, 259 races.

| spec | top-pick ITM | delta | gain/lose | p |
|---|---|---|---|---|
| A `reference-na` (original) | 181/259 = 69.9% | +3.9pp | 17/7 | 0.064 |
| B `drop` running_style | 178/259 = 68.7% | +2.7pp | 12/5 | 0.143 |
| **C `explicit-na` (adopted)** | **181/259 = 69.9%** | **+3.9pp** | **17/7** | **0.064** |

A and C are identical because they span the same column space — four degrees of
freedom over five style levels, differently parameterised. C is adopted because
it is the *interpretable* parameterisation, not because it scores better.

**The key flags are stable across all three specs**, which is the answer to the
leak worry:

| spec | `is_first_timer` | `is_shipper` |
|---|---|---|
| A | -0.5014 | -0.1736 |
| B | -0.5482 | -0.1822 |
| C | -0.4642 | -0.1698 |

The core signal — demote horses the corpus cannot see — does not depend on
running style at all.

**Is `pp_running_style` genuine or a proxy for "has a record"?** Spec C settles
it by giving availability its own coefficient:

* `running_style__p` **+0.191** — a real style contrast against `e`
* `running_style_unknown` **-0.120** — the pure data-availability term
* `running_style__ep` -0.060, `running_style__s` -0.001

The largest style term is a genuine contrast and it is *larger* than the
availability indicator. The two are not collinear either: `na` appears in 265
rows, 63% of them corpus-invisible, but **89 corpus-invisible rows carry a known
style**. So running style is doing real work, with a second-order availability
component that spec C now isolates rather than hides.

Dropping it entirely (spec B) costs 1.2pp and answers nothing. Occam favours the
simpler model only when the effect is close; a 30% relative reduction is not
close, and spec C is the same size as A while being easier to read in six
months.

**Final coefficients** (`dpv1_pp_reranker.pkl`, `pp-reranker-1.0`, offset mode,
12 features, intercept -0.786):

```
is_first_timer          -0.4642      pp_best_speed__missing  +0.0644
running_style__p        +0.1907      running_style__ep       -0.0603
is_shipper              -0.1698      pp_best_speed           +0.0127
pp_races_in_60d         -0.1242      pp_career_starts        +0.0103
running_style_unknown   -0.1195      career_starts_delta     +0.0052
                                     pp_days_off             -0.0011
                                     running_style__s        -0.0008
```

`career_starts_delta` and `pp_days_off` are inert. The work is done by the two
indicator flags, running style, and `pp_races_in_60d`.

##### Per-track breakdown

| track | races | rows | ITM base | ITM reranked | delta | gain/lose | p |
|---|---|---|---|---|---|---|---|
| CT | 98 | 729 | 69/98 = 70.4% | 75/98 = 76.5% | **+6.1pp** | 8/2 | 0.109 |
| GP | 143 | 1,012 | 90/143 = 62.9% | 93/143 = 65.0% | +2.1pp | 7/4 | 0.549 |
| ELP | 18 | 169 | 12/18 = 66.7% | 13/18 = 72.2% | +5.6pp | 2/1 | 1.000 |
| MNR | — | — | — | — | — | — | — |
| **all** | **259** | **1,910** | **171/259 = 66.0%** | **181/259 = 69.9%** | **+3.9pp** | **17/7** | **0.064** |

**The effect is positive on every track that has evaluable data**, which is the
generalisation check. It is not a CT-only artifact — though CT (+6.1pp) carries
most of it and GP (+2.1pp) is weak.

MNR has no rows: its single PP card (2026-08-03) has no loaded entries to join
to. ELP's 18 races are too few to mean anything on their own, which is a pity —
at **38.5% corpus-invisible runners** against CT's 8.4% and GP's 12.7%, ELP is
where the reranker has by far the most to do and the least sample to prove it.

##### Deployment verification, CT 2026-08-28 and 2026-08-29

Both cards generated successfully, 21 races, 159 horses.

* **Reranker fired on 159 of 159 horses (100%)** — the predicted outcome for a
  live card handed a PP file, and the reason this was built as a
  prediction-time reranker rather than a training feature.
* All four log fields populate on every row; `reranker_version` is
  `pp-reranker-1.0` throughout.
* Logit delta ranged -0.657 to +0.664, mean +0.053. **76 of 159 horses moved
  at least 2pp** in P(ITM).

**Two of 21 races had the top pick change, and they split one-all.**

| race | base top pick | reranked top pick | outcome |
|---|---|---|---|
| CT 8/29 R6 | #6 Improbable Dream 47.9 -> 36.5 (-0.657) | #7 Saint Shance 36.3 -> 52.3 (+0.485) | **reranker right** — Saint Shance 2nd, Improbable Dream 6th |
| CT 8/29 R8 | #10 Solomons Gold 70.1 -> 68.5 (-0.057) | #2 Outdoor Cat 64.1 -> 68.7 (+0.228) | **reranker wrong** — Solomons Gold 2nd, Outdoor Cat DNF |

R6 is the mechanism working as designed: Improbable Dream has 0 corpus starts
and 5 PP starts with no speed figure; Saint Shance has 2 corpus and 7 PP starts
with a best speed of 88. The reranker demoted the one PP could not vouch for
and promoted the one it could.

R8 is worth recording plainly. **Outdoor Cat — the horse this entire gap was
named for — was promoted to top pick by the reranker and then did not finish.**
The base model's pick finished second. One race proves nothing either way, but
it is a fitting coda to the diagnosis reversal: the anecdote that motivated
Gap #1 did not pay off even once the model was rebuilt to act on it.

##### Notes for whoever picks this up

* The artifact is a `__main__` pickle. Use
  `dpv1_pp_reranker_train.load_reranker()`, never a bare `pickle.load`.
  `card_picks.get_reranker()` wraps it and returns None on any failure, so a
  missing or broken artifact degrades to base-model behaviour with a warning
  rather than killing the card.
* Inference builds its features by calling the training module's own
  `build_features()`, so the two cannot drift apart. A feature-name mismatch is
  detected and skips the rerank rather than scoring against the wrong columns.
* The `pp_best_speed` imputation median (79.0) is stored in the artifact's
  `training_notes`. Without it a live card would impute against its own field
  and use a different scale from the fitted coefficients.
* The adjustment is applied to the *fundamental* probability and then pushed
  back through `normalise_itm` and `invert_harville`, so P(win) and the
  simulator stay consistent with the reranked P(ITM) instead of describing a
  different race.

##### Session 3 follow-ups

1. ~~**`parse_pp_files.py` per-card idempotency**~~ — **DONE 2026-09-02.**
   `parse` gained an `--incremental` flag: `CREATE TABLE IF NOT EXISTS` instead
   of `DROP`, and each parsed card replaces only its own rows. Default stays
   drop-and-replace for backward compatibility. Card-grain replacement rather
   than row-grain UPSERT, because the table has no UNIQUE constraint on
   `(track, race_date, race_num, program_num)` and adding one is unsafe — the
   parser has emitted two horses on the same program number in one race, which
   a unique index would turn into an insert failure.

   It also closes the fivefold-multiplication hole: parsing a second Brisnet
   product for a card now replaces rather than accumulates, and warns naming
   the superseded source. Verified on a database copy — 4,266 rows preserved,
   zero duplicate keys, zero cards with multiple sources; default mode
   reproduces the old 4,606-row state exactly.

2. **PP acquisition automation** — **now unblocked.** New PP files can be
   staged without a full rebuild, either through
   `parse_pp_files.py parse --incremental` for a catalogue sweep or
   `load_pp_card.py stage` for a single card. Coverage at 0.86% remains the
   binding constraint on everything in Gap #1 and is upstream of anything code
   can fix; this removes the ingest friction that made growing it painful.

##### Loading the artifact

The pickle is written by this script run as `__main__`, so
`PPReranker` is pickled as `__main__.PPReranker` and a bare `pickle.load`
elsewhere raises AttributeError — the same property `dpv1.pkl` has. Use
`dpv1_pp_reranker_train.load_reranker()`, which installs the shim.

##### Feature notes (superseded by the cleanup pass above)

The `pp_running_style` caveat recorded here on first build — that the one-hots
might be re-encoding "has a racing record" — was investigated and largely
cleared. Spec C isolates the availability term at -0.120 against a genuine
style contrast of +0.191, and the two indicator flags are stable whether style
is included or dropped. Kept as a record of the concern and how it was settled.

##### An implementation bug worth recording

The first `offset` implementation fitted `w . X` against `y` *ignoring*
`base_logit`, then added `base_logit` at prediction time. That is not an offset
model — it is an equal-weight ensemble of two full predictors, double-counting
the signal, and it showed up as an intercept of **-2.59** compensating for the
doubled scale. It scored *better* (70.3%) precisely because ensembling helps,
which is exactly how such a bug survives review.

Replaced with a true penalised offset fit (L-BFGS, `fit_offset_logistic`),
since sklearn has no offset term and statsmodels is not installed. Corrected
intercept is **-0.884** and the mean absolute logit shift fell from 0.452 to
0.192.

##### Session 3 candidates (noted, not started)

1. **Make `parse_pp_files.py` per-card idempotent** — scope its
   drop-and-replace to one card instead of the whole table, so it can be run
   routinely without wiping load-time staged rows.
2. **PP file acquisition automation** — coverage is the binding constraint at
   0.86%, and it is upstream of anything code can fix.

#### Three things that affect Option A's feature design

**1. Start counts are far more reliable than speed figures.**
`pp_career_starts` is populated for every row; the speed block is 91-95% and,
more importantly, is often NULL *precisely for the lightly-raced horses that
matter here*. On CT 2026-08-29, Reportittourlawyer has 2 PP starts and no
`pp_best_speed` at all. A shipper feature built on PP speed will be NULL for a
meaningful share of the horses it exists to serve; one built on PP start counts
will not.

**2. The first-timer/shipper split is now available and is the single most
valuable thing here.** `pp_career_starts = 0` with `career_starts = 0` is a
true debut runner; `pp_career_starts > 0` with `career_starts = 0` is a shipper
the corpus cannot see. Nine of nineteen thin-corpus horses on CT 2026-08-29
fell on the shipper side. These are opposite situations that DPv1 currently
scores identically, and this is horse-level, so it can reorder a race — unlike
the field aggregates of Gap #6 Option C.

**3. Coverage is thin and recent, which caps what a retrain can prove.**
Superseded by the Coverage ceiling section above: the real joinable figure is
**0.86%**, not the ~2% first stated, and a backfill sweep found nothing left to
stage. Concentrated in May-June and late August 2026. A PP-backed history fallback will therefore fire
on a small minority of training rows. That is not a reason not to build it, but
it does mean a fold-level ITM comparison may be underpowered in the same way
Gap #6's was — and the Gap #6 sessions established that a corpus-matched
control plus a paired significance test are the minimum bar for believing any
sub-1pp movement. Expect to need PP files loaded across many more cards before
a retrain can settle the question.

### How it manifests in picks

The shipper ranks low, usually mid-pack to last, with a coverage figure in the
40s. The morning line disagrees sharply — the horse is often favoured — and
the live tote disagrees more sharply still. The model is not making a
contrarian call it can defend. It is ranking a horse it cannot see, and the
missing-data block pushes the horse *down* rather than toward the field mean.

The tell is the combination: low coverage, low rank, short price.

### Observed cases

| Date | Race | Horse | Model rank | ML | Coverage | Notes |
|---|---|---|---|---|---|---|
| 2026-08-28 | CT R3 | #2 Just Deeds | 4 of 8 entered (6 started) | 3/5 | 45% | **Won**, final odds 1/5, despite stumbling at the start. Prime Power 116.1. Zero prior starts in corpus — the only `entries` row for this horse is the race itself. |
| 2026-08-29 | CT R8 | #2 Outdoor Cat | 9 of 11 (6 of 11 with the PP bridge applied) | 3/5 | 46% | Bet to 1/9 live pre-race. Prime Power 123.0. Zero prior starts in corpus. |

Both horses were the shortest price in their race and both sat in the bottom
half of the model's ranking. Neither was a first-time starter — both had full
past-performance lines in the Brisnet PP file, parsed and available.

### Frequency estimate

Measured as the share of starters with fewer than two prior starts in the
corpus at the time of their race:

| Track | Window | Thin-history starters |
|---|---|---|
| CT | 2026-07-30 → 2026-08-29 | 140 / 920 = **15.2%** |
| ELP | 2026-08-01 → 2026-08-23 | 656 / 883 = **74.3%** |

CT's figure is the one that matters for routine use: roughly one starter in
seven, or **one to two per race**. ELP's 74.3% is a different problem in
degree — a boutique meet whose runners nearly all ship in — and it is the
reason the Phase 6C ELP model underperforms its home-track counterpart.

Applying the interim warning rule to live cards gives a consistent picture:
9 of 71 horses flagged on CT 2026-08-29 (12.7%), 5 of 57 on CT 2026-07-25
(8.8%).

### Impact on picks

What a reader might get wrong:

* **Treating a low-ranked shipper as a throw-out.** This is the expensive
  error. A rank of 9 of 11 reads as a considered judgment; for a shipper it is
  an absence of judgment. Just Deeds won at 1/5 from rank 4.
* **Reading the model/market disagreement as an edge.** The whole value of
  DPv1's fundamental is that it forms an opinion without looking at the board,
  so disagreement with the price is normally informative. On a shipper it is
  not information, it is a blind spot, and betting against the market on that
  basis is betting on nothing.
* **Trusting P(ITM) as calibrated.** For a shipper the probability is closer
  to a prior than an assessment, and its position in the ranking is largely an
  artifact of how the missing-data block happens to score.
* **Exotics construction.** A shipper wrongly excluded from a tri/super box is
  a structural hole in the ticket, not a marginal one.

### Proposed fix — options

**Option A — PP-backed history fallback in the feature builder.**
When a horse has no corpus history, populate the history block from
`pp_entries_raw` instead of leaving it NaN. The data is already parsed and
stored; the work is a fallback join in `feature_builder_dpv1.py`, a scale
reconciliation, and a retrain.
*Effort: medium-large, roughly 2-4 sessions.*

> **PREREQUISITE — do not start Option A until this is done.**
> `load_pp_card.py` must be fixed so that PP cards are actually ingested into
> `pp_entries_raw` as a matter of routine. The table currently holds 4,318 rows
> across a handful of dates and has **zero rows for CT 2026-08-29**, whose PP
> file was read directly at prediction time by `pp_feature_bridge` and never
> stored. Building the fallback join first would produce a feature that is NULL
> on exactly the cards it exists to serve, and worse, would look like it worked
> on the few dates that happen to be loaded. Fix the ingest, confirm coverage
> across recent cards, then build the join.
> *(Agreed with Doug, 2026-08-31.)*

Risks, both real:
- **Scale mismatch.** Brisnet speed figures are not `computed_speed_figures_dpv1`
  figures. Feeding them into the same column without calibration would put two
  different units in one feature. A mapping has to be fitted on horses that
  appear in both sources.
- **Leak class.** The obvious implementation adds a "history came from PP"
  indicator, which is a missingness-derived feature — precisely the class that
  has bitten this project before. If such an indicator is added it must be
  validated the way the earlier leaks were, not assumed safe.

**Option B — load result charts from the shipper tracks.**
Acquire and load Laurel, Parx, Churchill, Penn National and the rest, so the
shippers stop being shippers. This is the only option that fixes the problem at
its source rather than patching around it.
*Effort: large and open-ended.* Per-track parser validation, an unbounded data
acquisition commitment, a corpus rebuild and a retrain. The track list has no
natural end — CT alone draws from a dozen tracks.

**Option C — coverage-aware shrinkage at prediction time.**
Do not add information; stop the model from spending information it does not
have. When coverage is low, shrink the horse's score toward the field mean
instead of letting the missing-data block push it to the bottom.
*Effort: small, roughly 1 session.* Purely a runtime change, no retrain.
It would not have ranked Just Deeds first, but it would have moved it from
"throw-out" to "unknown", which is the honest answer.

**Option D — warning only.** Implemented; see below.

### Recommended option and why

**Option A**, with **Option C** shipping alongside it as a stopgap.

Option A is recommended because the data already exists in the database. This
is not a data acquisition problem dressed as a modelling problem — the PP files
are parsed, `pp_entries_raw` is populated, and the feature builder simply never
looks at it. That makes A by a wide margin the best value per unit of effort,
and it addresses the actual cause: the history block is empty when a filled
version is sitting one join away.

Option B is the theoretically correct fix and should not be attempted. It
trades a bounded engineering task for an unbounded data-acquisition
commitment, and it would still leave every *new* shipping track blind until
someone noticed and loaded it.

Option C is recommended alongside rather than instead, because it is cheap,
needs no retrain, and is honest in a way A is not yet: until A is validated,
shrinking toward the mean states "no opinion" rather than manufacturing one.

The sequencing matters: C is safe to ship immediately, A needs a retrain and
therefore a Piece 4 promotion decision, which needs a much larger out-of-sample
window than currently exists.

### Interim mitigation — shipped

`card_picks.py` flags likely shippers inline. A horse is flagged when **corpus
coverage is under 60%** *and* it has **fewer than two prior starts** across
CT/ELP/GP/MNR. Both conditions are required: low coverage alone catches
first-time starters, who are genuinely unknown to everybody and not a model
failure; no corpus history alone catches horses the today's-race fields still
describe well.

The warning prints under the horse's reasons block:

```
        ⚠ SHIPPER — check PP directly, model may be blind to prior form
```

Coverage for this test is measured **before** the PP bridge runs. The bridge
lifts a shipper's coverage substantially — 46% to 64% for Outdoor Cat — which
would push the horse back over the threshold and silence the warning on exactly
the runs where the reader has the PP file open. What the warning is about is
what the corpus knows, and that is the pre-bridge number.

Every logged prediction now carries `shipper_flag` and `corpus_coverage`, so
`model_health.py` can eventually report shipper-warning frequency and, once
enough cards accumulate, the ITM rate of flagged horses against unflagged ones.
That comparison is the empirical case for or against Option A.

**This is a warning, not a fix. The model is exactly as blind as it was.**

---

## Gap #2 — Pace Scenario

### Status: DOCUMENTED, TESTED, CLOSED — NEGATIVE (2026-09-17)

The hypothesis was that DPv1 reads per-horse running style but not the
**race-level pace shape**, so it cannot know that three front-runners in one
field produce a different race than one front-runner and five closers.

Per the Feature Design Principle, the race-level quantity is constant within a
race and can only move calibration. The testable form of the hypothesis is
therefore the **interaction**: own running style × race pace shape. That is
what was measured.

**Result: four of five pre-registered predictions are null, the fifth does not
survive multiple-comparison correction or threshold perturbation, and the
oracle ranking bound is under 0.05pp. There is no ranking signal to build
around.** Detail below, then two side findings that are worth more than the
main result.

### What the model already has

Three active features already carry this, all built from prior starts only
(`new_features/pace_bias_features.py`):

| Feature | Level | Values |
|---|---|---|
| `early_pace_position_projected` | horse | front / press / off, from the style of the most recent prior start |
| `running_style_last_3` | horse | front / stalk / mid / close, dominant over last ≤3 starts |
| `pace_pressure_in_race` | **race** | hot (`n_front>=3`) / moderate (`==2`) / slow (`<=1`), null when fewer than 3 runners are projectable |

Style itself comes from `style_from_position` on the first pace call of the
prior race: pos ≤2 front, ≤4 stalk, ≤6 mid, else close. So the corpus already
encodes the E / E-P / P / S distinction, and it already encodes the field-wide
pace count. The gap, if any, is only that the two enter as separate main
effects and never multiply.

### Method

Out-of-sample fold predictions `dpv1_fold_predictions_20260913_step3_base.csv`
— 119,535 rows, 15,971 races — joined to `entry_features_dpv1`, restricted to
the 118,825 rows with an observed `finish_pos`. Ranking is measured on
`p_fund` (top-pick ITM 64.65%), the fundamental column `card_picks` actually
ranks on, not the market-blended `y_pred`.

Metric: **within-race demeaned residual.** `resid = y_true - p_fund`, then the
race mean is subtracted. Demeaning removes every quantity that is constant
inside a race by construction, so whatever survives is necessarily a
within-race — that is, ranking-capable — effect. Uncertainty is a 2,000–4,000
draw bootstrap **clustered on race**, since horses in one race are not
independent.

One correction had to be applied before any cell mean could be read, and it
changes the answer — see the confounder section below.

### Bucket sizes

15,237 of 15,971 races have ≥3 projectable runners. Mean composition per race:
1.54 front, 1.77 press, 3.25 off, 6.56 projectable of 7.44 starters.
`pace_pressure_in_race`: slow 58,561 rows / moderate 32,819 / hot 22,786 /
null 5,369. Coverage of the horse-level style columns is 84.8–84.9%
(a horse with no prior start has no projection); the race-level shape is 95.5%.

### The confounder that has to be removed first

The raw cell means looked promising: `front × slow` came in at **+1.99pp**
[+0.73, +3.18] and `off × slow` at −0.51pp [−0.88, −0.13]. Both vanish or
halve under a control, because the within-race residual has a large monotone
dependence on the horse's **own predicted level**:

| predicted rank in race | mean p_fund | actual ITM | resid_wr |
|---|---|---|---|
| 1 | 62.2 | 64.6 | **+2.37pp** |
| 2 | 53.5 | 55.7 | +2.14pp |
| 3 | 47.3 | 49.2 | +1.87pp |
| 4 | 41.7 | 42.5 | +0.83pp |
| 5 | 36.2 | 34.6 | −1.38pp |
| 6 | 30.5 | 27.9 | −2.02pp |
| 8 | 20.5 | 16.9 | −3.19pp |
| 10 | 13.6 | 11.8 | −3.00pp |

That is a 5.7pp spread — **four times any pace effect measured here** — and it
is present in every cell. Front-runners are over-represented at the top of the
board and closers at the bottom, so any style × shape table reads this level
effect as if it were a pace effect. Controlling for it (20 `p_fund` quantile
bins, and independently a `pred_rank × field_size` grid, which agree) is what
the numbers below do.

### Interaction strength, after the level control

| prediction | cell | mean | p | 95% CI |
|---|---|---|---|---|
| closers over-perform in hot pace | off × hot | +0.61pp | 0.167 | [−0.21, +1.48] |
| front-runners under-perform in hot pace | front × hot | −0.33pp | 0.405 | [−1.05, +0.41] |
| front-runners over-perform in soft pace | front × slow | **+1.35pp** | **0.038** | [+0.08, +2.58] |
| pressers, hot pace | press × hot | +0.94pp | 0.149 | [−0.33, +2.21] |
| pressers, soft pace | press × slow | −0.18pp | 0.553 | [−0.81, +0.43] |

**The hot-pace half of the hypothesis is rejected outright.** Neither "closers
over-perform when the pace is contested" nor "front-runners collapse when the
pace is contested" is detectable. `front × hot` is the single cell the
hypothesis was most confident about and it is −0.33pp, p=0.405, on 9,602 rows.

One cell survives nominally: the lone front-runner in an uncontested-pace race,
+1.35pp. Bonferroni over the five pre-registered tests requires p < 0.010 and
it comes in at 0.038, so it does not clear correction. The 4-level
`running_style_last_3` version of the same table produces `front × slow`
+1.09pp [+0.01, +2.18] and one unhypothesised cell, `mid × moderate` −1.14pp —
the latter being roughly what 12 cells at α=0.05 will hand you for free.

### Threshold-perturbation stability

The lone-speed cell is a **single-bin** effect:

| cell definition | mean | p | n |
|---|---|---|---|
| front-style, `n_front < 2` (hot := 2+) | +1.28pp | 0.049 | 5,284 |
| front-style, `n_front < 3` (hot := 3+, **shipped cut**) | +0.33pp | 0.379 | 13,976 |
| front-style, `n_front < 4` | +0.08pp | 0.803 | 20,021 |
| front-style, `n_front < 5` | −0.03pp | 0.913 | 22,581 |
| front-style, `n_front` **exactly 1** | +1.28pp | 0.048 | 5,284 |
| front-style, `n_front` **exactly 2** | −0.25pp | 0.578 | 8,692 |
| front-style, `n_front` **exactly 3** | −0.50pp | 0.304 | 6,045 |

Replacing the count with `front_share` gives the same shape: Q1 (share 0.19)
+1.05pp p=0.044, Q2–Q4 null and sign-flipped.

This cuts both ways and the report should say so. **Against:** an effect that
exists in exactly one bin at p≈0.05, among nine-plus cells examined, is
indistinguishable from noise, and it is the bin the shipped `>=3` threshold
does *not* isolate. **For:** "nobody else wants the lead" is a genuinely
binary mechanism, so single-bin concentration is what a real uncontested-lead
effect would look like, and the +1.28pp at `n_front==1` → −0.25pp at
`n_front==2` step is mechanistically the right shape. The perturbation test
cannot separate these two readings. The ranking bound below is what settles it.

### Redundancy with existing features

The effect is not already priced by the other pace machinery, but neither is it
cleanly its own thing:

* Within quartiles of `pace_progression_last_race`, lone-speed is +0.43pp
  (Q1, n=3,089) and +4.26pp (Q2, n=1,912) — concentrated, not uniform.
* Within `track_bias_running_style == front`, lone-speed is +1.94pp [+0.57,
  +3.31]; the 90-day bias feature does not absorb it.
* Whether `running_style_last_3` agrees with the projection barely matters:
  +1.92pp when it agrees, +2.42pp when it does not.

### Distance and surface

No usable distance interaction. Lone-speed is +1.95pp [+0.37, +3.47] in
sprints (n=3,494) and +2.06pp [−0.12, +4.20] in routes (n=1,745) — the same
point estimate, the route arm simply smaller. The hot-pace cells are null in
both. By surface, lone-speed is +1.63pp dirt, +3.03pp all-weather, +2.20pp
turf; the ordering is not significant and the all-weather arm is 1,072 rows.

The hypothesis that sprint and route pace pressure behave differently is not
supported.

### The finding that closes the gap: the ranking bound

Even granting every cell effect at full measured strength, the ranking cannot
move. Cell offsets were fitted on the same data they were measured on and
added to `p_fund` — an **oracle** that no out-of-sample feature can beat:

| re-ranking | top-pick ITM | change | top pick changed |
|---|---|---|---|
| baseline `p_fund` | 64.648% | — | — |
| oracle, proj × 3-level shape (9 cells) | 64.617% | **−0.031pp** | 2.3% of races |
| oracle, style3 × shape (12 cells) | 64.692% | **+0.044pp** | 3.1% of races |
| oracle, lone-speed cell only | 64.667% | **+0.019pp** | 0.8% of races |

An in-sample oracle worth +0.04pp is worth nothing out of sample. The reason
is structural: the lone-speed cell is 4.4% of rows, at most one horse per race,
and a +1.35pp nudge to a single horse's P(ITM) crosses the top-pick boundary in
0.8% of races. The pace interaction passes the Feature Design Principle — it
does vary within a race — and still cannot reorder anything, which is the
Principle's own "necessary, not sufficient" clause landing for the third time
after Gap #6's main effects and interactions.

**No feature should be built for Gap #2.** Not because the pace scenario does
not matter to a race, but because the corpus-derived style projection resolves
it too coarsely for the residual to be actionable, and the one cell that shows
anything cannot reach the picks.

### Two side findings, both larger than the result

**1. `pace_pressure_in_race` and `expected_pace_shape` are the same column.**
Byte-identical on all **222,362 rows** of `entry_features_dpv1`, and
identically null. They are the same `shape` Series assigned twice in
`compute_pace` (`pace_bias_features.py:102-105`), registered as two separate
active features in buckets 6 and 8. So two of the 95 active fundamental
features are one feature. It is not a leak, and the pace shape is constant
within a race, so it could not affect any ranking result on record.

> **CORRECTED 2026-09-18.** This paragraph originally said the pace shape
> entered the linear predictor with "double weight" and that the duplicate
> would "silently double any future pace-shape coefficient". **That was
> wrong.** The fit is regularized (L2), and with two identical columns it
> **split one effect evenly across the two copies**. `dpv1.2.2-4track-g4fix`
> carries identical coefficients on both, e.g. −0.0374 on each `__hot` level.
> Fitted without the duplicate, the single coefficient is −0.0767, roughly
> their sum (MISSING +0.0784 → +0.0881, moderate −0.0305 → −0.0318, slow
> +0.0185 → +0.0191). So the pace shape's total contribution to the predictor
> was about what one column would give. What the duplicate actually did:
>
> * **Cosmetic.** Each printed coefficient showed **half** the feature's true
>   size, so any coefficient-rank or importance reading understated it.
> * **Regularization.** Splitting a weight across two copies halves its L2
>   penalty, so the feature was regularized **less** than intended. At
>   `l2 = 0.001` that is a mild shift.
> * A wasted feature slot.
>
> Removing it moved predictions by a mean |Δp| of 0.0015, left top-pick ITM
> flat (+0.013pp, p 0.908), and cost +0.00003 fundamental log-loss (z +2.64),
> most likely optimizer termination rather than a feature effect: both fits
> converged in under 100 of 400 iterations, and the de-duplicated fit reached
> a slightly *lower* training objective. Source: the 2026-09-18 pace-duplicate
> retrain, `_pacefix/` (control reproduced live bit-for-bit). Fixed and
> promoted as `dpv1.2.3-4track-pacefix`; see `PHASE_6E_LOGGING.md`.

**2. The fundamental model under-disperses within race.** The rank table above
is a clean monotone calibration error: rank 1 is priced 62.2% and returns
64.6%, rank 10 is priced 13.6% and returns 11.8%. `p_fund` sums to 3.004 per
race on average, so the race-level total is right; the *spread* around it is
compressed. Because the error is monotone in `p_fund`, it reorders nothing —
this is a calibration finding, not a ranking one, and it belongs with Gap #8's
class-drop result rather than with anything in the ranking line of work.
Anything that would price P(ITM) in absolute terms — ticket EV, Kelly
sizing, a confidence band on a pick — is reading numbers that are too flat at
both ends.

**Methodological note for gaps #3, #4, #5 and any future cell diagnostic.**
The level effect in that table will contaminate any residual-by-bucket table
where the bucket correlates with the horse's own predicted strength, which is
most interesting buckets. Strip it — `p_fund` quantile bins or a
`pred_rank × field_size` grid, they agree here — before reading a cell mean.
Gap #2's headline cell fell from +1.99pp to +1.35pp and its supporting cells
fell to nothing under that control alone.

### Reproducing this

Read-only throughout: no model retrained, no feature built, no reranker
touched, no change to `card_picks.py`. Scripts are session scratch, not
committed; the analysis is four steps — join folds to `entry_features_dpv1`,
demean the residual within race, subtract the `p_fund`-quantile mean, then take
race-clustered bootstrap means by (style, shape) cell.

## Gap #3 — Hot Trainer/Jockey Combo

### Status: DOCUMENTED, TESTED, CLOSED — SIGNAL REAL BUT IMMATERIAL (2026-09-17)

The hypothesis was that `trainer_*_winrate_shrunk` and `jockey_*_winrate_shrunk`
enter separately, so a pairing that produces more together than either rate
predicts alone is invisible to the model.

**The premise is correct.** The combo features exist in the catalog and are all
**inactive**: `trainer_jockey_combo_winrate_shrunk`, `trainer_jockey_combo_starts`,
`trainer_jockey_bond_strength` and `is_first_time_combo` are `active=False`
(all Doug-rank 3), and no combo column exists in `entry_features_dpv1`. The
model has no representation of the pairing.

**The signal is real.** Unlike Gap #2, this is not a marginal cell that fails
under correction: the residual slope on combo delta is positive at every
minimum-sample threshold tested, with a clean placebo. **And it is still not
worth building**, because the in-sample oracle re-rank tops out at **+0.069pp**.

This gap closes for the same reason as Gap #2 but on different evidence:
there Gap #2's effect was probably not there, here Gap #3's effect *is* there
and cannot reach the picks.

### Method

Same harness as Gap #2. Out-of-sample folds
`dpv1_fold_predictions_20260913_step3_base.csv`, 118,825 scored rows, 15,971
races, **2023–2026** (the fold set does not reach back to the corpus start).
Ranking measured on `p_fund`, baseline top-pick ITM 64.648%.

Combo rates are **strictly prior**: per `(trainer, jockey)` pair, starts and
ITM finishes are accumulated by race date and the whole of the current day is
subtracted, so no same-day leakage. Same for the trainer's and the jockey's own
rates. 220,943 scored entries, 29,330 distinct pairs.

Expected-under-independence is **log-odds additive**:
`sig(logit(t) + logit(j) - logit(base))`. The union form suggested in the brief,
`1-(1-t)(1-j)`, is wrong for a rate this size — it predicts 0.688 against an
observed 0.493 on established pairs, so every pair would score as ice-cold.
Log-odds independence centres correctly: mean expected 0.4889 against mean
actual 0.4925 (+0.37pp) on pairs with ≥30 prior starts.

Combo delta = shrunk combo rate − expected, shrinking toward the pair's *own*
independence expectation with k=30, which is the right null.

**The level effect from Gap #2's methodological note was stripped first**
(20 `p_fund` quantile bins, cross-checked against a `pred_rank × field_size`
grid). It mattered in the opposite direction from Gap #2:

| | raw `resid_wr` | level-stripped |
|---|---|---|
| slope on combo delta, min 30 starts | +0.033, p=0.394 | **+0.092, p=0.021** |

`corr(combo delta, p_fund) = −0.277`, so the level effect was *masking* the
signal rather than manufacturing it. Gap #2's note is load-bearing in both
directions: strip first, then read, whichever way it moves the answer.

### Bucket distributions

35.8% of rows (42,581) have a pair with ≥30 prior starts together; 14,949 of
15,971 races contain at least one. Within those, at a ±5pp threshold:

| bucket | rows | of qualifying | of all rows |
|---|---|---|---|
| HOT (delta ≥ +5pp) | 7,136 | 16.8% | 6.0% |
| NEUTRAL | 26,793 | 62.9% | 22.5% |
| COLD (delta ≤ −5pp) | 8,652 | 20.3% | 7.3% |

Prior starts together: median 9, 75th pct 38, 99th pct 695. Half of all rows
have fewer than 10 starts together, which is why a minimum-sample rule is not
optional — the unshrunk delta has an 8.01pp standard deviation on ≥30-start
pairs alone.

### Why bucket means cannot be read against zero

All three buckets came out positive (HOT +1.92pp, NEUTRAL +0.86pp, COLD
+0.30pp at ±5pp). That is not three effects; it is one selection effect.
Restricting to pairs with many prior starts together selects a population that
the model under-rates regardless of delta:

| prior starts together | rows | level-stripped residual | mean p_fund |
|---|---|---|---|
| 0 (first-time pair) | 13,735 | **−1.73pp** | 33.4 |
| 1–4 | 23,635 | −0.99pp | 36.2 |
| 5–9 | 14,381 | −0.32pp | 38.0 |
| 10–29 | 24,493 | +0.51pp | 40.2 |
| 30–99 | 22,808 | +0.72pp | 43.2 |
| 100+ | 19,773 | **+1.15pp** | 48.9 |

So HOT/NEUTRAL/COLD must be read as a **contrast**, never against zero. Every
number below is a contrast.

### Effect strength, level-stripped

**Continuous (no threshold to choose — the cleanest single test):**

| min prior starts | slope | p | 95% CI | n |
|---|---|---|---|---|
| 10 | +0.1225 | 0.001 | [+0.059, +0.185] | 67,074 |
| 20 | +0.1168 | 0.000 | [+0.046, +0.188] | 51,622 |
| 30 | +0.0916 | 0.021 | [+0.013, +0.168] | 42,581 |
| 50 | +0.0984 | 0.040 | [+0.005, +0.184] | 31,865 |
| 100 | +0.1240 | 0.019 | [+0.015, +0.240] | 19,773 |
| **placebo** (delta shuffled within `p_fund` bins) | **+0.0186** | **0.628** | [−0.059, +0.094] | — |

Positive at every threshold, stable around +0.09 to +0.12, placebo clean. About
**10% of the combo delta is unpriced** — a pair beating independence by +10pp
carries roughly +1pp of ITM the model has not accounted for.

**Bucket contrasts:**

| min starts | threshold | HOT − NEUTRAL | HOT − COLD |
|---|---|---|---|
| 20 | ±3pp | +0.45pp (p=0.370) | +1.26pp (p=0.015) |
| 20 | ±5pp | +1.14pp (p=0.035) | +2.02pp (p=0.005) |
| 20 | ±7pp | +1.37pp (p=0.043) | **+3.19pp (p=0.000)** |
| 30 | ±5pp | +1.06pp (p=0.079) | +1.62pp (p=0.030) |
| 30 | ±7pp | +1.07pp (p=0.163) | +2.99pp (p=0.003) |
| 50 | ±7pp | +1.19pp (p=0.215) | +2.91pp (p=0.014) |

### Threshold-perturbation stability

Unlike Gap #2's single-bin artifact, this **strengthens monotonically with the
threshold** (±3 → ±5 → ±7 gives +0.45 → +1.14 → +1.37 against NEUTRAL) and
holds from 10 to 100 minimum prior starts. That is the shape of a real
gradient, not a bin that got lucky. The HOT−NEUTRAL contrasts individually do
not clear Bonferroni over the nine threshold combinations (needed: p<0.0056);
HOT−COLD at min 20 / ±7pp does. The continuous slope is the test that carries
the verdict, and it needs no threshold at all.

### The caveat that limits the interpretation

The delta is **mechanically anti-correlated with its own components**:
`corr(delta, trainer rate) = −0.375`, `corr(delta, jockey rate) = −0.577`. A
pair containing a strong jockey has a high independence expectation and can
only fall short of it. So "HOT" is enriched in weak-jockey pairings that
outperform a low bar, and is not a clean measure of chemistry. Some of the
+0.09 slope is the model over-trusting the standalone jockey rate — which is a
statement about `jockey_*_winrate_shrunk`, not about the pairing.

### Redundancy with existing features

The signal is not simply the trainer and jockey rates again, but it is unstable
once conditioned on them. HOT-minus-rest, within quartiles:

| quartile | within trainer rate | within jockey rate |
|---|---|---|
| Q1 | +0.42pp | +1.73pp |
| Q2 | +1.20pp | +0.06pp |
| Q3 | +2.92pp | **−3.11pp** |
| Q4 | −0.08pp | **+4.21pp** |

Across the joint 4×4 trainer × jockey grid, all 16 cells usable, the weighted
mean contrast is **+0.88pp** — so something survives conditioning on both — but
the per-cell range is −8.70pp to +6.41pp. The effect does not sit in any
identifiable subpopulation; it is a weak average over a very noisy surface.

### Per-track

Concentrated at Charles Town, reversed at Ellis:

| track | rows (≥30 starts) | HOT | rest | contrast |
|---|---|---|---|---|
| CT | 14,506 | +3.24pp | +0.43pp | **+2.81pp** |
| MNR | 7,848 | +0.90pp | +0.27pp | +0.63pp |
| GP | 19,176 | +1.49pp | +0.95pp | +0.55pp |
| ELP | 1,051 | −0.00pp | +4.37pp | **−4.38pp** |

CT being strongest is plausible on the ecosystem argument — a small closed
colony where the same barns and riders pair constantly. ELP reversing is
equally consistent with 222 HOT rows being noise. This is a hypothesis the
diagnostic cannot settle and is not evidence of a per-track feature.

### In-sample oracle re-rank — the bound that closes the gap

Cell offsets fitted on the same data they were measured on, added to `p_fund`:

| re-ranking | top-pick ITM | change | top pick changed |
|---|---|---|---|
| baseline `p_fund` | 64.648% | — | — |
| combo delta × fitted slope, ≥30 starts | 64.667% | **+0.019pp** | 1.4% |
| HOT/NEUTRAL/COLD cell offsets | 64.605% | **−0.044pp** | 2.3% |
| established-pair band offsets (6 bands) | 64.642% | **−0.006pp** | 3.7% |
| both together | 64.717% | **+0.069pp** | 4.0% |
| full 5×5 `cb_n` × delta grid (25 cells) | 64.636% | **−0.013pp** | 6.0% |

The best oracle is +0.069pp while changing the top pick in 4.0% of races — the
changes it makes are coin-flips. The 25-cell grid, with the most freedom to
fit, goes *negative*. No out-of-sample feature beats an in-sample oracle, so
nothing here can be built into a ranking gain.

The arithmetic is plain: a HOT horse is the model's top pick in 5.3% of races,
and a +1 to +2pp nudge to one horse's P(ITM) rarely crosses the boundary.

**Recommendation: do not build a combo feature.** The four inactive combo
entries in `dpv1_feature_config.json` should stay inactive. This is a positive
finding about the signal's existence and a negative one about its usefulness,
and only the second governs.

### Side finding: established pairs vs first-time pairs

The band table above is the larger effect — a **2.9pp monotone spread** from
first-time pairings (−1.73pp, model over-rates) to 100+ start pairings
(+1.15pp, model under-rates) — and it survives both controls independently
(under `pred_rank × field_size`: −1.62pp → +0.93pp, every band significant).
`new_trainer_flag` is active but `is_first_time_combo` and
`trainer_jockey_combo_starts` are not, so the model sees a new trainer and not
a new pairing.

Three reasons it is still not actionable, in order of weight:

1. **Its oracle is −0.006pp.** Six band offsets across all 118,825 rows change
   the top pick in 3.7% of races and lose ground. Same verdict, same reason.
2. **It is decaying.** Within-year first-time-vs-100+ spread: 2023 **+4.74pp**,
   2024 +3.28pp, 2025 **+1.16pp**, 2026 +1.92pp — and the 100+ band is
   *negative* (−0.34pp) in 2026. Whatever drives it is mostly historical.
3. **It vanishes where the connections are strongest.** Within quartiles of
   combined trainer+jockey experience the spread runs +1.86, +3.41, +5.31, then
   **+0.22pp** in Q4.

Part of the raw band effect is corpus maturity — pairs accumulate joint starts
as the corpus deepens, so `cb_n` partly indexes calendar time. The within-year
and within-experience breakdowns show it is not *only* that, but they also show
what is left is shrinking.

### Methodological note added by this gap

Gap #2 established that the level effect must be stripped before reading a
residual-by-bucket table. Gap #3 adds the second half: **check whether the
bucket restriction itself carries a residual.** Every one of HOT, NEUTRAL and
COLD read positive against zero here, and the entire common component was the
≥30-prior-starts filter, not the delta. Any future diagnostic that restricts to
a qualifying subpopulation — minimum starts, minimum coverage, a data-quality
gate — must report the contrast against a matched bucket inside the same
restriction, never against zero.

### Reproducing this

Read-only throughout: no model retrained, no feature built or activated, no
reranker touched, no change to `card_picks.py`, no change to the duplicate
`pace_pressure_in_race` / `expected_pace_shape` pair left by Gap #2. Scripts
are session scratch, not committed. Five steps — strictly-prior combo/trainer/
jockey rates from `entries` + `race_days`, log-odds independence expectation,
shrink the combo toward it, join to folds, strip the level effect, then
race-clustered bootstrap contrasts and the oracle re-rank.

## Gap #4 — Declining Speed Trajectory

### Status: DOCUMENTED, TESTED, CLOSED — NEGATIVE ON RANKING (2026-09-17)

The hypothesis was that the model summarises recent speed but not its
**trajectory**, so two horses with the same average figure but opposite
directions rank the same.

**The trajectory hypothesis is null.** IMPROVING-minus-STABLE is +0.46pp
(p=0.277) and DECLINING-minus-STABLE is +0.01pp (p=0.995). The model already
carries `speed_trajectory_3_races` and it is doing its job.

Two residuals the model genuinely cannot represent were found instead —
**curvature** (+0.70pp/sd) and **recent average speed level** (+1.64pp/sd) —
both robust to five different level controls. Neither clears the oracle's own
noise floor, so neither is buildable. The noise-floor measurement is the part
of this gap most worth carrying forward; it applies retroactively to Gaps #2
and #3.

### Correcting the placeholder's premise

The stub said `speed_trajectory_3_races` "is a single slope and may not
distinguish a horse regressing off a peak from one improving off a low base."
The second half is right. The first half needs correcting, because it misreads
what the feature is.

`aggregate_features.py:100-103` computes `(sf[-1] - sf[-3]) / 2`. That looks
like a crude two-point difference that throws away the middle race — but for
three equally spaced points **the OLS slope is exactly `(y₁-y₃)/2`**: the
middle point cancels out of the slope algebra. Measured: `corr(traj_shipped,
slope_ols3) = 1.0000`. The shipped feature *is* the 3-race OLS slope, not an
approximation to one. Nothing is lost by the encoding.

What the middle race actually carries is **curvature**, which is orthogonal to
any slope — `corr(curv, traj_shipped) = +0.0098` — and that is the quantity
the model has no way to see.

### Method

Same harness as Gaps #2 and #3. Folds
`dpv1_fold_predictions_20260913_step3_base.csv`, 118,825 scored rows, 15,971
races, ranking on `p_fund` (baseline top-pick ITM 64.648%). Speed figures from
`computed_speed_figures_dpv1`; per-horse prior windows by date, strictly prior.
The shipped feature was reproduced exactly (max |diff| = 0.000000 on 103,636
rows) before anything was built on top of it.

Encodings tested, with whether the model has them:

| encoding | definition | in model? |
|---|---|---|
| `traj_shipped` | `(sf1-sf3)/2` = 3-race OLS slope | **yes** (`speed_trajectory_3_races`) |
| `f_last` | most recent figure | **yes** (`last_race_speed_figure`) |
| `slope_ols5` | OLS slope over up to 5 starts | no |
| `step_last_vs_prior` | `sf1 - mean(sf2,sf3)` | partly |
| `curv` | `sf2 - (sf1+sf3)/2` | **no** |
| `off_peak` | `sf1 - max(sf1..sf3)` | no |
| `mean3` | `mean(sf1,sf2,sf3)` | **no** — `career_avg_speed_figure` is inactive |

### Sample-size discipline

60.8% of rows (72,193) have ≥3 prior speed figures; 14,648 of 15,971 races
contain at least one. The excluded population is materially different —
mean `p_fund` 37.42 vs 42.29, actual ITM 37.21 vs 42.22 — so per Gap #3's rule
every contrast below is computed **inside** the ≥3-figure population, never
against zero. Its level-stripped residual differs by only +0.05pp, so the
restriction itself carries no offset, unlike Gap #3's.

### The trajectory hypothesis: null

| threshold | IMPROVING − STABLE | DECLINING − STABLE |
|---|---|---|
| ±2 pts (24% / 22% / 54%) | +0.46pp (p=0.277) | +0.01pp (p=0.995) |
| ±4 pts (12% / 10% / 78%) | +0.87pp (p=0.111) | −0.36pp (p=0.513) |
| ±6 pts (6% / 5% / 90%) | +1.32pp (p=0.070) | −0.79pp (p=0.334) |

The decile table is flat: nine of ten deciles fall between −0.45pp and +0.50pp,
with only the top decile reaching +1.09pp (p=0.051). Declining-form horses are
not over-rated; improving-form horses are not under-rated.

**Representation check.** The slope is not a hidden-encoding failure either:
sd = 4.33, a typical ±2-point move arrives at 0.46σ, only 0.28% of rows lie
beyond |20| (against 16% for `class_score_change_from_last`), and it is a plain
numeric with no threshold. Neither Representation Principle failure mode
applies. The feature is visible to the model and the model is using it.

### What is unpriced, level-stripped

Slope of the level-stripped residual on each encoding, in pp of ITM per
standard deviation:

| encoding | in model? | effect | p |
|---|---|---|---|
| `mean3` | **no** | **+1.64pp/sd** | 0.000 |
| `f_last` | yes | **+1.07pp/sd** | 0.000 |
| `curv` | **no** | **+0.70pp/sd** | 0.000 |
| `traj_shipped` | yes | +0.46pp/sd | 0.006 |
| `off_peak` | no | +0.14pp/sd | 0.405 |
| `step_last_vs_prior` | partly | +0.10pp/sd | 0.569 |
| `slope_ols5` | no | +0.08pp/sd | 0.606 |

A 5-race slope adds nothing over the 3-race one. The signal is in **level** and
**shape**, not in direction.

**Robustness of the level strip.** `mean3` and `f_last` are the strongest
`p_fund` correlates here, so their effects are the ones most at risk of being
the level effect leaking through a coarse control. They are not:

| encoding | corr w `p_fund` | 20 bins | 50 bins | 200 bins | cubic logit | rank × field |
|---|---|---|---|---|---|---|
| `mean3` | +0.228 | +1.64 | +1.64 | +1.63 | +1.65 | +1.70 |
| `f_last` | +0.213 | +1.07 | +1.07 | +1.07 | +1.08 | +1.11 |
| `curv` | −0.037 | +0.70 | +0.70 | +0.69 | +0.70 | +0.71 |
| `traj_shipped` | +0.028 | +0.46 | +0.46 | +0.47 | +0.46 | +0.46 |

Every effect is flat from 20 bins to 200 bins to a cubic in `logit(p_fund)` to
a `pred_rank × field_size` grid. Gap #2's control is not merely adequate here,
it is demonstrably not the binding choice.

### Curvature: real, but the direction is the opposite of the stub's

`curv > 0` means the middle race was a **spike** (a big run two back, then
regression); `curv < 0` means a **dip** (a bad run in the middle, bracketed by
better ones). The continuous slope is +0.70pp/sd and strengthens on longer
windows (+0.80pp/sd at 4+ and 5 figures, both p<0.001).

But the bucket view shows the effect is **asymmetric**, and not where the stub
expected:

| |curv| ≥ 8 | n | level-stripped residual |
|---|---|---|
| PEAK (spike two back) | 5,062 | +0.86pp |
| FLAT | 44,782 | +0.62pp |
| DIP (bad race in the middle) | 5,098 | **−1.66pp** |

PEAK − FLAT is only +0.24pp. The signal is almost entirely the **DIP** tail
being *over-rated* by the model. So the finding is not "horses regressing off a
peak are under-rated" — it is "**horses that bounced back from one bad race are
over-rated**." The model sees a good last figure and a flat-to-positive slope
and does not discount for the fact that the good figures bracket a bad one.

**Redundancy.** Curvature survives conditioning on both active speed features,
except in the bottom quartile of each:

| quartile | within `last_race_speed_figure` | within `speed_trajectory_3_races` |
|---|---|---|
| Q1 | −0.03pp/sd (p=0.937) | +0.03pp/sd (p=0.946) |
| Q2 | +1.63pp/sd (p=0.001) | +0.83pp/sd (p=0.028) |
| Q3 | +1.39pp/sd (p=0.000) | +0.91pp/sd (p=0.015) |
| Q4 | +0.92pp/sd (p=0.020) | +1.09pp/sd (p=0.009) |

Not captured by what is active. The Q1 nulls are consistent — slow horses and
sharply declining horses are already rated low enough that shape adds nothing.

**Per-track.** Curvature is consistent at the two large tracks (GP +0.71pp
p=0.015, CT +0.75pp p=0.025) and not significant at the small ones (MNR
+0.62pp p=0.140, ELP +0.80pp p=0.629 on 901 rows). `mean3` is significant at
GP, CT and MNR. No track-specific story; the small-track nulls are sample size.

### The oracle, and its noise floor

Gaps #2 and #3 compared an in-sample oracle against zero. That is not the right
comparison, and this gap measured why. Fitting cell offsets in-sample and
re-ranking the same rows produces apparent lift **from nothing**, and the
amount grows with the number of cells. Placebo = the same grid built on
independently shuffled inputs, 40 draws:

| grid | real gain | placebo mean | placebo sd | z |
|---|---|---|---|---|
| 3×3 (9 cells) | +0.006pp | −0.009pp | 0.050 | +0.31 |
| 5×5 (25 cells) | +0.106pp | +0.009pp | 0.081 | +1.20 |
| 10×10 (100 cells) | +0.257pp | **+0.101pp** | 0.125 | +1.25 |
| trajectory-only 5×5 | +0.175pp | +0.012pp | 0.077 | +2.12 |
| trajectory-only 10×10 | +0.144pp | +0.141pp | 0.125 | +0.03 |

A 100-cell oracle gains **+0.101pp from pure noise**. The real 100-cell grid's
+0.257pp sits at the placebo 95th percentile (+0.263pp) — z = +1.25, not
significant. The trajectory-only 5×5 reaches z = +2.12, but the same
construction at 10×10 gives z = +0.03; an effect that appears at one grid
resolution and vanishes at another is not an effect.

Linear oracles were also tried (`p_fund` + fitted slope × encoding) and all
*lose* ground — `mean3` at −1.039pp while changing 20.1% of top picks. That is
a defect of the construction rather than a finding: the residual slope is
measured on a within-race-demeaned quantity, so adding it back additively in
probability space re-ranks by `mean3` instead of nudging. Recorded so the next
diagnostic does not repeat it. The cell-offset grid is the right form, and it
is the form that must be compared to its own placebo.

**Retroactive note on Gaps #2 and #3.** Their oracle figures — Gap #2's
+0.044pp on 12 cells, Gap #3's +0.069pp combined — were read against zero. The
floor measured here for grids of that size is roughly +0.01pp with sd ≈ 0.05 to
0.08, so both sit inside their own noise. **Neither verdict changes**; both
were already negative, and this makes them more clearly so, not less. Any
future gap that reports a positive oracle must report its placebo alongside it.

### Recommendation

**Do not build a trajectory feature.** The direction hypothesis is null, the
shipped slope is correct and visible, the 5-race slope adds nothing, and the
two real residuals — curvature and recent-average level — do not clear the
oracle's noise floor.

`mean3` is the largest unpriced quantity found in any Phase 6D gap so far
(+1.64pp/sd) and it is tempting, but it is a **level** signal, not a trajectory
one, and level signals are what the model already ranks on. Adding more of a
quantity the ordering already tracks scales that ordering rather than
reordering it — the same structural reason Gap #2's pace interaction failed,
arriving from the opposite direction. If it is ever revisited it should be as a
calibration question alongside Gap #8 and the within-race under-dispersion from
Gap #2, not as a ranking feature.

### Side finding: `last_3_avg_finish` averages across horse boundaries

`aggregate_features.py:96-99` does:

```python
s.groupby("horse_id")["finish_pos"].shift(1).rolling(3, min_periods=1).mean()
```

The `groupby` applies to the `shift`, but the `.rolling(3)` that follows runs
on the **whole series**, not within group. At each horse's first and second row
the window reaches back into the *previous horse's* rows.

Verified rather than inferred — the shipped column was reproduced exactly
(max |diff| = 0.000000) and compared against a correct per-horse rolling mean:

* **19,499 of 217,938 non-null rows are wrong (8.95%)**
* **100.0%** of them are at a horse's 1st or 2nd corpus start
* mean error **1.54 finish positions**

> **CORRECTION (2026-09-17, same day).** Those three figures **understate the
> defect** and should not be quoted. The comparison that produced them required
> a correct value to exist and differ, which silently excluded every row at a
> horse's *first* corpus start — where the correct value is NULL because there
> are no prior starts, and the shipped column carried a **fabricated** one.
>
> | ord | rows | wrong | |
> |---|---|---|---|
> | 0 (first corpus start) | 38,526 | **34,137 fabricated** | correct value is NULL |
> | 1 (second) | 27,938 | 19,499 (**69.8%** of that ord) | contaminated window |
> | 2+ | — | **0** | correct |
>
> True scope is **53,636 rows, 24.6% of non-null**, not 8.95%. And
> `gate_break_avg_last_3` carries the **identical** defect from
> `scripts/feature_builder.py:714` — another 53,434 rows. Both features are
> active and Doug-rank 2. See the interlude below for the fix and its
> evaluation.

This is contamination, not a label leak: the imported values are a *different*
horse's finish positions and say nothing about this row's own outcome. It is
temporally improper as well — rows are sorted by `horse_id`, so the neighbouring
horse's races can post-date the row being scored — but since the contaminating
quantity is unrelated to the target, the effect is noise in a rank-2 feature on
the population that can least afford it: first- and second-time starters, which
is exactly Gap #1 and Gap #6 territory.

Not fixed here — Gap #4 was a read-only diagnostic, and the fix changes a
feature column, which means a retrain to evaluate. Logged for whoever next
touches `aggregate_features.py`. The correct form is
`.groupby("horse_id")["finish_pos"].apply(lambda x: x.shift(1).rolling(3, min_periods=1).mean())`
or a `transform` equivalent.

### Reproducing this

Read-only throughout: no model retrained, no feature built or activated, no
reranker touched, no change to `card_picks.py`, and none of the three
previously logged defects fixed (duplicate `pace_pressure_in_race` /
`expected_pace_shape` from Gap #2, the `dd-` → `ded-` Delta Downs rename which
is intentional, and the `last_3_avg_finish` bug above). Scripts are session
scratch, not committed.

---

## Interlude — the trailing-window contamination fix (2026-09-17)

### Status: FIXED IN CODE; `dpv1.5.3` candidate HELD; live-configuration retrain (Option C) PROMOTED 2026-09-18 as `dpv1.2.2-4track-g4fix`

Candidate `dpv1.5.3-4track-g4fix` is built and evaluated. `dpv1.pkl` is
untouched, both reranker artifacts are untouched, `card_picks.py` is untouched.
Same discipline as the Path A candidates and `dpv1.5.2`.

### The defect

`groupby(...).shift(1)` is group-aware. A `.rolling()` **chained onto its
result** is not — the shifted Series carries no grouping, so the window spans
the whole frame and, at each horse's first rows, averages in the *previous
horse's* values. Rows are ordered by `horse_id`, so the neighbour's races can
also post-date the row being scored.

Two active Doug-rank-2 features had it:

| feature | site | ord 0 fabricated | ord 1 wrong | ord 2+ |
|---|---|---|---|---|
| `last_3_avg_finish` | `new_features/aggregate_features.py:98` | 34,137 | 19,499 (69.8%) | 0 |
| `gate_break_avg_last_3` | `scripts/feature_builder.py:714` | 33,971 | 19,463 | 0 |

**53,636 and 53,434 rows respectively — about 24.6% of non-null.** Not a label
leak: the imported values are a *different* horse's finishes/gate breaks and
say nothing about this row's outcome. It is noise, landing entirely on first-
and second-start horses — Gap #1's and Gap #6's populations.

A repo-wide sweep found no third instance; `.rolling(` appears exactly twice in
`scripts/` and once in `scripts_dpv1/`, and the remaining `groupby().shift()`
uses (`speed_trajectory_3_races`, `pace_bias_features.py:52`) are correct
because `shift` alone stays inside the group.

### The fix

`groupby(...).transform(lambda x: x.shift(1).rolling(3, min_periods=1).mean())`
keeps both operations inside the group and stays aligned to the frame.

`gate_break_avg_last_3` lives in `scripts/`, which the DPv1 brief leaves
untouched. It is therefore corrected **DPv1-side** in `aggregate_features.py`
instead, using the mechanism `feature_builder_dpv1.py` already documents —
`DPV1_MODULES` run before `V1_BUCKETS`, so the DPv1 implementation wins the
merge. The build log confirms it: `superseded by an earlier frame:
['gate_break_avg_last_3', ...]`. **`scripts/feature_builder.py` still contains
the bug** and anything else driven from it is still exposed. By decision on
2026-09-18 it will **not** be fixed there — `scripts/feature_builder.py` is
formally superseded for DPv1; see *Decisions, 2026-09-18* at the end of this
interlude.

### Verification of the rebuilt table

Control and candidate tables were rebuilt **from the same config
(`dpv1.5.2`, 124 active)** into two isolated DB copies under
`scripts_dpv1/_gap4fix/`, differing only by the code change, so that config
drift could not contaminate the comparison.

* **2 of 131 columns changed** — exactly the two above, nothing else
* changes at ord 0: 34,137 / 33,971 · ord 1: 19,592 / 19,463 · **ord ≥ 2: 0**
* 34,230 / 34,021 rows went from a fabricated value to correctly NULL
* candidate mismatches against an independently computed ground truth:
  **0 and 0**, where the control had 53,729 and 53,434

The training pipeline is deterministic — a repeated control run reproduced
`p_fund` bit-for-bit (`max|diff| = 0.0`) and the same blend coefficients — so
there is no seed to pin.

### Retrain results

118,825 scored rows, 15,971 races. 30,942 rows (26.0%) are affected; **10,222
races (64.0%)** contain at least one affected horse.

**Top-pick ITM, McNemar:**

| population | control | candidate | delta | b01/b10 | p |
|---|---|---|---|---|---|
| all races | 65.312% | 65.538% | **+0.225pp** | 249/213 | 0.103 |
| races with an affected horse | 64.146% | 64.576% | **+0.430pp** | 186/142 | **0.017** |
| GP | 65.285% | 65.300% | +0.015pp | 103/102 | 1.000 |
| CT | 67.138% | 67.349% | +0.211pp | 65/55 | 0.411 |
| MNR | 65.191% | 65.703% | +0.512pp | 51/34 | 0.082 |
| ELP | 57.529% | 58.301% | +0.772pp | 30/22 | 0.332 |

The gain concentrates where the fix applies, which is the right shape. Read it
honestly in both directions: the affected-races subgroup is the **pre-specified
endpoint** for a fix of this kind, and at p=0.017 it is the only significant
cell — but six populations were tested, and Bonferroni over six needs p<0.0083,
which it does not clear. The overall +0.225pp (p=0.103) is not significant on
its own. This is a **plausible small improvement, not a demonstrated one.**

**Log-loss** (fundamental / blended):

| population | n | fund Δ | blend Δ |
|---|---|---|---|
| ALL | 118,825 | −0.00031 | −0.00000 |
| AFFECTED (1st/2nd start) | 30,942 | −0.00038 | −0.00001 |
|   ord 0 | 17,799 | **−0.00069** | −0.00001 |
|   ord 1 | 13,143 | +0.00005 | −0.00001 |
| UNAFFECTED (3rd start on) | 87,883 | −0.00029 | −0.00000 |

Improvements everywhere and largest at ord 0, but all are ~1e-4 — negligible.
Unaffected rows move too, because the refitted coefficients shift every
prediction slightly; that is expected, not a sign of leakage.

**Gap #11 class-direction residual table** — undisturbed. DROPPING +0.93 →
+0.92, SAME −0.74 → −0.73, RISING −1.15 → −1.18, NO_HISTORY +0.16 → +0.18.
Every shift ≤ 0.03pp.

**Gap #8 calibration recheck** — undisturbed. Weighted mean |calibration error|
across predicted deciles is **0.522pp on both** arms; on affected rows only it
improves 0.673pp → 0.653pp. Gap #8's finding is a calibration effect and the
fix neither creates nor removes it.

> **RETRACTED 2026-09-18:** the affected-rows figure (0.673 → 0.653) is
> bin-definition dependent and not a defensible finding. See the retraction
> under *Option C* below. The 0.522pp whole-population figure stands.

### Downstream: both rerankers

**pp-reranker-1.0 — its credit shrinks, as predicted.** It was trained on the
contaminated table, and *100% of its target population* (first-time starters,
ord 0) carried fabricated values in both features.

| base | base ITM | reranked (offset) | delta | p |
|---|---|---|---|---|
| control | 67.9% (182/268) | 71.3% (191/268) | **+3.4pp** | 0.093 |
| candidate | 68.7% (184/268) | 71.3% (191/268) | **+2.6pp** | 0.210 |

The corrected base absorbs **0.8pp** of what the reranker was previously
credited with, and the reranked ceiling is unchanged at 191/268 — the fix
reaches the same horses the reranker was reaching. The mechanism shows in the
logit shifts: the reranker's mean |shift| **on first-timers falls 0.308 →
0.253 (−18%)**, while on "others" it is flat (0.187 → 0.188). Part of what
pp-reranker-1.0 was doing on first-time starters was correcting this bug.

This compounds c68f2c5, which already found the +3.9pp shipping justification
did not survive clean re-evaluation (+1.4pp, p=0.648). **Gap #1's status should
now read that the artifact was fitted against a base whose first-start rows
were 100% fabricated in two rank-2 features.**

**classctx-reranker-0.1 — null on both bases, for an unrelated reason.**
5-fold CV, shipped hyperparameters:

| arm | race/offset | race/free | year/offset | year/free |
|---|---|---|---|---|
| control | −0.031pp | +0.025pp | −0.013pp | −0.013pp |
| candidate | −0.013pp | +0.019pp | +0.013pp | +0.025pp |

All p > 0.79. That is not the fix's doing — it is null on the control too. The
stored `dpv1_classctx_reranker_eval.json` (+0.82 to +0.88pp, p≈3e-5) was
measured against the **dpv1.2.0 base with 95 features**. Against the
dpv1.5.2 base with 124, which includes the Step 3 class features,
classctx-reranker-0.1 adds nothing — those features appear to have absorbed it.
Its log-loss z of +2.1 to +2.3 says it slightly *worsens* calibration.
**This is a finding about the W/Y/Z decision independent of the bug fix.**

### Are the W and Z shadow arms invalidated?

**The reconstruction machinery is robust; the accumulated comparison is not
portable across a base promotion.**

Both artifacts are `mode="offset"` and neither carries `base_logit` as a
feature (pp: 12 features, classctx: 15). Their deltas are `X·coef + intercept`
and cannot depend on what they sit on — the property d3c86d5 established and
short-circuited on. The fix touched none of their input columns, so measured
directly: `max |cc_delta(ctrl) − cc_delta(cand)| = 0.000e+00`. **The deltas are
bit-identical.**

What does move is the arms' *relative standing*, because the same fixed delta
lands on a different base:

| base | X | W | W − X | W reorders |
|---|---|---|---|---|
| control | 65.062% | 65.193% | **+0.131pp** | 10.69% of races |
| candidate | 65.268% | 65.331% | **+0.063pp** | 10.39% of races |

W's edge over X **halves** on the corrected base, and the two bases disagree on
the W top pick in 5.01% of races (X: 4.89%). So:

* Nothing currently logged is invalidated — the shadow instrument is still
  **empty**, so there is no accumulated W/Z data to void.
* Shadow rows accumulated under one base **cannot be pooled** with rows
  accumulated under another. If this candidate is ever promoted, W/Z
  accumulation restarts from zero — the same reasoning that made d3c86d5 keep
  `reranker_version` stable so races pool into one arm.
* Promoting the base **before** accumulating shadow data is therefore strictly
  cheaper than promoting after.

### Effect on the closed gaps

Gaps #2, #3 and #4 were all measured on `p_fund` from the pre-fix table. Their
residual tables shift by ≤0.03pp where checked (the Gap #11 table above is the
direct evidence), and all three closed **negative** — a fix that slightly
improves the base cannot turn a null into a signal. **No prior conclusion is
reversed.** The one number that changes materially is pp-reranker-1.0's
marginal credit, above.

### Recommendation — hold, and what to decide next

The fix is unambiguously correct: it removes 53,636 + 53,434 fabricated or
contaminated values and introduces none. Its *measured* benefit is small and
not significant at the whole-corpus level.

Two things should be settled before promotion, neither of which needs new PP
files:

1. **`scripts/feature_builder.py:714` and `:520` still carry the bug.** The
   DPv1 path is now clean, the v1 path is not. Decide whether v1 is fixed or
   formally declared superseded.
2. **classctx-reranker-0.1 appears dead on the current base.** That bears
   directly on the open W/Y/Z question and was found independently of this
   work. It deserves its own confirmation before W or Z is considered further.

Artifacts are in `scripts_dpv1/_gap4fix/` (two DB copies, two models, two fold
CSVs, two reranker eval JSONs). Nothing there is wired into anything.

### Decisions, 2026-09-18

**1. `scripts/feature_builder.py` is formally superseded for DPv1. It is not
the source of truth for any DPv1 feature.** Question 1 above is closed by
declaration, not by a fix: `:520` and `:714` keep their bug.

What that means in practice, stated precisely, because "superseded" is a
policy and not a claim that DPv1 no longer calls the file:

* `feature_builder_dpv1.py` still **imports** it (`import feature_builder as
  v1`), and `dpv1_common.py` imports helpers from it. `V1_BUCKETS` still runs
  Phase 3C buckets 1, 2, 6 and 7. A static read of the current config
  (`dpv1.5.2`, 124 active) finds **10 active columns still computed by
  Phase 3C code**: `distance_furlongs`, `is_sealed_track` (bucket 1);
  `distance_change_from_last_race`, `pace_type_last_race`, `post_position`,
  `weight_change_from_last_race`, `weight_lbs` (bucket 6); `implied_probability`,
  `is_favorite`, `log_final_odds` (bucket 7).
* **Authority rests with the DPv1 implementation.** `DPV1_MODULES` run before
  `V1_BUCKETS`, and any column both emit is taken from DPv1 on merge. That is
  the route the `gate_break_avg_last_3` fix took, and it is how the Phase 4B.1
  alignment bug was routed around (buckets 3, 4 and 8 are not run at all).
* **When a defect is found in a Phase 3C-derived DPv1 column, the fix is a
  DPv1-side re-implementation that supersedes it on merge — never an edit to
  `scripts/`.** A clean audit of a DPv1 column means auditing the code path
  that actually wins the merge.
* Out of DPv1 scope, flagged and not fixed: `entry_features_v1` — the table
  `scripts/feature_builder.py` writes — is read by the v2 pipeline
  (`scripts/prepare_training.py`, `cross_validation.py`, `baselines.py`,
  `apply_v10_priors.py`, `diagnostics.py`) and by v2a
  (`scripts_v2a/prepare_training_v2a.py`). Those still carry both
  trailing-window defects wherever those features are active in their
  configs. DPv1 only *deletes* `entry_features_v1` rows during card purges
  (`retrain_pipeline.purge_card`, `_load_pending_results.py`); it never reads
  them.

**2. `classctx-reranker-0.1` stays shadow-logged. It is not unwired from
`card_picks.py`.** The fold-level null above is evidence, not a verdict. The
shadow framework (`d3c86d5`) exists to measure live behaviour over 50–100
scored races and has not had the chance yet. This is the same discipline that
held `dpv1.5.2` on fold evidence, applied in the other direction.

**The evaluation baseline matters, and it is not the same base in every
number on this page.** `classctx-reranker-0.1`'s stored +0.82 to +0.88pp
(`dpv1_classctx_reranker_eval.json`, p≈3e-5) was measured against
**`dpv1.2.0` with 95 features** — the live base, with no class-context
features. Against **`dpv1.5.2` with 124**, which includes Path A's and Step 3's
class features, it is null (all p > 0.79, table above). Step 3's class
features appear to have absorbed the signal. That replicates Step 4 Track 1's
own stacking test, which already found a class-context reranker over the
Path A base worth **−0.039pp (p 0.757)** — "an either/or", as that section put
it. So:

* On the **live** `dpv1.2.0-4track` base, the W and Z shadow arms measure the
  configuration in which `classctx-reranker-0.1` was shown to work. They are
  worth accumulating as they stand.
* If a base carrying the Step 3 / Path A class features is ever promoted, W
  and Z would be expected to collapse onto X and Y, and their accumulated rows
  would not pool across the promotion in any case (above).
* Any future reranker number must state the base, and the base's feature
  count, that it was measured against.

**3. The `dpv1.5.3-4track-g4fix` candidate was NOT promoted.** It is the
`dpv1.5.2` configuration plus the fix: 119 fundamental columns against live's
95, carrying all 24 held Path A / Step 3 / Gap #6 features. Promoting it would
have shipped Step 3 without its pre-registered live evaluation and settled
W/Y/Z by default. What was promoted instead is Option C, below.

### Option C — live's 95-feature configuration, corrected (2026-09-18)

**Status: PROMOTED to `dpv1.pkl` as `dpv1.2.2-4track-g4fix`.**

Live's exact 95 `fund_cols` were retrained on the fixed table (candidate) and
on the buggy table (control), from the same corpus with the same grid
(half-life 913 d, l2 0.001) and no interaction terms. Nothing else differs.
The feature list was pinned to `dpv1.pkl`'s `fund_cols` by a wrapper
(`_gap4fix/train_c95.py`) with no change to `train_dpv1.py`. A repeat control
run reproduced coefficients and `p_fund` bit-for-bit (`max|diff| = 0.0`).

The harness (`_gap4fix/eval_pair.py`) was validated by reproducing the
2026-09-17 numbers on the `dpv1.5.2` pair first. Definitions that matter:
"affected" = a horse's 1st or 2nd start **within the feature table** (30,942
scored rows, 10,222 races). The class-direction table is the
**within-race demeaned** residual.

**Top-pick ITM (`p_fund`), exact McNemar, 15,971 races:**

| population | control | candidate | delta | b01/b10 | p |
|---|---|---|---|---|---|
| all races | 64.461% | 64.636% | **+0.175pp** | 229/201 | 0.193 |
| races with an affected horse (10,222) | 63.344% | 63.735% | **+0.391pp** | 174/134 | **0.026** |
| races without one (5,749) | 66.446% | 66.238% | −0.209pp | 55/67 | 0.319 |
| GP | 63.831% | 64.136% | +0.305pp | 106/85 | 0.148 |
| CT | 66.294% | 66.357% | +0.063pp | 45/42 | 0.830 |
| MNR | 65.372% | 65.372% | +0.000pp | 52/52 | 1.000 |
| ELP | 57.336% | 57.722% | +0.386pp | 26/22 | 0.665 |

The top pick changes in 5.11% of races. Same shape as the `dpv1.5.2` pair: the
gain is where the fix applies, the affected-races cell is the pre-specified
endpoint, and it does not clear Bonferroni over 7 populations. The per-track
pattern **reverses** between the two bases (MNR/ELP carried it on 5.2, GP
carries it here), so per-track readings are noise.

**Log-loss, candidate − control (race-clustered z):**

| population | n | fund Δ | z | blend Δ | z |
|---|---|---|---|---|---|
| ALL | 118,825 | −0.00032 | −4.60 | −0.00000 | −0.65 |
| AFFECTED (1st/2nd start) | 30,942 | −0.00036 | −1.82 | −0.00000 | −0.15 |
|   ord 0 | 17,799 | −0.00052 | −1.83 | −0.00000 | −0.02 |
|   ord 1 | 13,143 | −0.00015 | −0.56 | −0.00001 | −0.23 |
| UNAFFECTED (3rd start on) | 87,883 | −0.00030 | −4.94 | −0.00000 | −0.79 |

Every cell improves, all by ~1e-4. The fundamental improvement is
statistically clear and practically tiny; the blend does not move.

**Gap #11 class-direction residual** (within-race demeaned, pp): DROPPING
+2.55 → +2.63, SAME −1.96 → −1.99, RISING −2.57 → −2.62, NO_HISTORY +0.08 →
+0.06. Every shift ≤ 0.08pp. The spread is far larger than on the 5.2 base
(+0.93 / −1.15) because the 95-feature base has no class-context features.
Gap #11's error is present here, and the fix neither creates nor removes it.

**Gap #8 calibration** (weighted mean |calibration error|, pp):

| population | bins | control | candidate |
|---|---|---|---|
| ALL | own deciles | 0.556 | 0.532 |
| ALL | fixed 0.1 bins | 0.620 | 0.612 |
| AFFECTED | own deciles | 0.611 | 0.619 |
| AFFECTED | fixed 0.1 bins | 0.668 | 0.462 |

Overall calibration is unharmed. On the affected subgroup the answer depends
on the bin definition, so the defensible reading is "not worse", not
"improved".

Neither arm over-rates the first-start population on average (ord 0: −0.07pp
control, −0.20pp candidate).

> **RETRACTION — the 2026-09-17 affected-row calibration reading.** The
> interlude's "on affected rows only it improves 0.673pp → 0.653pp" is **not a
> defensible finding** and should not be quoted. That subgroup's weighted
> calibration error is **bin-definition dependent**. On the same `dpv1.5.2`
> pair, the candidate arm alone reads 0.405, 0.502, 0.616 or 0.617pp
> depending on how the deciles are drawn, and 0.653 could not be reproduced
> under any of the four definitions tried. The control's 0.673 does
> reproduce, as own-subset deciles. The whole-population figure (0.522 on
> both arms) is robust and stands.

**Why it was promoted.** This is a bug fix, and the promotion standard for a
bug fix is "correct, and not measurably worse", not a corrected-significance
improvement. The measured effect is consistent with the size of the error.
The deciding factor was the rebuild hazard: with the fix in code and an
unfixed live model, the next routine feature rebuild would have fed corrected
values to a model trained on contaminated ones. Measured: +1.28pp mean P(ITM)
on 53k first/second-start rows, and a top-pick change in 2.66% of races, all
unvalidated.

**Bundled with the fix** (held constant by the matched control, so not
measured above): corpus growth since `dpv1.2.0-4track`'s 2026-08-22 training
(149,995 → 152,865 training rows), and the `running_style_last_3` tie-break
fix (`d317f76`).

**Not included:** none of the 24 held `dpv1.5.2` features (Path A class
context, Step 3 last-race deadband, Gap #6 field experience). The Step 3
decision is still separate and still gated on races after 2026-09-13.

**Consequences.** The live record on `dpv1.2.0-4track` (40/64 top-pick ITM)
does not carry over; the new version string starts its own window in
`model_health.py`. Both rerankers are offset models whose deltas do not depend
on the base, so they apply unchanged. The W/Z shadow arms remain meaningful,
since the new base still lacks class-context features, which is where
`classctx-reranker-0.1`'s +0.88pp was measured.

## Gap #5 — Brisnet Angles Ingest

### Status: DOCUMENTED, TESTED, CLOSED — NEGATIVE ON RANKING (2026-09-22)

The PP parser extracts angle statistics (`pp_has_strong_trainer_angle`,
`pp_positive_trainer_angles`, `pp_pos_angle_count`, `pp_neg_angle_count`) plus
the Brisnet proprietary ratings (`pp_prime_power`, the E1/E2/Late pace figures,
running style, the workout tab) that no model feature consumes. This gap asked
whether any of it carries ranking signal the model is missing.

**It does not.** 27 candidate angles were tested; exactly one CI excluded zero,
against 1.4 expected by chance, and that one fails every follow-up control.

### The coverage constraint, stated first

This diagnostic is the most sample-limited in Phase 6D, and the limit is worse
than Gap #1's headline number suggests.

| population | rows | races |
|---|---|---|
| `pp_entries_raw` | 4,330 | — |
| `match_status = 'matched'` | 1,605 | — |
| `entry_pp_features` (de-duplicated) | 1,579 | — |
| **joins to `dpv1_fold_predictions.csv`** | **1,579** | **220** |

> **Population changed twice after this gap was closed, both on 2026-09-22.**
> First, re-matching the ELP 2026-08-22/23 cards added 169 rows / 18 ELP races
> (1,579 → 1,748 rows, 220 → 238 races). Then a full `cmd_match` pass cleared a
> 332-row backlog that had been sitting with `match_status` NULL, adding a
> further 292 matches — CT 2026-08 (158), GP 2026-05 (75), GP 2026-09 (59).
>
> | | rows | races | tracks |
> |---|---|---|---|
> | as measured in this section | 1,579 | 220 | 2 (CT, GP) |
> | after the ELP re-match | 1,748 | 238 | 3 |
> | **current** | **1,965** | **268** | **3 (CT, ELP, GP)** |
>
> Every number in this section was computed on the 1,579 / 220 two-track
> population and was **not** re-run. Gap #5 remains closed — nothing here turned
> on sample size in a way a 24% row increase would reverse — but a re-run would
> not reproduce these figures exactly. The coverage caveat that drove the
> verdict still holds: 268 races is 0.90% of the corpus, against 0.74% before.

**Two tracks, seven weeks.** The joinable population is CT (569 rows, 77 races)
and GP (1,010 rows, 143 races), 2026-05-08 to 2026-06-26. ELP, MNR, and the
August CT cards are **not** in it. 220 races is 0.74% of the 29,910-race corpus.

97.7% of those races (215 of 220) have PP rows for every runner, so within-race
contrasts and re-ranking are well-posed where they are run.

**What this sample can and cannot resolve.** sd(within-race residual) = 44.1pp.
At 220 races the SE on a race-level mean is ~3.0pp. The Gap #2 level effect —
clean and monotone on the full corpus — is **not recoverable here**: residual by
predicted rank runs -6.67, +3.09, +2.00, +5.20, -4.30, +4.52, -3.71, spread
11.87pp against a typical SE of 3.32pp, which is what noise across nine cells
looks like. The level control was applied regardless (20 `y_pred` quantile bins,
re-stripped inside each angle's own coverage restriction per Gap #3), but it is
being applied to a sample that cannot verify it is working.

Any angle below ~200 rows carrying the signal was not tested rather than tested
and cleared. That covers `pp_has_recent_bullet` (104 rows with a bullet),
`pp_blinkers_added_today` (47), `pp_blinkers_removed_today` (16) and
`pp_first_time_lasix` (16). **These are untested, not negative.**

### Two parser defects found by enumerating

* **`pp_figure_high_recent` is degenerate.** 92.2% coverage, and every one of
  the 1,456 non-null values is `1`. Zero within-race variation. It cannot
  affect ranking or calibration; it carries no information at all. Whatever the
  parser intended to capture here, it is not capturing it.
* **`pp_best_speed_aw` remains 0.0%.** Confirms the 2026-09-01 finding — no
  all-weather surface in this corpus. Still do not build on it.

### What was tested

All 27 angles vary within a race (the Feature Design Principle's necessary
condition), which is why they were testable at all. Binary angles were
contrasted 1-vs-0 **inside their own coverage restriction**; continuous angles
were within-race rank-normalised and correlated with the level-stripped
residual. CIs are race-clustered bootstrap, B = 2,000.

Nothing in the Brisnet ratings block moved:

| angle | n | rho | 95% CI |
|---|---|---|---|
| `pp_prime_power` | 1,508 | +0.0167 | [-0.0338, +0.0659] |
| `pp_prime_power_rank` | 1,508 | -0.0177 | [-0.0672, +0.0332] |
| `pp_best_e1` | 1,339 | +0.0314 | [-0.0285, +0.0945] |
| `pp_best_e2` | 1,456 | +0.0168 | [-0.0385, +0.0750] |
| `pp_best_late` | 1,451 | +0.0344 | [-0.0193, +0.0902] |

Nor the trainer/jockey angle statistics the placeholder named
(`pp_has_strong_trainer_angle` -1.27pp [-7.35, +4.61];
`pp_has_strong_jky_angle` -2.27pp [-7.51, +3.03];
`pp_positive_trainer_angles` rho -0.0271; `pp_positive_jky_angles` rho -0.0259),
nor the workout tab (`pp_bullet_count_60d` rho -0.0072,
`pp_workout_avg_pace` -0.0497 [-0.1016, +0.0008]).

### The one hit, and why it is an artifact

`pp_pos_angle_count` came in at rho **-0.0667** [-0.1181, -0.0183] — CI excludes
zero, and the sign says *more positive Brisnet angles predicts running **below**
model expectation*. Four checks kill it.

**1. It is not directional.** Decomposing into total and net:

| form | rho | 95% CI | |
|---|---|---|---|
| `pos` | -0.0667 | [-0.1170, -0.0167] | excludes 0 |
| `neg` | -0.0339 | [-0.0870, +0.0182] | — |
| **`pos + neg` (volume)** | **-0.0889** | **[-0.1402, -0.0343]** | **excludes 0, strongest** |
| **`pos - neg` (directional)** | **-0.0280** | **[-0.0766, +0.0233]** | **null** |

The purely directional form is null and the pure volume form is the strongest.
This is not "positive angles are bad"; it is "horses with more angle lines
printed at all run below expectation." A handicapping signal would live in
`net`. It does not.

**2. Threshold perturbation is unstable.** Null at the natural cuts, appearing
only at the extreme ones:

| cut | n1 | n0 | diff | 95% CI |
|---|---|---|---|---|
| >= 1 | 1,415 | 164 | -2.46pp | [-9.27, +3.94] |
| >= 2 | 1,076 | 503 | -3.58pp | [-8.03, +0.79] |
| >= 3 | 701 | 878 | -5.49pp | [-9.64, -1.46] |
| >= 4 | 379 | 1,200 | -5.62pp | [-10.31, -0.65] |

Per Gap #4: an effect that appears at one resolution and vanishes at another is
not an effect.

**3. It does not replicate across tracks.** GP rho -0.0819 [-0.1426, -0.0146];
CT rho -0.0335 [-0.1070, +0.0413]. One track of two.

**4. It is inside the multiple-comparison budget.** 27 angles tested, 1 CI
excluding zero, 1.4 expected by chance. Getting exactly one hit is what noise
predicts. (`pp_jockey_change` is a fifth data point on this: its CI excluded
zero at B=400 [+0.32, +8.99] and included it at B=2,000 [-0.05, +9.57]. An
effect that flips on bootstrap draws is noise.)

### Redundancy: distinct information, but still not signal

Worth recording because it cuts against the obvious dismissal. Angle volume is
**not** already captured by the existing features:

| | |
|---|---|
| raw rho(volume, residual) | -0.0855 |
| partial rho, controlling `pp_career_starts`, `pp_days_off`, `pp_races_in_60d`, `pp_best_speed` | **-0.0867** |
| variance of angle volume explained by those four | **4.3%** |

The controls change nothing, so this is genuinely information the base model and
`pp-reranker-1.0` do not hold. It is simply information that does not predict
anything. *Not redundant* and *not useful* are independent properties, and this
quantity is the first and not the second.

### The oracle bound, against its placebo

In-sample cell-offset oracle on angle volume, 215 fully-covered races, baseline
top-pick ITM 68.84%. Placebo = same grid on shuffled angle values, 40 draws:

| grid | real gain | placebo mean | placebo sd | z |
|---|---|---|---|---|
| 3x3 (9 cells) | +1.395pp | +1.209pp | 0.941 | **+0.20** |
| 5x5 (25 cells) | +5.581pp | +2.395pp | 1.969 | **+1.62** |
| 10x10 (100 cells) | +7.442pp | +7.477pp | 2.150 | **-0.02** |

No resolution separates from its own placebo. Note the placebo magnitudes: on
220 races a 100-cell in-sample oracle gains **+7.48pp from pure noise**, against
the ~+0.10pp Gap #4 measured on the full corpus. Gap #4's warning is not a
technicality at this sample size — read against zero, this table would have
looked like a +7.4pp discovery.

### Side finding: Brisnet's own rating ranks level with the model

The most direct form of the question. On the 212 races where every runner has a
Prime Power figure:

| ranker | top-pick ITM |
|---|---|
| Brisnet morning-line favourite | 69.34% +/- 3.17 |
| **DPv1 `y_pred`** | **68.87% +/- 3.18** |
| **Brisnet Prime Power** | **68.87% +/- 3.18** |
| `p_fund` only | 67.92% +/- 3.21 |
| Brisnet best speed figure | 56.13% +/- 3.41 |

Prime Power and the model land on exactly the same number while disagreeing on
the top pick in **37.3% of races**. Two rankers of equal measured strength that
disagree a third of the time would normally be a blending opportunity — but the
residual correlation above (+0.0167, CI spanning zero) says the disagreements
do not resolve in Prime Power's favour. At 212 races the +/-3.2pp error bar
cannot separate any of the top four rankers, so this is "no evidence of a gap",
not a proven equivalence.

### Running style

`pp_running_style` (E/EP/P/S, 1,375 rows after dropping 201 `na`) spreads
6.24pp across the four categories against a typical SE of 2.44pp, with `p`
(presser) highest at +5.04pp. That is ~2 SE on one of four categories chosen
post hoc, and Gap #2 already closed pace/running-style as negative on a sample
two orders of magnitude larger. Not pursued.

### Verdict

**No Brisnet angle in the current PP corpus carries ranking signal the model is
missing.** The single statistical hit is a non-directional volume artifact that
fails threshold perturbation, fails to replicate across tracks, and sits inside
the multiple-comparison budget. The oracle bound is indistinguishable from
placebo at every grid resolution.

**Do not build features on this.** The honest reason is not that the angles were
shown to be worthless — it is that 220 races across two tracks and seven weeks
cannot distinguish a small real effect from noise, and every candidate here is
small. The binding constraint is the same one Gap #1 hit on 2026-09-01: **45 PP
files, full stop.** This gap should be re-opened only if PP coverage grows
materially, and the two parser defects above should be fixed before it is.

### Side finding: 101 dangling `entry_id` references

`pp_entries_raw` has 101 ELP rows with `match_status = 'matched'` whose
`entry_id` values (256573-256673) no longer exist in `entries`.
`entry_pp_features` correctly excludes them, so nothing downstream is affected
today, but any future join that trusts `match_status` alone rather than joining
through `entry_pp_features` will silently pick up 101 rows pointing at deleted
entries. Worth a cleanup pass when PP ingest is next touched.

**RESOLVED 2026-09-22, and two statements above were wrong when written.** This
paragraph originally said the rows were "the 2026-08-22/23 ELP cards ... since
removed." Both halves were incorrect. The dangling rows are **all 2026-08-23**
(the 08-22 file's 105 rows were never matched at all — `match_status` NULL — a
separate defect). And the cards were **not** removed: both `race_days` rows
survive and both cards were reloaded *with results* under new entry ids
257174-257342. The 101 rows pointed at the pre-results ids for horses that
still exist.

Fixed by re-matching on `(race_date, race_num, program_num)` with a horse-name
agreement check — 169 of 206 rows resolved, all 169 agreeing on name, tagged
`match_method = 'rematched_progno'`. The 37 unresolved rows are scratches (31
named explicitly in `races.scratched_horses`), left unmatched rather than
forced. Dangling references went 101 → 0.

**The deeper defect is not fixed.** `cmd_match` resets every row to NULL and
re-classifies, so `match_status IS NULL` means "inserted since the last match
run". **437 rows across five files** are in that state — `ctx0828y` (112),
`ctx0829y` (71), `elp0822y` (105), `gpx0509y` (85), `gpx0904y` (64) — and four
of those five have no `pp_parsed_files` record at all, so a later backfill path
stages rows without registering them. The ELP re-match above was deliberately
scoped to two cards and did **not** run `cmd_match`, because a global re-match
would reclassify all 4,330 rows and rebuild `entry_pp_features` wholesale. The
matcher itself is untouched and this remains open.

Both failure modes share one proximate cause — the match pass not being re-run
— but they differ in danger. A NULL status is visibly incomplete. A stale
`matched` id is silently wrong, and that is the one that sat unnoticed for a
month until Gap #5 happened to join through it.

### Reproducing this

Scripts are in the session scratchpad, not committed (read-only diagnostic):
`g5_build.py` (population), `g5_enum.py` (27-angle enumeration),
`g5_resid.py` (residual + level controls), `g5_sig2.py` (signal tests),
`g5_follow.py` (directionality, thresholds, per-track),
`g5_final.py` (redundancy, oracle vs placebo), `g5_pp.py` (Prime Power, style).

---

## Gap #6 — Maiden Race Chaos with Underraced Horses

### What the model can't see

A horse that has barely run, and — more damagingly — a *field* that has barely
run. Maiden races are non-winners by definition and are weighted heavily toward
first- and second-time starters. DPv1's signal lives in its history block, so a
maiden race is the case where the model has structurally least to work with,
and the shortfall is not confined to the individual blank horses.

### Root cause

Three mechanisms compound.

**1. Thin history per horse.** Every history feature is built from `entries`
and `computed_speed_figures_dpv1` keyed on `horse_id`. A horse with zero to two
starts has zero to two rows, so career win%, ITM%, `last_3_avg_finish`,
`speed_trajectory_3_races` and the rest are empty or computed from a sample too
small to mean anything.

**2. The model cannot tell "never raced" from "never raced here."**
`career_starts` is corpus-derived. A first-time starter reads 0, and so does a
shipper with twenty runs at Laurel. These are opposite situations — one horse
is unknown to everybody, the other is well documented somewhere the corpus
cannot see — and the model treats them identically. On CT 2026-08-29 R6 the
four horses showing 0 career starts were all also shipper-flagged; nothing in
the feature set distinguishes which of them had actually never run.

**3. Race-level contamination.** Pace projection (`expected_pace_shape`,
`pace_pressure_in_race`, `early_pace_position_projected`), class-of-field and
the field-relative features are computed *across the whole field*. A few blank
runners degrade those estimates for the experienced horses standing beside
them. This is why the failure is not confined to low-coverage horses: on
CT 2026-08-29 R3 the top pick had **80%** coverage and still finished 5th, and
on R5 the top pick had 86% and finished 4th.

### How it manifests in picks

The model's top pick in a maiden race is frequently the horse that simply has
the most data rather than the most ability — an experienced maiden ranked first
because the alternatives are blank. The winner then comes out of the blank
block, where the model had no opinion to offer. On CT 2026-08-29 the winners of
R5 and R6 were the model's rank 2 and rank **7**; R3's winner was disqualified.

### Observed cases

All three from CT 2026-08-29, the card that prompted this entry.

| Date | Race | Horse (top pick) | Model rank | ML | Coverage | Notes |
|---|---|---|---|---|---|---|
| 2026-08-29 | CT R3 MSW WV-bred | #3 Stettie Hayesen | 1 of 7 | 9/5 | 80% | Finished **5th**. Race won by #5 Conejo Dorado (2 career starts) who was **disqualified** — the race has no recorded winner in the DB and is excluded from WIN denominators. 5 of 7 starters had under 3 career starts. |
| 2026-08-29 | CT R5 MSW WV-bred | #7 Goldeck | 1 of 12 | 7/2 | 86% | Finished **4th**. Winner #10 Knight Sage (6/5 favourite) was model rank 2. 8 of 12 starters underraced. Doug reports the 3-track model picked this winner; no 3-track run is in the prediction log, so that is unverified here. |
| 2026-08-29 | CT R6 MSW open | #6 Improbable Dream | 1 of 10 | 15/1 | 64% | Finished **6th**. Winner #8 Zaptastic (26 career starts) was model rank **7**. 6 of 10 underraced, **4 also shipper-flagged** — the compound-broken race, Gap #1 and Gap #6 firing together. |

The card's three maiden races went **0 for 3** on top-pick ITM. Its five
non-maiden races went 3 of 5.

### Frequency estimate

Across all results-loaded races in the corpus, share with at least one starter
under 3 corpus career starts:

| | races | with an underraced starter |
|---|---|---|
| Maiden (all MAIDEN* types) | 9,081 | 8,934 = **98.4%** |
| Non-maiden | 20,084 | 14,199 = 70.7% |

Maiden races are **9,081 of 29,165 = 31.1%** of the corpus, so this is roughly
one race in three.

**The presence of a single underraced starter is close to vacuous on maidens.**
At 98.4% it barely narrows anything. The discriminating measure is the *share
of the field* that is underraced: median **67%**, mean 65%, and 44.1% of maiden
races have more than three-quarters of the field underraced.

The flag was moved onto that share on 2026-08-31. Thresholds evaluated against
the whole corpus, and against the three observed cases the threshold has to
keep (R3 = 5/7 = 71.4%, R5 = 8/12 = 66.7%, R6 = 6/10 = **60.0%**):

| rule | maidens flagged | share of all races | keeps R3/R5/R6? |
|---|---|---|---|
| any underraced starter (original) | 8,934/9,081 = 98.4% | 30.6% | yes |
| share >= 50% | 6,493 = 71.5% | 22.3% | yes |
| share > 60% | 5,127 = 56.5% | 17.6% | **no — drops R6** |
| **share >= 60% (adopted)** | **5,302 = 58.4%** | **18.2%** | **yes** |
| share >= 67% | 4,455 = 49.1% | 15.3% | no — drops R5 and R6 |
| share >= 75% | 4,007 = 44.1% | 13.7% | no — drops all three |

**The comparison is `>=`, not `>`, and that is load-bearing.** R6 — the worked
compound-chaos case, the one race on the card where four runners were also
shipper-flagged — sits at exactly 0.60. A strict `>` would drop precisely the
race the threshold was chosen to catch.

`>= 60%` cuts maiden flagging from 98.4% to **58.4%**, and flagged races from
30.6% to **18.2%** of all racing — roughly one race in five instead of one in
three. Worth being straight about the trade-off: it still flags a majority of
maiden races. Getting below half needs `>= 67%`, which drops R5 and R6. Given
that both of those are cases Doug identified from live use, the observed cases
win over the round number.

### Impact on picks

* **Trusting a top pick that is closer to a coin flip.** A rank of 1 in a
  maiden looks identical on the page to a rank of 1 in an allowance, and it is
  not the same object. On CT 2026-08-29 R6 the winner was the model's 7th
  choice.
* **Mistaking data availability for ability.** The top pick in a thin maiden is
  often just the horse the corpus knows. That is a selection artifact, not an
  assessment.
* **Exotics.** With most of the field blank, the model's ordering below the top
  few ranks carries little information, so tickets built off it are close to
  random within the blank block.
* **DQ interaction.** Maiden races with underraced horses appear more prone to
  disqualification (R3 here). Piece 2 excludes no-recorded-winner races from
  WIN denominators, so those races quietly leave the win-rate sample.

**What the aggregate evidence does *not* yet show.** The premise that the model
performs materially worse on maidens is **not currently supported by the scored
log**, and this entry should not claim it does:

| window | maiden | non-maiden |
|---|---|---|
| all scored races | 12/18 = **66.7%** | 21/37 = 56.8% |
| out-of-corpus only | 7/12 = **58.3%** | 16/25 = 64.0% |

The direction flips depending on the window and both samples are far too small
to separate. The all-scored maiden figure is inflated by two in-corpus cards
(CT 7/25 went 3/3, ELP 8/21 2/3) that the model trained on. The out-of-corpus
split is directionally consistent with the hypothesis — 5.7pp worse — on twelve
maiden races, which is nothing.

So the case for this gap currently rests on **mechanism and on the three
observed cases, not on aggregate evidence**. `maiden_flag` is now logged
precisely so that Piece 3 can accumulate that evidence and settle it.

### Proposed fix — options

**Option A — a maiden-specific model.** Train a separate model on maiden races
only. The corpus has 9,081 of them with results, which is enough data to fit on.
*Effort: large, 2-4 sessions plus a retrain and a promotion decision.*
Risk: splits an already-thin corpus into two smaller ones, and the aggregate
evidence that a split is warranted does not yet exist.

**Option B — PP-backed history bridge.** The same fix as Gap #1 Option A: fill
the history block from `pp_entries_raw` when the corpus has nothing.
*Effort: medium-large, shared with Gap #1.*
Two caveats specific to this gap. It does **nothing for a true first-time
starter**, who has no past performances anywhere. And it has an unmet
prerequisite: `pp_entries_raw` is only populated for cards that have been run
through `load_pp_card.py`, which is not happening routinely — the table holds
4,318 rows across a handful of dates and has **zero rows for CT 2026-08-29**,
whose PP file was read directly at prediction time and never ingested.

**Option C — field-experience features.**
Give the model an explicit representation of how thin the field is: share of
field under N career starts, count of true first-time starters, and — using
`pp_career_starts` — the distinction between a first-timer and a shipper that
the corpus cannot make.

> **STATUS: main effects BUILT, TESTED and CLOSED (2026-08-31).**
> Approved 2026-08-31, implemented the same day, measured, and closed the same
> day. The two race-level components — share of field underraced, debut counts —
> are constant within a race and therefore cannot reorder it. Measured effect
> on top-pick ITM against a corpus-matched control: **-0.045pp overall,
> -0.043pp on maidens.** Evidence in the status block below.
>
> **Still live:** the *third* component, first-timer-versus-shipper separation
> via `pp_career_starts`. That one is **horse-level** — it differs between
> runners in the same race — so it can reorder a race where the other two
> cannot. It remains blocked on routine PP ingest, and it is properly part of
> Gap #1 Option A rather than a maiden-specific fix.

*Effort spent: 1 session. Remaining component: blocked on PP ingest.*

**Option D — runtime shrinkage on thin fields.** When most of a field is blank,
shrink the spread of P(ITM) toward uniform rather than presenting a confident
ordering built on nothing.
*Effort: small, no retrain.* Same shape as Gap #1 Option C and could share an
implementation.

**Option E — warning only.** Implemented; see below.

### Recommended option and why

**Option C, then Option B. — Approved by Doug 2026-08-31.**

Option C is recommended first because the model currently has **no
representation of field-level experience at all**. It scores a race where eight
of twelve runners have never started exactly as it scores a race where all
twelve are seasoned, and mechanism 3 above — race-wide contamination of pace
and class estimates — is a direct consequence. That is the part of this gap
that is genuinely distinct from Gap #1, and it is a feature addition rather
than a corpus split, so it is cheap to test and easy to reverse.

Option B follows because it is shared work with Gap #1 and would be built once
for both. Its prerequisite — routine PP ingest — should be treated as a
separate small task, since without it Option B has no data to read on the cards
that need it most.

**Option A is not recommended yet.** A dedicated maiden model is the kind of
change that needs evidence first, and the scored log currently does not show
maidens underperforming. Revisit once `maiden_flag` has accumulated a few
hundred races and Piece 3 can report the split with a straight face.

### Gap #6 status: DOCUMENTED, MAIN-EFFECTS AND INTERACTIONS TESTED, OPTION C CLOSED (2026-09-01)

**Option C's field-experience features as race-level main effects are TESTED
AND CLOSED.** They do not improve top-pick ITM, and there is a structural
reason why they cannot — see the Feature Design Principle at the top of this
document, which this result produced.

"Closed" applies to the main-effects implementation specifically, not to the
gap. Gap #6 itself remains open and unfixed; the interim `maiden_flag` warning
is still the only mitigation in place.

**Artifacts**

| what | where |
|---|---|
| feature module | `new_features/field_experience_features.py` |
| distribution diagnostic | `logs/gap6_diagnostic.txt` (`diagnose_field_experience.py`) |
| candidate model | `dpv1_20260831_gap6_main.pkl` (named `dpv1_20260831.pkl` until 2026-09-18) (`dpv1.3.0-4track`), 102 fundamental cols vs 95 |
| corpus-only control | `dpv1_20260831_corpus_only.pkl` (`dpv1.2.1-4track`) |
| retrain log | `logs/retrain_history.jsonl` |

Seven features, computed per race and broadcast to every entry:
`field_avg_career_starts`, `field_median_career_starts`,
`field_max_career_starts`, `field_min_career_starts`, `field_pct_debut`,
`field_pct_underraced`, `field_experience_variance`.

Absent history counts as **0 starts**, not excluded — excluding unknown horses
would make `field_pct_debut` structurally incapable of exceeding 0, since the
horses it exists to count are exactly the ones that would be dropped. Variance
uses population std so a one-horse field is 0.0 rather than NaN. No nulls are
produced, so the preprocessor generates no `__missing` indicators: there is
nothing missing to indicate.

#### The diagnostic says the features are real

Across 29,285 races they separate maiden from non-maiden cleanly:

| feature | non-maiden mean | maiden mean | separation |
|---|---|---|---|
| `field_pct_underraced` | 0.261 | 0.653 | **+0.392** |
| `field_pct_debut` | 0.095 | 0.322 | +0.226 |
| `field_avg_career_starts` | 9.048 | 2.630 | -6.418 |
| `field_max_career_starts` | 19.025 | 6.992 | -12.033 |
| `field_experience_variance` | 5.680 | 2.254 | -3.426 |

And they place Gap #6's three observed cases in the underraced tail of all
racing — CT 2026-08-29 R3, R5 and R6 sit at the **78th, 74th and 73rd**
percentile of `field_pct_underraced` across the corpus.

One honest qualification the diagnostic surfaced: *among maiden races* those
three sit at only the 52nd, 44th and 42nd percentile. They are extreme
relative to racing generally and unremarkable relative to other maidens. R6 is
the exception, and it is the interesting one — its `field_experience_variance`
of 7.54 is the **98th percentile among maidens**, because Zaptastic's 26 starts
sat in a field of debutants. Zaptastic won, from model rank 7.

#### The retrain says they add nothing

Cross-validated, 15,561 shared fold races, three models compared. The
corpus-only control is what makes this readable — it isolates the effect of the
features from the effect of the 265 races of corpus growth that arrived with
them.

| subset | current 2.0 | corpus-only 2.1 | field-exp 3.0 | features alone |
|---|---|---|---|---|
| all races | 64.090% | 64.109% | 64.064% | **-0.045pp** |
| maiden only (n=4,634) | 65.063% | 65.170% | 65.127% | **-0.043pp** |
| non-maiden (n=10,927) | 63.677% | 63.659% | 63.613% | **-0.046pp** |
| `field_pct_underraced >= 0.60` (n=3,484) | 62.658% | 62.744% | 62.715% | **-0.029pp** |

Against the *current* model the candidate looks flat-to-slightly-positive on
maidens (+0.065pp). Against the *control* it is negative everywhere. Every
apparent gain belongs to the corpus, not to the features.

**Keeping the corpus-only control is what made this legible.** Without it the
+0.065pp maiden movement would have read as the features working.

Coefficients are correspondingly small. The largest, `field_experience_variance`
at +0.0374, ranks 88th of 219 — about the median |coefficient| of 0.0252.
`field_pct_debut` is effectively zero at -0.0014, rank 209/219. For scale, the
pre-existing `field_size` sits at -0.3471, rank 4.

#### Why they cannot work as main effects

This is the finding worth carrying forward, and it is not a data problem.

**A race-level feature is constant within its race.** Verified: across the whole
corpus, zero races have more than one distinct value for any of the seven. A
constant shifts every horse's linear predictor by the same amount, the logistic
link is monotonic, so the **within-race ordering is unchanged**. The candidate
model has `with_interaction = False`.

Top-pick ITM is a pure within-race ranking metric. So these features cannot move
it by construction — only indirectly, by perturbing the fit of other
coefficients, which is exactly the ±0.05pp noise observed.

Knowing a field is green tells the model the race is uncertain. It does not tell
it *which* green horse will hit the board, and ranking is the only thing
top-pick ITM measures.

Where they could still pay:

* **Calibration.** They shift the absolute level of P(ITM), which is what the
  Harville inversion, the simulator and any ticket EV consume. Nothing here
  measured that.
* **Interactions.** `career_starts x field_pct_underraced` varies within a race
  and *can* reorder it. `train_dpv1.py` already has a `--with-interaction` path.
* **A separate maiden model**, which refits every coefficient inside the maiden
  regime rather than adding a constant to it.

#### Interaction test, 2026-09-01: also null — Option C fully closed

The mechanism analysis said race-level main effects cannot reorder a race but
*interactions* with horse-level features could. That was tested. **They do not
help either, and no result is statistically distinguishable from noise.**

**`--with-interaction` does not do this.** The flag toggles a hardcoded pair of
class-change terms — `INTERACTION_FEATURES = ("won_last_class_up_flag",
"won_last_class_down_flag")` in `prepare_training_dpv1.py`, Doug's rank-1
"won last out and stepping up in class" insight. It has nothing to do with
field experience. All four models compared here were trained with
`with_interaction = False`, so that variable is held constant and the only
thing that changes is the field-experience feature set.

Six new terms were built instead, in `field_experience_features.py`, each
combining the horse's own `career_starts` with the field around it:
`career_starts_vs_field_mean`, `career_starts_pctile_in_field`,
`is_most_experienced_in_field`, `career_starts_x_field_pct_underraced`,
`career_starts_x_field_variance`, `experience_edge_x_pct_underraced`.

The premise checks out — they do vary within a race, where the main effects do
not:

| set | races where the feature varies within the race |
|---|---|
| 7 main effects | **0 of 29,285 (0.0%)** |
| 6 interactions | 22,756-28,824 (77.7-98.4%) |

The two at 77.7% are the ones multiplied by `field_pct_underraced`, which is
zero for the whole field in 22% of races, making the product uniformly zero
there.

##### Results — four models, same 15,561 shared fold races

| subset | current 2.0 | corpus-only 2.1 | field-exp 3.0 | **fx+interact 3.1** |
|---|---|---|---|---|
| all races (n=15,561) | 64.090% | 64.109% | 64.064% | **64.154%** |
| maiden only (n=4,634) | 65.063% | 65.170% | 65.127% | **65.235%** |
| `pct_underraced >= 0.60` (n=3,484) | 62.658% | 62.744% | 62.715% | **62.342%** |

Against the corpus-only control — the fair baseline — the interacted model is
**+0.045pp** overall, **+0.065pp** on maidens, and **-0.402pp** on the
high-underraced subset that Gap #6 is actually about.

##### None of it is significant

Small deltas on subsets this size demand a paired test rather than eyeballing.
Exact McNemar on the discordant races, 3.1 against the corpus-only control:

| subset | control missed / candidate hit | control hit / candidate missed | net | delta | p |
|---|---|---|---|---|---|
| all races | 181 | 173 | +8 | +0.051pp | **0.710** |
| maiden only | 52 | 49 | +3 | +0.064pp | **0.842** |
| `pct_underraced >= 0.60` | 31 | 45 | -14 | -0.395pp | **0.135** |

**This is a null result, not a negative one.** The -0.40pp on the target subset
looks alarming and is the kind of number that invites a story about interaction
terms adding noise. It rests on 31 versus 45 discordant races out of 3,540 and
does not survive a significance test. The honest summary is that the
interactions changed nothing measurable in either direction.

##### Coefficients: the targeted terms landed mid-pack

No interaction term reached the top 30 of 225 coefficients. The best is
`career_starts_x_field_variance` at rank 53 (+0.0608). The term the mechanism
analysis specifically nominated, `career_starts_x_field_pct_underraced`, came
in at **rank 106/225 with +0.0297** — barely above the model's median
|coefficient| of 0.0284.

| rank | coef | term |
|---|---|---|
| 53/225 | +0.0608 | `career_starts_x_field_variance` |
| 54/225 | +0.0606 | `career_starts_pctile_in_field` |
| 56/225 | -0.0591 | `career_starts_vs_field_mean` |
| 106/225 | +0.0297 | `career_starts_x_field_pct_underraced` |
| 111/225 | -0.0293 | `experience_edge_x_pct_underraced` |
| 183/225 | +0.0080 | `is_most_experienced_in_field` |

##### Complexity and regularisation are fine

| model | fund cols | coefficients | max abs coef | median abs coef |
|---|---|---|---|---|
| corpus-only 2.1 | 95 | 212 | 0.4745 | 0.0277 |
| field-exp 3.0 | 102 | 219 | 0.4867 | 0.0252 |
| fx+interact 3.1 | 108 | 225 | 0.4570 | 0.0284 |

Same `l2 = 0.001` from the same grid combo as every reference model. Zero
coefficients exceed 1.0, the maximum actually *fell* slightly against both
other models, and the largest interaction coefficient (0.0608) is an order of
magnitude below the model maximum. **No instability, no blow-up, and no reason
to think stronger regularisation would change the answer.** The features are
not being suppressed by the penalty; they are simply not carrying signal.

##### Verdict: Option C is closed entirely

Per the decision framework: the interacted candidate *matches* the corpus-only
control — two subsets within 0.07pp, the third negative but not significant,
all three p > 0.05.

**Option C is closed in full**, main effects and interactions alike. The
information "this field is inexperienced" does not improve which horse DPv1
ranks first, whether supplied as a race-level constant or interacted down to
horse level.

That is worth stating plainly because it narrows the problem usefully. Gap #6's
mechanism section argued the model cannot see the experience composition of a
field. It now can, in six forms that vary within the race, and it does not
rank any better for it. So the maiden problem — if it is real, which the
aggregate evidence still does not establish — is not a *field-composition*
problem. Something else is going on in maiden races.

**Path forward is Gap #1 Option A**, unchanged: horse-level history features
from `pp_entries_raw`, blocked on routine PP ingest. That path supplies
information the model genuinely lacks about individual horses, rather than
re-expressing information it already has about fields.

Remaining live from Option C: nothing. The first-timer-versus-shipper split via
`pp_career_starts` was already reassigned to Gap #1 Option A on 2026-08-31 and
stays there.

##### Artifacts

| what | where |
|---|---|
| candidate | `dpv1_20260901_interact.pkl` (`dpv1.3.1-4track-interact`), 108 fund cols |
| fold predictions | `dpv1_fold_predictions_20260901_interact.csv` |
| reference: corpus-only | `dpv1_20260831_corpus_only.pkl` (`dpv1.2.1-4track`) |
| reference: main effects | `dpv1_20260831_gap6_main.pkl` (`dpv1.3.0-4track`) |
| main-effects diagnostic | `logs/gap6_diagnostic.txt` |

All thirteen features stay in the config and the built table. They cost no
measurable accuracy, the interaction terms are the more defensible half of the
set, and re-deriving them later would be rework. **Not promoted.** `dpv1.pkl`
remains `dpv1.2.0-4track`.

#### This reverses the recommendation

The roadmap previously recommended **Option C over Option A**, on the reasoning
that Option C is a feature addition rather than a corpus split and so is cheap
to test and easy to reverse. That reasoning held — it was cheap, it was tested,
and the answer is no.

Option C as specified is **closed**: field-experience main effects do not
improve ranking and will not, whatever the corpus. What remains live is the part
of Option C that was never about main effects — the first-timer-versus-shipper
separation via `pp_career_starts`, which is a *horse-level* feature and does
vary within a race. That stays blocked on routine PP ingest.

**Option A (a maiden-specific model) is now the better candidate**, for the
reason that made it look expensive before: it refits all coefficients within the
maiden regime instead of adding a race-level constant to a global fit. The
earlier objection — that the aggregate evidence for maidens underperforming did
not exist — still stands and still needs the `maiden_flag` window to accumulate.

The seven features are left in the config and the built table. They cost one
module and no measurable accuracy, they are the natural inputs to the
interaction terms above, and re-deriving them later would be pure rework.
**They are not in a promoted model** — `dpv1.pkl` remains `dpv1.2.0-4track`.

### Interim mitigation — shipped

`card_picks.py` prints a race-level warning immediately under the race header
when the race type starts with `MAIDEN` **and at least 60% of the field** has
fewer than 3 corpus career starts. NULL counts as underraced — the feature
builder writes NULL when it found no history at all, which is the most
underraced a horse can be.

```
--- Race 6  (10 horses)  MAIDENSPECIALWEIGHT  1430  Dirt  $32,900
    ⚠ MAIDEN with underraced horses — high variance, model recommends handicapping directly
      (6 of 10 = 60% have under 3 career starts)
    feature coverage 81%
```

The count is printed beside the warning so a reader can see how thin the race
actually is rather than taking the flag on faith — 60% of a field and 100% of
it are different races.

Every logged prediction carries `maiden_flag` (race-level, repeated on each row)
and `underraced_share`, alongside `shipper_flag` and `corpus_coverage`.

Predictions are still produced for maiden races and the output is otherwise
unchanged. **This is a warning, not a fix.**

Threshold history: the rule originally fired on *any* underraced starter, which
hit 98.4% of maiden races and functioned as a category label rather than a
discriminator. Moved to the share-based rule on 2026-08-31 — see the frequency
section above for the thresholds evaluated and why `>=` matters.

Effect on recent cards:

| card | old rule | new rule |
|---|---|---|
| CT 2026-08-29 | R3, R5, R6 | **R3, R5, R6** (all three observed cases kept) |
| CT 2026-08-28 | none | none (no maiden races) |
| CT 2026-08-27 | R1 | **none** |
| CT 2026-07-25 | R1, R4, R9 | **R4** |
| ELP 2026-08-22 | R1, R5, R6, R9 | R1, R5, R6, R9 |
| ELP 2026-08-23 | R2, R3, R4, R5, R7, R9 | R2, R3, R4, R5, R7, R9 |

At CT the rule now discriminates — CT 7/25 drops from three flags to one, CT
8/27 from one to none — while the compound cases survive. At ELP nothing
changes, and that is a finding rather than a failure: ELP maiden fields really
are more than 60% invisible to the corpus, because ELP's runners ship in. Gap
#1 and Gap #6 are the same problem there.

---

## Gap #7 — Trip Signal (Equibase chart comments and running lines)

> **STATUS: DOCUMENTED AND CLOSED — hypothesis tested and REJECTED (2026-09-11).**
>
> Do not re-open without *new evidence*, meaning a new data source or a new
> framing — not a re-run of this one. The measurement below is large,
> out-of-sample and unambiguous.

### The hypothesis

That Equibase trip comments and running lines carry ranking signal DPv1 cannot
see: specifically that the model's top pick is disproportionately a horse that
met trouble, and the longshots that beat it got clean trips — so that trip
quality explains where the model mis-ranks.

### What was actually available

**No PDF extraction was required.** The data was already ingested:

| field | coverage |
|---|---|
| `entries.trip_comment` | 222,303 / 222,367 (**100%**) |
| `entries.pace_calls_json` (position + beaten lengths per call) | 222,303 (**100%**) |
| `races.footnotes` (long-form narrative) | 29,421 / 30,055 (97.9%) |

`scored_predictions.jsonl` held only **57 scored races** (6 cards, CT and ELP,
Aug 2026) — too small to bucket. The measurement therefore ran on
`dpv1_fold_predictions.csv`: **116,555 genuinely out-of-sample (year-fold CV)
predictions across 15,526 races**, four tracks, 2023-2026. Ranking used
`p_fund`, because `card_picks.py` reranks `pred.p_fund`; the blend is
alpha=0.106 fundamental against beta=0.772 market and is mostly a tote board.

Extraction success **100%** (trip comments), **99.7%** (running lines),
**57/57** live races joined.

### Classifier accuracy

Rule-based classification of the short comments was validated against an
**independent** long-form classifier run on `races.footnotes` (different
vocabulary) over 2,676 horse-segments: **89.9% agreement** (87.4% before four
bugs were fixed). Precision is high; the residual is mostly *short-comment
omission* — roughly **30% of the trouble the footnote records never appears in
the short comment**. If trip is ever revisited, `footnotes` is the
higher-recall source.

Two parsing traps, recorded because they silently corrupt naive matching:

* **`1/8p` is the eighth POLE (a location); `3p` is the three PATH (ground
  loss).** Collapsing both flags half of every field as "wide".
* Comments are whitespace-stripped, so `\b` anchors never fire inside a token
  (`bmpdbtw`, `stdydinto`), while substrings collide: `altered` in `faltered`,
  `lug` in `sluggish`, `wide` in `widened`, `steady` in `steadygain`.

### Finding 1 — "positive trip" is a label leak, not a feature

P(descriptor) by actual finish position:

| finish | n | positive% | trouble% | fade% | wide% |
|---|---|---|---|---|---|
| 1 | 15,434 | **45.5** | 11.2 | 0.1 | 46.6 |
| 2 | 15,545 | 29.6 | 15.1 | 1.6 | 49.0 |
| 3 | 15,525 | 22.6 | 16.4 | 13.1 | 50.8 |
| 4 | 15,525 | 6.4 | 16.9 | 40.5 | 50.0 |
| 5 | 15,266 | 2.0 | 18.0 | 59.2 | 47.8 |
| 6+ | 38,577 | **0.5** | 20.6 | 66.7 | 42.6 |

"Rallied / drew away / driving" is a **restatement of the finish position**,
45.5% to 0.5% monotone. `fade` is the same in reverse. This is a fourth
instance of the label-leak class. Only `trouble` is quasi-exogenous (11.2% to
20.6%) and therefore usable. **`wide` is nearly flat** (46.6 to 42.6) and
carries almost no signal — contradicting standard handicapping practice.

### Finding 2 — the mis-ranking hypothesis is false

Winners do have trouble ~4pp less often than top picks, in every bucket
(ALL -4.0pp; maiden -5.2pp; turf -4.9pp; dirt -3.7pp; small field -3.9pp;
large field -4.1pp). But that is an **ex post** correlation.

Tested directly on the 4,808 races where the top pick missed ITM *and* a
rank-5+ horse hit ITM:

| quantity | measured | chance baseline | lift |
|---|---|---|---|
| top pick had trouble | **19.6%** | 15.4% | +4.2pp |
| winning longshot had a clean trip | **44.8%** | 44.4% | **+0.4pp** |
| *both* (the hypothesised pattern) | **6.0%** | 6.8% | **-0.8pp** |
| *neither* | 41.6% | — | — |

**The hypothesised pattern occurs slightly LESS often than chance.** The live
57-race sample agrees independently: top-pick trouble 17% against a 17.5%
baseline, longshot clean 33% — *below* baseline.

### Finding 3 — the decisive test: no lift as a lagged feature

Trip comments do not exist at prediction time. The only usable form is lagged.
Across **98,939 entries with a prior start**, within `p_fund` deciles:

**prior-trouble ITM 40.14% vs prior-clean 40.71% — delta -0.57pp, p=0.167.**
Wrong sign, not significant.

Calibration conditional on prior trip: trouble **+0.26pp**, wide **+0.13pp**,
clean **-0.97pp**. The model is **already calibrated on trip to within 1pp**.
The classic "troubled horse bounces back" angle is false in this corpus.

Eleven targeted subgroups were stressed. One survived nominally — *severe
interference last race AND beaten <5L*, +2.86pp net, z=2.58, p=0.010,
n=2,765 — and it does not hold up:

* **Multiple comparisons:** 11 tests; Bonferroni gives p≈0.11.
* **Unstable:** 2023 +1.5pp, 2024 +1.1pp, 2025 +3.4pp, 2026 +9.2pp. The
  magnitude lives almost entirely in the newest, smallest folds.
* **Practically inert:** it would change the top pick in **102 of 15,382
  races (0.7%)**.

**Running lines (99.7% parsed) showed nothing either.** Every prior-race shape
feature — ground gained early-to-wire, led at first call, far back early — has
a *negative* residual (-0.40 to -1.75pp net of control).

### Turf routes and closing kick — tested, NOT found

Checked explicitly, because a weak turf effect was suspected. Prior-race late
ground gain, split by today's surface and distance (route = 1,540+ yards):

| bucket | subgroup | n | net resid | z |
|---|---|---|---|---|
| turf routes | prior gain >3L | 284 | **-1.55pp** | -0.94 |
| dirt routes | prior gain >5L | 467 | -2.05pp | -0.89 |
| dirt sprints | prior gain >5L | 848 | -2.12pp | -1.19 |

**Every cell is negative and none is significant.** There is no turf
closing-kick signal in this corpus; the sign is the opposite of the
hypothesis. Recorded here so the idea is not revived as an open lead.

### Verdict

Trip signal is **not strong enough to justify feature building**. The ex post
correlation is real, which is why trip *feels* explanatory when reading charts.
It does not survive translation into a prediction-time feature. By the Feature
Design Principle above, trip trouble is ranking-capable but empirically
empty — the same shape as Gap #6 Option C.

No model changes, no features, no retraining came out of this session.

---

## Gap #7-alt — next places to look if pursuing ranking-error investigation

Recorded as candidate directions only. **None has been measured**; none has an
observed case attached yet; no implementation is proposed. Each needs the
Feature Design Principle applied before any work.

* **Fundamental class assessment** — **INVESTIGATED, see Gap #8.** The model
  reads class direction correctly for ranking, but misprices poor-form horses
  taking a class drop. Calibration-only; do not re-test with top-pick ITM.
* **Field-relative talent shift** — a horse's ability measured *against the
  specific field it faces today* rather than against an absolute scale.
* **Pace shape** — **TESTED AND CLOSED NEGATIVE, see Gap #2.** The
  style × pace-shape interaction was measured on 15,971 fold races. The
  hot-pace predictions are null; the lone-front-runner cell is +1.35pp but
  fails Bonferroni and exists in a single bin; the in-sample oracle re-rank is
  worth +0.04pp. Do not build a feature here.
* **Distance-surface interactions** — whether distance aptitude is being
  modelled separately enough per surface.
* **Form reliability (consistent good form)** — **found incidentally in
  Gap #9, exploratory.** Low finish variance plus good mean finish is
  under-rated by +2.35pp and reorders 3.4% of races. It needs a pre-registered
  test on new data before anything else; see Gap #9. **Mechanism investigated
  in Gap #10:** two-sided under-extrapolation of a reliable record comparable
  to today's class. The mechanism does not sharpen the ranking gain.
* **Multi-race class context** — **found in Gap #11.** Horses racing below
  their recent-average class are under-rated and those above over-rated; the
  model's class feature looks one race back. Held out, +0.42pp top-pick ITM on
  all horses. This is the recommended next build direction; see Gap #11.

---

## Gap #8 — Class Drop Intent (Kuck A/B/C framework)

> **STATUS: INVESTIGATED 2026-09-11. Hypothesis as stated REJECTED, but a real
> and stable CALIBRATION error was found underneath it.**
>
> This is **not** a Gap #7-style dead end. Read the verdict before deciding
> anything: the signal is real, survives every control, and is stable across
> all four years and all four tracks — but it moves **calibration, not
> ranking**. Measuring it with top-pick ITM will show nothing, and that would
> be the wrong instrument, not a negative result.
>
> **THE NUMBER THAT MATTERS — the interaction.** "No ITM in the last 3" is
> worth **+0.07pp (z=0.19)** on its own: nothing. Split by class direction, the
> halves have **opposite signs** — **-1.68pp** for horses not dropping,
> **+2.88pp** for horses dropping (z=+4.30). Adding the severity filter gives
> bucket C at **+3.80pp (z=4.84)**. The model prices poor form, and prices
> class change, but **not their product**. A main-effect test on either
> variable alone declares this dead; that is how it stayed hidden.
>
> **MECHANISM IS NOT ESTABLISHED — do not reopen this without the follow-up
> test.** What is measured is *that* the model misprices poor-form droppers,
> not *why*. The class-relief reading (the horse meets materially weaker
> company and the model under-credits that) is the most plausible account but
> was **not tested causally**, and at least two rivals survive: a **claiming
> -price/eligibility effect**, where the drop changes who the horse actually
> races against in ways `class_score` only proxies; and **connections' private
> information**, where the drop encodes barn intent that partly predicts the
> outcome on its own. Distinguishing them needs a test that holds the beaten
> field's strength fixed while varying the drop — not another residual split.
> **Do not build features on the class-relief story alone.**
>
> **CLASSIFIER VALIDATION IS SELF-CONSISTENCY, NOT INTER-ANNOTATOR.** 27/30 is
> one labeler, in-sample. A threshold-perturbation test (2026-09-12) found the
> **C rule structural**: numeric gates move <=3.2% of labels singly and <=10.5%
> jointly across 162 combos, with hand accuracy 23-28/30. C is also immune by
> construction to every A-side choice. The **A/B boundary is definitional**:
> reshaping the A rule relabels 6.5-22.8% of droppers. The finding rests on C.

### The hypothesis

Tested from Gap #7-alt's "fundamental class assessment". For a claiming horse
dropping in class, the Kuck framework splits intent three ways:

* **A (positive)** — consistent competence at the higher level; placed to win.
* **B (neutral)** — mixed form, hoping it improves against cheaper.
* **C (negative)** — no ability shown recently, dropped hard; connections
  effectively giving up, hoping the horse is claimed.

The hypothesis was that DPv1 cannot tell these apart, and specifically that it
**over**-ranks C horses.

### Sample

`dpv1_fold_predictions.csv` joined to `entry_features_dpv1`. Filtered to
claiming and optional-claiming, **excluding maidens and stakes**, then to
horses whose `class_score_change_from_last < 0`: **17,149 out-of-sample
class-droppers**, against 40,306 non-dropper controls in the same race types.
Ranking on `p_fund`, as in Gap #7.

Two data notes. `purse_change_from_last` is a **fractional** change (-0.54 = a
54% purse cut), not a dollar delta. `class_score` is higher-is-better (STAKES
77.7, ALLOWANCE 54.5), so a drop is negative.

### Classifier and its calibration

The A/B/C rules as originally specified scored **22/30 (73.3%)** against
hand-labels, failing in two systematic directions:

* **B-should-be-A:** the "modest drop" gate (<=25% purse cut, <=1 notch)
  blocked A for horses with strong repeated form at the higher level taking a
  *large* drop. That is the strongest "placed to win" case there is, not the
  weakest. Drop magnitude was removed as a gate on A.
* **A-should-be-B:** a single ITM in the last 3 was accepted as "consistent
  competence" even when the horse was 10th last out. A now requires two board
  hits at or above today's level, or one plus an in-the-money last-out.

Refined rules (`classify_v2`) score **27/30 (90.0%)**, with bucket C separated
perfectly (10/10) and all residual confusion on the A/B boundary.

**Methodology — self-consistency, NOT inter-annotator agreement.** Read the
27/30 precisely:

* **Single labeler.** The 30 hand-labels (a stratified sample, 10 per v1
  bucket, `random.seed(7)`) were produced by the same author who wrote the
  rules. Unlike Gap #7's trip classifier, which was checked against an
  *independent* source (`races.footnotes`), nothing here is independent.
* **No second annotator, no inter-annotator variance test.** None was run and
  none is recorded anywhere in this entry; do not remember one.
* **In-sample.** `classify_v2` was refined *on these same 30 cases*, so 27/30
  is a training-set score, not a held-out one. One case is 3.3pp.

Three things stand in for independent validation:

1. the headline rests on a **judgment-free cut** needing no classifier at all
   (Finding 3);
2. a **label-stability threshold perturbation** (2026-09-12, below): the
   closest real analogue for a *rule-based* classifier. Annotator variance is
   the wrong instrument when labels come from thresholds rather than people;
   the right question is whether nearby thresholds give the same labels; and
3. an **effect-size sensitivity sweep** on the C gates (below), which asks a
   different question: whether the +3.80pp survives, not whether labels do.

**Label-stability perturbation (2026-09-12).** Every A/B/C gate was varied
within a reasonable range. Two readings for each variant: accuracy against the
30 hand-labels, and **population swing**, the share of all 17,149 droppers whose
bucket changes against baseline. Swing is the better brittleness measure,
because it does not ride on 30 cases.

*Numeric thresholds, one at a time:*

| gate | variant | hand acc | pop swing | C kept |
|---|---|---|---|---|
| — | baseline `classify_v2` | 27/30 | 0.0% | 100% |
| level slack (claiming `class_score` steps) | 0 / 2 / 3 steps (base 1) | 27 / 27 / 27 | 0.7 / 0.5 / 0.6% | 100% |
| last-out ITM counts for A | only 1st/2nd (base <=3rd) | 28 | 2.9% | 100% |
| severe drop: purse cut | -35 / -40 / -60 / -65% (base -50%) | 27 / 27 / 26 / 25 | 3.1 / 1.7 / 1.4 / 2.0% | 100 / 100 / 94 / 91% |
| severe drop: claiming notches | >=1 / >=3 (base >=2) | 27 / 27 | 1.9 / 1.7% | 100 / 92% |
| layoff (gates A and C) | 60 / 75 / 120 / 180d (base 90d) | 27 / 27 / 25 / 25 | 2.6 / 0.9 / 1.3 / 3.2% | 100 / 100 / 99 / 97% |

*Numeric thresholds, jointly:* a full grid of slack {0,1,2} x purse cut
{-35,-50,-65%} x notches {1,2,3} x layoff {60,90,120d} x last-out bar {2nd,3rd}
gives **162 combinations**:

* **Hand accuracy 23-28/30.** Distribution: 23 (9 combos), 24 (9), 25 (36),
  26 (36), 27 (36), 28 (36). **108 of 162 (67%) sit at 26-28.**
* **Population swing: median 6.0%, 90th percentile 8.8%, max 10.5%.**
* **Worst case is the joint-strict corner** (slack 0, -65%, 3 notches, 120d) at
  23/30. Its losses come from the purse -65% and layoff 120d gates, each
  costing 2 hand cases. The C bucket still keeps 81% of its members there, and
  its effect is still +3.51pp (effect-size table below).
* The single 28/30 (last-out bar 1st/2nd) is **one case on the tuning set and
  should NOT be adopted**. It is noise at n=30.

*Rule shape (structural choices, not thresholds):*

| change | hand acc | pop swing | A kept |
|---|---|---|---|
| re-add "modest drop" gate on A: purse >=-15%, <=1 notch | 23/30 | 20.6% | 18% |
| ...purse >=-25%, <=1 notch (= v1) | 24/30 | 18.6% | 26% |
| ...purse >=-35%, <=1 notch | 25/30 | 16.2% | 36% |
| ...purse >=-50%, <=2 notches | 26/30 | 10.5% | 59% |
| consistency bar: >=1 ITM at level (v1 bar) | 24/30 | 22.8% | 100% (B kept 57%) |
| consistency bar: >=2 ITM at level only | 25/30 | 6.5% | 74% |
| consistency bar: 1 ITM at level + last-out ITM only | 26/30 | 8.5% | 66% |
| consistency bar: 3 of 3 ITM at level | 23/30 | 22.0% | 13% |

**Verdict: the C rule is structural; the A/B boundary is a definitional
choice.**

* **Numeric thresholds are stable.** No single numeric perturbation moves more
  than 2 hand labels or more than 3.2% of the population. Across the whole
  joint grid, at most 10.5% of horses change bucket.
* **C is insulated from every A-side choice by construction.** A requires an
  ITM in the last 3 and C requires none, so A-side changes can only trade
  A<->B. C keeps 100% of its members under all eight rule-shape changes above.
  Its own gates (purse cut, notches, layoff) keep 91-100% singly and 81% in the
  harshest joint corner. **The Gap #8 finding rests on C, so it does not
  depend on how A is defined.**
* **The A/B boundary is where the judgment lives.** Changing the *shape* of the
  A rule relabels 6.5-22.8% of all droppers. Two consequences:
  * Finding 1's A-bucket numbers (+1.33pp, p=0.077) are the least robust in
    this entry. Treat them as definition-dependent.
  * The "modest drop" gate is not merely a threshold that was tuned. Accuracy
    falls **monotonically** as the gate tightens (26 -> 25 -> 24 -> 23), which
    supports v2's decision to remove it: drop size is not evidence against
    "placed to win".
* **This is still not independent validation.** Every accuracy number above is
  scored against the same single labeler's 30 in-sample cases. The perturbation
  shows the rules are not balanced on a knife-edge. It cannot show they match
  anyone else's reading of the Kuck framework.

Script: `g8_perturb.py` (session scratchpad, not committed). It re-implements
`classify_v2` with parameterised gates and asserts an exact match to the
original on all 30 hand cases and on the first 3,000 population rows before
perturbing.

**Effect-size sensitivity (C gates only).** A separate question from the table
above: whether the +3.80pp *effect* survives. Every gate in the C rule was
perturbed independently and jointly:

| variant | n | net | z |
|---|---|---|---|
| baseline (purse -50%, 2 notches, 90d) | 3,775 | +3.80pp | +4.84 |
| purse cut -35% | 4,299 | +3.44pp | +4.66 |
| purse cut -65% | 3,439 | +3.87pp | +4.71 |
| notches >=1 | 4,107 | +3.27pp | +4.34 |
| notches >=3 | 3,489 | +3.57pp | +4.36 |
| layoff >=60d | 3,874 | +3.51pp | +4.53 |
| layoff >=120d | 3,731 | +3.77pp | +4.77 |
| loose (-35%, 1 notch, 60d) | 4,569 | +2.99pp | +4.19 |
| strict (-65%, 3 notches, 120d) | 3,062 | +3.51pp | +4.04 |

The result is **insensitive to every threshold choice** — the whole range is
+2.99 to +3.87pp at z 4.04 to 4.84. The finding is not an artifact of where the
cuts were drawn.

### Finding 1 — the model DOES distinguish the three buckets

| bucket | n | share | predicted ITM | actual ITM | residual | 95% CI on actual |
|---|---|---|---|---|---|---|
| A | 4,333 | 25.3% | 0.547 | 0.560 | +1.33pp | [0.545, 0.575] |
| B | 9,041 | 52.7% | 0.430 | 0.429 | -0.11pp | [0.418, 0.439] |
| C | 3,775 | 22.0% | 0.338 | **0.370** | **+3.20pp** | [0.355, 0.386] |
| all droppers | 17,149 | — | 0.439 | 0.449 | +0.98pp | [0.442, 0.456] |
| non-droppers | 40,306 | — | 0.405 | 0.393 | -1.19pp | [0.389, 0.398] |

The ordering is correct and well separated in both prediction and outcome
(predicted 0.547 > 0.430 > 0.338; actual 0.560 > 0.429 > 0.370). **The premise
that DPv1 confuses strategic drops with give-up drops is false.**

When the top pick *is* a class-dropper, bucket ordering holds and all three
beat the non-dropper top pick: A 68.1% ITM (n=1,420), B 63.9% (n=1,278),
C 59.2% (n=179), against 62.3% for non-dropper top picks (n=5,246).

### Finding 2 — the model UNDER-rates C, the opposite of the hypothesis

A is +1.33pp (z=1.77, p=0.077 — not significant). B is flat. **C is +3.20pp,
z=4.07, p<0.001.** Net of a `p_fund`-matched control drawn from the same
claiming/OC pool, C is **+3.80pp, z=4.84**.

The give-up narrative assumes the connections' intent predicts the outcome. It
does not: the horse still receives a large *class relief*, and the model —
reading poor recent form — under-credits it.

**Stability.** Contrast this with Gap #7's one survivor, which lived in a
single fold:

| year | n | net | z |
|---|---|---|---|
| 2023 | 1,064 | +4.53pp | +3.05 |
| 2024 | 1,008 | +4.64pp | +3.05 |
| 2025 | 1,119 | +3.58pp | +2.48 |
| 2026 | 584 | +1.37pp | +0.69 |

| track | n | net | z |
|---|---|---|---|
| CT | 782 | +5.23pp | +3.01 |
| ELP | 285 | +1.83pp | +0.63 |
| GP | 1,772 | +3.84pp | +3.38 |
| MNR | 936 | +3.09pp | +1.94 |

Positive in **every** year and **every** track.

### Finding 3 — it is an INTERACTION, invisible as a main effect

The specificity test, which uses **no classifier judgment at all** — just two
booleans:

| cut | n | net resid | z |
|---|---|---|---|
| no ITM in last 3 (any claiming/OC horse) | 14,139 | **+0.07pp** | +0.19 |
| ...and NOT dropping class | 8,957 | **-1.68pp** | -3.67 |
| ...and dropping class | 5,182 | **+2.88pp** | +4.30 |
| bucket C (adds severe-drop/layoff filter) | 3,775 | +3.80pp | +4.84 |
| dropping class but HAS recent ITM | 13,374 | +0.93pp | +2.16 |

Poor form alone is worth **nothing** (+0.07pp). Split by class direction, the
two halves have **opposite signs** — which is exactly why the main effect is
zero. The model prices poor form, and prices class change, but not their
product. The bucket-C severity filter sharpens +2.88 to +3.80, so the
classifier adds real signal on top of the judgment-free cut, but **the core
result does not depend on the classifier.**

### Finding 4 — `trainer_dropping_class_win_pct` does NOT already capture it

The control this investigation was designed around. The feature is populated
only for class-droppers (0% of non-droppers), covering 59.9% of them.

A-minus-C spread in **actual** ITM, within each trainer group:

* bottom quartile of `trainer_dropping_class_win_pct`: A 0.459, C 0.312 —
  spread **+14.7pp**
* top quartile: A 0.616, C 0.528 — spread **+8.7pp**

**The A/B/C signal does not disappear when conditioning on trainer stats.** It
is largely orthogonal to that channel, so explicit Kuck classification would
not be redundant with what is already in the model.

Residuals by cell show where the mispricing concentrates:

| bucket | bottom quartile | top quartile |
|---|---|---|
| A | -3.72pp | -2.68pp |
| B | -3.13pp | -0.11pp |
| C | -0.16pp | **+6.02pp** |

The worst-priced cell is **C with a hot dropping-class trainer**: net
**+6.43pp, z=2.54 (n=388)**. A give-up-looking horse whose barn actually wins
with class drops is live, and the model does not see it — the trainer feature
is in the model as a **main effect**, and this is an interaction. Treat this
cell as suggestive only: n=388, and only 2024 (+12.38pp) and 2025 (+9.26pp)
have enough rows to evaluate.

### Verdict — real signal, but calibration, not ranking

| question | answer |
|---|---|
| Does the model distinguish A/B/C? | **Yes** — ordering correct, well separated |
| Does it over-rank C? | **No — it under-rates C** by +3.80pp |
| Does it under-rank A? | No (+1.33pp, p=0.077) |
| Do existing trainer features capture it? | **No** — spread persists in both quartiles |
| Would Kuck features be worth building? | **For calibration only, and not on the class-relief story alone** — mechanism is untested. |

**Practical impact on ranking is 0.7%**, the same ceiling Gap #7 hit:

* races containing at least one bucket-C horse: 2,863 of 15,532 (18.4%)
* races where the top pick is already a C horse: 179 (1.2%)
* races whose **top pick changes** under a +3.8pp correction: **101 (0.7%)**

C horses sit low in the ranking by construction, so a +3.8pp bump on a horse at
p=0.34 rarely overtakes one at p=0.60. By the Feature Design Principle this is
a **calibration-only** effect: it is horse-level and does vary within a race,
so it *can* reorder, but empirically it almost never does.

**That does not make it worthless — it makes top-pick ITM the wrong
instrument.** The Harville inversion, `simulate_race.py` and `ticket_ev.py` all
consume absolute probabilities, and a systematic +3.8pp error on 22% of
claiming droppers is exactly the kind of thing that distorts exotic pricing
while leaving win-bet rankings untouched. If this is ever built, **measure it
with a calibration metric (log-loss, Brier, reliability curve) on the dropper
subgroup, not with top-pick ITM.** Measuring it the wrong way will produce a
false negative and close the question incorrectly.

No features were built, no model was retrained, nothing outside the diagnostic
script was modified.

---

## Gap #9 — Erratic Horse Factor (finish-position variance)

> **STATUS: INVESTIGATED 2026-09-12. Hypothesis REJECTED. A different,
> unplanned signal turned up underneath it: CONSISTENT good-form horses are
> under-rated. That signal is EXPLORATORY, not established.**
>
> **The erratic-horse claim is dead under every definition tried.** High
> finish-position variance is priced correctly: net of a p_fund-matched
> control, **+0.07pp (z=0.13, n=8,366)**. With a top-3 in the window it is
> +0.12pp. Across 13 threshold and definition variants it never comes out
> significantly under-rated; the range is -1.17pp to +1.05pp. The model already
> credits erratic horses' upside, through career ITM/win rates (Finding 4).
>
> **Two apparent leads inside the high-variance bucket are artifacts:**
> * The **class-context split** (best finish at higher class +3.75pp, at lower
>   class -2.00pp) is **not specific to variance**. The same gradient appears
>   in moderate- and low-variance horses, and it vanishes for erratic horses
>   who are not dropping in class today. It is Gap #8's class-relief family,
>   seen from another angle.
> * The **CT -3.59pp / GP +1.77pp track split** is a **field-size artifact** of
>   raw finish positions. With finish normalised by field size, both are null.
>
> **The surprise — read the caveat before acting on it.** Low-variance horses
> with a good recent mean finish (<4.5) are under-rated by **+2.35pp (z=6.60,
> n=15,268)**:
> * positive in all 4 years (+1.69 to +3.17pp) and at 3 of 4 tracks;
> * robust to every perturbation (+1.55 to +2.62pp, including
>   field-normalised and a 3-start window);
> * it **changes the top pick in 3.4% of races**, about 5x the ceiling
>   Gaps #7 and #8 hit;
> * leave-one-year-out it improves top-pick ITM by **+0.26pp** (160 races
>   gained vs 119 lost, exact McNemar p=0.016).
>
> **But this cell was found by looking**, not pre-registered. It came out of
> roughly 70 exploratory cuts. The residual (z=6.60) survives any reasonable
> multiple-comparison correction; the ranking gain (p=0.016) is conditional on a
> post-hoc cell and does not. **Treat it as a hypothesis for a pre-registered
> test, not a feature spec.** The mechanism is also untested (see "What is not
> established").

### The hypothesis

From a longshot handicapping article. DPv1's recent-form features
(`last_3_avg_finish`, `speed_trajectory_3_races`) average over recent starts.
An erratic horse, e.g. finishes [4, 8, 2, 9, 3], averages 5.2, and the claim
is that the alternation signals a horse that can run big when it tries, so
averaged form **understates its upside**.

Testable form: horses with above-average finish-position variance outperform
their predicted P(ITM), particularly when the variance includes a top-3 finish
at similar class and distance to today.

### Sample and definitions

**Sample.** `dpv1_fold_predictions.csv` (116,665 out-of-fold horse-starts,
15,561 races) joined to `entry_features_dpv1`. Kept: horses with at least 3
prior **finished** starts in the corpus, strictly before today, giving
**75,940 rows**. 60,927 use a 5-start window and 15,013 the 3-start fallback;
40,725 lacked 3 prior starts. The live scored log (933 rows, 83 races) is far
too small to bucket and is used only as a consistency check at the end.
Predictions are `p_fund`, as in Gaps #7 and #8.

**Definitions — each one was a judgment call:**

* **Variance** is the **sample** SD (n-1) of finish position over the last 5
  finished starts, falling back to the last 3 when fewer than 5 exist.
  Sample rather than population SD because the brief's own example
  [4, 8, 2, 9, 3] is 3.11 by sample SD (erratic) but 2.79 by population SD
  (not erratic).
* **DNFs** (1,172 in the corpus) carry no finish position and are excluded
  from the window.
* **Starts outside the corpus tracks are invisible.** "Last 5 starts" means the
  last 5 corpus starts.
* **Buckets:** LOW sd <= 1.5, MODERATE 1.5-3.0, HIGH > 3.0. The sample
  quantiles are p10 1.00, p25 1.41, p50 1.92, p75 2.51, p90 3.05, so HIGH is
  the top ~11%.
* **Class.** `races.class_level` is NULL in all 30,055 races, so class comes
  from `class_score`. Its scale runs in ~10-point bands by race type (claiming
  21-29, allowance 53-59, stakes 75-79) with 1-point steps inside each band.
  "Within 1 class level" is read as **+/-1 `class_score` point**, the same
  slack Gap #8 used. When several starts tie for best finish, the most recent
  one sets the class and distance context.
* **Similar distance** means within **220 yards (1 furlong)**. The brief's
  "or 1 half-mile" was ambiguous and was not implemented separately.
* **Error bars.** Horses in a race are not independent (exactly three hit the
  board), so every z below uses a **race-clustered** standard error.
* **"Net"** is the group's residual minus the residual that `p_fund`-matched
  rows outside the group show (20 bins). This removes the model's generic
  calibration curve. On this sample the model's overall residual is -0.33pp.

### Finding 1 — high variance is priced correctly

| bucket | n | predicted ITM | actual ITM [95% CI] | residual | net | z |
|---|---|---|---|---|---|---|
| LOW (sd <= 1.5) | 20,828 | 0.444 | 0.450 [0.444, 0.457] | +0.65pp | **+1.53pp** | +5.32 |
| MODERATE | 46,746 | 0.404 | 0.396 [0.392, 0.401] | -0.78pp | **-1.27pp** | -7.88 |
| **HIGH (sd > 3.0)** | 8,366 | 0.388 | 0.386 [0.375, 0.396] | -0.21pp | **+0.07pp** | +0.13 |
| HIGH with >= 1 top-3 in window | 8,129 | 0.391 | 0.389 [0.379, 0.400] | -0.16pp | +0.12pp | +0.24 |
| HIGH with no top-3 | 237 | 0.281 | 0.262 [0.206, 0.318] | -1.97pp | -1.54pp | -0.58 |

The ordering is right in both prediction and outcome, and the erratic bucket's
prediction lands on its outcome. Nearly every erratic horse (97%) has a top-3
in its window by construction: a high SD needs a spread of finishes. So the
"especially with a top-3" qualifier barely changes the set.

**Stability of the null:** by year -0.29, -0.79, +0.91, +1.06pp, all
|z| < 1.1. Non-maiden -0.20pp; maiden +1.64pp (z 1.19).

### Finding 2 — the class-context split is class relief, not variance

Within HIGH + top-3, split by the best finish's class relative to today:

| best finish at | n | predicted | actual | net | z |
|---|---|---|---|---|---|
| higher class | 1,355 | 0.411 | 0.446 | **+3.75pp** | +2.93 |
| same class | 3,540 | 0.413 | 0.416 | +0.62pp | +0.82 |
| lower class | 3,234 | 0.359 | 0.337 | **-2.00pp** | -2.59 |

Read alone, this says the model fails to discriminate erratic horses by where
their big race came. **The control says it is not about variance.** The same
split in the other buckets:

| bucket | higher class | same class | lower class |
|---|---|---|---|
| LOW | +2.79pp (z 2.99) | +3.17pp (z 6.59) | -0.70pp (z -1.06) |
| MODERATE | +2.05pp (z 3.76) | -0.36pp (z -1.35) | -2.58pp (z -7.12) |
| HIGH | +3.75pp (z 2.93) | +0.62pp (z 0.82) | -2.00pp (z -2.59) |

"Best recent finish came at a higher class than today" is under-rated at every
variance level. That is a horse stepping down to a level below its best, which
is Gap #8's class-relief mispricing. **Restricted to horses not dropping in
class today**, the HIGH higher-class cell goes to **-0.83pp (z -0.36,
n=380)**. Stability was also weak: every year positive, but at z 0.90-1.89,
none above 2. By track only GP clears z 2 (+5.40pp, z 3.03); CT and MNR sit at
z 0.51 and 0.63.

**Distance context carries nothing:** best finish at similar distance +0.05pp,
not similar +0.52pp.

### Finding 3 — the track split is a field-size artifact

HIGH by track looked like a textbook masked interaction (the Gap #8 lesson):
**CT -3.59pp (z -3.92)** against **GP +1.77pp (z +2.68)**, cancelling to zero.
It is not. Raw finish-position SD is mechanically smaller in small fields, and
CT runs small fields. With finish normalised by field size and bucket cuts
matched to the same shares, **CT is -1.07pp (z -1.27) and GP +0.63pp
(z +0.86)**, both null. Under population SD, CT is also null (-1.17pp).
Recorded so this split is not mistaken for a lead.

### Finding 4 — existing features already carry the erratic horse's upside

Step 5's question: does the model use variance through a different channel?
**Yes, through career rates.** At the same recent mean finish, erratic horses
carry higher `career_itm_pct_shrunk`, and `p_fund` rises with it:

| window mean finish | LOW career ITM / p_fund | MOD | HIGH |
|---|---|---|---|
| 3.0-4.5 | 0.403 / 0.450 | 0.409 / 0.438 | 0.416 / 0.433 |
| 4.5-6.0 | 0.312 / 0.307 | 0.351 / 0.347 | 0.372 / 0.373 |
| 6.0-8.0 | 0.286 / 0.242 | 0.299 / 0.261 | **0.334 / 0.322** |

A horse averaging 6th-7th that sometimes hits the board has a better career
record than one that runs 6th-7th every time, and the model prices that. The
averaged recent form understates the erratic horse; the career features
restore it. That is why the HIGH residual is zero.

Within `career_itm_pct_shrunk` quartiles the HIGH residual is -0.48, +0.17,
-1.91, +2.56pp: no consistent sign, and no |z| above 1.94.

### Finding 5 — not a last-race effect (step 6)

| cut | n | net | z |
|---|---|---|---|
| HIGH, last race NOT top-3 | 4,849 | +0.34pp | +0.54 |
| HIGH + top-3 in window, last race NOT top-3 | 4,612 | +0.43pp | +0.66 |
| HIGH, last race WAS top-3 | 3,517 | -0.38pp | -0.48 |
| LOW, last race NOT top-3 | 10,006 | +0.94pp | +2.21 |
| LOW, last race WAS top-3 | 10,822 | **+2.08pp** | +4.84 |

The erratic null holds whether or not the last race was strong. The LOW
effect concentrates in horses whose last race was also on the board. That is
consistent with the surprise below ("consistently good") rather than a pure
last-race effect, since LOW still carries +0.94pp without it.

### The surprise — consistent good form is under-rated

The LOW bucket's +1.53pp is two opposite halves, split by form level:

| cell | n | predicted | actual | net vs all others | net vs same-level others |
|---|---|---|---|---|---|
| **LOW, mean finish < 4.5** | 15,268 | 0.504 | 0.518 | **+2.35pp (z 6.60)** | **+2.35pp (z 6.60)** |
| LOW, mean 4.5-6 | 3,308 | 0.307 | 0.309 | +0.56pp | +0.81pp |
| LOW, mean >= 6 | 2,252 | 0.238 | 0.199 | -3.41pp (z -4.23) | -1.76pp (z -2.18) |

* **Consistently good horses are under-rated** by +2.35pp. The two nets agree
  to two decimals (+2.3508 vs +2.3500); that was checked, and it is not a
  code error.
* **Consistently poor horses look over-rated**, but most of that is the
  model's general over-rating of poor form. Against same-level horses it
  shrinks from -3.41 to -1.76pp (z -2.18), and it is concentrated in maidens
  (-4.62pp). Weak; not pursued.

**Stability (LOW & good):**

| year | n | net | z |
|---|---|---|---|
| 2023 | 4,243 | +3.17pp | +4.69 |
| 2024 | 4,510 | +1.69pp | +2.60 |
| 2025 | 4,280 | +1.95pp | +2.87 |
| 2026 | 2,235 | +2.59pp | +2.80 |

| track | n | net | z |
|---|---|---|---|
| CT | 5,490 | +3.48pp | +5.96 |
| GP | 5,866 | +1.66pp | +2.89 |
| MNR | 3,680 | +1.72pp | +2.32 |
| ELP | 232 | -0.03pp | -0.01 |

Non-maiden +2.43pp (z 6.24); maiden +1.69pp (z 1.91).

**Ranking impact.** This cell differs from Gaps #7 and #8 because consistent
good horses sit *near the top* of the ranking:

* races containing a LOW & good horse: 9,373 of 15,561 (60%)
* **races whose top pick changes** under a +2.35pp correction: **530 (3.4%)**
  (Gap #8: 0.7%)

**Leave-one-year-out ranking test.** The correction was estimated on the other
three years, applied to the held-out year, and scored by exact McNemar on the
discordant races:

| held-out year | net (train) | top pick changed | gained | lost | top-pick ITM delta | p |
|---|---|---|---|---|---|---|
| 2023 | +2.00pp | 132 | 38 | 33 | +0.11pp | 0.635 |
| 2024 | +2.62pp | 161 | 46 | 40 | +0.14pp | 0.590 |
| 2025 | +2.48pp | 138 | 44 | 29 | +0.34pp | 0.101 |
| 2026 | +2.29pp | 92 | 32 | 17 | +0.66pp | 0.044 |
| **all** | — | **523** | **160** | **119** | **+0.26pp** | **0.016** |

Positive in every held-out year, and the train-fold estimate is stable
(+2.00 to +2.62pp). **Read the p-value precisely:** the magnitude was estimated
out of sample, but *the cell itself* was chosen after seeing all four years.
The p=0.016 does not account for that selection.

### Threshold and definition perturbation

| variant | HIGH net | HIGH + top-3 net | LOW & good net | HIGH at CT | HIGH at GP |
|---|---|---|---|---|---|
| baseline (sample SD, 5/3, LOW <= 1.5, HIGH > 3.0) | +0.07 (z 0.13) | +0.12 | **+2.35 (z 6.60)** | -3.59 (z -3.92) | +1.77 (z 2.68) |
| HIGH > 2.5 | -1.17 (z -4.02) | -1.08 | +2.35 | -2.59 | -0.48 |
| HIGH > 3.5 | +0.56 (z 0.70) | +0.56 | +2.35 | -2.15 | +1.33 |
| HIGH > 4.0 | +0.25 (z 0.19) | +0.26 | +2.35 | -4.81 | +1.91 |
| LOW <= 1.00 | — | — | +1.64 (z 2.98) | — | — |
| LOW <= 1.25 | — | — | +1.78 (z 4.18) | — | — |
| LOW <= 1.75 | — | — | +1.61 (z 5.73) | — | — |
| LOW <= 2.00 | — | — | +1.55 (z 6.48) | — | — |
| population SD | +1.05 (z 1.39) | +0.98 | +1.62 (z 5.70) | -1.17 | +2.28 |
| exactly 5 starts, no fallback | +0.19 (z 0.33) | +0.26 | +2.62 (z 6.48) | -3.58 | +2.86 |
| last 3 only | -0.54 (z -1.30) | -0.50 | +1.70 (z 5.25) | -2.34 | -0.12 |
| last 4 (fallback 3) | -0.69 (z -1.46) | -0.61 | +1.57 (z 4.97) | -4.65 | +1.45 |
| **field-normalised finish, share-matched cuts** | -0.32 (z -0.67) | -0.33 | **+2.16 (z 5.49)** | **-1.07 (z -1.27)** | **+0.63 (z 0.86)** |

(pp; "—" = unchanged from baseline, because the LOW threshold does not move
the HIGH cells.)

* **The erratic hypothesis is never supported.** HIGH is null or *negative*.
  The one significant reading (sd > 2.5, -1.17pp) is the loose cut absorbing
  over-rated moderate horses: the wrong sign for the claim.
* **The consistent-good signal survives every variant**, at +1.55 to +2.62pp,
  z 2.98 to 6.60. It survives field normalisation, so it is not a small-field
  artifact. It survives a 3-start window matching `last_3_avg_finish`'s own
  span, so it is not just information from starts 4 and 5.
* **The track split dies under field normalisation** (Finding 3).

### Live log consistency check

`dpv1.2.0-4track`, latest run per race per model. 517 scored horses, 229 with
3+ prior finished starts:

| bucket | n | predicted | actual | residual |
|---|---|---|---|---|
| LOW | 88 | 0.425 | 0.466 | +4.04pp |
| MOD | 114 | 0.366 | 0.439 | +7.27pp |
| HIGH | 27 | 0.332 | 0.185 | -14.71pp |
| LOW & good | 73 | 0.460 | 0.562 | +10.16pp |

**Uninformative at this size.** Live cards are under-predicted across the board
(62.5% top-pick ITM), and n=27 for HIGH is noise. It does not contradict
anything above. Nothing should be read from it until the live log is several
times larger.

### What is not established

* **The mechanism behind the consistent-good signal.** The most natural reading
  is **reliability**: a mean finish from a low-variance history is a more
  precise estimate of ability. The model's averaged-form features treat a
  4.0 mean from [4,4,4] and from [1,7,4] identically, so it under-reacts to the
  reliable one. Plausible, but **not tested**. At least two rivals survive:
  * **class stability.** Consistently good horses may be staying at a level
    they suit, which `class_score_change_from_last` sees only for the last
    race.
  * **selection by connections.** Horses that keep running well keep being
    entered where they fit, and that placement intent is invisible to the
    model.
* **Whether it is calibration or ranking.** Unlike Gaps #7 and #8 it reorders
  enough races (3.4%) to register on top-pick ITM, and the held-out gain is
  positive. But +0.26pp is small, and the cell is post hoc.
* **Anything about erratic horses beyond "priced correctly".**

### Verdict

| question | answer |
|---|---|
| Are high-variance horses under-predicted? | **No** — +0.07pp net (z 0.13), null under all 13 variants |
| Does a top-3 in the window matter? | No — 97% of erratic horses have one; +0.12pp |
| Does best-finish class context discriminate them? | Yes, but it is **not variance-specific**: the same gradient appears in every bucket (class relief, Gap #8 family) |
| Does best-finish distance context matter? | No |
| Do career rates already capture it? | **Yes** — they lift erratic horses' p_fund in step with their actual ITM |
| Is it a last-race effect? | No — the null holds with or without a top-3 last out |
| Anything real underneath? | **Exploratory:** consistent good form under-rated, +2.35pp (z 6.60), stable and threshold-robust, with a small held-out ranking gain |

**The erratic-horse factor is closed. Do not reopen it without a new data
source or framing.** The article's intuition is right that averaged form
understates an erratic horse's recent performance. DPv1 already corrects for
it through career rates.

**The consistent-good cell is open, and next is a pre-registered test, not a
feature.** Fix the definition now (sample SD <= 1.5 over the last 5 finished
starts, fallback 3; window mean finish < 4.5). Then measure it on data not
used here, for example the next ~3 months of live cards once the scored log
can bucket, and test the reliability mechanism against its rivals before any
feature is designed. Because it does reorder races, **measure it with both**
top-pick ITM (paired McNemar) **and** a calibration metric on the subgroup.
It is the first gap in this series where the ranking metric is not
automatically the wrong instrument.

No features were built, no model was retrained, the reranker was not touched,
and nothing outside the diagnostic scripts (session scratchpad: `g9_build.py`,
`g9_lib.py`, `g9_main.py`, `g9_controls.py`, `g9_robust.py`) was modified.

---

## Gap #10 — Cause of the consistent-good mispricing (from Gap #9)

> **STATUS: INVESTIGATED 2026-09-12. A mechanism is IDENTIFIED for the
> calibration error. It does NOT explain the ranking gain. Read both halves
> before choosing a build path.**
>
> **Mechanism — the model under-trusts a finish record that is a reliable
> guide to TODAY's race.** Three conditions stack:
> * **consistent:** low finish variance;
> * **comparable:** earned at one class band, and today is at that class;
> * **long:** more starts, a weaker contributor.
>
> Where all hold, the model under-extrapolates recent form **in both
> directions**: good records are under-credited and poor ones under-penalised.
> The decisive split:
> * consistent good form earned at today's class: **+4.02pp (z 6.12)**;
> * the same consistency earned at a *different* class than today:
>   **+0.06pp** (nothing).
>
> The residual slope on mean finish for consistent horses is **-0.0197 per
> position (z -6.2)** where the record is comparable, and flat (-0.0007)
> where it is not.
>
> **Scoring the three brief mechanisms:**
> 1. **RELIABILITY — SUPPORTED, in a refined form.** Two-sided and
>    variance-graded, as reliability predicts. The literal "more starts" test
>    is only weakly positive; *comparability* of the starts matters more than
>    their number.
> 2. **CLASS STABILITY (placement at true level) — REJECTED as stated.**
>    Controlling for it does **not** eliminate the residual; it
>    **concentrates** it. Class-stable horses as a group are *over*-rated
>    (-1.48pp), which placement cannot explain. Its real role is to make the
>    record comparable, which belongs to mechanism 1.
> 3. **TRAINER PLACEMENT — REJECTED.** No top-quartile concentration in any of
>    14 variants; if anything the effect is largest for *bottom*-quartile
>    trainers (+3.99pp).
>
> **THE CAVEAT THAT DECIDES THE BUILD PATH.** Held out by year, a flat bump on
> the mechanism-sharpened cell gains only **+0.08pp top-pick ITM (p=0.26)**.
> The *non*-comparable remainder of the Gap #9 cell carries most of Gap #9's
> +0.26pp (**+0.21pp, p=0.024**), and this investigation does **not** explain
> that part. The mechanism describes where the **calibration** error is;
> it is **not** yet a better ranking rule. A feature built from it must be the
> **two-sided interaction** (form slope conditioned on consistency x class
> comparability), never a one-sided bonus.

### Sample and test design

Same sample as Gap #9: 75,940 out-of-fold horse-starts with 3+ prior finished
starts. The cell is Gap #9's, unchanged: sample SD <= 1.5 over the last 5
finished starts (fallback 3) and window mean finish < 4.5; n=15,268, baseline
+2.35pp (z 6.60). Stats use race-clustered SEs and p_fund-matched nets, as in
Gap #9. The added data was trainer fields for today plus the trainer on every
prior start.

Each brief test was sharpened before running, because each has a confound as
literally stated:

* **Test 1 (5 starts vs 3).** Horses on the 3-start fallback are also
  *less experienced* (mean 3.5 prior starts vs 15.0), and a 3-point SD is
  noisier. The literal comparison was run, plus a fixed-population version
  (horses with 8+ prior starts) and a **two-sided prediction** unique to
  reliability: consistently poor horses should be over-rated too, so the
  residual slope on mean finish should steepen as variance falls.
* **Test 2 (class stability).** Looking only at class-stable horses cannot
  separate cause from confounding. Run instead: the cell *within* class-stable
  and *within* non-stable strata, and class-stable horses at *any* variance.
  "Class-stable" means every window start is within +/-1 `class_score` of
  today.
* **Test 3 (trainer).** `trainer_365d_winrate_shrunk` quartiles (the brief's
  "trainer_win_pct or similar") and `trainer_at_track_winrate_shrunk`, plus
  whether the same trainer handled every window start.
* **Step 4 (joint).** The residual (y - p_fund) was regressed on the cell
  indicator plus all mechanism controls and p_fund bins, with race-clustered
  SEs.
  * **A column-indexing bug** in the first run printed control coefficients
    from the wrong positions. It was caught because one z came out NaN.
    Columns are now named, and only the corrected run is reported.

### Mechanism 1 — reliability

**1a, literal (cell over 5 starts vs the 3-start fallback, each vs same-window
others):** 5 starts **+2.62pp (z 6.48, n 11,971)**; 3 starts **+1.23pp
(z 1.50, n 3,297)**. Larger with more starts, but confounded by experience.

**1b, fixed population (8+ prior starts, n 45,408), cell re-defined over k
starts:**

| k | net | z | cell share |
|---|---|---|---|
| 3 | +2.21pp | 5.24 | 24.1% |
| 4 | +2.40pp | 5.88 | 26.0% |
| 5 | +3.03pp | 6.48 | 20.2% |
| 6 | +2.56pp | 5.11 | 17.8% |
| 8 | +2.31pp | 4.05 | 14.0% |

**Not monotone; it peaks at k=5.** Holding the set fixed does show a dose
effect: horses consistent over 3 **and** 8 starts net **+3.05pp (z 4.21)**,
against **+1.72pp (z 3.12)** for horses consistent over 3 only. Verdict on the
literal "more observations" prediction: **weakly supported**.

**1c, two-sided (the prediction only reliability makes).** Residual slope on
window mean finish, by variance bucket, mean finish 1-9:

| bucket | n | actual slope | model slope | residual slope | z |
|---|---|---|---|---|---|
| LOW (sd <= 1.5) | 20,809 | -0.0791 | -0.0706 | **-0.0085** | -4.71 |
| MODERATE | 46,722 | -0.0646 | -0.0611 | -0.0035 | -2.22 |
| HIGH (sd > 3) | 8,361 | -0.0420 | -0.0433 | +0.0014 | +0.28 |

The model already gives consistent horses a steeper form slope than erratic
ones, so it partly accounts for reliability, but **not enough**, and the
shortfall grades with variance. That is the reliability signature: under-
extrapolation of a trustworthy mean in *both* directions, not an upward shift.
The poor half is weaker than the good half: consistent-poor horses net
-1.46pp (z -1.08) and -1.93pp (z -1.94) in the two class strata.

### Mechanism 2 — class stability

| cut | n | net | z |
|---|---|---|---|
| cell, within class-stable horses | 4,341 | **+4.03pp** | +5.74 |
| cell, within non-stable horses | 10,927 | **+1.86pp** | +4.39 |
| class-stable horses, any variance, vs non-stable | 17,965 | **-1.48pp** | -4.94 |
| class-stable, not in cell, vs non-stable non-cell | 13,624 | -2.24pp | -6.46 |

Class-stable share: 28.4% of the cell against 22.5% of other horses.

**As stated, the mechanism fails both of its predictions.** Controlling for
class stability leaves a significant residual in each stratum, and class-stable
horses are *over*-rated as a group; trainers placing horses at their true level
would push the other way. What class stability does is **steepen the
two-sided slope**:

| residual slope on mean finish | class-stable | not class-stable |
|---|---|---|
| LOW | **-0.0194 (z -5.63)** | -0.0047 (z -2.18) |
| MODERATE | **-0.0130 (z -3.96)** | -0.0000 (z -0.02) |
| LOW, window 5 vs 3 | -0.0102 (z -4.63) | -0.0051 (z -1.55) |

Among moderate-variance horses the *entire* under-extrapolation lives in the
class-stable group. Class stability is not a placement effect; it decides
whether the finish record is a comparable measure of today.

### Disentangling: consistent-with-itself vs matched-to-today

"Class-stable" as defined also means *no class change today*, which overlaps
Gap #8. It was split into two separate conditions:
* **internal:** window starts within a 2-point `class_score` band of each
  other;
* **today-match:** today within +/-1 of the window's mean class.

| internal | today-match | n | cell vs same-stratum others | consistent-horse residual slope |
|---|---|---|---|---|
| yes | **yes** | 21,091 | **+4.02pp (z 6.12, n 4,945)** | **-0.0197 (z -6.16)** |
| yes | **no** | 7,053 | **+0.06pp (z 0.05, n 1,717)** | -0.0007 (z -0.12) |
| no | yes | 2,700 | +4.05pp (z 1.77, n 425) | -0.0058 (z -0.52) |
| no | no | 45,096 | +1.97pp (z 3.94, n 8,181) | -0.0039 (z -1.53) |

**A consistent record earned at a class other than today's shows no mispricing
at all.** The model is right to discount it. When today *is* at that class,
the model under-trusts it. Excluding every horse changing class today (Gap #8's
territory), the cell is still **+2.82pp (z 5.47)** with slope -0.0125
(z -4.89). This is not Gap #8 resurfacing.

The "no/no" row (+1.97pp) is the part of the effect this mechanism does
**not** account for.

### Mechanism 3 — trainer placement

| `trainer_365d_winrate_shrunk` quartile | cell vs same-quartile others |
|---|---|
| Q1 (<= 0.092) | **+3.99pp (z 4.42, n 2,813)** |
| Q2 | +2.16pp (z 2.65) |
| Q3 | +1.08pp (z 1.45) |
| Q4 (> 0.169) | +2.53pp (z 3.92, n 5,090) |

`trainer_at_track_winrate_shrunk` gives the same picture: Q1 +4.52pp, Q4
+1.36pp. The same trainer across the whole window: +2.33pp; not the same:
+2.14pp. **No concentration in sharp barns.** Separately, top-quartile trainers
are mildly under-rated as a *main effect* (+1.84pp, z 3.50 in the joint model),
but the cell x trainer-Q4 interaction is **-0.79pp (z -0.82)**. The trainer
channel and the consistent-good cell are independent.

### Step 4 — joint control

Residual regression, race-clustered SEs, p_fund bins in every spec:

| spec | cell | notes |
|---|---|---|
| cell only | **+2.48pp (z 5.61)** | |
| + class_stable, window-5, same trainer, trainer quartiles | **+2.61pp (z 5.90)** | class_stable -1.58pp (z -4.22); window-5 +0.14pp; same trainer +0.62pp (z 1.81); trainer Q4 +1.84pp (z 3.50) |
| + window mean-finish bins | **+2.14pp (z 4.15)** | survives conditioning on form level |
| + cell x {class_stable, window-5, trainer Q4} | -0.30pp (z -0.27) | **cell x class_stable +3.09pp (z 3.22)**, cell x window-5 +2.17pp (z 2.05), cell x trainer Q4 -0.79pp (z -0.82) |

**The effect holds after controlling for all three mechanisms as main
effects.** It resolves into **interactions**: with them in the model, the
cell's base term goes to zero, and the effect lives where the record is
comparable (strongly) and long (moderately). Trainer does not interact.

### Threshold and definition perturbation

Values are pp (z) unless shown as slopes. "CS" = class-stable.

| variant | cell net | joint cell | cell in CS | cell not in CS | cell x CS | cell x W5 | trainer Q1 | trainer Q4 | LOW slope, CS | LOW slope, not CS |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | +2.35 (6.6) | +2.61 (5.9) | +4.03 (5.7) | +1.86 (4.4) | +3.09 (3.2) | +2.17 (2.0) | +3.99 (4.4) | +2.53 (3.9) | -0.0194 (-5.6) | -0.0047 (-2.2) |
| LOW sd <= 1.00 | +1.64 (3.0) | +1.85 (3.0) | +2.98 (2.8) | +1.21 (1.9) | +3.37 (2.5) | +0.62 (0.5) | +2.60 (1.9) | +3.53 (3.8) | -0.0203 (-4.5) | -0.0042 (-1.5) |
| LOW sd <= 1.25 | +1.78 (4.2) | +2.08 (4.2) | +4.19 (5.1) | +0.99 (1.9) | +4.30 (4.0) | +1.60 (1.4) | +3.82 (3.5) | +2.44 (3.3) | -0.0200 (-5.2) | -0.0038 (-1.6) |
| LOW sd <= 1.75 | +1.61 (5.7) | +1.90 (4.8) | +3.96 (6.8) | +1.01 (3.0) | +3.31 (3.9) | +1.88 (2.0) | +3.46 (4.7) | +1.75 (3.3) | -0.0179 (-6.1) | -0.0031 (-1.7) |
| LOW sd <= 2.00 | +1.55 (6.5) | +1.87 (5.0) | +4.36 (8.3) | +0.87 (3.0) | +3.51 (4.4) | +1.94 (2.2) | +3.49 (5.5) | +0.97 (2.1) | -0.0166 (-6.2) | -0.0028 (-1.7) |
| good mean < 4.0 | +2.37 (6.1) | +2.62 (5.5) | +4.63 (6.0) | +1.67 (3.7) | +4.02 (3.9) | +2.24 (2.0) | +4.10 (4.0) | +2.60 (3.9) | -0.0194 (-5.6) | -0.0047 (-2.2) |
| good mean < 5.0 | +2.39 (7.0) | +2.63 (6.1) | +4.06 (6.0) | +1.91 (4.6) | +3.02 (3.2) | +2.16 (2.1) | +3.95 (4.7) | +2.73 (4.3) | -0.0194 (-5.6) | -0.0047 (-2.2) |
| class tolerance +/-0 | +2.35 (6.6) | +2.59 (5.8) | +3.74 (3.9) | +2.20 (5.7) | +2.45 (2.0) | +2.20 (2.1) | +3.99 (4.4) | +2.53 (3.9) | -0.0177 (-3.8) | -0.0071 (-3.6) |
| class tolerance +/-2 | +2.35 (6.6) | +2.61 (5.9) | +3.87 (6.2) | +1.68 (3.7) | +3.19 (3.5) | +2.13 (2.0) | +3.99 (4.4) | +2.53 (3.9) | -0.0179 (-6.0) | -0.0034 (-1.5) |
| class tolerance +/-3 | +2.35 (6.6) | +2.60 (5.9) | +3.96 (6.5) | +1.56 (3.4) | +3.33 (3.7) | +2.12 (2.0) | +3.99 (4.4) | +2.53 (3.9) | -0.0161 (-5.5) | -0.0039 (-1.7) |
| population SD | +1.62 (5.7) | +1.91 (4.8) | +3.87 (6.6) | +1.04 (3.1) | +3.19 (3.8) | +1.88 (2.0) | +3.36 (4.6) | +1.47 (2.7) | -0.0177 (-6.0) | -0.0033 (-1.8) |
| exactly 5 starts | +2.62 (6.5) | +2.84 (5.7) | +3.92 (4.8) | +2.36 (4.9) | n/a* | n/a* | +4.78 (4.6) | +2.47 (3.4) | -0.0163 (-3.9) | -0.0076 (-2.9) |
| last 3 only | +1.70 (5.3) | +1.90 (4.5) | +4.58 (8.5) | **+0.11 (0.3)** | +5.02 (6.0) | n/a | +3.33 (4.1) | +1.63 (2.8) | -0.0198 (-8.2) | -0.0008 (-0.4) |
| field-normalised finish | +2.16 (5.5) | +2.40 (5.1) | +3.49 (4.6) | +1.79 (3.8) | +2.70 (2.7) | +1.81 (1.7) | +2.66 (2.7) | +2.77 (4.0) | -0.0214 (-7.4) | -0.0053 (-2.9) |

\* With no fallback every row has window 5, so the window-5 term is collinear
with the constant and cell x window-5 is collinear with the cell. The
regression's split of those terms is not interpretable.

**Every structural reading holds in all 14 variants:**
* the cell is larger inside class-stable horses than outside;
* the consistent-horse slope is steep where the record is comparable (z -3.8
  to -8.2) and near-flat elsewhere;
* cell x class-stable is positive (z 2.0-6.0);
* trainer Q4 never concentrates the effect. Q4 exceeds Q1 only at sd <= 1.00
  (+3.53 vs +2.60) and under field normalisation (+2.77 vs +2.66), and neither
  is a concentration.

**The weakest component is window length** (cell x window-5, z 0.5 to 2.2).
With a 3-start window, the entire effect sits inside class-stable horses
(+4.58pp vs +0.11pp).

### Ranking: the mechanism does not sharpen the ranking gain

Leave-one-year-out, as in Gap #9. The correction is estimated on three years,
applied to the fourth, and scored by exact McNemar on discordant races. 32.4%
of the Gap #9 cell has a comparable class record.

| cell | top pick changed | gained | lost | top-pick ITM | p |
|---|---|---|---|---|---|
| Gap #9 cell | 523 (3.4%) | 160 | 119 | **+0.26pp** | 0.016 |
| **sharpened: cell & comparable class** | 198 (1.3%) | 54 | 42 | **+0.08pp** | 0.261 |
| cell & NOT comparable | 322 (2.1%) | 110 | 78 | **+0.21pp** | 0.024 |

Per year, the sharpened cell reads -0.02, +0.20, +0.02, +0.13pp; the
non-comparable remainder +0.02, +0.20, +0.23, +0.53pp.

**Most of Gap #9's held-out ranking gain comes from the part the mechanism
does not explain.** The likely reason is structural, not a contradiction.
Measured against *all* horses, comparable-class horses are over-rated as a
group (class-stable main effect -1.58pp), so a flat upward bump on only their
good half is the wrong-shaped correction. The mechanism is two-sided, and a
one-sided flat bonus cannot express it. That is a hypothesis about the shape a
feature needs; **it is not tested here.**

### Verdict

| question | answer |
|---|---|
| Reliability? | **Supported, refined:** two-sided under-extrapolation that grades with variance (slope -0.0085 / -0.0035 / +0.0014 for LOW / MOD / HIGH) and concentrates where the record is comparable. "More starts" alone is weak. |
| Class stability (placement)? | **Rejected as stated.** Control does not eliminate the residual, and class-stable horses are over-rated. It works as the *comparability* condition of reliability. |
| Trainer placement? | **Rejected.** No Q4 concentration in any variant; the interaction is null. |
| Holds after controlling all three? | **Yes**, +2.61pp (z 5.90), +2.14pp with form-level bins. It resolves into cell x comparability (+3.09pp) and cell x window length (+2.17pp). |
| Stable to thresholds? | **Yes**, all structural readings in all 14 variants. |
| Does the mechanism give a better ranking rule? | **No.** The sharpened flat cell gains +0.08pp (p 0.26); most of the ranking gain is in the unexplained remainder. |
| Unexplained | The non-comparable consistent-good horses: +1.97pp calibration, +0.21pp held-out ranking |

**Input for the build decision (not a decision).**
* The mechanism is identified well enough to specify a **feature shape**:
  recent-form level *interacted with* a reliability term (finish consistency)
  and a comparability term (window class band matching today). It must be
  two-sided, and it is horse-level, so by the Feature Design Principle it
  can reorder.
* The evidence does **not** support shipping a one-sided "consistent-good
  bonus". It also does not show that the mechanism-shaped feature would beat
  Gap #9's cruder cell on ranking; that must be measured.
* **Any build must be measured three ways on held-out folds:** top-pick ITM
  with paired McNemar; log-loss/Brier on the consistent and comparable
  subgroups; and the residual slope table above, which should flatten if the
  feature works.
* Build it **alongside a corpus-matched control** (Gap #6 rule).
* Nothing here yet explains the ranking gain from non-comparable
  consistent-good horses.

No features were built, no model was retrained, the reranker was not touched,
and nothing outside the diagnostic scripts (session scratchpad: `g10_build.py`,
`g10_lib.py`, `g10_main.py`, `g10_joint.py`, `g10_robust.py`, `g10_rank.py`)
was modified.

---

## Gap #11 — The residual ranking gain (Gap #10's unexplained remainder)

> **STATUS: INVESTIGATED 2026-09-12. The remainder is REAL, and its mechanism
> is identified. It is NOT a second consistency effect. It is a slice of a
> broader, general CLASS-CONTEXT gap that affects every horse.**
>
> **Mechanism — the model misprices a horse racing below (or above) its
> RECENT AVERAGE class.** DPv1's only class-movement feature,
> `class_score_change_from_last`, looks back one race.
> * Horses racing below their 3-5-start average class are **under-rated
>   +1.60pp raw (z 7.58, n 31,027)**.
> * Horses racing above it are **over-rated -2.01pp raw (z -7.88)**.
> * Where the model's own feature cannot see the drop, because the last race
>   was already at today's class, the miss is **+3.38pp (z 9.0)** against
>   level horses in the same stratum.
>
> **The Gap #10 remainder is exactly this.** Not-comparable consistent horses
> racing below their window class gain **+0.31pp top-pick ITM held out
> (p 0.001)**; the rest of the remainder gains **-0.03pp**. Comparable horses
> are level by construction, so the two effects are **disjoint**.
>
> **As a rule on all horses it beats every consistent-cell rule on ranking.**
> Below-window-class alone, held out by year: **+0.42pp (p 0.001)**. Combined
> with Gap #10's comparable-cell term: **+0.48pp (p 0.0004)**, positive in every
> year. Gap #9's crude cell: +0.26pp.
>
> **Brief candidates:**
> * **class improvement — NULL; the sign is reversed.** It is the drop.
> * **fresh start — null.**
> * **layoff — null or negative.** It cancels the effect rather than
>   explaining it.
> * **sample artifact (maiden graduation / `class_score` cross-type scale) —
>   ruled out.** Maiden special weight -> claiming, the scale-artifact
>   transition, contributes nothing.
>
> **TWO CAVEATS THAT SHAPE ANY BUILD:**
> 1. **The ranking gain comes from drops that cross race types** (allowance,
>    stakes or starter into cheaper company): +0.28pp, p 0.001. Drops within
>    one race family are mispriced (+4.21pp net) but reorder almost nothing
>    (+0.03pp). A feature has to carry class across race-type bands.
> 2. **The direction was data-chosen.** The brief proposed class
>    *improvement*, and this is its reverse. The evidence is strong (raw z 7.6,
>    held-out gain in every variant and year), but the build should be judged
>    on a pre-registered held-out test like any other.

### Sample

Same as Gaps #9 and #10: 75,940 out-of-fold horse-starts with 3+ prior finished
starts. The Gap #9 cell (15,268) splits into **comparable 4,945 / not
comparable 10,323**, using Gap #10's definition: window class band <= 2 points
and today within +/-1 of the window's mean class.

`dir` = today's `class_score` minus the window's mean `class_score`.
**BELOW** = dir < -1; **ABOVE** = dir > +1. Race families (maiden, claiming,
starter, allowance, stakes) come from `races.race_type` for every window start.

**Composition of the remainder** (not-comparable cell vs comparable cell vs
non-cell horses):

| attribute | not comparable | comparable | non-cell |
|---|---|---|---|
| today ABOVE window class | **50.8%** | 0% | 26.2% |
| today BELOW window class | **45.1%** | 0% | 43.5% |
| window includes a different race type than today | **80.1%** | 0.1% | 57.1% |
| maiden graduate (maiden in window, not today) | 27.4% | 0% | 20.9% |
| maiden race today | 12.9% | 26.2% | 18.0% |
| never raced within +/-1 of today's class | 24.8% | 0% | 17.5% |
| layoff >= 60d | 19.1% | 11.9% | 16.6% |
| model top pick | 26.8% | 25.4% | 11.3% |
| mean p_fund | 0.508 | 0.495 | 0.390 |

The remainder is almost entirely horses **moving class**, split roughly half up
and half down, and mostly across race types. Both halves of the cell sit near
the top of the ranking.

### Finding 1 — the remainder is real, and it lives in one stratum

| subset | calibration net | LOYO top-pick ITM | p |
|---|---|---|---|
| not comparable (all) | **+2.08pp (z 4.76)** | **+0.21pp** (gained 110, lost 78) | 0.024 |
| ...internally class-consistent, today at another class | -0.35pp | +0.02pp | 0.68 |
| ...not internally consistent, today matches | +1.57pp (n 425) | -0.01pp | 1.00 |
| ...**neither** | **+2.62pp (z 5.24)** | **+0.22pp** | 0.023 |

**Placebo.** The same per-year corrections were applied to random non-cell
horses matched on model rank (50 draws), testing whether the gain comes merely
from bumping horses near the top.
* Placebo mean +0.003pp; 5th-95th percentile -0.103 to +0.109pp; max +0.129pp.
* **The real +0.206pp beats all 50 draws.** The gain comes from mispricing,
  not ranking position.

### Finding 2 — mechanism candidates

Columns:
* **[A]** not-comparable cell horses with the attribute, net vs non-cell horses;
* **[B]** cell horses with the attribute vs non-cell horses *with the same
  attribute* (is it consistency-specific?);
* **[C]** the attribute among non-cell horses generally (is it general?);
* **[D]** LOYO ranking on [A].

| candidate | share | [A] | [B] | [C] | [D] |
|---|---|---|---|---|---|
| **class improvement** (today ABOVE window) | 50.8% | **+0.17pp (z 0.27)** | +2.77pp | **-2.27pp (z -7.29)** | **-0.03pp** |
| **class drop** (today BELOW window) | 45.1% | **+4.28pp (z 6.38)** | +2.23pp (z 3.33) | **+3.90pp (z 16.41)** | **+0.31pp, p 0.001** |
| fresh start (never at today's class) | 24.8% | -0.30pp | -0.35pp | +0.71pp | +0.08pp |
| layoff >= 60d | 19.1% | -2.21pp (z -2.12) | +0.17pp | -0.54pp | +0.03pp |
| layoff >= 180d | 7.6% | -4.61pp (z -2.70) | -1.64pp | -1.48pp | -0.06pp |
| maiden graduate | 27.4% | +0.45pp | +1.99pp | -1.62pp | +0.01pp |
| any race-type change in window | 80.1% | +1.79pp | +1.83pp | +0.65pp | +0.08pp |
| ABOVE, no type change | 7.1% | -1.86pp | +0.52pp | -2.12pp | +0.01pp |
| BELOW, no type change | 10.8% | +6.36pp (z 4.47) | +2.21pp | +3.13pp (z 6.22) | +0.10pp |

* **Class improvement — rejected.** The brief's idea was that consistency at a
  lower class makes the model over-penalise a move up. Instead, horses moving
  up are priced correctly when consistent ([A] +0.17pp) and **over**-rated in
  general ([C] -2.27pp). The model under-penalises a move up, if anything.
* **Class drop — the mechanism.** Consistent horses racing below their recent
  average class carry the whole ranking gain. [C] shows the effect is
  **general**: +3.90pp across 26,371 non-cell horses. [B] shows consistency
  adds to it (+2.23pp), not that it creates it.
* **Fresh start — rejected.** Null on every column.
* **Layoff — rejected.** Negative, and in a residual regression it *cancels*
  the remainder: not-comparable x layoff 60+ is -4.13pp (z -3.19); x fresh class
  -2.76pp (z -2.22).
* **Maiden-graduation artifact — rejected.** See Finding 4.

### Finding 3 — the effect is general, and the model's class feature misses it

Raw residuals (actual - p_fund), no pooling:

| window direction | all horses | non-cell | cell |
|---|---|---|---|
| ABOVE (> +1) | **-2.01pp (z -7.88)**, n 21,122 | -2.46pp | -0.65pp |
| LEVEL | -1.36pp (z -5.37), n 23,791 | -2.31pp | +1.91pp |
| BELOW (< -1) | **+1.60pp (z +7.58)**, n 31,027 | +1.34pp | **+3.13pp** |

On this sample the model's overall residual is -0.33pp. The gradient runs
about 3.6pp from ABOVE to BELOW.

**Specificity vs the existing feature (step 3).** BELOW-window horses against
LEVEL-window horses, within strata of the model's own
`class_score_change_from_last`:

| last-race class change | share BELOW | BELOW vs LEVEL |
|---|---|---|
| drop | 75% | **+0.53pp (z 1.53)** — the model already sees these |
| same | 33% | **+3.38pp (z 9.02)** — invisible to the model |
| rise | 18% | **+3.38pp (z 4.28)** — invisible to the model |

**`class_score_change_from_last` captures the drop only when it happened in the
last race.** A horse whose last start was already at today's level, or was a
brief step up, but whose recent average class was higher, is under-rated by
about 3.4pp. The model has no multi-race class context.

**Stability (BELOW, all horses, net vs non-BELOW):**
* **By year:** 2023 +3.72pp (z 9.42), 2024 +3.23pp (z 8.14), 2025 +3.05pp
  (z 7.63), 2026 +3.88pp (z 7.07).
* **By track:** CT +3.50, GP +3.81, MNR +2.56pp (all z > 5); ELP +0.46pp
  (n 498).
* **By today's race family:** positive in every family (claiming +4.49pp,
  z 17.4).

### Finding 4 — where the ranking gain lives: cross-type class relief, not a scale artifact

`class_score` is not monotone across race types: maiden special weight
(43-48) scores above ordinary claiming (21-29). The worry was that "BELOW"
ranking gains came from that scale. Split by transition (dominant window
family -> today):

| BELOW group | n | calibration net | raw | LOYO ITM | p |
|---|---|---|---|---|---|
| no race-type change | 7,765 | **+4.21pp (z 9.18)** | +2.48pp | **+0.03pp** | 0.71 |
| type change, maiden graduate | 5,030 | +2.31pp | +0.52pp | +0.01pp | 0.86 |
| **type change, not maiden graduate** | 18,232 | **+3.34pp (z 11.58)** | +1.53pp | **+0.28pp** | **0.001** |
| ...allowance -> claiming | 4,052 | +4.76pp (z 6.83) | +2.93pp | +0.08pp | 0.19 |
| ...stakes -> allowance/claiming | 968 | +4.63pp (z 3.19) | +2.47pp | +0.08pp | 0.029 |
| ...starter -> claiming | 1,587 | +4.92pp (z 4.24) | +3.13pp | +0.05pp | 0.32 |
| ...claiming -> starter | 283 | +1.55pp | -0.11pp | -0.01pp | 1.00 |
| **...maiden special weight -> claiming** (scale-artifact candidate) | 1,888 | +1.28pp (z 1.26) | **-0.55pp** | **-0.01pp** | 1.00 |

* **The scale-artifact transition contributes nothing.** It is null on raw
  residual and on ranking.
* **The ranking gain is genuine class relief across race-type bands**, spread
  over allowance, stakes and starter horses dropping into cheaper company.
  Each is individually under-rated +4.6 to +4.9pp on calibration, and no
  single transition carries the ranking gain.
* **Within-family drops are a calibration-only error.** They are mispriced
  +4.21pp but reorder almost nothing. That is consistent with the model's
  last-race feature doing most of the within-family ordering, but the
  explanation is **not tested**.

Mean ranking position is similar in both groups (rank 4.20 vs 4.01), so
position does not explain the difference.

### Finding 5 — overlap with Gap #8

Gap #8's judgment-free cut is claiming/OC, no ITM in last 3, last-race class
drop. **81% of it is BELOW-window.**

| stratum | no-ITM-last-3 & last-race drop | no-ITM-last-3 & NOT dropping |
|---|---|---|
| all claiming/OC | +3.30pp (z 4.40), n 3,625 | -3.12pp (z -6.91) |
| BELOW window | +2.10pp (z 2.46), n 2,936 | -3.00pp (z -3.69) |
| NOT BELOW window | +0.87pp (z 0.55), n 689 | -2.77pp (z -4.96) |

**Partial overlap.** Window class direction absorbs part of Gap #8's
under-rated dropper half: +3.30pp overall, +2.10pp within BELOW. It leaves
+2.10pp within BELOW, and n=689 outside it is too small to read. It does
**not** touch Gap #8's over-rated half (poor form, not dropping: about -3pp in
every stratum). One class-context feature might cover part of Gap #8, not all
of it.

### Threshold and definition perturbation

LOYO values are top-pick ITM in pp.

| variant | remainder calib | remainder LOYO | remainder & BELOW | remainder & not BELOW | BELOW raw | BELOW (all) LOYO | BELOW vs LEVEL, last-race same | BELOW, no type change LOYO | two-part LOYO |
|---|---|---|---|---|---|---|---|---|---|
| baseline | +2.08 (z 4.8) | +0.21 p .024 | +0.31 p .001 | -0.03 | +1.60 (z 7.6) | **+0.42 p .001** | +3.38 (z 9.0) | +0.03 | **+0.48 p .0004** |
| BELOW dir < -0.5 | +2.08 | +0.21 | +0.31 p .001 | -0.03 | +1.58 (z 8.2) | +0.41 p .004 | +3.63 (z 10.7) | +0.08 | +0.45 p .002 |
| BELOW dir < -3 | +2.08 | +0.21 | +0.24 p .004 | +0.08 p .035 | +1.94 (z 8.0) | +0.46 p .000 | +3.53 (z 8.2) | +0.03 | +0.50 p .000 |
| BELOW dir < -5 | +2.08 | +0.21 | +0.22 p .003 | +0.09 | +2.20 (z 8.3) | +0.35 p .006 | +3.11 (z 6.5) | -0.01 | +0.38 p .003 |
| comparability band 1, tol 0 | +2.38 (z 6.1) | +0.25 p .018 | +0.31 p .001 | +0.12 p .018 | +1.60 | +0.42 | +3.38 | +0.03 | +0.46 p .001 |
| comparability band 3, tol 2 | +1.95 (z 4.3) | +0.17 p .039 | +0.24 p .006 | -0.03 | +1.60 | +0.42 | +3.38 | +0.03 | +0.44 p .001 |
| cell sd <= 1.25 | +1.19 (z 2.3) | **+0.08 p .16** | +0.09 p .20 | -0.04 | +1.60 | +0.42 | +3.38 | +0.03 | +0.43 p .001 |
| cell sd <= 1.75 | +1.29 (z 3.7) | **+0.08 p .30** | +0.24 p .020 | -0.02 | +1.60 | +0.42 | +3.38 | +0.03 | +0.48 p .000 |
| cell mean < 4.0 | +1.79 (z 3.8) | +0.15 p .052 | +0.30 p .000 | -0.04 | +1.60 | +0.42 | +3.38 | +0.03 | +0.47 p .001 |
| cell mean < 5.0 | +2.19 (z 5.2) | +0.21 p .025 | +0.42 p .000 | -0.03 | +1.60 | +0.42 | +3.38 | +0.03 | +0.42 p .001 |
| exactly 5 starts | +2.68 (z 5.4) | +0.21 p .029 | +0.37 p .000 | -0.02 | +1.74 (z 7.1) | +0.42 p .001 | +3.49 (z 8.5) | +0.04 | +0.40 p .003 |
| last 3 only | +0.63 (z 1.4) | **+0.06 p .14** | +0.15 p .031 | -0.03 | +1.68 (z 6.9) | +0.33 p .008 | +2.93 (z 6.2) | +0.08 | +0.29 p .029 |

Two readings with opposite robustness:
* **The remainder, as a slice of the consistent cell, is threshold-fragile.**
  It loses significance at sd <= 1.25, sd <= 1.75 and with a 3-start window.
  The consistency label was never the operative variable.
* **The class-context effect is robust everywhere.** BELOW (all horses) holds
  in all 12 variants (+0.33 to +0.46pp, p <= 0.008). The miss invisible to
  the model's feature holds at +2.93 to +3.63pp, z >= 6.2. The two-part
  correction holds at +0.29 to +0.50pp, and within-family drops never gain on
  ranking.

### What is not established

* **Why within-family drops mispricing stays calibration-only.** The model's
  last-race feature may already order them; untested.
* **Whether a trained feature reproduces a flat-bump gain.** Every ranking
  number here is a flat per-year correction on `p_fund`, not a retrained
  model. A trained feature interacts with everything else and could capture
  more or less.
* **The over-rated ABOVE half.** It is as large as the under-rated BELOW half
  (-2.01 vs +1.60pp raw), but a flat penalty on it was not tested for ranking.
* **Gap #8's residual** after window context: +2.10pp dropper half, -3pp
  non-dropper half.

### Verdict

| question | answer |
|---|---|
| Is the +0.21pp remainder real? | **Yes.** Placebo beats 50/50 draws; calibration +2.08pp (z 4.76). As a consistent-cell slice it is threshold-fragile, because consistency is not the operative variable. |
| Mechanism | **Racing below recent average class** (window-mean `class_score`, not last race). General to all horses; consistency amplifies calibration but is not required. |
| Class improvement / fresh start / layoff / artifact? | Improvement null (reversed); fresh start null; layoff null or negative; maiden-graduation and cross-type scale artifacts ruled out. |
| Does an existing feature capture it? | **Only partly.** `class_score_change_from_last` handles drops from the last race (+0.53pp residual) and misses drops relative to the recent average (+3.38pp, z 9.0). |
| Two real effects on the consistent-good cell? | **Yes, disjoint.** Gap #10 (reliable comparable record, two-sided, mainly calibration) and Gap #11 (window class drop, calibration and ranking). |
| What was Gap #9's crude cell? | **A proxy.** It picked up Gap #10's comparable horses (calibration) plus a slice of Gap #11's class-drop horses (ranking). Its +0.26pp ranking gain is mostly Gap #11. |

**Shipping decision input (a recommendation, not a decision):**

| option | held-out top-pick ITM | assessment |
|---|---|---|
| Gap #9 crude cell | +0.26pp (p 0.016) | **Do not ship.** A proxy for two other effects, and threshold-fragile. |
| Gap #10 cause-sharpened cell | +0.08pp (p 0.26) | **Do not ship as a flat bonus.** The mechanism is two-sided; worth it only inside a slope-shaped feature. |
| Gap #11 BELOW-window, all horses | **+0.42pp (p 0.001)** | Strongest single rule, general, robust in every variant. |
| **Gap #11 + Gap #10 two-part** | **+0.48pp (p 0.0004)** | Best measured. Every year positive (+0.29 to +0.61pp). |

**The recommended next build is a new cause-informed feature:**
* **Multi-race class context:** today's class relative to the horse's recent
  window of 3-5 starts. Signed, so it covers the over-rated ABOVE side as well
  as the BELOW side, and it must carry class across race-type bands.
* **Optionally, Gap #10's two-sided comparability term:** form slope x
  consistency x class match. Both are horse-level and vary within a race, so
  both can reorder.

Requirements for that build:
* Train it **alongside a corpus-matched control.**
* Judge it on **held-out folds** with paired McNemar on top-pick ITM, **plus**
  log-loss/Brier on the BELOW and ABOVE subgroups, **plus** the raw
  direction-residual table above, which should flatten.
* **Check Gap #8's residual** in the same run.

**Unifying hypothesis, untested:** Gaps #8, #10 and #11 each trace to the same
structural blind spot. DPv1's form features are **class-agnostic averages**,
and its class feature looks **one race back**. A single class-contextualised
form representation might address all three. Record it as a direction, not a
finding.

No features were built, no model was retrained, the reranker was not touched,
and nothing outside the diagnostic scripts (session scratchpad: `g11_lib.py`,
`g11_part1.py` to `g11_part5.py`) was modified.

### Gap #11 build — Path A (base-model feature), 2026-09-12

> **RESULT: the class-context feature improves the base model on every
> measure asked for, against a corpus- and feature-matched control.**
> * **Top-pick ITM +0.43pp:** 535 races gained vs 467 lost, exact McNemar
>   **p = 0.034**, positive in all 4 years.
> * **Log-loss improves:** z -7.6 overall, and in every class-direction
>   subgroup.
> * **The class-direction residual spread collapses** from 3.56pp to -0.48pp.
> * **Gap #10's two-sided slope flattens** from -0.0189 to -0.0009.
>
> **Two new problems, and a caveat:**
> * **A new miscalibration.** Horses whose last race was a class rise but who
>   still sit below their recent average class are now **over-rated -4.86pp
>   (z -6.2, n 3,145)**, where the control had -1.97pp.
> * **Gap #8 is mostly not fixed.** Bucket C goes from +3.60 to +3.18pp.
> * **Not a pre-registered test.** The feature was designed from Gaps #9-#11,
>   which analysed out-of-fold outcomes over these same years. The fold
>   comparison is out-of-sample for the *model*, not for the *design*.
>   Confirmation needs data after 2026-09-12.
>
> **Not promoted.** `dpv1.pkl` is unchanged (sha256 verified).

**What was built**
* `new_features/class_context_features.py`, registered in
  `feature_builder_dpv1.DPV1_MODULES`.
* `class_direction` registered in `prepare_training_dpv1.DPV1_CATEGORICAL_FEATURES`.
  Without that entry an object-dtype column is silently dropped by the
  Preprocessor.
* Config `dpv1.3.0` -> **`dpv1.4.0`** (121 active features).

Eight columns:

| column | definition |
|---|---|
| `avg_class_recent` | mean `class_score` over the last 5 prior finished starts (fallback 3) |
| `class_drop_signed` | today minus the window mean (+ = rising) |
| `class_direction` | DROPPING < -0.5 / SAME / RISING > +0.5 / NO_HISTORY |
| `class_context_missing` | explicit flag; values imputed with today's race class |
| `low_finish_variance` | window finish SD <= 1.5 |
| `lowvar_x_dropping`, `lowvar_x_rising` | spec interaction; SAME is the reference |
| `lowvar_same_x_mean_finish` | Gap #10's two-sided slope term |

`lowvar_same_x_mean_finish` goes beyond the brief's literal flag x flag
interaction. Gap #10 found a slope, which a level shift cannot express.

**Verification before training**
* **Exact reproduction of the Gap #11 diagnostic** on its 75,940 rows: max
  |signed - dir| = 0; BELOW 31,027 / LEVEL 23,791 / ABOVE 21,122 identical.
  The low-variance flag and mean finish also match exactly.
* **Imputation:** 39.6% of entries flagged missing (career_starts < 3: 39.5%);
  every missing row has signed = 0.
* **Values vary within races:** 87.8% of races.
* **Range:** signed runs -52 to +65. The 412 rows beyond |40| are cross-band
  moves such as stakes to maiden-claiming, not outliers.

**Control design**
* **Trained through Piece 4** (`retrain_pipeline.py --execute --skip-load`) on
  the identical corpus: 152,865 rows, 20,525 races, no charts pending.
* **Control** `dpv1_20260912_classctx_control.pkl` (`dpv1.3.2-4track-ctrl`):
  the pre-change config, which includes the 13 Gap #6 features
  (108 fundamental cols).
* **Candidate** `dpv1_20260912_classctx_candidate.pkl`
  (`dpv1.4.0-4track-classctx`): the same, plus the 8 columns.
* **Both artifacts carry protected suffixes**, so Piece 4 housekeeping cannot
  prune them.
* **Both runs pinned `PYTHONHASHSEED=0`**, because of the determinism bug
  below. After the runs, **all 120 pre-existing feature columns were
  byte-identical** between the control's and candidate's training tables. The
  only difference between the two models is the eight new columns.

**FOUND DURING THE BUILD — pre-existing bug, FIXED the same day in `d317f76`:
`running_style_last_3` was nondeterministic.**
* **Cause.** `pace_bias_features._dominant_style_last_3` breaks ties by
  iterating `set(vals)`. Python randomises string hash order per process, so a
  horse whose last three starts show three different styles gets a random
  "dominant" style on **every rebuild**. The comment says ties break toward the
  most recent start; the code does not.
* **Evidence.** Two consecutive rebuilds on 2026-09-12 disagreed on **23,799 of
  222,362 rows (10.7%)**. A probe reproduced it under different seeds and gave
  stable output with the seed pinned.
* **Consequences.**
  * Every model has been trained on one random draw of this column, while live
    picks read whatever the latest rebuild produced.
  * Any before/after model comparison that did not pin the seed carries this
    noise, including the Gap #6 comparisons.
* **Fixed in `d317f76`** (2026-09-12, after this build). Ties now break toward
  the most recent start, which is what the docstring already claimed. Output is
  identical under hash seeds 1, 7 and 12345, and the feature table was rebuilt
  so live picks read deterministic values. `running_style_last_3` was the only
  column that changed: 33,043 rows (14.9%), the full tie population. No model
  was retrained for it, so **the control and candidate above were trained on
  the pre-fix `PYTHONHASHSEED=0` draw and are not comparable to anything built
  on the current table.** Step 3 therefore retrained its own control rather
  than reusing these two artifacts.

**Results (fold predictions, 119,535 rows, 15,971 races, rank by `p_fund`)**

| measure | control | candidate | delta |
|---|---|---|---|
| top-pick ITM | 64.310% | **64.736%** | **+0.426pp**, 535 vs 467 discordant, **p 0.034** |
| top-pick win | 28.646% | 28.940% | +0.29pp, 426 vs 379, p 0.10 |
| top pick changed | — | — | 1,783 races (11.2%) |
| log-loss, all | 0.61536 | **0.61436** | -0.00100 (z -7.61) |

On the 15,561 races shared with the live model's own 8/22 folds: live 2.0
64.090%, control 64.212%, candidate **64.617%**.

**Per year, top-pick ITM delta:** 2023 +0.24pp (p 0.56), **2024 +0.82pp
(p 0.035)**, 2025 +0.27pp (p 0.49), 2026 +0.33pp (p 0.54).

**Log-loss by class direction** (negative = better; residual = y - p_fund):

| subgroup | n | log-loss delta | z | residual control -> candidate |
|---|---|---|---|---|
| DROPPING (feature, +/-0.5) | 36,389 | -0.00101 | -4.27 | +1.45 -> -0.55pp |
| SAME | 17,057 | -0.00200 | -4.87 | -1.89 -> -0.36pp |
| RISING | 24,478 | -0.00202 | -7.18 | -2.17 -> -0.25pp |
| NO_HISTORY | 41,588 | +0.00004 | +0.26 | -0.22 -> -0.22pp (untouched, as expected) |
| Gap #11 BELOW (< -1) | 31,705 | -0.00107 | -4.01 | +1.48 -> -0.62pp |
| Gap #11 ABOVE (> +1) | 21,818 | -0.00195 | -6.42 | -2.08 -> -0.14pp |

**Class-direction residual table** (raw y - p_fund, horses with 3+ prior
finished starts):

| stratum | BELOW | LEVEL | ABOVE | ABOVE-to-BELOW spread |
|---|---|---|---|---|
| all, control | +1.48 (z 7.1) | -1.39 | -2.08 (z -8.3) | 3.56pp |
| all, **candidate** | -0.62 (z -3.0) | -0.39 | -0.14 | **-0.48pp** |
| last-race class SAME, control | +2.27 (z 6.1) | -1.24 | -1.81 | 4.07pp |
| last-race class SAME, **candidate** | -0.21 | -0.13 | +0.51 | **-0.72pp** |
| last-race class DROP, control | +1.52 | +0.87 | -2.51 | 4.03pp |
| last-race class DROP, **candidate** | -0.10 | +1.01 | +0.45 | -0.55pp |
| last-race class RISE, control | -1.97 | -5.12 | -2.18 | 0.22pp |
| last-race class RISE, **candidate** | **-4.86 (z -6.2)** | -3.90 | -0.67 | **-4.19pp** |

* **The gap is closed, slightly over-corrected.** BELOW overall went from
  +1.48 to -0.62pp.
* **The stratum the old feature could not see is fixed completely.**
* **New error in the last-race RISE x window BELOW cell.** These horses fell
  well below their average, then rose partway back. A main-effect feature
  credits the window drop without knowing the last move was up, so they are
  now over-rated -4.86pp.
  **TESTED IN STEP 3 (below), and the interaction hypothesis was WRONG.** The
  cause is not a missing interaction with last-race direction — it is a
  **representation failure** in the model's *existing* class features, which
  Path A did not create and could not have fixed. `class_change_from_last`
  discards every 1-2 point move into its `SAME` category (all 38,707 of them),
  and `class_score_change_from_last` is standardised against a tail where 16%
  of rows exceed 20 points, so a small move reaches the model at about
  0.1 sigma. The model had **no usable representation of a 1-2 point class
  move at all**, and the residual across that band ran +3.8pp to -5.6pp **in
  the control as well as the candidate**. What Path A did was credit those
  horses a second time, turning a pre-existing blind spot into a visible cell.
  See the **Representation Principle** at the top of this file — this is its
  worked example — and Step 3 for the fix, which measured the interaction
  terms at coefficient ranks 193-220 of 250 against rank 10 for the
  representation fix — though one of the two turned out to be load-bearing for
  the target cell despite that rank; see Step 3's trim experiment.

**Gap #10 two-sided slope** (consistent, same-class horses, n 5,564): residual
slope on mean finish **-0.0189/pos (z -5.29) -> -0.0009 (z -0.25)**. Flattened.

**Gap #8 recheck** (claiming/OC droppers, `classify_v2` buckets, net vs
p_fund-matched claiming/OC pool):

| cut | control | candidate |
|---|---|---|
| bucket A | +2.69pp (z 3.9) | +2.20pp (z 3.2) |
| bucket B | +0.30pp | -0.17pp |
| **bucket C** | **+3.60pp (z 4.9)** | **+3.18pp (z 4.3)** |
| droppers, no ITM last 3 | +2.67pp (z 4.3) | +2.13pp (z 3.4) |
| droppers, has recent ITM | +1.36pp (z 3.5) | +0.87pp (z 2.3) |

**Gap #8 is reduced by about 0.4-0.5pp but not fixed.** Its poor-form x drop
interaction needs its own term.

**Coefficients** (standardised, of 239 model columns):
`low_finish_variance` +0.163 (rank 18), `lowvar_x_dropping` -0.105 (30),
`class_direction__DROPPING` +0.095 (33), `class_drop_signed` -0.092 (36),
`lowvar_x_rising` -0.088 (39), `lowvar_same_x_mean_finish` -0.076 (50). For
scale: the old one-race `class_score_change_from_last` is -0.021 (rank 136),
and `field_size` -0.342 (rank 4). The three `__missing` flags come from the 28
rows with NULL class (coefficients about 0.003).

**Live safety**
* `card_picks.py` with `dpv1.pkl` and `pp-reranker-1.0` runs all 9 races of GP
  2026-09-04 from the rebuilt table; models read only their own `fund_cols`.
* sha256 of `dpv1.pkl`, `dpv1_pp_reranker.pkl` and `dpv1_3track.pkl` are
  unchanged.

**Carry into Session 2 (Path B) and the promotion review**
* **The reranker is trained on live 2.0's logit.** If the Path A candidate were
  promoted, `pp-reranker-1.0` would sit on a different base, so it needs
  re-validating on that base.
* **Picks would change a lot.** The candidate changes the top pick in 11.2% of
  races, so the live baseline window (Piece 3, by `model_version`) would
  restart.
* **Open follow-ups:**
  * the last-race RISE x window BELOW over-rating — **taken up as Step 3 below**;
  * ~~the `running_style_last_3` determinism bug~~ — fixed in `d317f76`;
  * Gap #8's residual.

### Gap #11 build — Step 3 (last-race deadband), 2026-09-13

> **RESULT: the -4.86pp step-up-then-return bucket is resolved, and the base
> model improves again on top of Path A.** Against a corpus- and
> feature-matched Path A control:
> * **Target bucket -4.84pp -> -1.13pp (z -1.46)**, no longer distinguishable
>   from zero.
> * **Top-pick ITM +0.30pp** over Path A (264 vs 216, McNemar **p = 0.032**);
>   **+0.73pp over the no-class-context base** (608 vs 492, **p = 0.0005**).
> * **Log-loss improves** z -6.3 vs Path A, z -9.8 vs base, in every
>   class-direction subgroup.
>
> **But the cause was not the hypothesised interaction.** It was a **deadband**.
> And two new problems appeared. See "What this did not fix", below.
>
> **Final candidate: `dpv1_20260913_step3_up.pkl` (`dpv1.5.2-4track-lastdir-up`),
> 3 of the 4 built columns.** The fourth was trimmed after a measured
> experiment; see "Coefficients, and the trim experiment", below.
>
> **Not promoted.** `dpv1.pkl`, `dpv1_pp_reranker.pkl` and `dpv1_3track.pkl`
> are byte-identical to HEAD.

**The diagnosis: a blind spot exactly one to two ladder points wide**

Path A's -4.86pp cell was framed as "a main-effect feature credits the window
drop without knowing the last move was up". That framing is right about the
symptom and wrong about the cause. The cause is that **the model cannot see a
1-2 point class move at all**:

* `class_change_from_last` is categorical with
  `class_change_threshold = 3.0`, so every move of 1 or 2 points is labelled
  `SAME`. Verified on the built table: **all 38,707 rows with |move| in {1,2}
  carry the `SAME` label**.
* `class_score_change_from_last` is a raw signed difference on a ladder where
  **16% of rows move more than 20 points** (tier = 10). The Preprocessor
  standardises without winsorising, so after scaling a 1-2 point move is about
  0.1 sigma. Its fitted coefficient was rank 136 of 239 — the model had
  effectively discarded it.

Residual (y - p_fund) by integer last-race move, Path A fold predictions:

| move | -2 | -1 | 0 | +1 | +2 |
|---|---|---|---|---|---|
| Path A candidate | +2.88 | +1.17 | -0.03 | -4.69 | -5.27 |
| Path A control | +3.82 | +1.97 | -0.20 | -5.14 | -5.57 |

A clean monotone gradient the model treats as one flat category, asymmetric —
small rises hurt about twice as much as small drops help. **It is present in
the control, so Path A did not create it.** What Path A did was credit these
horses twice: `class_drop_signed` resolves fractional class, so a horse that
dropped hard last out and steps back up 1-2 points today still reads BELOW its
window average and is credited for relief it is not getting.

Robustness of the gradient: holds in **all 4 years**, **all 4 tracks**, and
every race type with meaningful n (claiming -6.42, maiden-claiming -6.60,
allowance -4.30, MSW -2.97; stakes ~0). It **also holds where the multi-race
window is missing** (-3.63, z -3.4), which is why the direction terms are
deliberately *not* gated on window context.

**Spec selection (done before training, on the Path A fold predictions)**

Twelve specifications were fitted as corrections on top of the Path A logit as
an offset, and ranked by **leave-one-year-out** gain — fit on three years,
scored on the held-out year:

| spec | LOYO log-loss gain (e-3) |
|---|---|
| **dirs + s x dir slopes + clipped move (chosen)** | **+0.553**, positive all 4 years |
| dirs + hinge magnitudes (+ variants) | +0.48 to +0.52 |
| dirs + clip(move, +/-5) | +0.452 |
| dirs + clip(move, +/-3) | +0.377 |
| Doug's option (b), `return_to_normal` flag | +0.242 |
| clipped move alone, no direction flags | **-0.028** (useless alone) |

Doug's option (c), a signed weight on recent-history depth, was **rejected as
collinear by construction**: `last_race_vs_window` = `class_drop_signed` minus
`class_score_change_from_last` exactly, so as a linear main effect it adds
nothing to a model that already has both. It can only contribute in a
non-linear form.

**What was built** — 4 columns built and measured, **3 shipped**. Config
`dpv1.4.0` -> `dpv1.5.0` (125 active) -> `dpv1.5.1` (123, both interactions
trimmed) -> **`dpv1.5.2`** (**124 active**, final):

| column | definition | final |
|---|---|---|
| `last_class_direction_fine` | UP / SAME / DOWN / NO_LAST at +/-0.5, not 3.0 | **kept** |
| `last_class_move_clipped` | last-race signed move clipped to +/-10, so small moves survive standardisation | **kept** |
| `class_drop_signed_x_last_up` | clip(`class_drop_signed`, +/-10) where the last race was a rise, else 0 | **kept** — carries the target cell |
| `class_drop_signed_x_last_down` | the same for a drop | **trimmed** — no cell, no cost |

`last_class_direction_fine` is registered in
`prepare_training_dpv1.DPV1_CATEGORICAL_FEATURES`; without it the object column
is silently dropped.

**Verification before training**
* **0 band violations** across all four labels; `NO_LAST` is exactly the 38,525
  rows with no prior in-corpus start.
* `last_class_move_clipped` matches `clip(move, -10, 10)` with 0-fill on all
  222,334 non-null rows.
* Interactions are **exactly zero off-regime**; within UP the value equals
  `clip(class_drop_signed, +/-10)`.
* **Determinism confirmed end to end:** the trimmed config was accidentally
  trained twice, and the two runs produced **bit-identical** fold predictions
  (max abs difference 0.0) — an unplanned but real check on the seed pinning.
* **Varies within a race:** 88.7% (move) and 94.5% (direction) of races.

**Three models, not two.** The `a8325cf` Path A pickles were trained on the
pre-fix `running_style_last_3` draw and are no longer comparable to anything
built on the current table, so Step 3 retrained the whole ladder on the fixed
table: base (`dpv1.3.3-4track-ctrl-step3`, 113 active), Path A
(`dpv1.4.1-4track-classctx-step3`, 121), Step 3
(`dpv1.5.0-4track-lastdir`, 125), and after the trim experiment the final
**`dpv1.5.2-4track-lastdir-up`** (124). All seed-pinned `PYTHONHASHSEED=0`,
all through Piece 4 (`--execute --skip-load`), identical corpus (152,865 rows,
20,525 races). **All 120 pre-existing feature columns verified byte-identical**
between the base-config and Step 3-config builds — content hash per column,
no column present in one and not the other.

**Results (fold predictions, 119,535 rows, 15,971 races, rank by `p_fund`)**

| comparison | top-pick ITM | delta | discordant | McNemar p |
|---|---|---|---|---|
| Path A vs base | 64.335 -> 64.761% | +0.426pp | 524 vs 456 | 0.032 |
| **Step 3 vs Path A** | 64.761 -> 65.062% | **+0.301pp** | 264 vs 216 | **0.032** |
| **Step 3 vs base** | 64.335 -> 65.062% | **+0.726pp** | 608 vs 492 | **0.0005** |

Path A rebuilt on the fixed table reproduced its original +0.426pp / p 0.034
almost exactly, so the `running_style` fix did not disturb that conclusion.

**Step 3 vs base, per year:** 2023 +0.27pp (p 0.52), **2024 +0.89pp (p 0.030)**,
2025 +0.71pp (p 0.078), **2026 +1.26pp (p 0.020)**. Win rate +0.57pp
(508 vs 417, p 0.0031). On the 15,561 races shared with the live model's own
8/22 folds: live 2.0 64.090%, base 64.231%, Path A 64.649%, **Step 3 64.957%**.

**Log-loss** (negative = better): vs base **-0.00156 (z -9.82)**; vs Path A
-0.00055 (z -6.32). Better in all four class-direction subgroups against both.

**The target bucket, and the deadband it came from**

| cell | n | Path A control | Step 3 candidate |
|---|---|---|---|
| **last-race RISE x window BELOW (the target)** | 3,145 | **-4.84 (z -6.17)** | **-1.13 (z -1.46)** |
| last-race RISE x window LEVEL | 2,599 | -3.85 (z -4.62) | -0.76 (z -0.92) |
| last-race RISE x window ABOVE | 11,813 | -0.67 | -0.42 |

Residual by integer last-race move, window present:

| move | -2 | -1 | 0 | +1 | +2 |
|---|---|---|---|---|---|
| control | +2.91 | +1.21 | +0.01 | -4.61 | -5.20 |
| **candidate** | **+0.62** | **-1.31** | **-0.05** | **-0.81** | **-1.84** |

By fine direction overall: UP -1.69 (z -6.90) -> **-0.42**; DOWN +0.69
(z +2.94) -> -0.37.

**Coefficients, and the trim experiment that corrected their reading**

In the 4-column build: `last_class_direction_fine__UP` **-0.2248 (rank 10 of
250)**, `__DOWN` +0.1781 (rank 16), `last_class_move_clipped` +0.0365 (rank
101), while `class_drop_signed_x_last_up` sat at rank 197 and
`class_drop_signed_x_last_down` at rank 220. The first reading was that the
fix is the deadband level shift and **both** interactions were unearned.

**That reading was half wrong, and the trim proved it.** Three builds:

| build | cols | top-pick ITM vs base | target cell |
|---|---|---|---|
| 4-column (`dpv1.5.0`) | dirs + move + both interactions | +0.726pp (p 0.0005) | **-1.13pp (z -1.46)** |
| trimmed (`dpv1.5.1`) | dirs + move only | +0.720pp (p 0.0006) | **-1.84pp (z -2.36)** |
| **final (`dpv1.5.2`)** | **dirs + move + `_x_last_up`** | **+0.726pp (p 0.0005)** | **-1.13pp (z -1.46)** |

Dropping both interactions left the **headline untouched** (+0.720 vs +0.726pp)
but **gave back 0.7pp on the target cell**, pushing it back over significance.
Restoring `_x_last_up` alone recovered the target cell exactly, at the same
headline, with `_down` gone for good.

**The lesson, now recorded as a corollary to the Representation Principle:**
coefficient rank measures a term's *average* contribution, and is not evidence
it is idle in the cell it was built for. `_x_last_up` ranks 193 of 248 in the
final build and is still load-bearing for its 3,145-row cell, because that is
exactly where `class_drop_signed` is large and negative. `_down` had no such
cell, and dropping it cost nothing on every measure.

For scale in the final build, `class_score_change_from_last` is -0.0296
(rank 115) and `field_size` -0.3444 (rank 4).

**What this did not fix, and what it broke**

* **Over-correction on the mirror cell.** Small last-race DROP x window far
  below (`move -3..-1` x `s -3..-1`, n 2,358) goes **+0.00pp -> -2.10pp
  (z -2.28)** in the final build (-2.05 in the 4-column, -2.11 trimmed — the
  interaction columns do not touch it). The DOWN-side level term over-fires. This is the same shape of
  error Step 3 was created to fix, with the sign flipped.
* **Gap #8 moved the wrong way.** Every dropper cut is now *below* control:
  bucket A +2.16 -> +0.96, **bucket C +3.20 -> +2.08**, droppers with no ITM in
  last 3 +2.15 -> +1.05, and **bucket B -0.20 -> -1.21 (z -2.65)**, newly
  over-rated. Gap #8's under-rating is being absorbed by a class term that is
  not Gap #8's poor-form x drop interaction, and bucket B overshoots as a
  result. Gap #8 still needs its own term; it is now partly masked.
* **Gap #10's slope was already flat** in the Path A control (-0.0014, z -0.39)
  and stays flat (-0.0009). Step 3 neither helps nor hurts it.
* Persistent, untouched by Step 3: `move <=-10 x s>3` -4.64pp (n 309) and
  `move 3..9 x s>3` -3.29pp (n 1,661) — large moves in one direction with the
  window in the other. Both were already there in the control.

**Still not a pre-registered test.** The deadband was found by inspecting
residuals on the same fold predictions the comparison is scored on. Spec
selection used LOYO, which is honest about *year* but not about *design* — the
design saw all four years. **Confirmation needs races after 2026-09-13.** The
promotion gate is unchanged: a pre-registered live evaluation over 100-200
races before any promotion.

**Live safety**
* `card_picks.py` runs all 9 races of GP 2026-09-04 under `dpv1.2.0-4track`
  with `pp-reranker-1.0` from the rebuilt table.
* `dpv1.pkl`, `dpv1_pp_reranker.pkl`, `dpv1_3track.pkl` byte-identical to HEAD.
* DB backed up as `scripts/racing_full.db.pre-step3.bak` before the rebuild.
* Artifacts on disk (all protected from `prune_models` by their non-numeric
  suffixes): `dpv1_20260913_step3_base.pkl`, `_patha.pkl`, `_cand.pkl`
  (4-column), `_trim.pkl` (both interactions removed), `_up.pkl` (**final**),
  each with a matching `dpv1_fold_predictions_20260913_step3_*.csv` left
  untracked on disk.

**Carry into Step 4**
* ~~Decide the two unearned interaction columns~~ — resolved 2026-09-13:
  `_x_last_down` trimmed, `_x_last_up` kept. See the trim experiment above.
* The mirror-cell over-correction and bucket B are the next two errors in line.
* Gap #8's interaction is now **partly masked** by the class terms — measure it
  against the Step 3 control, never against the old live-2.0 folds.
* Promotion still restarts the live baseline window and needs the reranker
  re-validated on the new base.

### Gap #11 build — Path B (reranker architecture), Step 4 Track 1, 2026-09-13

> **RESULT: the class-context signal is fully captureable in the reranker
> architecture, and the two routes are the SAME signal — not complements.**
>
> On the identical 15,561 races with identical entry sets, against the live
> `dpv1.2.0-4track` base:
>
> | | top-pick ITM | vs base | McNemar p |
> |---|---|---|---|
> | live `dpv1.2.0-4track` | 64.090% | — | — |
> | **Path B reranker** | **64.977%** | **+0.887pp** | **<0.0001** |
> | Path A `dpv1.5.2` | 64.944% | +0.855pp | 0.0001 |
> | **Path B vs Path A** | — | **+0.032pp** | **0.865** |
>
> **Indistinguishable.** 278 races where Path B hits and Path A misses against
> 273 the other way.
>
> **Stacking them adds nothing.** A class-context reranker fitted over the
> Path A base finds nothing left to correct: **-0.039pp (127 vs 133, p 0.757)**
> and log-loss very slightly *worse* (+0.00010, z +2.09). **So "ship both"
> would double-count a single correction. This is an either/or.**
>
> **Not promoted, nothing shipped.** `dpv1.pkl`, `dpv1_pp_reranker.pkl` and
> `dpv1_3track.pkl` are byte-identical to HEAD.
>
> **EVALUATION-BASELINE NOTE (2026-09-18).** Every Path B number in this
> section was measured against **`dpv1.2.0` with 95 features**. Against
> **`dpv1.5.2` with 124**, which includes the Step 3 class features,
> `classctx-reranker-0.1` is null (all p > 0.79; see *the trailing-window
> contamination fix*, "Downstream: both rerankers"). The Step 3 features appear
> to have absorbed the signal. That is consistent with the stacking result
> directly above. Read +0.887pp as "worth this much *over a base without
> class-context features*", not as a property of the artifact.

**What was built**

`dpv1_classctx_reranker_train.py`, deliberately mirroring
`dpv1_pp_reranker_train.py` — same `PPReranker`-shaped dataclass, the same
`fit_offset_logistic` L-BFGS offset fit (lifted with its warning that adding
an offset at prediction time is not an offset model), the same GroupKFold-by-race
cross-validation, the same `__main__` unpickling shim. Artifact
`dpv1_classctx_reranker.pkl`, version `classctx-reranker-0.1`, **offset mode**
to match `pp-reranker-1.0`.

Feature block: the 11 shipped Step 3 columns (config `dpv1.5.2`), one-hot on
the two categoricals with `SAME` as the dropped reference level, median
imputation stored on the artifact so a live card cannot silently use a
different fill.

**One structural difference from the PP reranker, stated because it changes
how to read the result.** The PP reranker exists because PP data joins to only
0.86% of the corpus; it adjusts a small, well-defined subpopulation. Class
context is present for almost every row, so this is a correction applied to the
whole field — much closer to "refit the model" than the PP case, and a weaker
device than Path A only in that the base's 95 coefficients stay frozen. The
finding is that freezing them costs nothing.

**Method**

* Base contribution is the base model's **out-of-sample** fold prediction
  (`dpv1_fold_predictions.csv`, written with `dpv1.pkl` on 2026-08-22),
  never a refit on rows it trained on.
* Reranker cross-validated by **race group** (5-fold) *and* **leave-one-year-out**.
  LOYO is reported because GroupKFold shuffles races across time and LOYO does
  not; it is the discipline Step 3 was held to. **The two agree closely**, so
  nothing here rests on the weaker scheme.
* Head-to-head restricted to races whose **full entry set** appears in both
  corpora, so the top-pick comparison is like for like.

| CV scheme | mode | top-pick ITM | delta | McNemar p | log-loss delta (z) |
|---|---|---|---|---|---|
| by race | offset | 64.912% | +0.823pp | 0.0001 | -0.00138 (-9.13) |
| by race | free | 64.970% | +0.880pp | <0.0001 | -0.00146 (-9.38) |
| by year | offset | 64.919% | +0.829pp | 0.0001 | -0.00137 (-9.09) |
| **by year** | **free** | **64.977%** | **+0.887pp** | **<0.0001** | **-0.00140 (-9.03)** |

**The free base coefficient is +0.9593** — near unit weight. That is the
reassuring answer to the question the PP reranker's docstring raises: a
whole-field reranker *could* have degenerated into recalibrating every horse,
and a coefficient materially below 1 would have said so. It did not; `offset`
(which forces exactly 1.0) gives nearly identical coefficients and gives up
only 0.06pp, which is why the shipped artifact is `offset`.

**Per year, vs base** (both routes positive in all four years):

| year | races | Path B | Path A |
|---|---|---|---|
| 2023 | 4,498 | +0.38pp (p 0.34) | +0.33pp (p 0.43) |
| 2024 | 4,392 | **+1.41pp (p 0.001)** | **+1.25pp (p 0.002)** |
| 2025 | 4,389 | +0.62pp (p 0.13) | +0.84pp (p 0.039) |
| 2026 | 2,282 | **+1.40pp (p 0.020)** | +1.14pp (p 0.064) |

**Class-direction residuals flatten the same way** (base -> Path B):
BELOW +1.60 -> **-0.03**, LEVEL -1.36 -> **+0.04**, ABOVE -2.01 -> **-0.03**.

**The deadband gradient closes the same way** (base -> Path B): move -2
+3.67 -> +1.19, -1 +2.30 -> -0.57, 0 -0.37 -> -0.01, **+1 -4.93 -> -0.27**,
**+2 -4.75 -> -0.81**.

**Gap #8 recheck** (claiming/OC droppers, `classify_v2`, net of a
p-matched pool):

| cut | n | base | Path B | Path A |
|---|---|---|---|---|
| bucket A | 4,333 | +2.73 (z 3.9) | +0.98 (z 1.4) | +1.02 (z 1.5) |
| bucket B | 9,041 | +0.29 | **-1.35 (z -3.0)** | **-1.19 (z -2.6)** |
| bucket C | 3,775 | +3.61 (z 4.9) | +1.61 (z 2.2) | +2.11 (z 2.8) |
| droppers, no ITM last 3 | 5,182 | +2.68 (z 4.3) | +0.59 | +1.07 |
| droppers, has recent ITM | 11,967 | +1.37 (z 3.5) | -0.42 | -0.36 |

Path B absorbs slightly more of Gap #8's under-rating than Path A (C +1.61 vs
+2.11) and **overshoots bucket B slightly harder** (-1.35 vs -1.19). **Both
routes carry the same bucket-B defect**, which is further evidence they are one
signal. Gap #8 still needs its own poor-form x drop term either way, and must
be measured against whichever route is chosen, never against the old live-2.0
folds.

**Miscalibration scan.** Broadly the same cells as Path A, with the same
mirror-cell residue (`L -3..-1 x s -3..-1`: base +1.33, Path B -1.71, Path A
-2.17 — Path B slightly gentler). One cell where Path B is worse than base and
worse than Path A: `L>=10 x s>3`, base +0.06 -> **Path B +1.06 (z +2.24)**,
Path A +0.63 (n 7,020).

**What this means for the ship decision**

* **The signal is architecture-independent.** It is an additive correction that
  does not need the base model's other 95 coefficients refitted jointly. That
  was the open question Path B was built to answer.
* **They are substitutes, not complements** — the stacking test settles it.
* **Operationally the two routes are very different**, and that, not the point
  estimate, is the real basis for choosing:

| | Path A (`dpv1.5.2`) | Path B (`classctx-reranker-0.1`) |
|---|---|---|
| touches `dpv1.pkl` | **yes, base swap** | no |
| live baseline window | **restarts** (Piece 3 filters by `model_version`) | preserved |
| `pp-reranker-1.0` | **needs re-validating on a new base** | unaffected base, but two rerankers now compose over one logit — untested |
| reversibility | redeploy the old pickle | drop one artifact |
| where the signal lives | 124-feature config, one model | base + a 15-coefficient correction |

* **The unexamined risk in Path B is reranker composition.** `pp-reranker-1.0`
  and this one would both adjust the same base logit, on overlapping rows.
  Nothing here tested how they compose. Path A has the mirror-image problem
  (the PP reranker would sit on a base it was not fitted against). **Either
  route requires a reranker-interaction test before shipping; neither has one.**

**Still not pre-registered.** Path B uses the same feature block designed on
these same years in Steps 1-3. Its fold structure is honest for the *reranker*,
but the *design* saw all four years. Confirmation needs races after
2026-09-13 — the same gate as Path A, which is what Track 2 exists to collect.

### Reranker composition test — Step 4 Session 1, 2026-09-13

> **VERDICT: no interference. The two rerankers do orthogonal work and their
> effects are additive. But this test cannot settle a ranking question — 220
> races is far too few — and it should not be used to justify shipping.**

**Configurations**, shipped artifacts unmodified, replicating the live
application path (`card_picks.rerank_probabilities`): the PP reranker fires
only on horses with a PP row; the class-context reranker fires on the whole
field.

| config | definition | top-pick ITM (220 races) |
|---|---|---|
| **X** | base `dpv1.pkl` alone | 66.364% |
| **Y** | base + `pp-reranker-1.0` (shipped state) | 68.182% |
| **Z** | base + `pp-reranker-1.0` + `classctx-reranker-0.1` | 69.545% |
| **W** | base + `classctx-reranker-0.1` only | **70.455%** |

| comparison | delta | discordant | McNemar p |
|---|---|---|---|
| Y vs X (pp alone) | +1.818pp | 10 vs 6 | 0.45 |
| Z vs X (both) | +3.182pp | 14 vs 7 | 0.19 |
| **Z vs Y (adding classctx)** | **+1.364pp** | 10 vs 7 | **0.63** |
| W vs X (classctx alone) | +4.091pp | 12 vs 3 | **0.035** |
| Z vs W (adding pp) | -0.909pp | 8 vs 10 | 0.81 |

**The evidence for clean composition is the log-loss decomposition, not the
ranking table.** Adding the two corrections in either order gives the same
total, to five decimals:

| path | step | cumulative |
|---|---|---|
| X -> Y (pp) | -0.00521 (z -2.49) | |
| Y -> Z (classctx) | -0.00141 (z -0.93) | **-0.00662** |
| X -> W (classctx) | -0.00168 (z -1.12) | |
| W -> Z (pp) | -0.00493 (z -2.37) | **-0.00661** |

There is no interaction term. Corroborating it directly: the per-horse logit
adjustments the two rerankers make are **uncorrelated — r = +0.059**, and they
agree in sign on 49.1% of rows, which is chance. They are adjusting different
things about the same horses.

**They contribute on different axes.** The PP reranker carries the calibration
gain (z -2.49 as the first step, z -2.37 as the second); the class-context
reranker carries the ranking gain (the only nominally significant ranking
result in the table is W vs X). That is consistent with what each was built
for, and it is why Z beats Y on ranking while W beats Z.

**Why this test cannot decide the ship question**

* **220 races.** Every comparison rests on 13-21 discordant races. Z vs Y's
  +1.364pp meets the pre-stated +0.5pp bar on the point estimate and is
  meaningless at p = 0.63. One nominal significance out of five comparisons is
  what chance produces.
* **Config Y is in-sample.** `pp-reranker-1.0` was trained on exactly these
  rows, so Y is flattered and the Y-baseline is too high. The classctx
  reranker is effectively out-of-sample here (15 coefficients fitted on
  116,665 rows, of which these are 1.4%), so the asymmetry runs against
  classctx, not for it.
* **These are not disjoint subpopulations.** PP coverage inside these races is
  **99.9%** — 1,582 of 1,584 runners. So both rerankers act on essentially the
  whole field, and the composition question here is "two whole-field
  corrections", not "two corrections on different horses". On a live card with
  a PP file this is the realistic case.
* **`W > Z` is unresolved.** On these races, dropping the PP reranker ranks
  better than keeping it. It is not significant, it contradicts the log-loss
  reading, and 220 races cannot separate the two. It is a reason to carry
  config W into live testing, not a reason to act now.

**Flagged, out of scope, needs its own look: the PP reranker's applicable
population has shrunk.** *(**CORRECTED 2026-09-13 — this paragraph is wrong.
The population did not shrink; the comparison below is between a de-duplicated
count and a duplicate-inflated published figure. See the join-drop
investigation at the end of this file.** Left in place so the correction is
traceable.)* `pp_entries_raw` now joins to **1,969** corpus entries
across 29 cards, up from ingestion; but only **1,582** have an out-of-sample
base logit, against **1,910 rows / 259 races** when `pp-reranker-1.0` was
evaluated on 2026-09-01. 387 rows are simply after the base fold cutoff
(2026-08-21) and are expected. **That still leaves roughly 330 historical rows
that previously joined and now do not.** Candidate causes: the 2026-09-02
`parse_pp_files --incremental` change to card-grain replace, the GP 9/4
purge-and-reload, or the CT backlog loads altering `program_num` formatting.
Not diagnosed here. It does not affect this test's internal validity — every
config is scored on the same 1,582 rows — but it bears on how often
`pp-reranker-1.0` actually fires live, and should be checked before any
shipping decision that depends on it.

**Conclusion.** The composition risk raised in the Path B entry is **not
realised**: no interference, no degradation of the PP-covered subset
(residual +0.48 -> +0.27 -> +0.57pp across X/Y/Z), additive log-loss,
orthogonal adjustments. That removes the blocker. It does **not** establish
that Z is better than Y, or that Z is better than W. Those are ranking
questions at a sample size that cannot answer them, and the instrument for
them is Track 2's live parallel picks.

### PP join-drop investigation — Step 4 Session A, 2026-09-13

> **RESOLVED: there is no join drop, and nothing is broken. The applicable
> population is 1,582 unique entries / 220 races, and it is IDENTICAL before
> and after the period in question.** The apparent loss was my own measurement
> error: I compared a de-duplicated current count against a published figure
> that had been inflated by duplicate rows.
>
> **But the investigation turned up a real finding underneath it:
> `pp-reranker-1.0` was trained and evaluated on a dataset containing ~299
> duplicate rows (~16%), with 75 entries counted more than once and one entry
> appearing 6 times.** See "What this means for Gap #1", below.

**What was measured**

The `load_dataset` join (`pp_entries_raw` -> `entries` -> base fold
predictions) was replayed against every surviving database backup. The fold
file is fixed on disk (written with `dpv1.pkl`, 2026-08-22), so it is a
constant across all of them.

| backup | mtime (UTC) | pp rows | join rows | join rows in folds |
|---|---|---|---|---|
| `pre6b` | 08-22 01:20 | 4,217 | 1,881 | 1,881 |
| `pre6e` | 08-29 18:26 | 4,318 | 1,982 | 1,881 |
| `pre-backlog` | 08-29 18:41 | 4,318 | 1,966 | 1,881 |
| `pre0829` | 08-31 13:18 | 4,318 | 1,966 | 1,881 |
| `pre-retrain` | 08-31 19:10 | 4,318 | 1,966 | 1,881 |
| `pre-gap6` | 08-31 19:23 | 4,318 | 1,966 | 1,881 |
| `pre-ppingest` | 09-01 18:15 | 4,318 | 1,966 | **1,881** |
| `pre-gp0904` | 09-04 00:04 | 4,330 | 1,974 | **1,582** |
| `pre-classctx` .. current | 09-12 .. 09-13 | 4,330 | 1,969 | 1,582 |

The drop sits between 09-01 and 09-04 — and note `pp_entries_raw` **grew**
(4,318 -> 4,330) while the joined count did not fall. That is the shape of a
de-duplication, not a data loss.

**The cause, confirmed directly**

| database | rows | distinct `(track, race_date, race_num, program_num)` | duplicated keys | excess rows |
|---|---|---|---|---|
| `pre-ppingest` (09-01) | 4,318 | 3,978 | **85** | **340** |
| `pre-gp0904` (09-03) | 4,330 | 4,330 | 0 | 0 |
| current | 4,330 | 4,330 | 0 | 0 |

The pre-fix table held up to **6 copies** of the same horse in the same race
(GP 2026-05-09 race 1 had 6 copies of every program number). The
**2026-09-02 `parse_pp_files.py parse --incremental` change** — each parsed
card replaces only its own rows, instead of the table being dropped and
re-accumulated — is what removed them. It is the culprit only in the sense
that it is the **fix**; the duplicates predate it.

**Counting unique entries rather than join rows, the population is unchanged:**

| | join rows (with duplicates) | in folds | **unique entries** | **races** |
|---|---|---|---|---|
| before (09-01) | 1,966 | 1,881 | **1,582** | **220** |
| now | 1,969 | 1,582 | **1,582** | **220** |

Set difference of joined-and-in-folds entry ids between the two: **0 lost**.

**The three candidate causes, resolved**

* **`parse_pp_files --incremental` change — implicated, as the fix.** No action
  needed; the table is clean and the mechanism that accumulated duplicates is
  gone.
* **GP 9/4 purge-and-reload — not implicated.** No entry ids were lost; the
  card postdates the fold cutoff and never contributed.
* **CT backlog loads altering `program_num` — not implicated.** The unique
  join is byte-identical before and after.

**No data migration and no code fix are required.** A `UNIQUE` constraint on
`(track, race_date, race_num, program_num)` would be the obvious guard and is
**still the wrong move**, for the reason already recorded against the
incremental fix: the parser has legitimately emitted two different horses on
the same program number in one race, so the constraint would reject real data.
Card-grain replace is the correct mechanism and it is already in place.

**What this means for Gap #1**

`pp-reranker-1.0`'s published evaluation — **+3.9pp top-pick ITM over 259
races, p = 0.064** — was computed on the pre-fix table. Reconstructed from the
closest surviving backup, that dataset carried **1,881 rows for 1,582 unique
entries: 299 duplicate copies, 75 entries duplicated, one entry six times.**
Consequences, stated precisely:

* **No fold leakage.** Cross-validation is `GroupKFold` by `race_id`, and
  duplicates of an entry are by construction in the same race, hence the same
  fold. Duplicated rows never crossed the train/validation boundary.
* **The fit is weighted oddly.** Races with duplicated rows carried up to 6x
  their proper weight in the likelihood, so the shipped coefficients are
  tilted toward those races.
* **The reported sample size is overstated.** "259 races" cannot be reproduced
  from any surviving backup; the closest reconstruction is **220**. Part of the
  gap is duplicates and part is a PP-table state no backup captured. Either
  way, `n` and therefore `p = 0.064` were computed on non-independent rows.

**Recommended, not done:** re-run `dpv1_pp_reranker_train.py evaluate` against
the clean table to get an honest number for Gap #1. That is an evaluation, not
a retrain, and it does not touch the shipped artifact. Whether to refit
`pp-reranker-1.0` on de-duplicated data is a separate decision, and it would
restart that artifact's own validation.

**Correction to the record.** The "applicable population has shrunk by ~330
rows" note in the Step 4 Session 1 entry above is **wrong** and is retained
only so the correction is traceable. The population did not shrink; the
comparison was between a de-duplicated count and a duplicate-inflated one.

### Gap #1 re-evaluation on the clean table, 2026-09-13

> **THE HEADLINE RESULT DOES NOT REPRODUCE.** Re-running
> `dpv1_pp_reranker_train.py evaluate` against the de-duplicated table, with
> the shipped artifact untouched and the same code path, same CV scheme, same
> base fold file:
>
> | | published (2026-09-01) | clean (2026-09-13) |
> |---|---|---|
> | rows / races | 1,910 / 259 | 1,582 / 220 |
> | base top-pick ITM | 66.02% (171/259) | 65.91% (145/220) |
> | **reranked, offset** | **69.88%, +3.861pp, p = 0.064** | **67.27%, +1.364pp, p = 0.648** |
> | reranked, free | 69.11%, +3.089pp, p = 0.169 | 66.82%, +0.909pp, p = 0.839 |
> | discordant, offset | 17 gained / 7 lost | 11 gained / 8 lost |
>
> `pp-reranker-1.0` is **live in `card_picks.py` right now**. Nothing here
> shows it is harmful — the clean point estimate is still positive — but the
> evidence that justified shipping it does not hold up.

**Per track, clean** (`offset`, GroupKFold by race):

| track | races | base | reranked | delta | discordant | p | roadmap claim |
|---|---|---|---|---|---|---|---|
| CT | 77 | 74.0% | 74.0% | **+0.00pp** | 5/5 | 1.000 | +6.1 |
| GP | 143 | 61.5% | 63.6% | +2.10pp | 6/3 | 0.508 | +2.1 |
| ELP | — | — | — | **not in the joinable set at all** | — | — | +5.6 |

GP's +2.1 reproduces exactly. CT's +6.1 collapses to zero. ELP cannot be
evaluated: there are no ELP rows in the clean joinable set, because the ELP
cards postdate the base fold cutoff.

**Duplicates do not explain this on their own.** All 340 excess rows in the
pre-fix table were on **one card, GP 2026-05-09** (85 keys, ~5 extra copies
each) — and GP is the track whose number reproduces. So the duplicates are a
real defect in the training data, but the CT collapse and the missing ELP come
from somewhere else: the published dataset also held **39 races that are no
longer joinable**, from a `pp_entries_raw` state no surviving backup captured.
The `pre-ppingest` backup (09-01 13:15 local) already shows 1,582 rows / 220
races, and the evaluation ran about five hours later, after a PP ingest whose
contents were subsequently replaced by the card-grain fix.

**What can and cannot be said**

* **Can:** the published +3.9pp does not reproduce on the current clean data;
  the clean figure is +1.4pp at p = 0.648, which is no evidence of an effect.
* **Can:** the training data contained 340 duplicate rows concentrated on one
  card, and the shipped coefficients were fitted with that card weighted ~6x.
* **Cannot:** prove the published number was wrong when computed. The dataset
  it was computed on cannot be reconstructed from any backup.
* **Cannot:** conclude the reranker hurts. +1.4pp on 19 discordant races is
  consistent with a small positive effect, with zero, and with a small
  negative one.

**Consequences to weigh**

* **Gap #1's shipping decision rested on this number.** The roadmap's Gap #1
  status block and `project-phase6d-gaps` memory both quote "+3.9pp on 259
  races (p=0.064)". Both should now be read against this entry.
* **`model_health.py`'s live base-only vs with-reranker section is the real
  instrument**, and it still needs ~50-100 scored races. That was always the
  plan; it is now the *only* untainted evidence.
* **The composition test's Config Y** (Step 4 Session 1) is built on this
  artifact, so the PP side of that comparison is softer than it looked. The
  class-context side is unaffected — it was evaluated on 15,561 races of base
  fold predictions, which has nothing to do with the PP table.
* **Refitting `pp-reranker-1.0` on clean data is a separate decision.** It
  would restart that artifact's own validation, and on the clean table there
  are only 220 races to fit on.

**Artifacts.** `dpv1_pp_reranker_eval_clean_20260913.json` holds the clean
run. The original `dpv1_pp_reranker_eval.json` is **deliberately left
untouched** as the historical record; the re-run was directed to a separate
file via `--eval-out`. `dpv1_pp_reranker.pkl` is byte-identical to HEAD — this
was an evaluation, not a retrain.

**What this does to the live shipping question.** The Step 4 Session 1
composition test ran on these same 220 clean races, so its configurations can
be read directly against this result:

| config | composition | top-pick ITM | live status |
|---|---|---|---|
| X | base alone | 66.364% | never in production |
| **Y** | **base + pp** | **68.182%** | **current live config** |
| Z | base + pp + classctx | 69.545% | available, opt-in |
| W | base + classctx, no pp | 70.455% | not wired as a mode |

`W` directionally outperforms `Z` by 0.909pp — dropping the PP reranker ranks
*better* on these races. At p = 0.81 over 220 races with 18 discordant, that
difference is unresolved and must not be read as a result. It is noted because
it now points the same way as this re-evaluation rather than against it: the
log-loss decomposition credited `pp` with the calibration gain, and that
decomposition is unaffected, but the ranking case for `pp` is the part that
rested on the inflated number.

The consequence is that **production is running config Y on the strength of a
duplicate-inflated evaluation.** The open question is no longer whether to
enable class-context; it is which of **W / Y / Z** belongs live. Nothing
offline can answer it — `Y` is in-sample for `pp-reranker-1.0`, and 220 races
cannot separate configurations a percentage point apart. `model_health.py`'s
base-only vs with-reranker arms, at ~50-100 scored live races, remain the only
untainted instrument.

> **Update 2026-11-01:** live stays Config Y after the DED paired comparison;
> the pre-registered reranker review rule is in "Live configuration after the
> DED paired comparison (2026-11-01)" at the end of this file.

### Shadow-logged Arms: Reconstruction Discipline

Applies to every arm Piece 3 reconstructs rather than ran. As of 2026-09-13
that is **W** (base + classctx) and **Z** (base + pp + classctx); **Y**
(base + pp) is the live ranking and **X** (base alone) is recomputed from
`base_p_itm` on rows a live config produced.

> Shadow-logged reranker arms (W and Z in Piece 3's reconstruction) reflect
> what a reranker **would have picked**, but not what a reranker **that
> shipped** would have experienced. Live Config Y has absorbed scratch timing,
> late odds shifts, and any downstream friction that a reranker actually
> applied to real cards must survive. W and Z carry none of that.
>
> **Implication for promotion decisions:** if shadow W or Z shows a
> directional advantage over Y in Piece 3's reconstruction, some fraction of
> that advantage is measurement artifact, not signal. Any promotion decision
> from shadow evidence should apply a haircut for this gap, or prefer to see
> the advantage widen over what live Y accumulates.

The asymmetry runs in one direction only, which is what makes it usable: it
flatters the shadow arms and never the live one. A shadow arm that fails to
beat Y is therefore a clean negative result, while a shadow arm that beats Y
is a reason to look harder, not a reason to promote.

`model_health.py` prints an abbreviated form of this beneath the
reconstruction table so it cannot be read without the caveat attached. Two
further limits belong with it:

* **Races where a predicted horse has no outcome are dropped from all four
  arms.** A scratched or unscored horse is absent from the scored file
  entirely, so a reconstructed arm could have picked a horse that cannot be
  observed. Counting the best *surviving* horse instead would bias every
  shadow arm upward. The excluded count is printed.
* **Config Y is in-sample for `pp-reranker-1.0`** on any race inside that
  artifact's training window, which flatters Y rather than the shadow arms.
  On live races after 2026-09-01 this does not apply, and it is the reason
  the live accumulation is worth waiting for rather than substituting the
  fold estimate.

---

## Delta Downs: fifth training track (2026-09-18)

Delta Downs (DED) was loaded, audited, and tested as a fifth training track
against a matched four-track control. The evidence lives in
`scripts_dpv1/_ded/`. This section records the infrastructure work, the
decision rules **as they actually existed at evaluation time**, the Stage 4
result, and a calibration finding the rules did not measure.

### Infrastructure

**The corpus.** DED result charts parsed and loaded for 2021-01-04 through
2026-02-21: 3,690 races, 29,234 entries, 28,860 with a recorded finish. The
training corpus is filtered to 2022+, which is 23,599 finished DED rows
against 151,950 for the four existing tracks. Validation folds are 2023-2026,
2,249 DED races.

**The `TRACK_CODES` bug — the reason Stage 2 had to be redone.** `dpv1_common`
carried a hard-coded `TRACK_CODES = {1: "GP", 2: "CT", 3: "MNR", 4: "ELP"}`,
and `cross_track_features` derived a module-level `TRACK_IDS` from it. DED
loaded as track 5, outside both. The failure was silent and total on the new
track:

| column | what DED got |
|---|---|
| `track_code` | 100% NULL (a `.map()` of an absent key) |
| `jockey_at_other_tracks_*`, `trainer_at_other_tracks_*` | 100% NULL — no `t5` column was ever created |
| `track_specialist_flag` | 100% NULL |
| `trainer_home_track` / `jockey_home_track` | 86.1% / 84.9% NULL |
| `starts_at_track`, `wins_at_track` | **INT64_MIN** (−9.22e18) — a NaN through `.astype("int64")` |

The last row is the dangerous one. The other columns went NULL, which the
null-rate audit in `_ded/stage2.txt` catches on sight. `.astype("int64")` on a
NaN does not raise and does not warn; it produces a finite, enormous,
plausible-looking integer that flows into the model as a real count. Nothing
downstream would have flagged it.

Fixed in four files, committed ahead of this evaluation:

* `dpv1_common.py` — `TRACK_CODES` replaced by `load_track_codes(conn)`, which
  reads the `tracks` table. There is no hard-coded track list left in DPv1.
* `feature_builder_dpv1.py` — maps `track_code` from the database and **raises**
  on any `track_id` with no `tracks` row, so the 100%-NULL mode cannot recur
  quietly.
* `cross_track_features.py` — per-track ids derived from the frame;
  `_home_track` takes an explicit `{id: code}` map.
* `aggregate_features.py` — `starts_at_track` / `wins_at_track` are nullable
  `Int64`, so a missing count stays NULL instead of becoming INT64_MIN.

`scripts/feature_builder.py` is untouched, consistent with the 2026-09-18
decision that it is formally superseded for DPv1.

**History-only tracks.** DED's field is heavily Louisiana-circuit, so a DED
starter's prior form frequently ran at a track the corpus did not contain.
Evangeline Downs, Fair Grounds and Louisiana Downs were loaded as
**history-only** — present in the corpus for prior-race context, never trained
on and never predicted:

| track | races | entries | span |
|---|---|---|---|
| EVD | 2,774 | 21,373 | 2022-04-06 .. 2026-06-25 |
| FG | 3,504 | 27,246 | 2021-11-25 .. 2026-03-22 |
| LAD | 2,329 | 16,118 | 2022-05-07 .. 2026-09-16 |

Two charts failed to parse (`20230810-usa-evd`, `20250215-usa-fg`, both
`Non-Ascii85 digit found`). They are absent from the experiment DB and from
live, so the two agree; they are not silently different.

What the history load actually bought, from `_ded/stage275_compare.txt`:

* **5,226 DED rows gained a prior start they did not have.** On those rows
  `last_race_days_ago` went 33.9% NULL → 0.0% and its mean fell 294 → 79 days;
  `last_race_finish_pos` 34.5% → 0.5% NULL; `career_starts` mean 3.08 → 10.15.
  Those rows were not first-time starters — they were shippers whose record
  was invisible.
* **15,365 DED rows already had their prior start in the corpus** and were
  largely unmoved, which is the control that says the fill is real.
* **Existing-track rows moved too**, which is expected and was checked:
  72 of 94 live features changed on some rows out of 222,362, concentrated in
  pooled connection rates — `jockey_at_other_tracks_*` 11.02%,
  `trainer_at_other_tracks_*` 10.91%, `*_at_distance_winrate_shrunk` ~9-10%,
  `*_365d_winrate_shrunk` ~7%. Adding tracks widens the denominator on every
  pooled jockey/trainer statistic. No numeric `|value| > 1e12` anywhere in the
  new table — the INT64_MIN check, kept as a standing assertion.

**Feature table.** Rebuilt across all eight loaded tracks: 316,333 rows ×
130 columns, config `dpv1.5.4` (123 active). The live model reads 94 of them.

### Stage 4: the arms

Four training runs on `_ded/racing_ded.db`, live's 94 fundamental features
pinned by `_ded/train_arm.py` (it asserts every live feature is present and
fits exactly that list, so no arm can quietly gain or lose a column).
`<tracks>` sets the corpus loaded and validated; `<train_tracks>` restricts
only what is fitted, which is the Phase 6C design and is what makes the
validation rows identical across arms.

| arm | trained on | purpose |
|---|---|---|
| **A** | GP, CT, MNR, ELP | four-track control |
| **B** | GP, CT, MNR, ELP, DED | the candidate |
| **C** | DED only | is a specialist better than a generalist on DED? |
| **A2** | = A | determinism re-run |

All four validate on the same 136,959 rows / 18,220 races. A and B are
row-identical by construction; C covers the 2,249 DED races.

**A2 reproduced A exactly**: `folds_armA2.csv` is byte-identical to
`folds_armA.csv` (md5 `baadd611c006c01212fc5c387c8941f9`). The `.pkl` files
differ only in an embedded timestamp. `PYTHONHASHSEED=0`, and the
`running_style_last_3` set-iteration fix (`d317f76`) is in place.

### The decision rules, and an honest note about them

The three rules are reproduced below as they ran. **They were not committed
before the evaluation.** They live in `_ded/eval_stage4.py`, which was written
in the same session and in the same hour as the run it judges, and Rule 1
carries the label `Rule 1 (revised)` — it was changed late in that session.
The reasoning for the revision was not written down and is not recoverable.

This is a real weakness and it is recorded rather than smoothed over. A rule
authored next to the numbers it grades is not a pre-registration; it is a
summary with a pass/fail header. The rules below are still useful — they are
specific, they bind, and one of them fails — but they carry less evidential
weight than the same rules committed a day earlier would have, and **Rule 1's
thresholds in particular should be read as descriptive.** Future track
additions should commit the rule file before the arms are trained; the
`_ded/train_arm.py` / `_ded/eval_stage4.py` split makes that easy, because the
evaluator never needs the arms to exist in order to be written.

> **Rule 1 (revised) — do not damage the incumbents.** Each primary incumbent
> (GP, CT, MNR) at ≥ −0.5pp top-pick ITM vs control; every incumbent including
> ELP at ≥ −2pp; pooled incumbents not significantly negative.
>
> **Rule 2 — the new track must actually gain.** DED delta ≥ 0, positive in
> **at least 3 of 4** validation years, and DED fundamental log-loss improved.
>
> **Rule 3 — does a specialist beat the generalist?** Reopen a DED-only model
> only if C − B on DED exceeds +1pp with p < 0.05 and C leads in ≥ 3 of 4 years.

### Stage 4: results

**Rule 1 — PASS.** Adding DED does not cost the incumbents anything; if
anything it helps slightly.

| population | races | A (4-track) | B (5-track) | delta | p |
|---|---|---|---|---|---|
| GP | 6,876 | 64.21% | 64.37% | +0.16 | 0.428 |
| CT | 4,738 | 66.29% | 66.57% | +0.27 | 0.302 |
| MNR | 3,321 | 65.19% | 65.40% | +0.21 | 0.595 |
| ELP | 1,036 | 56.95% | 56.85% | −0.10 | 1.000 |
| pooled incumbents | 15,971 | 64.56% | 64.75% | +0.19 | 0.179 |
| all five tracks | 18,220 | 64.29% | 64.53% | +0.24 | 0.091 |

Positive in all four validation years (2023 +0.09, 2024 +0.30, 2025 +0.14,
2026 +0.26). Incumbent fundamental log-loss z −0.67. Separately, B was checked
against the **live** `dpv1.2.3-4track-pacefix` on the old four-track table
(`_ded/eval_vs_live.txt`): +0.10pp pooled, p 0.577 — B is not quietly worse
than what is actually deployed, which the A-vs-B comparison alone would not
establish.

**Rule 2 — FAIL.** DED top-pick ITM is +0.62pp (62.34% → 62.96%, p 0.333,
97/83 discordant races) and DED fundamental log-loss improves sharply. But the
year test fails: **2 of 4 positive**, needing 3.

| DED year | races | A | B | delta | p |
|---|---|---|---|---|---|
| 2023 | 727 | 61.21% | 60.39% | **−0.83** | 0.519 |
| 2024 | 600 | 62.67% | 65.00% | +2.33 | 0.049 |
| 2025 | 667 | 60.87% | 62.22% | +1.35 | 0.306 |
| 2026 | 255 | 68.63% | 67.45% | **−1.18** | 0.607 |

No year is below control by more than 2pp, and the two negative years are the
smallest-n and the least significant of the four — but the rule as written is
a count, and the count is 2. **Rule 2 fails.**

**Rule 3 — generalist stands.** The DED-only specialist is *worse on its own
track* than the generalist: C − B = **−2.18pp** (p 0.017), behind in all four
years, fundamental log-loss +0.01275 (z +8.10), AUC 0.6789 vs B's 0.6914. C is
also behind the four-track control A (−1.56pp, p 0.126) — a model trained only
on DED loses to a model that has never seen DED. 23,599 DED training rows are
not enough to learn what ~175,000 rows across five tracks transfer for free.
**No specialist. The generalist stands, and the transfer direction is the
finding.**

### What the rules did not measure: DED calibration

The rules grade ranking (top-pick ITM) and one pooled log-loss sign. They do
not grade calibration. On DED, calibration is where nearly all of the movement
actually is:

| DED, Gap #8 metric | A (4-track) | B (5-track) |
|---|---|---|
| mean predicted − actual | **−2.34pp** | **+0.30pp** |
| weighted mean abs. calibration error (own deciles) | 2.340 | **0.607** |
| same, fixed 0.1 bins | 2.461 | **0.369** |
| fundamental log-loss delta B − A | — | **−0.00525 (z −11.51)** |
| AUC | 0.6850 | 0.6914 |

The four-track model was under-predicting DED horses by **2.34 percentage
points on average** — a systematic bias, not noise. Arm B removes essentially
all of it. The log-loss improvement is negative in all four DED years
(z −1.75, −7.97, −8.35, −4.39), including both years where top-pick ITM went
the wrong way. That is the signature of a calibration gain that ranking cannot
see: the ordering barely moves, the numbers attached to the ordering get much
closer to right.

Incumbent calibration is not harmed overall (all-track mean abs. error
0.694 → 0.468 own-deciles), though it is mildly worse on GP (0.687 → 0.781)
and mildly better on CT, MNR and ELP.

The Gap #11 class-direction residual table is essentially unchanged between A
and B on both incumbents and DED (e.g. DED DROPPING +3.15 → +3.09), so B is
not achieving this by disturbing the class-direction structure.

### Decision: promote Arm B, against Rule 2

**`dpv1.3.0-5track` is promoted**, and Rule 2's failure is overridden
deliberately. The reasoning, stated so it can be argued with later:

1. **The rule measured the wrong quantity for how these numbers get used.**
   Rule 2 is a ranking test. The model's output is consumed as P(ITM) — a
   probability, used in EV-shaped reasoning, not only as an ordering. A
   −2.34pp systematic bias on every DED horse is a defect in the thing being
   consumed, and Rule 2 is blind to it by construction. Overriding a rule
   because the result is disappointing would be indefensible; overriding it
   because it does not measure the output's actual use is a different claim,
   and it is the one being made here.
2. **The evidence that survives is the stronger kind.** The year-count test
   fails on 255- and 727-race slices with p 0.607 and 0.519 — it is being
   decided by noise. The calibration and log-loss results are z −11.51 pooled
   and negative in 4 of 4 years. Where the two disagree, the low-variance
   measurement is the one to believe.
3. **Rule 1 passes on its own terms and against live.** Nothing is being traded
   away. The incumbents are flat-to-slightly-better both against the control
   and against the deployed model.
4. **Rule 3 removes the alternative.** There is no specialist option to fall
   back to — a DED-only model is materially worse on DED.
5. **The rule itself is weakly held.** Rules authored in the same hour as the
   run they grade cannot be leaned on as hard as committed ones. That cuts
   against treating Rule 2's failure as decisive, and it cuts equally against
   treating this override as cost-free. Both are recorded.

**What would falsify this.** The claim is that DED calibration improves in a
way that matters and DED ranking is roughly neutral. If live DED cards show
top-pick ITM running below the four-track control's ~62.3%, or if realised
P(ITM) on DED continues to sit above predicted, this decision was wrong and
the promotion should be reverted — not re-argued. Per Phase 6E, the promotion
resets the live record, so that measurement starts clean.

**What is explicitly not included:** none of the 24 held `dpv1.5.2` features,
no reranker change (`pp-reranker-1.0` applied, `classctx-reranker-0.1`
shadow-only, both artifacts untouched), and no change under `scripts/`.

---

## Kel-Co diagnostics

The Kel-Co Class Computer (A. Stuart Kelsey, 1979; sold into the mid-1990s)
argued that **purse is a better class measure than claiming price**, for three
reasons:
1. Claiming price doesn't work for allowance races and above.
2. Claiming prices don't compare cleanly across tracks.
3. Claiming-price ranges within a race can hide class shifts.

These diagnostics test that claim on modern data, with the live model's other
features controlling for confounds. Read-only, same discipline as Gaps #2-#5.

### Test 1 — purse vs claiming price as the class measure (2026-09-29)

#### Status: TESTED, CLOSED — KELSEY'S CLAIM DOES NOT HOLD AS A GENERAL RULE; ONE NARROW CELL WHERE PURSE WINS

**Short version.** In most of the corpus, purse and claiming price are
close substitutes. Where they differ, they each win in different places:
- **Claiming price wins inside claiming races.** The entry-level tag carries
  within-race information that purse cannot see (Subset 3).
- **Claiming price wins for class moves across race families at the horse's
  home track.**
- **Purse wins in one cell: horses whose recent window was run at another
  track *and* in another race family** (13% of windowed starts). This is
  Kelsey's reason #2 in spirit.

Reason #1 is null on its narrow test. Reason #2, tested directly on the last
race, is directional but underpowered. Reason #3 points the **opposite** way to
Kelsey.

#### Premise corrections — why the test was scoped this way

The brief as first written would not have measured anything. Checked before
any test was run, against `dpv1.pkl` itself (94 base features):

1. **`class_score` is already purse-based for ~70% of races**
   (`dpv1_common.class_score_vec`). It is tier × 10 plus a 0-9 offset. The
   offset is:
   - the **claiming price**, only for race types containing "CLAIM":
     claiming, maiden claiming, AOC, SOC, MOC;
   - **log10 purse** for everything else.

   So Kelsey's reason #1 is already how the model works, except for
   **allowance optional claiming** (9.0% of races), which is placed by its
   claiming tag.
2. **Race-level class features cannot reorder a race** (Feature Design
   Principle). `class_score` and `claiming_price` are both read from `races`,
   so they are constant within a race. Replacing `class_score` with a
   purse-based score, as the original step 5 proposed, is ranking-inert by
   construction. Only horse-level quantities can reorder:
   - `class_score_change_from_last` (coef rank 83 of 226)
   - `class_change_from_last` (UP is rank 30)
   - **`purse_change_from_last`, already purse-based, rank 11 (−0.197)**
   - the trainer class-move rates
3. **"Average purse of the last 3 races" would have changed two things at
   once** — the measure (purse vs tag) and the look-back (window vs last
   race). The look-back alone is Gap #11's effect (+1.60pp raw, z 7.6), and
   the live base model has no window class feature. Compared against the live
   model, a purse window would mostly rediscover Gap #11. The fair comparison
   is a purse window against a `class_score` window of the same length.

#### Method

- **Predictions:** out-of-fold `dpv1_fold_predictions.csv`. This is the
  **5-track** fold basis, 137,908 rows, 18,220 races. It is not the 4-track
  basis Gap #11 was measured on.
- **Ranking and baseline:** ranked on `p_fund`, baseline top-pick ITM
  64.19%.
- **History:** all tracks, including the history-only EVD/FG/LAD.
- **Window:** the last **3 finished starts** strictly before the race date,
  matching Gap #11's fallback rule; 68.0% of rows have one.
- **The two window directions** (+ = today is above the window):
  - `cs_dir` = today's `class_score` − the window mean `class_score`
  - `lp_dir` = today's log10 purse − the window mean log10 purse
- **Every table below** uses the same five steps:
  1. Level-strip the residual (y − p_fund): 20 `p_fund` bins, re-stripped
     inside each restriction.
  2. Demean the quantity within the race.
  3. Report the slope in pp of ITM per sd.
  4. Use race-clustered z.
  5. Run the Gap #4 cell-offset oracle (feature quantile × `p_fund` quantile)
     against 40 placebo draws.

Scripts are session scratch, not committed: `kc_lib.py`, `kc_sizes.py`,
`kc_test.py`, `kc_robust.py`, `kc_decomp.py`, `kc_local.py`.

#### Subset sizes (on out-of-fold predictions)

All three subsets came in at or above the pre-test estimates, so no
checkpoint was triggered.

| subset | rows | races |
|---|---|---|
| main: horses with a 3-start window | 93,756 | 17,151 |
| 1: AOC today or in the window | 19,641 | — (1,627 AOC races today) |
| 2: claiming → claiming, last race at a different track | 4,642 | 2,583 |
| 3: claiming race with more than one entry-level tag | 19,319 | 2,486 |

Subset 2 is larger than the ~2,800 estimated earlier because the history-only
tracks count as the previous track: EVD→DED 1,047, LAD→DED 1,038, CT→MNR 574.

#### Main comparison — purse window vs `class_score` window

**Measured globally, the purse window looks much better.** Within the race the
two directions correlate at 0.77. Each alone:

| measure | slope | z |
|---|---|---|
| `cs_dir` | −2.78pp/sd | −17.1 |
| `lp_dir` | −3.39pp/sd | −21.2 |

Each after removing the other:

| measure | slope | z |
|---|---|---|
| purse beyond `cs` | **−1.97pp/sd** | −12.2 |
| `cs` beyond purse | −0.28pp/sd | −1.7 |

This one is flat across level controls: −1.97 / −1.98 / −1.98 at 20 / 50 / 200
bins, and −1.74 on a rank × field-size grid. It is stable by year. It survives
controlling for `purse_change_from_last`, `class_score_change_from_last` and
log purse change from the last race (−1.40, z −8.6). Its oracle beats placebo
at every resolution:

| grid | real | placebo mean (sd) | z |
|---|---|---|---|
| 3×3 | +0.490pp | +0.037 (0.069) | +6.55 |
| 5×5 | +0.571pp | +0.083 (0.096) | +5.08 |
| 10×10 | +0.636pp | +0.176 (0.115) | +4.00 |

The positive control, the Gap #11 `cs_dir` window, also beats placebo:
z +3.17 at 3×3, +4.49 at 5×5, +2.25 at 10×10. So the harness can detect a
known effect.

**That headline does not survive decomposition, and it should not be quoted
alone.** Both the "purse beyond `cs`" regression and the within-race
demeaning were fitted **once across all rows**. Fitted **inside** each cell,
per Gap #3, the picture splits:

| cell (window vs today) | share | purse beyond `cs` | `cs` beyond purse |
|---|---|---|---|
| same track, same race family | 37% | −1.04pp/sd (z −4.0) | −0.40 (z −1.5) |
| same track, **cross family** | 42% | −0.19 (z −0.8) | **−1.37 (z −5.3)** |
| shipper window, same family | 8% | −0.65 (z −1.1) | −1.58 (z −2.8) |
| **shipper window, cross family** | 13% | **−2.55 (z −5.7)** | +0.72 (z +1.6) |

The single global slope relating purse to `class_score` is wrong in every
cell. That is where the global "purse wins" figure comes from: it is
Simpson-style pooling, not a property of either measure.
- At the home track, across race families, the **tier ladder is the better
  measure.**
- Purse clearly wins only for horses whose window was run at other tracks in
  other race types.

The oracle confirms this. On same-track cross-family rows, "purse beyond `cs`"
is null against placebo: z −0.26 / −1.73 / +0.37. On no-shipper, no-maiden
rows it weakens to z +3.13 / +1.55 / +1.90, which is not stable across
resolution.

Two further checks bear on this:
- **Where both measures are purse-based by construction** (a single
  non-claiming family), neither is incremental (−0.31 / −0.49, z < 1). That
  is the expected null, so the harness is not inventing differences.
- **The ladder's tier jumps are not the cause.** Clipping `cs_dir` to ±10,
  rank-normalising it, or using the within-tier offset only all leave purse
  incremental globally (−1.72 to −1.94). The decomposition above is what
  locates it.

**Standalone, the purse window is at least as good a substrate as the
`class_score` window.** On its own, `lp_dir` gives an oracle z of +6.45 /
+5.65 / +4.51 (10×10: +0.729pp vs placebo +0.191). The `class_score` window
gives +0.472pp vs +0.187 at 10×10. The ranking value in both is mostly
**Gap #11's look-back effect**, which the live base model still does not
have. The choice of measure matters in cells, not overall.

#### Subset 1 — allowance optional claiming re-scored by purse (Kelsey #1, narrow)

For AOC races, the purse offset averages **1.29 ladder points below** the
claim-tag offset (sd 1.02, range −4 to +1).

Because today's score is shared by the whole field, the change can only
reorder horses through history. In 15,642 rows, a prior AOC race moves the
window mean by 0.98 points on average. It also flips 508 last-race UP/SAME/DOWN
categories.

| quantity | result |
|---|---|
| window shift, within race | +0.75pp/sd (z +2.18); partial on last-race controls +0.70 (z +2.02) |
| last-race shift | +0.54pp/sd (z +1.48) |
| UP→SAME flips (219) vs staying UP | +3.41pp (z +1.1) |
| DOWN→SAME flips (279) vs staying DOWN | −0.97pp (z −0.4) |
| oracle z (3×3 / 5×5 / 10×10) | +0.90 / +1.01 / −0.48 |

**Null on ranking, and the weak slope has the wrong sign for Kelsey.** If
purse were the truer measure, horses that purse scores as rising more should
be over-rated. That would give a negative slope; it is positive.

#### Subset 2 — claiming → claiming across tracks (Kelsey #2)

`d2` is the part of the last-race log purse move that the claim-tag move does
not explain. The fit is on all 64,853 claiming → claiming starts, where
R²(purse | tag) is only 0.17.

Cross-track `d2` is three times as dispersed as same-track (sd 0.214 vs 0.073
log10 units), so the tag and the purse really do diverge across tracks. That
part is Kelsey's premise, and it is right.

| | slope | z |
|---|---|---|
| cross-track | −1.61pp/sd | −2.39 |
| cross-track, partial on `purse_change_from_last` + `class_score_change_from_last` (R² 0.79) | −1.36 | −1.88 |
| same-track (contrast) | −2.06 | −10.6 |
| interaction d2 × cross-track | **+1.73** | +4.64 |

By today's track, every sign is negative and none is individually
significant beyond MNR (−3.15, z −2.2).

**Power:** SE 0.67pp/sd, so the minimum detectable effect at 80% power is
~1.9pp/sd. **Oracle** z +1.28 / +0.45 / +1.14: none beats placebo.

**Directional but not established.** Most of the cross-track divergence is
already carried by `purse_change_from_last` (R² 0.79). The interaction says
the per-sd effect is **smaller** across tracks than within a track — the
opposite of what Kelsey #2 predicts.

**Open lead, not a finding.** Same-track purse-beyond-tag is −2.06pp/sd
(z −10.6) even though `purse_change_from_last` is live. That feature is a raw
percentage change: heavy-tailed, and linear after standardisation. It may be
a representation failure (Gap #11 Step 3 pattern) rather than missing
information. It was not partialled or oracle-tested here.

#### Subset 3 — entry-level claiming price within the race (Kelsey #3)

The model reads the race-level tag. In 20% of claiming-type races, horses are
entered at different prices. Entry-level tags are 0.3% null there, and the
race tag equals the maximum entered price in 86.2% of races. This is the only
subset where the quantity varies within the race by itself.

| quantity | result |
|---|---|
| log(entered price / top tag), within race | **+1.24pp/sd (z +3.47)** |
| entered below the tag vs at it | **−3.63pp (z −5.07)**, n 5,329 vs 13,990 |
| ...at ~90% of the tag | −3.02pp (z −3.2) |
| ...at ~80% of the tag | −6.25pp (z −6.4) |
| ...at ≤75% of the tag | +0.66pp (z +0.5) — not monotone |
| partial on last-race class/purse moves + `weight_lbs` (R² 0.06) | +0.81pp/sd (z +2.26) |
| by year | 2023 +1.97 (z 3.0), 2024 +1.13, 2025 +0.73, 2026 +1.07 |
| by track | CT +2.08 (z 5.3), GP +2.29 (z 2.3), **DED −1.08** |
| oracle z (3×3 / 5×5 / 10×10) | **+2.74 / +0.99 / +0.33** |

**The direction is the opposite of Kelsey.** A horse entered for less than
the race's top tag is **over-rated** by the model, and purse — identical for
every horse in the race — cannot see it. Here the claiming price carries class
information that purse lacks.

It is not a ranking signal:
- The oracle beats placebo at 3×3 only. Per Gap #4, an effect that appears at
  one resolution and vanishes at another is not an effect.
- The gradient is not monotone.
- It reverses at DED and fades after 2023.

This is a calibration-level oddity, concentrated at CT. It is not a build
candidate.

#### Redundancy

- **Main (global):**
  - Purse-beyond-`cs` shares 11% of its variance with
    `purse_change_from_last` and `class_score_change_from_last`.
  - Its partial slope barely moves (−1.97 → −1.91). Adding log last-race purse
    change takes it to −1.40.
  - Not captured by the live last-race features. The live model has no window
    feature at all, so the more relevant comparison is the `class_score`
    window, covered above.
- **Subset 2:** 79% captured by the live last-race features.
- **Subsets 1 and 3:** little shared variance (R² 0.05-0.06), but neither
  carries ranking signal to be redundant with.

#### Verdict

| Kelsey's reason | test | result |
|---|---|---|
| #1: claim price fails for allowance and above | AOC re-scored by purse | **Null.** The model already scores allowance by purse; the one exception (AOC) doesn't matter, and its weak slope has the wrong sign. |
| #2: tags don't compare across tracks | cross-track claiming → claiming | **Premise true, effect not established.** Tag and purse diverge 3× more across tracks, but the residual is z −1.9 after controls, the oracle is null, and the per-sd effect is smaller than within-track. Underpowered at 4,642 starts. |
| #2, generalised | window-level decomposition | **The one real cell.** Shipper window × cross family (13% of windowed starts): purse beyond `cs` −2.55pp/sd, z −5.7. |
| #3: tag ranges hide class | entry-level tag within race | **Reversed.** The tag carries within-race information purse cannot, and it is not stable enough to rank on. |
| "purse is the better class measure" in general | window head-to-head | **No.** Globally it looks decisive, but that is a pooling artifact. In cell, the tier ladder wins at home across families. |

**Recommendation:** Kelsey's claim doesn't hold up as a general rule on
modern data. Do not replace `class_score` with a purse construction. Most of
what a purse window "finds" is Gap #11's look-back effect, which remains
unbuilt in the live base model.

**If Gap #11 is revisited,** carry one input from this test: the choice of
window substrate matters **for shippers**. A window measured in `class_score`
under-reads horses coming from other tracks across race types, where purse
does better. A build could reasonably carry both, or put a purse term on the
shipper rows. That would be judged on held-out folds like any other build, and
it is a recommendation, not a decision.

#### What carries forward

1. **Gap #11 is still the thing.** Most of the ranking value in a purse
   window is the window effect itself, and the live base model has no window
   class feature.
2. **The window substrate matters for shippers.** For horses whose window
   was run at other tracks in other race types, purse beats `class_score`
   (−2.55pp/sd, z −5.7). Everywhere else, it ties or loses.
3. **Open lead: is `purse_change_from_last` a representation problem?** On
   same-track claiming → claiming starts, the last-race purse move that the
   tag does not explain still leaves −2.06pp/sd (z −10.6), even though
   `purse_change_from_last` is live at coefficient rank 11. That feature is a
   raw percentage change: heavy-tailed, and linear after standardisation. This
   is the Gap #11 Step 3 pattern — the information is in the model, but at a
   scale it can't use. **Not partialled, not oracle-tested.** It is worth its
   own investigation before anyone treats it as missing information.
4. **Method note for future diagnostics.** Fitting a "beyond" regression
   once across heterogeneous cells produced a z −12 result that the per-cell
   fit mostly dissolved. When comparing two correlated measures, fit the
   residualisation inside each cell (Gap #3), not globally.

No features built, no model retrained, neither reranker touched,
`card_picks.py` and Piece 4 untouched, nothing shipped. The database was
opened read-only.

### Test 2 — Established Class Rating vs today's purse (2026-09-29)

#### Status: TESTED, CLOSED — THE SIGNAL IS REAL BUT NOT KELSEY'S; IT DECOMPOSES INTO GAP #11'S WINDOW PLUS RECENT FORM

Kelsey's whole method rests on one number, the **Established Class Rating
(ECR)**: recent earnings per start, expressed as a purse value. Compared with
today's purse, it labels a **dropdown** (rating > purse × 1.05) or a
**move-up** (rating < purse × 0.95). The size of the dropdown is his central
prediction signal, and the top-rated horses are his playability filter.

**Short version:**
- **The raw rating is a strong residual signal.** Dropdown magnitude:
  +3.01pp/sd, z +20.3. Oracle beats placebo: z +7.4 / +4.6 / +4.0.
- **Kelsey's top-rated horse is under-rated by the model.** +6.16pp
  level-stripped over all races (se 0.66). In races where it is not the
  model's pick, the figure is +5.06pp (se 0.84).
- **None of it is specific to Kelsey's construction.** The rating is
  algebraically (share of purse earned) × (window purse ÷ today's purse).
  The product adds nothing beyond those two parts: +0.27pp/sd, z +1.9. The
  window-purse part is Gap #11's look-back effect.
- **Once Gap #11's window directions and a window ITM rate are controlled,**
  the oracle is null at every resolution.
- **Kelsey's ±5% buckets carry nothing.** Only 4.6% of horses land in the
  middle band.
- **As a pick,** Kelsey's top-rated horse hits the board **11pp less often**
  than the model's top pick.

#### Premise notes

- **Commit reference.** The Test 2 brief cites Test 1 as closed at `cd7931f`.
  That commit is the PP match-backlog fix. Test 1 is `38be4bb`.
- **Lookback features.** The brief asked whether any lookback-window class
  features were being missed. The **live base model has none.** Its class
  terms are:
  - `class_change_from_last`: last race vs today, UP/SAME/DOWN with a ±3.0
    deadband
  - `class_score_change_from_last`: the continuous version
  - `purse_change_from_last`: percentage change from the last race
  - the two trainer class-move rates
  - the race-level `class_score` / `claiming_price` / `race_type`

  Gap #11's window features — `avg_class_recent`, `class_drop_signed`, the
  direction and fine last-race terms — exist only in the shadow
  `classctx-reranker-0.1`, trained on the 4-track `dpv1.2.0` basis. They are
  switched on in `dpv1_feature_config.json`, but not in `dpv1.pkl`.
- **Earnings are real here, so this is Kelsey's construction, not a proxy.**
  The brief allowed for a purse-weighted proxy "since your corpus may not have
  consistent earnings data." It does have them: `races.value_breakdown` holds
  the payout for every finishing position. Parsed, winners take a median
  59.8% of the purse, then 20% / 10% / 5% / 2.9%, and breakdowns sum to the
  purse (median 1.000).

  **A parser bug, caught before any result:** the first regex (`[\d,]+`)
  swallowed the comma and the next position's digit, giving winners a
  "share" of 5.98× purse. Fixed to `\d{1,3}(?:,\d{3})*`, then re-verified with
  the shares above.

#### Construction

- **Window:** the horse's last **5 finished starts** strictly before the race
  date, minimum 3. This is Kelsey's "current year, or both years if fewer than
  4," made date-independent.
- **ECR:** total earnings ÷ starts in the window ÷ k, where k = 0.1263. k is
  the mean earnings share for horses whose window purses average within ±5% of
  today's purse, so a horse that is level on class *and* ordinary on form rates
  at today's purse.
  - k only sets Kelsey's ±5% thresholds. It cancels in every within-race
    comparison.
  - Kelsey's track-category weights (Tc1-Tc4) were not reproduced. Purse
    already carries cross-track class, which Test 1 showed is where purse
    wins.
- **Dropdown magnitude:** `kd = log(ECR / today's purse + 0.05)`
  (+ = dropdown). Zero-earnings windows are only 0.4% of rated horses, so the
  +0.05 floor rarely binds.

**Sanity check:**

| check | value |
|---|---|
| rated (≥3 prior finished starts) | 93,774 of 137,908 OOF rows (68.0%); full 5-start window 75,974 |
| unrated (0 / 1 / 2 prior finished starts) | 18,551 / 14,159 / 11,424 |
| ECR ÷ purse quantiles, 5/25/50/75/95 | 0.12 / 0.45 / 0.94 / 1.55 / 2.80 |
| Kelsey buckets | UP 50.4%, **SAME 4.6%**, DROP 45.1% |
| races where every runner is rated | 5,083 of 18,220 (28%) |

**The concern that shapes the reading:**
- **The rating is mostly a form measure.** Within rated horses, `kd`
  correlates **0.91** with its earnings-share part and only **0.16** with its
  window-purse part.
- **Exact decomposition:** ECR ÷ today's purse = (earnings ÷ purses contested)
  × (mean window purse ÷ today's purse). So `kd` ≈ `form` + `pwin`, and every
  Kelsey result has to be split into those two parts before it can be
  attributed.

#### Signal, level-stripped

Level-stripped residual, within-race demeaned; + = rating above today.

| quantity | slope | z |
|---|---|---|
| `kd`, Kelsey's dropdown magnitude | **+3.01pp/sd** | +20.3 |
| `form`, earnings share | +1.63 | +10.7 |
| `pwin`, window purse vs today (Gap #11 / Test 1 `lp_dir`, sign flipped) | **+3.64** | +22.5 |
| `class_score_change_from_last` | −1.00 | −6.3 |
| `purse_change_from_last` | −0.94 | −4.1 |

The `kd` quintiles are monotone: −3.64 / −2.14 / −0.84 / +1.64 / **+4.99pp**.
**The ±5% thresholds are not:** DROP − SAME is +0.70pp (z 0.9) and
UP − SAME is +0.54pp (z 0.7). All the information is in the magnitude.

**Within the model's own `class_change_from_last` buckets** (Gap #3,
re-stripped inside each): `kd` is +2.47 (DOWN), +2.84 (SAME), +2.29 (UP),
all z ≥ 5.7. That is not what the last-race feature sees.

**Per cell** (Test 1 cells, fitted inside each), after C2 below:

| cell | `kd` given C2 |
|---|---|
| same track, same family | +2.48 (z 10.4) |
| same track, cross family | +1.29 (z 5.3) |
| shipper, same family | +1.76 (z 3.5) |
| shipper, cross family | +1.63 (z 3.8) |

Present in every cell. Unlike Test 1's window comparison, this is not a
single-cell effect.

#### Redundancy

Controls are within-race demeaned. Career wins and win% are computed from
corpus history, not the model's shrunk features.

| `kd` controlling for | R² | slope | z |
|---|---|---|---|
| C1: `class_change_from_last`, `class_score_change_from_last`, `purse_change_from_last` | 0.03 | +2.87 | +19.2 |
| C2: C1 + career wins, career win% | 0.26 | +2.33 | +15.5 |
| C3: C2 + Gap #11 / Test 1 window directions | 0.29 | +1.72 | +11.4 |
| C4: C3 + window ITM rate | 0.67 | **+0.79** | +5.2 |
| its own parts, `form` + `pwin` | 0.997 | **+0.27** | **+1.9** |

The live last-race features barely touch the rating (R² 0.03). Nearly all of
it is window purse plus window form:

| part | slope | z |
|---|---|---|
| `pwin` beyond `form` + C2 | +3.86 | +24.3 |
| `form` beyond `pwin` + C2 | +1.71 | +11.4 |

**Kelsey's multiplicative combination adds nothing beyond its parts.**

#### Oracle vs placebo (within-race shuffle, 40 draws, 17,153 races)

| feature | 3×3 | 5×5 | 10×10 |
|---|---|---|---|
| `kd` raw | +0.472 vs +0.007, **z +7.41** | +0.536 vs +0.077, **z +4.60** | +0.600 vs +0.154, **z +3.95** |
| `kd` beyond C2 | z +1.31 | z +1.58 | z +0.16 |
| `kd` beyond C4 | z −1.52 | z +1.03 | z −0.20 |

The raw oracle is the same size as Test 1's purse window alone (+0.536 /
+0.478pp at 3×3 / 5×5). Once career form is removed, nothing distinguishable
from placebo is left at any resolution. The C4 residual slope (+0.79, z 5.2)
is calibration-level only.

#### Sample size and stability (`kd` given C2)

- **By minimum prior starts:** min 3 +2.33, min 4 +2.26, min 5 +2.13; all
  z ≥ 12.9.
- **By year:** 2023 +2.10, 2024 +2.44, 2025 +2.58, 2026 +2.04; all z ≥ 5.3.
- **By track:** CT +2.56, DED +2.37, GP +2.02, MNR +2.78 (all z ≥ 6.4).
  ELP −1.10 (z −0.9, n 1,736), too small to read.

#### Kelsey's top-rated horse vs the model's top pick

Measured on the 5,083 races where every runner is rated. These skew to older,
more-raced fields.

| ranker | top-pick ITM | win |
|---|---|---|
| **model `p_fund`** | **66.16%** | 31.58% |
| Kelsey highest ECR | 58.90% | 26.38% |

- **Agreement:** the two agree in 33.8% of races.
- **Disagreements** (3,363): Kelsey 51.62% vs model 62.59%, a paired
  difference of **−10.97pp (se 1.29)**.
- **Where Kelsey's pick sits in the model's order:** 1st 33.8%, 2nd 22.9%,
  3rd 14.7%, 4th+ 28.6%.

**As a picker, Kelsey's rating is clearly worse than the model.** As
information the model under-uses, it is real:

| subgroup | ITM | mean `p_fund` | level-stripped residual |
|---|---|---|---|
| Kelsey's top-rated horse | 58.9% | 53.1% | **+6.16pp** (se 0.66) |
| within model top 2, Kelsey #1 | 68.9% | 61.9% | **+7.6pp** (n 2,885) |
| within model top 2, Kelsey #2-3 | 62.5% | 60.1% | +3.0pp |
| within model top 2, Kelsey #4+ | 55.4% | 55.9% | −0.2pp |

So among the model's top two, Kelsey's rating separates the stronger
contender.

**Split by whether the two top picks agree** (added at commit time). The
+6.16pp above is over **all** 5,083 races, including the 1,720 where Kelsey's
#1 *is* the model's #1. Restricted to disagreements:

| horse | n | ITM | mean `p_fund` | level-stripped |
|---|---|---|---|---|
| Kelsey #1, agree races | 1,720 | 73.14% | 65.62% | +8.32pp (se 1.05) |
| **Kelsey #1, disagree races** | 3,363 | 51.62% | 46.69% | **+5.06pp (se 0.84)** |
| model #1, disagree races | 3,363 | 62.59% | 62.40% | +0.82pp (se 0.83) |

When they disagree, Kelsey's pick is the worse bet (51.6% vs 62.6% ITM).
But the model under-prices it by about 5pp, while its own pick is roughly
calibrated. That makes it a calibration error on Kelsey's horse, not evidence
that the model is ordering the pair wrongly.

None of these subgroup residuals was re-run under the C3/C4 controls. The
pooled decomposition says they are the same window-purse-plus-form signal,
but for these subgroups specifically that is inferred, not measured.

#### Verdict

| question | answer |
|---|---|
| Does dropdown magnitude add ranking information beyond `class_change_from_last`? | **Beyond the last-race feature, yes** (z 19 after C1, present in every bucket and cell). |
| Is it Kelsey-specific? | **No.** Beyond its own two parts it is +0.27pp/sd (z 1.9). Beyond window directions + window ITM rate, the oracle is null at 3×3 / 5×5 / 10×10. |
| Kelsey's ±5% dropdown / move-up labels | **Null.** The information is in the magnitude, not the bands. |
| Kelsey's top-rated horse as a pick | **−11pp ITM vs the model on disagreements.** As a filter/tiebreak it points at under-rated horses, but that is the same decomposed signal. |

**Recommendation.** Kelsey's construction doesn't add beyond what is known.
Most of what it sees is **Gap #11's look-back effect**, measured in purse.
That is the strongest component here (+3.86pp/sd beyond form and career
controls), and it is **still not in the live base model**. The rest is
recent form (window earnings share / ITM rate), which the live model sees
only through career rates and `last_3_avg_finish`.

Both belong to Gap #11 and its "unifying hypothesis" (class-contextualised
recent form), not to a new Kelsey feature. Test 2 strengthens the case for
the Gap #11 build. It does not open a new one.

**Carry forward:**
- **The window's substrate:** Test 1 found purse beats `class_score` for
  horses whose window was at other tracks and in other race types.
- **A recent-form term:** window ITM rate or earnings share was +1.71pp/sd
  beyond window purse and career controls.
- **Judge any build on held-out folds,** as with every prior gap.

Basis: 5-track out-of-fold predictions (`dpv1_fold_predictions.csv`), the
same as Test 1. Gap #11's own figures were on the 4-track basis.

Scripts are session scratch, not committed: `k2_pre.py`, `k2_build.py`,
`k2_test.py`, `k2_tie.py`, `k2_disagree.py`; they reuse Test 1's `kc_lib.py` and
`kc_oof2.pkl`.

No features built, no model retrained, neither reranker touched,
`card_picks.py` and Piece 4 untouched, nothing shipped. The database was
opened read-only.

### Test 3 — high-consistency threshold effect (2026-09-29)

#### Status: TESTED, CLOSED — NO THRESHOLD; THE ITM HALF IS NULL, THE WIN HALF IS A SMOOTH TAIL THE MODEL UNDER-WEIGHTS

Kelsey Rule 3c: *"If the horse has a win consistency of 50%, or an
in-the-money consistency of 75%, increase his rating by 10%. This must be
based on at least 5 starts."* The claim is a **step** at those thresholds that
a linear treatment of career rates would miss.

**Short version:**
- **ITM ≥ 75%: null.** Every control set, every threshold from 70% to 85%,
  and the oracle (z +0.4 / +0.7 / +1.2).
- **Kelsey's OR rule:** null (+0.05pp given the model's rates), because the
  ITM half makes up most of it.
- **Win ≥ 50%: real.** +5.07pp (z 3.1) given flexible controls on the
  model's own career features. The oracle beats placebo at every resolution
  (z +5.6 / +7.1 / +5.2).
- **But it is not a threshold.** There is no discontinuity at 50%, the
  effect keeps growing past it, and a smooth function of raw win% absorbs the
  whole "step" (+5.07 → −0.80pp).
- **What is real is a smooth tail.** The model under-weights horses with high
  raw win rates, a representation finding, not Kelsey's rule.

#### Premise notes

- **Live consistency features** (`dpv1.pkl`): `career_win_pct_shrunk`
  (coef −0.168, rank 15), `career_itm_pct_shrunk` (+0.115, rank 26),
  `career_starts` (−0.091, rank 35), `career_wins` (+0.055, rank 65).
  There is no raw win% or ITM% feature.

  The brief listed "rank 15, 26" against win% and its shrunk version. Rank 15
  is shrunk **win%** and rank 26 is shrunk **ITM%**.
- **Shrinkage:** `(count + 15 × prior) / (starts + 15)`, with a win prior of
  0.12 and an ITM prior of 0.35 (`horse_career` k = 15). Verified exactly
  against `entry_features_dpv1` (max |diff| 0).
- **The model's win% response is negative in isolation.** Shrunk win% carries
  a **negative** coefficient, net of shrunk ITM% and wins. That is
  collinearity among the career terms. Any statement about "the model's
  response to win%" is only meaningful jointly, which is why every test below
  controls for all four career features together.
- **"Career" is corpus history, not lifetime.** It covers starts since
  2019-01-01 at any track in the database. `career_starts` counts every prior
  entry, scratches included. Kelsey's "at least 5 starts" is lifetime, so for
  older horses the corpus count is a lower bound.
- **What the model sees at Kelsey's thresholds:**
  - win ≥ 50%: raw median 0.57 → shrunk median **0.276** (population 0.127)
  - ITM ≥ 75%: raw median 0.80 → shrunk median **0.528** (population 0.395)

  As the brief anticipated, shrinkage pulls these horses well back toward the
  mean.

#### Sample sizes (out-of-fold predictions, 5-track basis; ≥5 corpus starts = 76,112 rows, 15,877 races)

| cell | rows | races | by starts 5-9 / 10-19 / 20+ |
|---|---|---|---|
| win ≥ 50% | 1,701 | 1,398 | 1,106 / 459 / 136 |
| ITM ≥ 75% | 5,912 | 4,348 | 3,517 / 1,889 / 506 |
| either (Kelsey's OR) | 6,451 | 4,622 | — |

**Power:** the minimum detectable step is ~4.6pp for win ≥ 50% and ~2.4pp for
the OR rule. Kelsey's +10%, read on `p_fund` at the threshold (55.7%), is
~5.6pp. So the test can detect an effect of Kelsey's size, marginally for the
win cell.

Win% cells are lumpy at low start counts (3/6 = 50%, 2/5 = 40%), so the 45%
and 50% cells are nearly the same horses (1,983 vs 1,701).

#### Residual curve — level-stripped, by raw rate, ≥5 starts

| raw win% | n | residual | | raw ITM% | n | residual |
|---|---|---|---|---|---|---|
| 0-10% | 27,574 | +0.79 | | 0-20% | 7,403 | −0.45 |
| 10-20% | 24,437 | −0.79 | | 20-35% | 15,236 | +0.05 |
| 20-30% | 15,292 | −0.91 | | 35-50% | 19,229 | +0.38 |
| 30-40% | 4,728 | −0.80 | | 50-60% | 15,576 | +0.17 |
| 40-50% | 2,380 | +1.42 | | 60-70% | 10,325 | −1.07 |
| **50-60%** | 991 | **+4.46** (se 1.48) | | 70-75% | 2,431 | +0.15 |
| **60%+** | 710 | **+10.59** (se 1.63) | | 75-80% | 1,779 | +0.62 |
| | | | | 80-90% | 3,154 | +0.03 |
| | | | | 90%+ | 979 | +2.17 (se 1.47) |

- **ITM%:** flat within noise from 20% to 90%. Shrinkage plus the linear
  terms are doing the job.
- **Win%:** flat to 40%, then **rising steeply**. It is a convex tail, not a
  step.

#### Threshold indicators, level-stripped (≥5 starts, race-clustered)

"Flex" means linear shrunk win%, shrunk ITM%, wins and starts, **plus decile
dummies of both shrunk rates**.

| indicator | no controls | linear career controls | flex | flex + 5-start ITM rate |
|---|---|---|---|---|
| win ≥ 50% | +7.18 (z 6.7) | +8.62 (z 6.7) | **+5.07 (z 3.1)** | +5.03 (z 3.1) |
| ITM ≥ 75% | +0.61 (z 1.0) | +0.39 | −0.20 | −0.29 |
| either | +1.01 (z 1.7) | +0.94 | +0.05 | −0.03 |

The results are the same with a 50-bin level strip.

#### Is 50 / 75 a bright line? No.

- **Local contrast just above vs just below** (flex controls):
  - win% in [40%, 60%): above 50% is **−3.20pp (z −1.1)**. No jump.
  - ITM% in [65%, 85%): +0.13pp (z 0.1).
- **Threshold perturbation** (indicator given flex):

| win% ≥ | 35% | 40% | 45% | **50%** | 55% | 60% |
|---|---|---|---|---|---|---|
| step | +2.90 | +2.48 | +4.14 | **+5.07** | +7.52 | +7.38 |

| ITM% ≥ | 60% | 65% | 70% | **75%** | 80% | 85% |
|---|---|---|---|---|---|---|
| step | −2.33 | −2.01 | −0.28 | **−0.20** | −0.43 | +1.47 |

  The win effect grows smoothly with the cut. That is the signature of a
  tail, not a threshold.
- **Minimum starts** (OR rule, flex): ≥3 +0.07, ≥5 +0.05, ≥8 +1.62,
  ≥10 +3.01 (z 2.0). This drifts up only as the cell shrinks toward the
  high-win horses.
- **The decisive check:** add a smooth cubic in **raw** win% to the flex
  controls, and the win ≥ 50% "step" goes from +5.07 to **−0.80pp (z −0.4)**
  (−0.72 with every confound control added). The whole effect is the smooth
  shape of raw win%, which the model sees only through a shrunk, linear,
  negatively-weighted term.

#### Oracle vs placebo

Within-race shuffle of the indicator, 40 draws. Horses with <5 starts get no
offset.

| indicator | 3×3 | 5×5 | 10×10 |
|---|---|---|---|
| **win ≥ 50%** | +0.164 vs +0.004, **z +5.64** | +0.189 vs −0.007, **z +7.09** | +0.214 vs +0.013, **z +5.15** |
| ITM ≥ 75% | z +0.36 | z +0.65 | z +1.22 |
| either | z +0.08 | z +0.60 | z +1.38 |
| raw ITM%, continuous (reference) | z −0.15 | z −0.92 | z −1.01 |

The win cell separates from its placebo at every resolution, but the absolute
bound is small: **+0.16 to +0.21pp top-pick ITM**, because only 1,701 horses
are in it.

#### Redundancy

| win ≥ 50% controlling for | step |
|---|---|
| flex career controls | +5.07 (z 3.1) |
| + `last_race_won`, `last_3_avg_finish`, `last_race_finish_pos`, 5-start ITM rate | +5.03 (z 3.1) |
| + Gap #11 / Test 1 window directions and last-race class/purse moves | **+4.74 (z 2.9)** |
| + smooth cubic in raw win% | **−0.72 (z −0.4)** |

- **Not recent form.**
- **Not Gap #11** — the one Kel-Co result that is not a Gap #11 restatement.
- **Not captured by the shrunk features as the model uses them.** Entirely
  captured by a smooth function of raw win%.
- **Distinct from Gap #9's "consistent good form" cell.** That cell is
  recent finish-position variance; the 5-start ITM rate control does not
  touch this effect.

**Where the problem is not.** The shrunk value is a good win-probability
estimate:

| raw win% | 0-10 | 10-20 | 20-30 | 30-40 | 40-50 | 50-60 | 60+ |
|---|---|---|---|---|---|---|---|
| actual win rate today | .103 | .119 | .146 | .169 | .203 | .268 | .338 |
| shrunk value the model sees | .083 | .130 | .172 | .214 | .233 | .278 | .303 |

So **shrinkage is roughly right**, only slightly too strong at the top. The
miss is in how the fitted model **uses** it: a linear term with a negative net
coefficient, alongside a correlated ITM term. The HW residual is not largest
at the fewest starts (5-7 starts +5.6, 8-11 +6.2, 12-19 **+12.5**, 20+ +6.5),
which also argues against over-shrinkage as the cause.

#### Magnitude vs Kelsey's +10%

| cell | mean `p_fund` | actual ITM | level-stripped | step given flex |
|---|---|---|---|---|
| win ≥ 50% | 56.4% | 62.6% | +7.02pp | **+5.07pp = +9.0% relative** |
| ITM ≥ 75% | 56.1% | 56.0% | +0.56pp | −0.20pp = −0.4% |
| either | 55.7% | 55.9% | +0.92pp | +0.05pp = +0.1% |

The win cell's +9% relative uplift is numerically close to Kelsey's +10%, but
the units differ: Kelsey's is on his rating, a purse value, and this is on
P(ITM). It is not a replication. And the shape is wrong for his rule: it
keeps rising past 50%, with no step there.

#### Per track and year (win ≥ 50%, given flex)

| | CT | DED | ELP | GP | MNR |
|---|---|---|---|---|---|
| step | +4.83 (z 1.9) | +6.42 (z 1.4) | +8.48 (n 29) | +3.94 (z 1.4) | **+8.80 (z 2.6)** |

| | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| step | +2.74 | **+10.10 (z 3.2)** | +3.76 | +3.12 |

The sign is positive at every track and in every year. Individually only MNR
and 2024 clear z 2. There is no track concentration of the kind the brief
anticipated (CT vs GP): both are about +4 to +5pp.

The OR rule is null at every track (−1.08 to +1.38pp, all |z| < 0.5).

#### Verdict

| question | answer |
|---|---|
| Threshold at 50% win / 75% ITM? | **No.** No discontinuity at either line. Perturbation is smooth, and a cubic in raw win% absorbs the whole step. |
| ITM ≥ 75% premium? | **Null.** Shrinkage plus the linear treatment already capture it. On the ITM side, modern shrinkage solved the problem Kelsey noticed. |
| Win ≥ 50% premium? | **Real as a residual (z 3.1 given flexible controls), oracle beats placebo at 3×3 / 5×5 / 10×10, but it is a smooth tail, not a step.** |
| Kelsey's +10% | Numerically similar (+9% relative on P(ITM)), but on a different quantity and with the wrong shape. |
| Already captured? | Not by the shrunk features as the model uses them, not by recent form, not by Gap #11. |

**Recommendation:** Kelsey's Rule 3c doesn't hold up as a threshold rule. Do
not build threshold indicators.

**Open lead — a representation finding, not a build.** The model
under-weights the top of the raw career win-rate distribution. That comes from
how the fitted model combines three correlated career terms (a negative net
win% coefficient), not from the shrinkage itself. It sits in the same family
as Gap #11 Step 3's deadband and Test 1's `purse_change_from_last` lead:
the information is present but at a scale or form the model can't use.

It is worth a pre-registered look, but the bound is small: +0.2pp top-pick
ITM in-sample, n 1,701, and only one year and one track individually
significant. **Post-hoc disclosure.** The ≥50% win indicator (and the ≥75% ITM one)
was pre-registered by Kelsey's rule, so its z 3.1 stands as a test of the
claim. The *smooth-tail* reading was reached only after seeing the
threshold-shift table and the cubic-absorption check. It is post hoc, and a
test of it should be pre-registered.

### Kel-Co diagnostics — closing summary (2026-09-29)

| test | Kelsey's claim | result |
|---|---|---|
| **1** (`38be4bb`) | purse beats claiming price as the class measure | **No clean winner; the answer depends on the cell.** The tier ladder wins at home across race families. Purse wins only for horses whose window was run at other tracks in other race types (13%). The pooled "purse wins" (z −12) was a Simpson-style artifact of one global fit. |
| **2** (`f2e841e`) | the Established Class Rating's dropdown magnitude predicts | **The signal is real (+3.01pp/sd, z +20.3) but not Kelsey's.** It decomposes exactly into form × window purse, and the product adds nothing (z 1.9). After Gap #11 window directions and window ITM rate, the oracle is null. Kelsey's top-rated horse is a worse pick than the model's (58.9% vs 66.2% board hit). |
| **3** (this commit) | a +10% premium at 50% win / 75% ITM consistency | **The threshold rule fails.** The ITM side is fully handled by shrinkage. The win side is a real under-rating shaped as a smooth tail, not a step, and it is **independent of Gap #11**. |

**What the three tests leave behind:**
- **No Kel-Co feature should be built.** None of the three constructions
  adds anything beyond what is already known.
- **Tests 1 and 2 independently confirm** that the live base model is
  missing Gap #11's look-back class signal. That strengthens the case for the
  Gap #11 build, and it does not open a new one.
- **Two open leads, neither urgent.** Both are representation questions
  about features already in the model — the information is present, at a
  scale or form the model can't use. That is the same class of problem as
  Gap #11 Step 3's ±3.0 deadband finding.
  1. **`purse_change_from_last` (Test 1).** On same-track claiming →
     claiming starts, the last-race purse move the tag does not explain still
     leaves −2.06pp/sd (z −10.6), although the feature is live at rank 11. It
     is a raw, heavy-tailed percentage change. Not controlled for, not
     oracle-tested.
  2. **The career win-rate tail (Test 3).** Horses above ~45% raw career
     win rate are under-rated, rising steeply. This comes from how three
     correlated career terms combine (shrunk win% has a negative net
     coefficient), not from the shrinkage itself. In-sample bound about
     +0.2pp top-pick ITM.

Scripts are session scratch, not committed: `k3_pre.py`, `k3_test.py`,
`k3_follow.py`; they reuse `kc_lib.py`, `kc_oof2.pkl` and `k2_ecr.pkl`.

No features built, no model retrained, neither reranker touched,
`card_picks.py` and Piece 4 untouched, nothing shipped. The database was
opened read-only.

## Sung & Johnson 2007 diagnostics (2026-09-30)

Two read-only checks prompted by Sung & Johnson, *J. Prediction Markets* 1(1)
43-59 (one-step vs two-step conditional logit). Production model
`dpv1.3.0-5track`, 5 training tracks, 2022+. Nothing retrained, no model or
reranker touched, database opened read-only. Scripts are session scratch
(`sj_diag.py`, `sj_conv.py`).

### Investigation 1 — how y_pred is produced

**It is two-step, but not Sung & Johnson's two-step.** Three differences:

| | Sung & Johnson | DPv1 (`train_dpv1.run_fold`) |
|---|---|---|
| fundamental | conditional logit on the winner (within-race softmax) | **binary per-entry logistic on ITM** (`FundamentalModelITM`), no within-race normalisation |
| market input | log P(win) from the tote | logit of **Harville P(ITM)** built from tote win odds |
| blend | `exp(α·log Pm + γ·log Pf)/Z`, within race | `sigmoid(α·logit Pf + β·logit Pm + γ)`, per entry, plus intercept |
| blend fit on | separate holdout | CV: blend fit on the **validation year itself** (3 params, mildly in-sample). Shipped artifact: blend fit on the **same rows as the fundamental** (in-sample p_f) |

The market is **not** one of the 94 features, so S&J's one-step
multicollinearity (market flipping fundamental signs) cannot occur here.

**Blend coefficients** (DPv1 naming: α = fundamental, β = market):

| fit | α fund | β mkt | β/α raw | β/α in SD units |
|---|---|---|---|---|
| fold 2023 | 0.079 | 0.801 | 10.1× | 20.3× |
| fold 2024 | 0.132 | 0.763 | 5.8× | 11.8× |
| fold 2025 | 0.070 | 0.781 | 11.2× | 22.0× |
| fold 2026 | 0.077 | 0.753 | 9.7× | 20.6× |
| **shipped** | **0.102** | **0.771** | **7.6×** | — |
| S&J UK | 0.139 | 0.780 | 5.6× | — |

The raw ratio looks close to S&J's, but it isn't comparable: sd(logit Pm)
≈ 1.6 against sd(logit Pf) ≈ 0.8. In SD units the market carries **12-22×**
the fundamental's weight. The shipped α (0.102, fit in-sample) sits inside
the fold range, so the in-sample blend fit has no practical effect. It is
still a methodology wart.

**S&J's exact form, refit on out-of-fold predictions** (within-race
conditional logit, 17,678 races, regressors log p_mkt_win and logit p_fund):

| stage | market coef (t) | fundamental coef (t) |
|---|---|---|
| winner | 1.108 (84.3) | **−0.028 (−1.5)** |
| 2nd given 1st | 0.793 (63.0) | 0.045 (2.5) |
| 3rd given 1st, 2nd | 0.631 (50.1) | 0.076 (4.1) |

**Given the tote, the fundamental carries no win information.** Its whole
contribution is at 2nd and 3rd, which is where Harville's win→place mapping
is known to be miscalibrated. This independently confirms Phase 4D (91% of
the edge was Harville recalibration). S&J's UK fundamental reached t=3.1 on
the *win*. Ours does not.

**Sign check, fundamental coefficients.** Each numeric coefficient was
compared with its within-race marginal correlation with ITM (level effects
stripped) and with a within-race conditional-logit refit.
- **Expected collinearity flips, no action needed:** `career_win_pct_shrunk`
  (−0.168, offset by `career_itm_pct_shrunk` and `career_wins`; same sign in
  the conditional logit), `last_race_won` (−0.072, conditional on finish pos
  and class change, consistent with Doug's note), `trainer_starts_30d`,
  `trainer_at_other_tracks_winrate`, `blinkers_change_flag` /
  `is_first_time_blinkers` (an offsetting pair). All small, or explained by a
  correlated partner.
- **`last_race_beaten_lengths` (+0.085): the sign is correct, the feature is
  mislabelled.** `entries.beaten_lengths` is the chart's per-horse margin
  **ahead of the next finisher**, with the winner forced to 0 and the last
  horse NULL. Mean by finish position: 0, 2.19, 2.22, 2.69 … 4.74 at 8th.
  NULLs per position match the count of races where that position is last.
  It is **not** lengths behind the winner. `card_picks` labels it "closeness
  to winner". The real closeness-to-winner signal (the cumulative sum) is
  not in the model. Some values are ≥50 (274 rows, probably eased or DNF
  sentinels). **Open lead #3:** a representation question, same class as the
  two Kel-Co leads.
- **68 of 226 preprocessed columns are race-constant** (field_size,
  class_score, claiming_price, distance, track bias, track/race-type
  one-hots). In a per-entry binary logit they only shift the race's base ITM
  rate and never reorder horses. That is not wrong for the ITM objective, but
  their large coefficients (`track_code__GP` −0.47, `field_size` −0.34) say
  nothing about ranking. Another 35 columns are exact or linear duplicates
  (`distance_yards`=`distance_furlongs`, `days_since_last_race`=
  `last_race_days_ago`, `lasix_first_time`=`is_first_time_lasix`, shared
  missing indicators). At l2=0.001 the split between them is arbitrary.
  That is harmless for prediction and meaningless for interpretation.

### Investigation 2 — explosion depth

**Production uses neither a winner-only nor an exploded logit.** It is a
binary logistic on ITM. That pools 1st/2nd/3rd as identical successes, which
is a *stronger* restriction than a depth-3 explosion (it also forces equal
scale across stages). The Watson-Westin test was never run, and depth "3"
follows from the ITM target choice. It was not validated.

The test was run anyway, on the production design matrix (shipped
preprocessor, 22,760 races with clean 1-2-3, ≥5 finishers, scratches out),
using a rank-ordered conditional logit. **Identifiable K = 123, not 94:** 94
features → 226 columns, minus 68 race-constant and 35 collinear. All fits
converged (rerun to 20k iterations; LL unchanged to 0.02).

| test | χ² | df | crit 95% | pool? |
|---|---|---|---|---|
| E=2: P12 vs S1+S2 | 535.4 | 123 | 149.9 | **no** |
| E=3: P123 vs P12+S3 | 701.0 | 123 | 149.9 | **no** |
| E=3: P123 vs S1+S2+S3 | 1236.4 | 246 | 283.6 | **no** |
| E=2, Benter scale factor λ₂ | 341.0 | 122 | 148.8 | **no** |
| E=3, scale factors λ₂, λ₃ | 784.9 | 244 | 281.4 | **no** |

At df=94 (crit 117.6) the answer is the same. Fitted scales are λ₂=0.79 and
λ₃=0.65, the usual "lower places are noisier" pattern. Correlations of the
stage coefficient vectors: S1-S2 0.71, S1-S3 0.89. **The coefficient
*shape* differs by stage, not just its scale.** Pooling is rejected at every
depth. With 22.7k races the test is very powerful, so this answers "are the
β equal?" and not "would pooling predict better?".

**Practical check** (train <2025, test win LL on 7,749 races in 2025-26,
paired per race against depth 1):

| depth | Δ win LL/race | z |
|---|---|---|
| 2 | +0.0031 | +1.96 |
| 2 + λ | +0.0032 | +2.68 |
| 3 | −0.0029 | −1.28 |
| 3 + λ | +0.0010 | +0.61 |

Depth 2 with a scale factor is a small out-of-sample win, even though the
test rejects pooling (a bias-variance trade). Depth 3 is no better than
winner-only. For scale: depth-1 vs uniform is +0.180/race, so depth-2 adds
about 1.7% of that. **This bears on a conditional-logit *win* model, not on
the shipped ITM model.** It is not a retrain recommendation as it stands.

### What this leaves
- Blend: nothing to change. The market dominates more than in S&J's UK
  data, and the fundamental adds place/show calibration, not win
  information.
- New open lead: `last_race_beaten_lengths` semantics (see above).
- Methodology warts, low priority: the shipped blend is fit in-sample, and
  the fold blends are scored on the slice they were fit on.
- If a win-target conditional logit is ever built, depth 2 with λ₂ ≈ 0.78
  is the efficiency gain on offer. Depth 3 is not.

## Lo & Bacon-Shone / Ali 1998 diagnostics (2026-09-30)

Ali (1998) and Lo & Bacon-Shone (2008) show that Harville placement
probabilities are biased: they over-predict favourites for 2nd and 3rd and
under-predict long shots. L&BS correct this with exponents on the win
probabilities, `π^τ / Σπ^τ` for 2nd and `π^λ / Σπ^λ` for 3rd. This section
measures that bias on our corpus and asks whether the correction would help
Doug's tickets.

Read-only. Nothing was retrained, and no model, reranker or Piece 1-4 code
changed. The scripts are session scratch: `lo_lib.py`, `lo_tables.py`,
`lo_steps89.py`, `lo_super.py`, `lo_super_report.py`.

**A correction to the reconstructed brief.** The 0.79 and 0.65 in the
Sung & Johnson section are scale factors on the *fundamental* score (λ·Xβ),
not tote exponents. Fitting the real L&BS exponents to the tote gives
τ = 0.816 and λ = 0.659 on 2022+ (0.812 and 0.665 on 2023+). The published
values are 0.81 and 0.65. So the conclusion survives, but the stated reason
did not. The published values were used throughout, which makes the
parameters pre-specified.

### Two Harville roles, plus one on the price side

| | Where | What it does | Live effect |
|---|---|---|---|
| **Role 1** | `train_dpv1.market_p_itm` → `MarketModelITM.predict_p_itm`; live: `dpv1_runtime.harville_itm` | tote odds → Harville P(ITM) → blend input | **Fold evaluation only.** Live picks are fundamental-only (`card_picks` → `predict_card(use="fundamental")`, Phase 6C §4.2) |
| **Role 2** | `normalise_itm` → `invert_harville` → `simulate_race` (Plackett-Luce = Harville ordering) | P(ITM) → win strengths → finishing-order probabilities | Every exacta, trifecta and superfecta probability in `card_picks` and `ticket_ev` |
| Role 3 (note) | `ticket_ev` → `payout_model.pl_combo_prob(w_pub)` | the tote's Harville combination probability → payout curve | The price side. The curve was fitted empirically against about 99k real payoffs on Harville q, so the fit absorbs the bias. **Do not Lo-correct this input without refitting the curve.** |

Path (a) in this diagnostic corrects Role 1, path (b) corrects Role 2, and
"combined" corrects both. **If Lo were ever put into production, it would be a
change in two places (three, counting the payout curve), not a single
substitution.** Path (a) was dropped by agreement, because it cannot affect
live picks.

### Confirmed findings (pre-specified: published τ = 0.81, λ = 0.65)

Tote only, on 22,760 races (2022+, five training tracks, a clean 1-2-3, at
least five finishers). Horses are bucketed by favourite rank, in the shape of
Ali's Tables 2 and 3. z = (observed − predicted) / SE.

| | Σz² 2nd | Σz² 3rd | 1-2-3 order LL/race |
|---|---|---|---|
| Harville | **535** | **1035** | −4.783 |
| Lo | **71** | **83** | −4.741 |

The χ² 95% critical value is 18.3 at df = 10.

- **Harville matches Ali's pattern.**
  - For 2nd, the favourite is predicted at .262 against .216 observed
    (z −15.9).
  - For 3rd, ranks 1 and 2 have z of −13.6 and −13.7.
  - Ranks 4 to 9 are under-predicted by 4 to 13 SE.
- **Lo improves the fit 8 to 12 times, but it still fails χ².** The leftover
  pattern:
  - The favourite is still over-predicted for 2nd and 3rd (z −5 and −4).
  - Ranks 4 and 5 are slightly under-predicted.
  - Lo *introduces* a new bias at the long end. Ranks 9 and 10+ are now
    over-predicted for 2nd (z −3.5 and −3.0), where Harville was nearly
    right.
- **The result holds out of sample.** Fitting on 2022-24 (15,011 races) and
  scoring 2025-26 (7,749 races):

  | | Σz² 2nd | Σz² 3rd |
  |---|---|---|
  | Harville | 227 | 363 |
  | Lo, published values | 41 | 28 |
  | Lo, refit (τ .825, λ .660) | 46 | 28 |

  The order LL gain is +0.044 per race, and the parameter choice is
  immaterial.
- **Playable subset (field ≤ 11).** This is 98.3% of races, and the results
  are the same: 527 → 67 at 2nd, 1039 → 84 at 3rd.
- **Per track** (ranks capped at 8+; the critical value is about 15.5). Lo
  improves every track at both positions.
  - DED (110 → 17 at 2nd, 177 → 6 at 3rd) and ELP end up roughly calibrated.
  - GP falls from 162 to 14 at 2nd but is still 45 at 3rd.
  - CT (32) and MNR (31) still misfit at 3rd.

### Structural findings (from the pipeline trace)

- **Lo cannot change selection.**
  - Live picks are ranked by P(ITM), and the `ticket_ev` menu by simulated
    P(win).
  - Both inversions reproduce P(ITM) exactly and keep the horses in the same
    order.
  - So the top 3 is the same under Harville and Lo by construction. Hit rates,
    and where the actual top 3 land, cannot move.
- **Lo only redistributes probability among orders *within* a set.** Once
  each horse's P(ITM) is pinned, the probability that a given set of three
  fills the top three barely depends on the ordering model.

### Operational findings

Out-of-fold `p_fund` from 17,651 fold races (2023+, field 4 to 11) was run
through the live pipeline: `normalise_itm`, then either production
`invert_harville` or the Lo inversion (both solve to about 1e-11), then exact
ordering probabilities. These results are **pre-reranker**, because the fold
predictions do not include the PP reranker.

**A: baseline.**
- The 1,2,3/1,2,3/1,2,3/ALL ticket hits in **11.3%** of races (SE 0.24%).
- By track: MNR 13.1%, CT 11.8%, GP 11.4%, DED 9.5%, ELP 6.7%.
- By field size, the hit rate falls from 44.6% with four runners to 4.2%
  with eleven.
- Where the actual top-3 horses land: 56.5% at model ranks 1-3, 14.1% at
  rank 4, 11.3% at rank 5, and 18.0% at rank 6 or worse.
- A rank-4 horse only rescues the ticket by finishing *4th*. The ALL leg
  covers 4th place; it does not cover a top-3 horse the model missed.

**B: path (b) calibration** (binned by Harville decile)

| ticket | observed | Harville | Lo | Σ\|pred−obs\| H → Lo | log-loss H → Lo |
|---|---|---|---|---|---|
| Superfecta 1,2,3/…/ALL (= trifecta box top-3, same event) | .113 | .096 | .095 | .175 → .183 | .3320 → .3322 |
| Exacta box, top 2 | .145 | .117 | .127 | .285 → **.190** | .4025 → .4000 |
| Exacta box, top 3 | .337 | .283 | .302 | .536 → **.351** | .6148 → .6102 |

- **Superfecta box: no operational value.** The Lo probability is 0.99×
  Harville in every decile, as the structure predicts.
- **Exacta boxes: a real improvement.** Lo cuts calibration error by about
  35%, improves log-loss, and raises probabilities by 5-9%. It still falls
  10-13% short of observed.
- **Harville *under*-predicts every ticket,** at every decile and on every
  track except ELP. That is the opposite of what the favourite-bias story
  predicts. Open lead 1 below explains why.
- **Bet-or-pass decisions are unaffected.**
  - Under the payout curve, the superfecta EV changes by a median of $0.03
    on a median $2.40 ticket.
  - The sign flips in 153 of 17,382 races (0.9%), spread evenly across
    deciles, so the effect is immaterial.
  - The 4th-place stage used λ, because L&BS publish no 4th-place parameter.
    That is an assumption, but it does not affect the hit probability.

### Exploratory findings

- **Three-parameter Lo with a win exponent.** Fit on 2022-24, it gives
  a = 1.095, τ = .825, λ = .660.
  - It fixes the favourite-longshot bias at the win stage: the win-stage Σz²
    on 2025-26 drops from 39.8 to 11.3.
  - It also removes most of the favourite's leftover misfit at 3rd.
  - It adds only +0.002 per race of order LL on top of Lo's +0.044, so it is
    marginal.
- **Bullring tracks (CT, MNR) still misfit at 3rd under Lo.** This may be the
  track-level effect that L&BS describe. It has not been tested.

### Post-hoc

- **Candidate win-stage mechanism.** Both constructions use the tote's own
  win probability. That probability under-predicts the favourite (.395
  observed against .374 predicted) and over-predicts long shots, which the
  two-parameter Lo cannot absorb. The three-parameter fit supports this, but
  it is a *candidate* mechanism, not a finding.

### Open leads (new, not investigated)

1. **Fundamental temperature calibration** (recommended post-DED
   follow-up). After normalisation, the fundamental P(ITM) is too flat:

   | model rank | 1 | 2 | 3 | 4 | 5 | 6+ |
   |---|---|---|---|---|---|---|
   | observed | .647 | .556 | .493 | .424 | .343 | .219 |
   | predicted | .625 | .537 | .473 | .417 | .358 | .241 |
   | z | +6.2 | +5.1 | +5.3 | +2.0 | −4.0 | −11.2 |

   - Every ticket built on the top picks inherits this flatness. It is the
     probable driver of the 15% superfecta under-pricing.
   - Lo cannot touch it, because the inversion pins P(ITM).
   - A sharpening correction applied before `normalise_itm` would address it.
   - Caveats: this is post-hoc and pre-reranker, and the PP reranker may
     already correct part of it.
2. **`ticket_ev` calibration conflict.** `ticket_ev` prices about 50% of these
   superfecta tickets as +EV on the fundamental. That conflicts with the
   −28.6% realised from indiscriminate betting quoted in `card_picks`. This is
   flagged only. It is a payoff question, separate from Lo.

Carried forward from earlier sections:
- `purse_change_from_last` representation (Kel-Co Test 1)
- the career win-rate top tail (Kel-Co Test 3)
- `last_race_beaten_lengths` semantics (Sung & Johnson)

### For future readers

The Lo correction is theoretically correct. It dramatically reduces
Harville's placement-calibration bias, in and out of sample, on every track.
**It does not, however, translate into an operational improvement on Doug's
primary bet.** The superfecta box is invariant to the ordering model by
construction. The exacta improvement is real but secondary.

**A Lo-based production change is not recommended.** The valuable result of
this diagnostic is open lead 1, the fundamental's under-confidence. A
temperature-calibration investigation is recommended as a post-DED follow-up.

## ticket_ev calibration (2026-09-30)

This section follows up the open lead flagged in the Lo & Bacon-Shone
section (`3cf84e8`). It extends **Phase 6A**
(`PHASE_6A_PREDICTION_RUNNER.md`, `phase6a_validation.json`), which had
already backtested `ticket_ev`'s default menu over 14,517 out-of-sample races.
On that menu, the fundamental model returned **−28.6%** on all tickets and
**−34.0%** on +EV tickets only, and Phase 6A concluded the +EV filter has
negative information content.

**There was no conflict to resolve.** The −28.6% is ROI on *every* ticket in
the default menu. The ~50% +EV share is the *fraction* of tickets the tool
labels positive. The two numbers measure different things, and Phase 6A had
already reported the +EV subset doing worse.

What was new here: Doug's own ticket structures, DED (loaded 2026-09-18,
after Phase 6A), deciles of predicted EV, and a breakdown of where the error
comes from.

Read-only. `ticket_ev`, the payout curve, `card_picks`, the model and the
rerankers are all untouched. Scripts are scratch: `tev_backtest.py` and
`tev_report.py`.

### How ticket_ev works

- **EV formula.** EV = Σ_c p(c)·v(c) − cost.
- **Probability p(c).** P(ITM) goes through `normalise_itm`, then
  `invert_harville`, then a Plackett-Luce simulation.
  - The P(ITM) source is set by `--use`, which defaults to `auto`: **the blend
    when the card has odds, otherwise the fundamental model**.
  - Doug enters TwinSpires morning-line odds, so he most likely gets the
    blend, with the **morning line standing in for the tote** in the market
    input.
- **Payout v(c).** This is an empirical curve,
  `log(payoff/base) = a + b·(−log q) + c·log(n_combos)`, fitted per (wager,
  track) on 99k real payoffs, with smearing, bias and field-size corrections.
  - q is the public's Plackett-Luce probability, computed from the card's
    odds. On Doug's cards those odds are the morning line, again in place of
    the tote.
  - The curve has no explicit pool, takeout or breakage model. All of that is
    implicit in the fit.
- **Without odds, exotic tickets are not priced at all.**

### Method

- **Corpus.** The 17,651 fold races used in the Lo & Bacon-Shone section
  (2023+, field size 4-11, a clean 1-2-3), with out-of-fold `p_fund` and the
  blend `y_pred`. The probability chain is replicated exactly; the
  Plackett-Luce probabilities are computed in closed form rather than
  simulated.
- **Doug's structures.** "Subset" is an assumption: model ranks 4-7 or 4-9.
  - S_ALL: 1,2,3/1,2,3/1,2,3/ALL, fields of 7 or fewer.
  - S_SUB4: 1,2,3/…/ranks 4-7 ($2.40), fields of 8-11.
  - S_SUB6: 1,2,3/…/ranks 4-9 ($3.60), fields of 10-11.
  - E_BOX2 and E_BOX3: exacta boxes of the top 2 and top 3, $1 base.
- **Realised returns.** Taken from `exotic_payouts`, rescaled to the ticket
  base. A ticket hits when it covers a winning combination; dead heats pay on
  each combination covered. Hits detected from finishing positions match
  hits detected from payoff rows in 198 of 198 smoke-test cases.
- **Limitation: final tote odds.** The backtest uses final tote odds on both
  the blend and the payout side. Morning-line history exists for only 268
  races, so **Doug's actual morning-line setup cannot be backtested**.
  Morning-line odds are noisier than the tote, so model-market disagreement
  would be larger and +EV labels more frequent, not more reliable.

### Data issue: exclude MNR from realised ROI

- On MNR hits, realised superfecta payoffs run at a **median 1.65× the fitted
  curve** (mean 1.95×). At every other track the median ratio is 0.74-0.96.
- MNR is also the only track where indiscriminate betting shows a profit
  (+28% to +45%).
- MNR is one of two tracks (with CT) whose superfecta rows are all
  `$1.00 Superfecta`. This is probably a payout-curve fit or base-amount
  labelling problem specific to MNR. It is **not investigated (open lead)**.
- The headline numbers below exclude MNR, and they are also shown without the
  three largest payoffs, because superfecta returns are tail-dominated.

### Results: all tracks except MNR

| Source | Ticket | All tickets | +EV only | −EV only | All, ex top 3 | +EV, ex top 3 | −EV, ex top 3 |
|---|---|---|---|---|---|---|---|
| fund | S_ALL (n≤7) | −22.5% | −27.7% | −18.3% | −28.4% | **−41.2%** | −22.5% |
| fund | S_SUB4 | −33.6% | −40.4% | −24.9% | −38.8% | **−49.5%** | −32.6% |
| fund | S_SUB6 | +2.2% | +11.5% | −13.5% | −32.6% | −38.2% | −51.0% |
| fund | Exacta box, 2 | −23.5% | −31.9% | −19.8% | −25.0% | −36.4% | −20.9% |
| fund | Exacta box, 3 | −23.2% | −29.2% | −18.8% | −23.8% | −30.7% | −19.4% |
| blend | S_ALL (n≤7) | −18.4% | −3.0% (n=242) | −19.0% | −21.0% | −31.4% | −21.7% |
| blend | S_SUB4 | −20.6% | −20.7% | −20.6% | −23.0% | −25.4% | −24.4% |
| blend | S_SUB6 | −17.5% | −22.3% | −12.8% | −25.5% | −31.6% | −28.8% |
| blend | Exacta boxes | −14.5% / −17.5% | 2 / 6 tickets | — | — | — | — |

The "ex top 3" columns drop the three largest payoffs in each set before
computing ROI.

**A. Phase 6A's finding generalises to Doug's structures.**
- With the fundamental model, +EV tickets do worse than −EV tickets on every
  structure, both raw and without the three largest payoffs. The one
  exception is S_SUB6 raw, which is carried by a single tail payoff.
- With the blend, the filter carries no information: S_SUB4 is −20.7% for +EV
  against −20.6% for −EV.
- The blend almost never labels an exacta +EV.

### Deciles of predicted ROI (fundamental, all tracks)

| Decile | S_ALL (n≤7) predicted → realised | S_SUB4 predicted → realised | Exacta box 2 predicted → realised |
|---|---|---|---|
| 1 | −63% → +16% | −61% → +10% | −69% → +5% |
| 5 | −17% → −3% | +2% → +24% | −32% → −13% |
| 8 | +52% → −11% | +98% → −32% | +17% → −6% |
| 10 | +501% → +1% | +738% → **−84%** | +268% → **−27%** |

**D. The filter does not just fail; at the top it inverts quality.**
- S_ALL is flat: realised ROI shows no trend while predicted ROI rises from
  −63% to +501%.
- S_SUB4 and the exacta box get *worse* as predicted EV rises.
- No EV threshold isolates a profitable subset.

### Mechanism

The decomposition is for superfectas pooled across Doug's structures, all
tracks.

| | Predicted ROI | Realised ROI | Hit rate, observed / predicted | Payout per hit, realised / model-expected | Payout curve on actual hits, realised / curve |
|---|---|---|---|---|---|
| fund +EV | +184% | −18% | **0.68** | **0.42** | 0.92 |
| fund −EV | −35% | −11% | 1.64 | 0.83 | 1.09 |
| blend +EV | +13% | −15% | 0.97 | 0.77 | 0.81 |

**C. Both factors contribute, and both are probability errors, not payout
errors.**
- **The payout curve is accurate where it matters.** On the combinations that
  actually hit, it is within about 8% for the fundamental's +EV set.
- **The fundamental's +EV tickets fail in two ways.**
  - (i) They hit 32% less often than predicted.
  - (ii) When they do hit, they pay 58% less than the model expected. The
    model puts its probability on long-priced combinations, but the hits come
    from the short-priced ones the crowd preferred.
- **Why this is not a contradiction.** The Lo & Bacon-Shone section found hit
  rates *under*-predicted in aggregate (the fundamental is under-confident on
  its top picks). +EV selects precisely the tickets where the model is *more
  bullish than the tote*. Across quintiles of model/tote hit-probability
  ratio, predicted ROI climbs from −48% to +397% while realised ROI stays flat
  at −7% to −21%. **Realised outcomes track the tote, not the model's
  disagreement with it.** The +EV filter is a "model disagrees with the
  crowd" filter, and the crowd is right. Phase 6A reached the same conclusion
  on the default menu.
- **The blend** has calibrated hit rates (0.97), but its expected payout per
  hit runs about 23% too high on its +EV tickets. Its +EV labels come from
  small disagreements that the takeout swamps.

### DED

| Source | Superfecta (Doug structures) +EV | Without largest payoff | Without top 3 | −EV |
|---|---|---|---|---|
| fund | +21.4% (52 hits, CI −46% to +133%) | **−21.6%** | **−38.7%** | −17.7% |
| blend | −20.0% | −24.6% | −31.9% | −9.7% |

**B. DED looks the same as the other tracks.**
- The fundamental's raw +21% is **a single $1,536 payoff**. Without it, +EV is
  −22%, worse than −EV.
- At DED, S_SUB4 (Doug's $2.40 ticket) returns −43% on +EV tickets
  (CI −72% to −5%) against −23% on −EV.
- Indiscriminate betting at DED returns about −10% to −34%, depending on
  structure and source.
- Nothing at DED supports trusting the +EV flag.

### Recommendation for DED (Oct 9)

1. **Doug should stop using ticket_ev's +EV label as a bet-or-pass filter.**
   Across every structure he plays, with both probability sources, on all
   tracks and at DED specifically, the +EV subset returns the same as or less
   than betting without a filter. With the fundamental, it is reliably worse:
   −41% against −23% on S_ALL, and −50% against −33% on S_SUB4, both without
   the top three payoffs.
2. **No EV threshold or decile is usable.** The highest predicted-EV tickets
   are the worst (S_SUB4 top decile: −84%).
3. **Operational rule: use ticket_ev for probability display only, not for
   bet filtering.** Its P(hit) column is informative. Its EV and +EV label are not.
4. **The EV numbers can be read as a disagreement gauge**, which is what Phase
   6A designed them to be. A large positive EV means "the model likes
   long-priced combinations the crowd does not", and historically the crowd
   has been right.
5. **Picks remain the product.** Model top-3 selection plus Doug's own review.
   Note that S_ALL in small fields is the cheapest structure to play (−18% to
   −23% ex-MNR).
6. **No bug was found in the EV formula.** It computes what it says it
   computes. The problem is that p(c) on long-priced combinations is not
   reliable enough to price against the tote. Nothing was changed before DED.

### Pre-specified vs exploratory

- **Pre-specified:** Doug's structures (with the subset taken as model ranks
  4-7 or 4-9), both sources, all-vs-+EV ROI, deciles, the DED slice, and the
  decomposition into hit rate and payout per hit.
- **Added after seeing the data:** excluding MNR, the "without top 3 payoffs"
  robustness check, and the model/tote-ratio quintiles.

### Open leads

1. **The MNR payoff scale.** Realised payoffs run 1.65× the fitted curve on
   MNR hits, and indiscriminate ROI there is positive. This affects
   `ticket_ev` pricing at MNR and any realised-ROI study that includes MNR,
   possibly including Phase 6A's numbers.
2. **The morning-line setup is unmeasured.** Doug's live EV uses the morning
   line on both the blend and the payout side. That could be logged
   prospectively at DED, alongside the final tote, to measure it.

## `purse_change_from_last` representation (2026-10-19)

The open lead carried from Kel-Co Test 1 ("is `purse_change_from_last` a
representation problem?"). Read-only investigation on the live model's own
out-of-fold predictions (`dpv1_fold_predictions.csv`, dpv1.3.0-5track Arm B,
137,908 rows, 2023-2026). Scripts and outputs:
`scripts_dpv1/diagnostics/purse_change/` (README there; `out/` is not
committed). Investigation run before the #15 label fix of the same day; the
scripts reproduce every number below on the fixed DB.

### Status: REAL, STABLE REPRESENTATION ERROR; CALIBRATION-HEAVY; RETRAIN ABLATION PRE-REGISTERED

### 1. How it is built

`(purse - prev_purse) / prev_purse` against the horse's most recent prior
start at any loaded track (`class_change_features.py`). Recomputed from the
DB it matches the stored feature on 100% of 269,650 rows. Training fills
NULL with the median (0.0) plus `__missing`, standardises (mean 0.051, sd
0.707 on the live fit) and uses one linear term, no clipping. Coefficient
**-0.197 per sd, |coef| rank 11 of 226**.

Training scope (2022+, five tracks, 179,126 rows, 13.2% NULL):

| quantile | 0.1% | 1% | 5% | 25% | 50% | 75% | 95% | 99% | 99.9% | max |
|---|---|---|---|---|---|---|---|---|---|---|
| value | -0.88 | -0.68 | -0.51 | -0.13 | 0.00 | +0.08 | +0.78 | +1.84 | +7.33 | **+62.3** |

Skew 31, kurtosis 1,881. Bounded at -100% below, unbounded above, so **the
sd is set by a few stakes jumps**: a 30% drop arrives as -0.39 sd, while the
Pegasus-type jumps (MSW/AOC/claiming into a $3M stake) arrive at +40 to +80
sd. Logit contributions: -0.5 → +0.15, +1 (double) → -0.26, +3 → -0.82,
+10 → -2.77, +50 → **-13.9**. 83% of the x > +3 tail is stakes races today;
the x ≤ -50% tail is mostly claiming / maiden claiming out of MSW, stakes and
allowance, and 25% of it ships (vs 9.5% overall).

### 2. Calibration by bucket (live OOF, raw `p_fund`)

| purse change | n | actual | pred | diff | z |
|---|---|---|---|---|---|
| ≤ -50% | 6,728 | .473 | .461 | +1.24pp | +2.2 |
| -50..-30% | 11,817 | .456 | .438 | **+1.82** | +4.6 |
| -30..-10% | 14,368 | .424 | .417 | +0.66 | +1.9 |
| -10..0% | 7,480 | .415 | .404 | +1.08 | +2.2 |
| 0 | 41,868 | .405 | .406 | -0.13 | -0.7 |
| 0..+10% | 10,232 | .408 | .429 | **-2.16** | -5.2 |
| +10..+30% | 10,695 | .372 | .406 | **-3.39** | -8.4 |
| +30..+60% | 7,932 | .335 | .369 | **-3.45** | -7.3 |
| +60..+100% | 4,376 | .326 | .335 | -0.93 | -1.4 |
| +1x..+3x | 3,821 | .292 | .283 | +0.94 | +1.5 |
| > +3x | 448 | .257 | .117 | **+13.96** | +6.1 |
| NULL | 18,143 | .352 | .357 | -0.53 | -1.9 |

S-shaped: drops under-credited, moderate rises over-rated, the stakes tail
crushed. Same shape on the card-style normalised P(ITM), and in every year
2023-2026 and every track except ELP. The blended (with-market) P(ITM) is
roughly calibrated across buckets: the market absorbs it. The odds-free card
P(ITM) Doug reads carries it in full.

**Residual slopes** (level-stripped in 20 `p_fund` bins, within-race
demeaned, race-clustered z; negative = the model over-rates higher values):
raw pct -0.75pp/sd (z -3.9); **log ratio -1.66 (z -11.4)**; capped pct
-1.69 (z -11.9); log ratio partial on raw pct -1.96 (z -10.7). In the core
range |x| ≤ 1 the raw term itself is under-used: -1.86pp/sd (z -12.7). Log
ratio by year -1.84 / -1.84 / -1.84 / -0.64 (2026, z -1.7); by track GP -1.52,
CT -1.97, MNR -1.96, DED -1.75, ELP -0.31 (n.s.). This is the Gap #11 Step 3
pattern: the information is in the model at a scale it cannot use.

**Kel-Co Test 1 revisited (same-track claiming → claiming, 35,767 rows).**
Test 1's "purse beyond tag" residual (-2.06pp/sd) **did not reproduce**: with
d2 = log purse move beyond the log tag move, -0.14 (z -0.5). My tag fit
explains far more of the purse move (R² 0.54 vs Test 1's 0.17), so the fit
population differs and this is a re-read, not a replication. What does
survive: the class-move magnitude as a whole is under-weighted. Log purse
ratio -2.55 (z -9.7), raw pct -2.55, log tag ratio -2.81 (z -10.7),
`class_score_change_from_last` -2.53 partial on d2. The lead is
representation of move size, not purse-specific information.

### 3. Logged DED cards

Horses whose largest negative card reason was "purse change vs last" in the
record run (card reasons are contributions relative to the race average, so
these are horses stepping up more than their field; mostly LAD/EVD claimers
into DED allowance): **31 horses, ITM 11 vs 6.6 expected (35.5% vs 21.2%),
z 2.0**, 0 wins. All DED logged horses run +4.2pp (33.9% vs 29.7%), so about
+10pp net. Same direction as the corpus; small sample.

### 4. Candidate representations

* **P1 (chosen by Doug for the retrain):** `purse_logratio_clipped` =
  clip(ln(purse / prev_purse), -ln 4, +ln 4), NULL where the raw feature is
  NULL. Symmetric up/down, the stakes tail capped at 4×, replaces the raw term.
* **P2 (deferred; its own experiment if P1 passes):** class tier move
  (clipped ±3) plus P1. Overlaps the unpromoted Gap #11 Step 3 features.

**Screen (not a retrain).** One-variable correction `y ~ offset(logit p_fund)
+ f(candidate)` fit on 2023-24, scored on 2025-26 (8,003 races). A correction
cannot remove the existing raw term, so this under-states a replacement:

| correction | log-loss Δ | top-pick ITM Δ | discordant up/down |
|---|---|---|---|
| raw refit | +0.8e-4 | +0.00pp | 8 / 8 |
| P1 clipped log | +0.8e-4 | -0.12 | 66 / 76 |
| P1 + >3x flag | -2.8e-4 | -0.17 | 83 / 97 |
| capped pct | +0.7e-4 | -0.19 | 56 / 71 |
| P2 tier move + log | -0.3e-4 | +0.39 (p≈0.045) | 128 / 97 |
| free bins (upper bound) | **-5.7e-4** | +0.32 (p≈0.16) | 185 / 159 |

Expect the main gain in calibration, not ranking. Measuring P1 with top-pick
ITM alone would likely read it as null (see Gap #8's warning).

### What happens next

Retrain ablation, rules committed before any arm trains:
`scripts_dpv1/_purse15/RULES.md` and `_purse15/eval_purse15.py`. Arm (a)
corpus cleanup only, arm (b) cleanup + P1, arm (a2) determinism re-run of
(a), compared with each other and with live on the same held-out rows and
cleaned labels. Live model unchanged.

### Retrain ablation results (2026-10-19)

Rules committed first (`40c0b6b`); full results in
`scripts_dpv1/_purse15/RESULTS.md`. Gate 0 (determinism) PASS. All three
comparisons pass Rules 1 and 2:

* **C1 live → (a) cleanup only:** +0.23pp top-pick ITM (p 0.012), 4/4 years,
  fund log-loss z -9.15. The cleanup earns its keep.
* **C2 (a) → (b) P1:** +0.06pp (p 0.70; 3/4 years on noise-sized deltas) but
  fund log-loss z -6.54 on every track and year, purse-bucket error 1.107 →
  0.874pp, stakes tail +14.4 → +4.3pp. **A calibration fix with no ranking
  effect**, as the screen predicted. It introduces one new error (drops of
  50%+ now over-credited, -2.35pp, z -4.2), DED top pick -0.36pp (n.s.), and
  overall own-decile calibration error is worse (0.497 → 0.556) while fixed-
  bin error is better.
* **C3 live → (b):** +0.29pp (p 0.068), fund log-loss z -9.72.

Nothing promoted; live unchanged. If P1 is pursued, a tighter lower cap
(e.g. -ln 2) would address the new big-drop error; that would be a new,
separately pre-registered arm.

**Decision (Doug, 2026-10-19): arm (a) PROMOTED as `dpv1.3.1-5track-clean`
(PHASE_6E promotion record); arm (b) HELD.** The over-corrected big-drop
bucket is the next step: a pre-registered arm (b2) with an asymmetric cap
(PHASE_6E follow-up #16). P2 stays deferred.

## Live configuration after the DED paired comparison (2026-11-01)

### Decision (Doug, 2026-11-01)

**Keep `dpv1.3.2-5track-stretch` with `pp-reranker-1.0` live (Config Y). No
rollback to `dpv1.3.0-5track`.** Nothing about the models, rerankers or code
changed.

Evidence: `tracking/DED_paired_comparison_2026-11-01.md` (commit `da2ea23`).
Five DED cards on 1.3.2 (10/23-10/30, 43 races, 370 starters), four arms
(1.3.0 / 1.3.2, each with and without the reranker), two scratch methods, and
the logged 1.3.2 record run reproduced row for row on every card. In short:

* 1.3.0 and 1.3.2 base models pick the same #1 in 41-43 of 43 races. 1.3.2 is
  slightly better calibrated on P(ITM). 1.3.0 with the reranker (as it ran
  live) was the weakest arm under both methods. No case for rollback.
* The reranker changed the #1 in 9 of 43 races: +1/-1 ITM, one winner either
  way. Its win-ROI deficit is the net of two races (10/24 R4 and R5). It
  lowered P(ITM) log loss by about 0.004 per starter on both base models and
  left P(win) calibration unchanged. Every interval crosses zero: too small
  to act on in either direction.

### Reranker review rule (written 2026-11-01, before seeing more data)

* **What counts.** A *qualifying race* is a scored DED race on
  `dpv1.3.2-5track-stretch` + `pp-reranker-1.0` where the reranked #1 differs
  from the base #1, both taken among the horses that ran (the nightly re-rank
  method). Counting starts with the **first card scored after DED 10/30**.
  The 15 changed races through 10/30 (the meet reranker tally in the nightly
  reviews) and the paired comparison have already been looked at, so they
  are excluded.
* **What is logged.** Nothing new is needed: `logs/scored_predictions.jsonl`
  already carries `base_p_itm`, `final_p_itm`, `rank` and the official
  finish for every scored horse. For each qualifying race, record the base
  #1 and reranked #1 (program, odds, official finish), and the race's P(ITM)
  log loss under base and under reranked, summed over starters.
* **When.** Revisit after **40 qualifying races** (about 200 scored races at
  the current rate of one change in five).
* **Judge on** #1 in-the-money rate and P(ITM) log loss. **Not on win ROI.**
* **Turn the reranker off only if both hold** over those 40 races: the
  reranked #1 is **clearly behind** the base #1 on in-the-money finishes,
  **and** P(ITM) log loss is no better than base.
* **"Clearly behind": SET 2026-12-01 (approved by Doug as written), at
  27 of 40.** Over the first 40 qualifying races, the reranked #1 has **at
  least 6 fewer in-the-money finishes** than the base #1 (15 points of 40;
  5 fewer is not enough). **"No better" on log loss:** the summed P(ITM) log
  loss over all starters in those 40 races is equal to or higher under the
  reranked probabilities than under the base. Both must hold.
  * **Official count:** the races, the two #1s and the probabilities **as
    logged** before post (`tracking/reranker_changes.csv`, `both_ran` = 1).
    Races are never re-judged with corrected inputs. From the first card
    built after the 2026-12-01 maintenance release the logged picks use the
    fixed speed reader; report races 1-27 (old reader) and 28-40 (fixed)
    separately as well as pooled. Decide on the pooled 40.
  * **Not blind, stated plainly.** This line was to be written before anyone
    tallied. It was not: the tally through race 27 (11/05-11/28) was seen
    first. Reranked #1 6 W / 17 ITM, base #1 8 W / 13 ITM; in the money only
    the reranked #1 10, only the base #1 6, both 7, neither 4. The corrected-
    speed re-run of the same races had been seen too (7 W / 17 ITM).
  * **Where 6 comes from.** If the two #1s were equally good and differed as
    often as so far (16 of 27), a deficit of 6 or more in 40 fresh races comes
    up by chance 13% of the time (5: 18%, 8: 6%). The number was not
    chosen from the current standing.
  * **What it means now.** The reranked #1 is 4 ahead, so the rule can only
    trigger if it loses the last 13 by a net 10 or more (under 0.1% by chance).
    In practice the reranker passes this review at 40. The review then says
    "not clearly worse", not "better".
  * **2026-12-10, at 33 of 40 (Doug):** the reranked #1 leads by 5 ITM
    (7 / 20 vs base 8 / 15) with 7 races left. One race can move the gap by
    at most 1, so at worst the reranked #1 ends 2 behind (5 - 7): the
    "clearly behind" condition (6 or more fewer ITM) **can no longer be
    met**, and the reranker cannot be turned off by this review. The
    remaining 7 races are still logged and reported, so the review closes
    at 40 as registered.
* **Input change inside the window (2026-11-04):** PP name matching is ON
  from the first DED card dated 2026-11-05 (PHASE_6E_LOGGING.md, "Input
  change, 2026-11-04"). Rows carry `name_matching` "on"/"off"; when the
  qualifying races are tallied, report the two parts separately as well as
  pooled.
* **RESULT 2026-12-18: the reranker review is CLOSED at 40; the reranker
  STAYS ON** (race 40 = DED 12/17 R4, graded at the 12/17 scoring;
  `tracking/reranker_changes.csv`, `tracking/DED_2026-12-17_review.md`).
  * Pooled 40, as logged (`both_ran` = 1): **reranked #1 9 W / 25 ITM, base
    #1 10 W / 20 ITM; summed P(ITM) log loss base 204.11, reranked 202.81.**
  * Races 1–27 (old reader): reranked 6 / 17, base 8 / 13, LL 137.37 →
    136.44. Races 28–40 (fixed reader): reranked 3 / 8, base 2 / 7, LL
    66.74 → 66.36.
  * Neither turn-off condition holds: the reranked #1 has 5 **more** ITM
    (the rule needs 6 or more fewer), and its log loss is 1.30 **lower**
    (the rule needs equal or higher). As registered, this reads "not clearly
    worse", not "better" (wins 9 vs 10; a 5-ITM gap in 40 is within chance).
  * Reranker #1 changes after race 40 are still logged in
    `reranker_changes.csv` for the record only (first: 12/18 R4); they are
    not review races. Model on HOLD; nothing changes.

### High-confidence #1 forward test (pre-registered 2026-11-06, before seeing more results)

* **Why.** A read-only backtest (`tracking/top1_roi.py`, 119 DED races
  10/10–11/05, all model versions) found the model's post-scratch #1 with
  P(ITM) over 60% was the only P(ITM) group in profit on win (+33.2%), place
  (+24.6%) and show (+7.2%), on 25 races. The 60% cut was chosen after
  looking at those results, and the sample is small. **The backtest is the
  reason for this test, not evidence for the rule.** It is not pooled into
  the result.
* **Rule.** In each DED race, take the model's #1: the horse with the
  highest logged P(ITM) (final value, after the reranker) among the horses
  that run, from the record run. If that horse's logged P(ITM) is **over
  0.60**, it gets a paper **$2 win** and a paper **$2 place** bet. A late
  scratch of the #1 passes the race to the next horse, which qualifies only
  on its own logged P(ITM). No other filter (odds, coverage, race type).
* **Logged.** `tracking/high_conf_top1.csv`, from **DED 2026-11-06** on:
  race, horse, P(ITM), model version, name matching, final odds, official
  finish, and the chart's $2 win and place payouts (0 on a loss). Qualifiers
  are written pre-race from the logged picks and graded at scoring.
* **When.** Review after **40 qualifying races** (about 10 cards at the
  rate of about four a card).
* **Judge on** win ROI and place ROI on the 40 races. Report the
  **over-4-1 subset** (final odds) separately. Also report hits and the
  two largest payouts so one long shot cannot carry the result unseen.
* **Pass mark: SET 2026-11-21, see "PASS MARK SET" below.** (Was: NOT YET SET.) Doug writes it here before the 40th
  qualifying race is scored and before anyone tallies the qualifying
  races. Until then this is tracking only and no real money follows it.
* **Over-4-1 subset: FINAL odds (decided 2026-11-15, Doug; CLOSED).** Kept
  as pre-registered on 11/06: "over 4-1" = final odds above 4.0 (exactly
  4-1 is out). The nightly reviews keep a morning-line column **for
  reference only**; it is not part of the test and is not judged. (Raised in
  the 11/14 review: after 17 races the two bases pick 3 horses each, 2 in
  common.)
* **OPEN: pass mark (Doug picks before race 40; 17 of 40 graded at
  2026-11-14).** Candidates drafted 2026-11-15 at Doug's request, below.
  **Caveat:** the bullet above says the mark is set "before anyone tallies
  the qualifying races"; the nightly reviews already show the running tally
  (17 races: 4 W, 10 ITM, win ROI −45.9%, place ROI −5.6%), and these
  drafts were written with it in view. To keep the mark from being fitted
  to those 17, every bar below is set from **expected values or break-even,
  computed at grading over the 40 races' own logged inputs**, not from the
  results so far. Numbers in brackets are what the 17 races' inputs imply
  when scaled to 40 races, for scale only.
  * **Expected values used.** Model ITM: sum of logged P(ITM) (17 races:
    11.2 expected vs 10 actual; at 40 ≈ **26.4, SD 3.0**). Model wins: sum
    of logged `p_win` (17: 4.4 vs 4; at 40 ≈ **10.4, SD 2.8**). Market wins:
    sum of 1/(final odds+1) (17: 6.4; at 40 ≈ **15.0**; includes the
    takeout overround, so it is a strict bar). The model's `p_win` on these
    horses averages 0.26 against the market's 0.37: **the crowd makes them
    stronger win favourites than the model does.** ROI: no pool model, so
    the bar is break-even (0%). Sampling error on a 40-race ROI, from the 17
    payouts: about **±16 points** (1 SE) for win and for place.
  * **A. Calibration (ITM).** Pass if #1 ITM ≥ model-expected ITM − 1 SD
    over the 40 [≈ 23 of 40]. Tests whether P(ITM) > 0.60 means what it
    says on the model's strongest picks. Says nothing about money.
  * **B. Place money, with an ITM guard.** Pass if $2 place ROI ≥ 0% **and**
    A holds. The bet the test would turn into. With SE ±16 points, a true
    −10% place ROI still passes about one time in four, so a pass is weak
    evidence; a fail is clearer.
  * **C. Win edge over the crowd.** Pass if #1 wins ≥ market-expected wins
    [≈ 15 of 40] **and** $2 win ROI ≥ 0%. The hardest bar: it asks the
    model to beat the odds board on the horses the crowd already likes.
  * Over-4-1 subset: reported separately under whichever mark is chosen,
    with its own counts; too few races (3 so far) to carry a pass mark of
    its own.
  * Doug writes the chosen mark (A, B, C or another) here, dated, before the
    40th qualifying race is graded.
* **PASS MARK SET 2026-11-21 (Doug; revised the same morning, before the
  11/21 races; 25 of 40 graded, the 3 logged 11/21 qualifiers R6/R8/R9
  ungraded).** This replaces the OPEN item above. It also replaces a first
  draft from earlier that morning, which had a hit-rate condition that was
  redundant (commit ea34fcb).
  * **Test 1 (the current test, to 40 qualifying horses).** It passes if
    the **$2 place ROI over all 40 is above 0%**. Win, show and the
    over-4-1 subset are reported, but they do not decide it.
    * **What a pass shows.** 25 of the 40 were already graded when this was
      set. They placed 17 times and returned $57.90 on $50 (place ROI
      +15.8%). The test passes if the last 15 return more than $22.10 on
      their $30, i.e. any place ROI better than −26.3% over those 15. **A
      pass only shows that the result has not collapsed. It is not evidence
      of an edge.** The deciding test is Test 2.
  * **Test 2 (decides; fresh horses only).**
    * **Start:** the first card after the card on which Test 1 passes.
      Qualifiers on the card that completes Test 1 are in neither test.
    * **Horses:** the next **60** high-confidence #1s. The qualifying rule
      is unchanged from this test: the model's post-scratch #1 (highest
      logged P(ITM) among the horses that run, from the record run) with
      logged P(ITM) **above 0.60**.
    * **Bets:** a $2 place bet on each, **paper only**. Logged pre-race and
      graded at scoring as now (`tracking/high_conf_top1.csv`, with a test
      label).
    * **Pass:** place ROI of **+5% or better** over the 60.
    * **Early stop:** after 30 horses, stop if the place ROI is below −20%.
    * **Reported, not judged:** the win and show lines.
    * **Frozen during the test:** no changes to the model, the reranker or
      the 0.60 threshold. Any change ends the test.
  * **If Test 1 fails, or Test 2 fails or stops early:** the model goes on
    hold, and HOLD_STATUS is written then. No `HOLD_STATUS` file exists
    yet.
  * **If Test 2 passes:** Doug and Claude discuss real bets. No money goes
    on it before that discussion.
* **DECISION 2026-11-22 (Doug): high-confidence place has no edge; Test 2
  CANCELLED.** This replaces the Test 2 and "If Test 2 passes" items above.
  * **Deciding evidence:** the out-of-sample check (`tracking/overlay_test.md`
    section 6, commit aeef260). The same rule on 1,055 out-of-sample races
    gave **625 $2 place bets, place ROI −17.1% (90% interval −23.0% to
    −11.2%)**. It is the same with Test 1's races and horses taken out
    (−16.7%). The model is calibrated on these horses (69% predicted, 68% in
    the money), but they are short-priced.
  * **Test 1 continues to 40 as pre-registered, for the record.** Its pass
    mark is unchanged and it is still graded at scoring. A pass is not
    evidence of an edge (as set on 11/21) and does not reopen Test 2.
  * **Test 2 is cancelled because of the out-of-sample result, not because
    of Test 1's outcome.** It was not started. No paper or real place bets
    follow from this rule, whatever Test 1 shows.
  * The "If Test 1 fails … HOLD_STATUS" item still applies as written for
    Test 1. Test 1 completing is still a condition for anything going live
    (see the 1.4 pass mark below).
* **RESULT 2026-11-29: Test 1 FAILED** (graded at the 11/28 scoring,
  `tracking/high_conf_top1.csv`). The last two were 11/28 R1 #6 Takethe Hint
  (#39, 2nd, $2.80 to place) and R2 #1 Play On Player (#40, 7th, $0).
  * **$2 place: $79.50 back on $80 over 40 bets, ROI −0.6%.** The pass mark
    was above 0%.
  * Reported, not judged: 15 W, 30 ITM (26.96 expected from the logged
    P(ITM)), 25 in the first two; $2 win $70.00 on $80 (−12.5%). Over-4-1
    on final odds: 4 bets, $6.40 place back on $8.
  * **Consistent with the out-of-sample −17.1% over 625 bets** (above). The
    model is roughly calibrated on these horses, but they are short-priced,
    so the place payouts don't cover the misses.
  * **Conclusion: there is no edge in betting the model's high-confidence #1
    to place. No more high-confidence place tests are planned.**
  * The five later qualifiers (11/28 R3, R4, R5, R7, R8) are graded in
    `tracking/high_conf_post_test.csv` only, for the record (3 W, 4 ITM;
    $10.20 place on $10). They are not part of Test 1 and change nothing.
  * **Open for Doug:** the pre-registered outcome above ("If Test 1 fails …
    the model goes on hold, and HOLD_STATUS is written then") has not been
    acted on. No HOLD_STATUS file was written and the live model and pipeline
    are unchanged (Doug, 11/29: no live-model changes this session).
  * **HOLD 2026-11-29 (Doug):** `HOLD_STATUS.md` written. The hold is a
    status only: no real-money bets on model signals. The live model, the
    DB, the runbook, the pipeline and the card builds are unchanged.
* **Inputs inside the window.** Name matching is ON for all of it (from
  11/05). The starter-allowance loader fix (`bb5b1a5`) changes race-type
  input from DED 11/07, the first card loaded after it (11/07 has no
  "Alw …s" race). The 11/06 R4 relabel
  was done by hand before the run. Any model or reranker change ends the
  window; report the parts separately.

### Archive impact check: all charts into the live DB? (2026-11-29, Doug's decision; NOT loaded)

Doug, 11/29: every chart (the ~10,800 archive charts and all later hand
downloads) should end up in the LIVE DB, but first check what it does to the
live 1.3.2 model. The rule: if 1.3.2 ignores the extra tracks, load live; if
picks change, load nothing and report. Scripts are in
`scripts_dpv1/archive_impact/`; the scratch DBs are in
`D:/Benter Model_v2 Data/scratch_archive_impact/`.

* **The scratch load:** the archive went into a verified copy of the live DB
  (`archive.db`); `control.db` is an untouched copy.
  * 10,786 of 10,798 charts loaded, through `load_chart.py`'s own
    preflight, the same loader and the same count checks.
  * The one difference: a track not in the DB was created (24 of them),
    where `load_chart.py` would refuse.
  * The integrity check is OK. 12 charts failed and are in `known_gaps.csv`.
* **How 1.3.2 treats races at other tracks (from the code): it USES them as
  history. It does not skip them.**
  * **Speed figures** (`speed_figures_dpv1.py`, frozen pars
    `pars-v1-20261108`):
    * The par key includes the track.
    * A cell that isn't in the frozen version falls back to the frozen
      coarse cell for that track and surface, and there is none for a new
      track. So it is "insufficient" and the entry gets **no figure (NULL)**.
    * On the scratch copy: 1,110 timed cells not in the frozen pars, all
      insufficient, so **0 of the 653,918 entries at the new tracks have a
      speed figure.**
  * **Features** (`feature_builder_dpv1.load_raw` reads every entry at every
    track):
    * The other-track races become each horse's previous races, feeding
      `prev_*`, days since the last race, `career_*` counts and the
      win/ITM shares.
    * The trainer and jockey rates (30/90/365 days, at distance and surface,
      at other tracks, home track), the `field_*` career-start features and
      `horse_shipping_starts` all count them too.
    * The `track_code` one-hot is all zeros for an unknown track, so a race
      AT a new track scores with no track coefficient. That only matters for
      predicting there, not for DED cards.
    * The previous-race speed figure is NULL when the last race was at a
      new track.
  * **The PP bridge** fills only NULL slots ("the database always wins"):
    * Today a shipper's `career_starts`, `days_since_last_race`, last-race
      beaten lengths and so on come from the PP file.
    * With the archive they come from the DB, and only the NULL speed
      figure is still bridged.
    * The non-bridgeable `*__missing` indicators that fire today for a
      shipper ("looks unraced") switch off.
  * **The PP reranker** reads only `pp_entries_raw` (PP career starts, days
    off, races in 60 days, style, best speed) plus the base P(ITM). So it
    changes only through the base model.
  * **Name matching:** candidates are people with a charted start. The
    archive adds thousands of jockeys and trainers, so the PP-name
    resolution at future card loads can change ("ambiguous" goes up, and so
    does "core").
  * **The shipper flag** in `card_picks` counts prior starts at
    `TRAINING_TRACKS` only, so it does not change.
* **Rebuild of the last 6 DED cards (11/20–11/28) on the copies:**
  * The control copy (no archive) is done. It already differs from the
    saved live picks because of the post-scratch fields and a newer build:
    5 of 52 #1s, mean |ΔP(ITM)| 0.026. So the archive effect has to be
    measured against the control.
  * **The archive copy's feature build did not finish.** The session
    stopped it because the PC was critically low on memory (11.9 GB RAM; the
    copy has 982,111 entries, against 327,084 live). Not rerun.
* **Verdict: picks WOULD change; not loaded live (Part 2 not run).** From
  the code alone, the archive changes inputs for every DED horse with history
  at a new track, and the trainer, jockey and field features for many
  others. So 1.3.2 does not "ignore the extra tracks". The rule says load
  nothing.
* **The side-by-side streak (part C, 10 of 14):**
  * A live load would be an input change for most current horses.
  * The next full build would differ from the incremental side table on
    every affected entry, so the run would be a DIFF (streak reset to 0) or
    a `--reseed`, which doesn't count.
  * Either way the 14-night count restarts after a load. It needs a
    PHASE_6E input-change entry like any other.
* **DECISIONS 2026-11-29 (Doug, on the report above).**
  1. **The six-card comparison is not rerun.** The code check settles the
     rule's question. With the archive, 1.3.2 would see thousands of extra
     past races with no speed figures at the new tracks, and its "looks
     unraced" (`*__missing`) inputs would switch off for those shippers. 1.3.2
     was never trained on that, and 52 races could not settle it either way.
  2. **(SUPERSEDED 2026-12-04, see the note after this list.) The live load waits for 1.4.** When 1.4 goes live, ALL archive charts
     and every hand-downloaded chart go into the live DB at the same time,
     with one PHASE_6E input-change entry and one side-by-side streak
     restart. Until then the live DB stays as it is, and the side-by-side
     streak carries on from 10 of 14.
  3. **The inbox stays pointed at scratch `archive.db`.** That includes the
     DED 2022 gap charts (hand list ranks 1–4, 10, 11, 19, …). Those charts
     are not on disk anywhere on D:. They load into scratch as Doug downloads
     them, and live at 1.4 go-live.
     **Superseded 2026-12-04 for live-DB tracks** (see the note after this list).
  4. **Hand list:**
     * EVD 2023-08-10 is a permanent gap (image-only) and is removed from the
       list.
     * HCN/EUR are confirmed as Equibase codes from its own DED charts' Last
       Raced field, but their links are never tried, so they're shown as
       "unverified".
     * Ordered so that the first 100 rows are the best.
  5. **Build wide, test narrow** (replaces the 1.4-history / 1.5 questions):
     scoping in `tracking/build_wide_test_narrow_scoping.md`. Nothing built.
     The 1.4 test and pass mark are unchanged.

* **UPDATE 2026-12-04 (Doug): decisions 2 and 3 are superseded.** 1.4 FAILED on
  11/30, so "load everything live at 1.4 go-live" no longer applies. New rule:
  * Hand-downloaded or archive charts for tracks already in the live DB load live
    with `load_chart.py` as normal maintenance (checked backup, refusals, a
    PHASE_6E input-change entry each time).
  * Charts for other tracks stay in scratch until a model trained to use them
    passes its own test.
  * `process_inbox.py` routes each file by track, and its dry run shows the DB.
    Proved on scratch copies 12/04 (PHASE_6E).
  * Nothing was loaded live on 12/04. Details: `tracking/chart_archive/PLAN.md`
    section 20.

### 1.4 candidate (bundled 2026-11-08, not started)

Doug, 2026-11-08: the input changes below (four on 11/08, item 5 added
11/09) go into **one** candidate model, `dpv1.4`, in this order. They come out of "Queued after this". **None
of them goes live on its own.** All four need **one retrain** of the
current feature set on the changed inputs, then **a paired comparison
against `dpv1.3.2-5track-stretch`** (same cards, same starters; #1 W, #1 ITM,
P(ITM) log loss and Brier, as in `tracking/DED_paired_comparison_2026-11-01.md`)
before Doug decides. Each item also gets its own PHASE_6E input-change entry
when it is built, and an OFF switch that reproduces 1.3.2's logged runs.

1. **PP-date recency fix.** When a horse's last race in the PP is newer than
   its last race in the DB (last race at a non-corpus track, or a missing
   chart), use the PP's last-race date (`pp_entries_raw.pp_days_off`) for the
   days-off features (`days_since_last_race`, `last_race_days_ago`). Other
   last-race features stay as they are. Background: the missing-last-race
   tally, **42 flagged starters 11/04–11/07, ITM 18 vs 12.6 expected** (11/07
   review); on 11/07 two of the model's #1s (R5 Fierce Cat, FON; R7 Paynted
   Blue, SWF) were in this group. Validation as for name matching: OFF must
   reproduce the logged runs exactly; then ON vs OFF on the scored DED cards
   (how many horses change, P(ITM) log loss, Brier, #1 ITM).
2. **Point-in-time speed-figure pars (no look-ahead).** Par = median final
   time of the (track, surface, distance, condition) cell over races
   **before** each race's date, instead of over the whole corpus
   (`speed_figures_dpv1.compute_par_times`). Removes the look-ahead in the
   training rows and stops old figures moving when a chart is loaded (the
   11/07 load moved 41,311 figures; `PHASE_7_SCALING_PLAN.md` section 2).
   The cell-minimum and fine/coarse fallback rules need a point-in-time
   version too.
3. **Speed-figure formula fix (beaten lengths from cumulative margins).**
   `entries.beaten_lengths` is the chart's margin **over the next
   finisher**, not lengths behind the winner (Sung & Johnson diagnostics,
   open lead #3; PHASE_6E PP-bridge note). Today horse time = winner's
   final time + the horse's **own** margin over the horse behind it, so a
   5th-place horse 10 lengths behind the winner but a nose clear of 6th gets
   almost the winner's time. It should use the **cumulative** margin behind
   the winner: the sum of the margins of every horse that finished ahead of
   it. Decide at the same time
   whether `last_race_beaten_lengths` itself becomes lengths behind the
   winner (it would then match the PP bridge's Brisnet value).
4. **Feeder-track question.** Which non-corpus tracks the DED shippers come
   from should be added (seen so far: ARP, GIL, PRM, LS, ATO, BAQ, RP, SWF,
   FON, EUR, OP). Decide from a **read-only count** first: DED starters by
   last-race track, and how many of them item 1 already covers. Adding a
   track is a model-input change (track-keyed features would see races they
   did not see in training).
   * **Fetch-test findings (2026-11-14,
     `tracking/missing_last_race_fetch_test.md`).** The missing-last-race
     gap is in shippers from tracks we have no data for. DED 11/04–11/13,
     51 flagged starters in two groups (`tracking/missing_last_race_tally.py`):
     * **no-data tracks: 30 starters, 14 in the money vs 9.3 expected**
       (PRM 5, ARP 4, GIL 4, LS 3, RP 2, SWF 2, ten others once each);
     * data tracks (EVD/LAD late or truncated charts, one MNR): 21 starters,
       7 vs 6.5 expected, close to the price.
   * **Single-chart fetches can't fix it.** A fetched line from a no-data
     track gets no speed figure (no pars for the track; the par never
     borrows from another track), so the speed and class terms stay blank.
     Most of those horses' jockeys and trainers are also new to the DB. The
     model has never been trained on races from those tracks, so it needs the
     track's data in bulk, pars frozen with it and **a retrain**. On the 11/04
     test (data-track horses, charts on disk) loading the missing lines made
     log loss worse (0.554 → 0.619 line only, 0.590 whole chart), and every
     fetch night fell back to a full build in the incremental side-by-side.
     No nightly fetch step (Doug, 2026-11-14).
   * **Suggestion: move this item up in 1.4** (ahead of items 2–3), since it
     is where the measured gap is. Item 1 (PP-date days off) still covers
     days off for these horses in the meantime. The first step is unchanged:
     the read-only count of DED starters by last-race track over the meet,
     to pick the few feeder tracks (PRM, ARP, GIL, LS look first) whose
     charts would be loaded, with pars, before the 1.4 retrain.
   * **Scoping done 2026-11-22** (read-only, `tracking/feeder_tracks_scoping.md`,
     aeef260): 1,586 of 25,775 DED starters 2022–26 (6.2%) last ran at one
     of 55 no-data tracks; the top 10 are all on disk.
   * **DECISIONS 2026-11-22 (Doug; step 0 of the scoping plan).** Work runs
     on a scratch copy only. No changes to the live model, live DB, runbook
     or nightly pipeline.
     * **Tracks:** the top 10: RP, PRM, LS, OP, CBY, HOU, ARP, CD, GIL, IND,
       2022–2026.
     * **History only.** Feeder races are used as past performance for
       horses that ran there. The training races stay the current five
       tracks.
     * **Pars:** build point-in-time pars (item 2) first, and give the feeder
       tracks pars through them. No frozen `pars-v2`.
     * **Before loading,** fix the three parser gaps from the scoping (bare
       final time at GIL/SWF/ATO, the Fairmount "FanDuel" header, "One Mile
       And Forty Yards") and the breed issue (Arabian races carry entries).
     * **PASS MARK (pre-registered 2026-11-22, before any result).** The 1.4
       candidate passes only if, against 1.3.2 on the **same out-of-sample
       races**:
       1. it has better ITM log loss **overall**;
       2. it has better ITM log loss on the **no-data-shipper horses**
          (last race at a track with no data in the live DB);
       3. its calibration on those shippers is **closer to actual**
          (predicted vs actual ITM);
       4. it is **no worse on the rest** (horses whose last race is at a
          data track, and first-time starters).
     * **The overlay test is rerun and reported, but it does not decide.**
     * **Nothing goes live until the side-by-side streak passes and Test 1
       is complete.** A promotion still needs the PHASE_6E input-change
       entry and its own live load step (scoping plan step 8).
     * Progress: see "Feeder tracks: build log" in
       `tracking/feeder_tracks_scoping.md`.
   * **DECISIONS 2026-11-27 (Doug; after step 4, before step 5).** Recorded
     only; step 5 not started.
     * **FG turf +2.9 (PIT vs frozen, 2025-26): accepted** as the honest
       point-in-time result (the frozen pars' look-ahead). The rail-setting /
       course-change question is noted to look into later; it does not block
       step 5.
     * **Training window: train from 2023, with 2022 as history only** (2022
       races feed the features as past performance; no 2022 training rows).
       This is because PIT figures are thin in 2022 at EVD, LAD and the
       feeders. 1.3.2 trains from 2022-01-01 (`TRAIN_DATE_MIN`), so the
       comparison needs a **1.3.2 control retrained on the same window, in
       the scratch copy only** (1.3.2 config, frozen pars, no feeders, the
       candidate parser as already decided). Otherwise a difference could
       come from the window, not the feeders or PIT pars. The live 1.3.2 is
       not touched. With no 2022 training rows, the first fold that can
       validate is 2024, so the same-OOS-races rule uses **2024+ folds only**
       (the pre-registered 2025+ test window is unaffected).
     * **CONFIRMED by Doug 2026-11-27 (later):** the 1.3.2 control retrain on
       the 2023+ window, scratch copy only, compared on the 2024–26 folds; live
       1.3.2 untouched.
     * **PP suffix fallback** (4 LOST horses on the foreign-bred check):
       **approved by Doug 2026-11-27** as recommended in
       `tracking/feeder_tracks_scoping.md` ("Decisions 2026-11-27"); coded and
       tested on the scratch copy (`candidate_1_4/horse_resolve_cand.py`).
     * **Step 5 waits for Doug's go-ahead after the weekend.**
   * **THIRD ARM REGISTERED 2026-11-29 (Doug), registered before any 1.4
     result exists.** No 1.4 feature build, retrain or comparison had been run
     when this was written (feeder step 5 not started; only the scoping in
     `tracking/build_wide_test_narrow_scoping.md`).
     * **Arms** (all on the same 2023+ training window, 2022 as history,
       compared on the same 2024–26 fold OOS races):
       * **(A) control:** 1.3.2's config and frozen pars retrained on the
         2023+ window, no feeder history (as confirmed 11/27).
       * **(B) 1.4 with feeder-track history, exactly as already registered:**
         the 10 feeder tracks (RP, PRM, LS, OP, CBY, HOU, ARP, CD, GIL, IND),
         history only, PIT pars.
       * **(C) 1.4 with all-track history** from the wide scratch DB (every
         archive chart and every hand chart, parser 0.2.2, the non-TB purge,
         the exclusions and the suffix re-key), history only, PIT pars.
     * **The DECIDING comparison is B against A,** with the pass mark word for
       word as registered on 2026-11-22 (the four conditions above).
     * **Arm C is reported for information only, to guide 1.5.** It cannot
       make 1.4 pass or fail. A C-vs-A or C-vs-B result does not promote,
       hold or reject 1.4.
   * **Step 5, steps 1–3 DONE 2026-11-29 (Doug's GO for 1–3 only), scratch
     only.** Target-subset feature builder IDENTICAL to the full build on
     live-size data; wide scratch DB built (0.2.2, exclusions at all tracks
     incl. new PRX 2025-02-05 R3, non-TB purge, re-key); feeder rows identical
     to feeder_cand_022 apart from set 1's GIL 2024-08-23 / PRM 2024-09-26;
     4 live shippers re-keyed; PIT figures identical on the 18 tracks apart
     from rows after added days. Details: "Step 5, steps 1–3" in
     `tracking/feeder_tracks_scoping.md`. Step 4 GO from Doug 2026-11-29,
     after the registration below.
   * **ADDED LIVE-TRACK DAYS, REGISTERED 2026-11-29 before any 1.4 result
     exists.** (Doug, 2026-11-29: "register your proposed wording ... exactly
     as written".) No 1.4 feature build, retrain or comparison had been run
     when this was written.
     * All three arms (A, B, C) are built from one snapshot,
       `scratch_wide/wide.db` (live copy of 2026-11-29, DED through 11-28).
       The arms differ only in which tracks' history they use:
       * A: the 8 live tracks;
       * B: the 8 live tracks plus the 10 feeder tracks;
       * C: every track.
     * In every arm, the live tracks include the 28 days missing from the
       live DB:
       * DED 2022-02-25, 03-02, 03-05, 10-05 to 10-08;
       * EVD 2021-09-04, 09-09, 09-15;
       * CT 2026-11-04 to 07 and 11-11 to 14;
       * GP 2026-11-01, 06, 07, 08, 13, 14;
       * MNR 2026-11-08 to 11.
     * These 28 days are history only in every arm. They are never training
       rows and never out-of-sample rows, so the set of scored races is the
       live DB's own.
     * Arm B's feeder history includes the two feeder days from hand set 1
       (GIL 2024-08-23, PRM 2024-09-26).
     * A uses frozen pars and B/C use point-in-time pars, as registered, so
       the added days move B/C's pars but not A's.
     * The B vs A decision and the 11/22 pass mark are unchanged.
     * **(2a) FOURTH ARM D, information only (Doug 2026-11-29, registered
       here before any result):** the 8 live tracks with **point-in-time**
       pars, no feeder history. D vs A shows the effect of the pars alone;
       B vs D the effect of feeder history alone. **B vs A stays the only
       deciding comparison**, with the 11/22 pass mark word for word. C and
       D are information only and cannot make 1.4 pass or fail. D is built
       from the same snapshot with the same history as A (the 8 live tracks
       incl. the 28 days, history only).
     * **(2b) KNOWN BIAS, no change to the design (Doug 2026-11-29):** arm
       A's frozen pars (`pars-v1-20261108`) were built with data through
       November 2026, so they include hindsight relative to the 2024–26
       folds. That favours A, which makes the B vs A test conservative.
     * **(2c) THE SHIPPER GROUP, FIXED NOW (Doug 2026-11-29):** one list of
       scored starts, used identically by all arms whatever history each
       arm can see. Built read-only from the live DB by
       `candidate_1_4/make_scored_starts.py`:
       * **Scored starts** = the rows the training frame scores
         (`load_full_frame`): `entry_features_dpv1` rows at the 5 model
         tracks (CT, DED, ELP, GP, MNR), 2024-01-01 on (the registered
         2024–26 folds), races with at least one recorded finisher. Live
         entry ids (every arm DB keeps them). **105,453 starts**, file
         `candidate_1_4/registered/scored_starts_2024_26.csv`, sha256
         `3a6ca6ca738e64059242edbcc56a94fdb77d24dfb2a3bff8ab410633addcb82c`.
       * **Group** from the chart's own "Last Raced" field
         (`entries.last_raced_raw`), not from what an arm has loaded:
         **no-data shipper** = last race at a track with no data in the live
         DB (any code other than its 8 tracks CT DED ELP EVD FG GP LAD MNR,
         foreign codes included); **data track** = last race at one of the
         8; **first time** = no last race ("---").
       * **Shipper list: 16,273 starts** (2024 5,983; 2025 5,788; 2026
         4,502; GP 5,687, MNR 3,498, ELP 3,289, CT 2,928, DED 871), file
         `candidate_1_4/registered/shipper_list_2024_26.csv` (race, horse,
         last race and the reason it qualifies), sha256
         `feb71e218a20a77cc8a137f3a4799cfbc34eba22ad58898b976e32ed8af8d817`.
         The rest: data track 83,080, first time 6,100.
     * **How each condition is computed (written before any result).** All
       on the 105,453 scored starts, on the blended P(ITM) (`y_pred`, what
       the live model outputs), out-of-sample fold predictions, B minus A:
       1. overall ITM log loss lower;
       2. ITM log loss on the shipper list lower;
       3. calibration on the shipper list closer to actual: |mean predicted
          P(ITM) − actual ITM rate| smaller (10-bin ECE reported alongside);
       4. no worse on the rest (data track + first time, 89,180 starts): B's
          log loss is not significantly higher than A's (race-clustered
          paired bootstrap, one-sided 95%). Each subgroup is also reported.
       Conditions 1 and 2 are judged on the point estimate, as worded
       ("better"); race-clustered 95% intervals are reported with them.
       PASS needs all four.
     * **Training, every arm (written before any result):** 1.3.2's feature
       config and fixed hyperparameters (half-life 2.5 years, l2 0.001, no
       interaction, no new grid search), training rows from 2023-01-01
       (2022 history only), rolling folds validating 2024, 2025, 2026,
       training rows = the same rule from 2023-01-01, i.e. only the live DB's
       own rows (entry ids in the live DB's frame), so no row from the 28
       added days is ever trained on or scored. The arms differ only in their history
       tracks and par table (A frozen; B, C, D point-in-time). **Scope
       (corrected 2026-11-30 by Doug; the 11/29 sentence "items 1, 3 and 5
       are not built and are not in any arm" was Claude's wording, not
       Doug's decision):** Items 1, 3 and 5 are built into arms B, C and D,
       together with items 2 and 4, as registered on 11/08 and 11/09. Arm A
       stays the unchanged 1.3.2 control.
     * **FULL-BUNDLE DECISIONS, REGISTERED 2026-11-30 (Doug, option (b)),
       before any full-bundle result exists.**
       * **The deciding test is the registered 1.4 bundle** (items 1–5), B
         vs A, with the 11/22 pass mark word for word and the computation
         above.
       * **Preview disclosed, superseded.** A preview of B *without* items 1,
         3 and 5 was seen on 2026-11-29/30 (results in
         `candidate_1_4/results/A`, `/B`): ITM log loss overall A 0.55416 /
         B 0.55415; shippers A 0.55912 / B 0.55920. It is superseded and not
         used for the verdict.
       * **Item 3 decision (before any result):** `last_race_beaten_lengths`
         switches to **total lengths behind the winner** (cumulative), in
         arms B, C and D.
       * **Item 3 rules (Doug 2026-11-30, before any result).** Total lengths
         behind the winner are summed in **crossing order** (`finish_pos`,
         the order the chart's margins describe), measured from the horse
         that crossed first. The **official order** still decides placings,
         the ITM label and payouts. Pars keep using the race's recorded final
         time, as before. Proof: figures of the horse that **crossed first**
         are unchanged; in the 557 DQ races, official winners that did not
         cross first are expected to change and are listed separately, not
         counted as failures.
       * **Arms C and D get the same items 1, 3 and 5 as B**, so B vs D
         isolates feeder history and C vs B isolates all-track history. A is
         the unchanged 1.3.2 control (frozen pars, own margins, same-day
         connection rule, no PP-date fix).
       * **KNOWN BIAS, no change to this test (Doug 2026-11-30):** in 1.3.2's
         fold code (`train_dpv1.run_fold`) the final model-plus-odds blend (3
         parameters) is fitted on each validation year itself. It is applied
         equally in every arm, so the comparison between arms is fair, but
         absolute log loss is slightly optimistic. **For 1.5's pre-registered
         test, fit that step on earlier years only.**
       * **1.4 GO-LIVE CHECKLIST (only if 1.4 passes; nothing done now):** add
         item 5's standing check ("no same-race result changes a feature") to
         `validate_dpv1_features.py` at go-live, not before (Doug 2026-11-30).
       * **Memory fix (Doug 2026-11-30): for all remaining arms (B, D, C),**
         `candidate_1_4/lowmem.py`, used only after identical-output proofs.
       * **ITEM 1, CLOSED by the two registrations below (found 2026-11-30; B not
         trained then).** (i) Bug in the first build, fixed: 159 rows with
         `pp_days_off` = 0 (debut in the PP) were given 0 days off; a PP with no
         earlier race now changes nothing, as the live bridge (> 0). (ii) The
         first build matched PP rows by `pp_entries_raw.entry_id` only. That
         column is empty for DED (card not yet charted when parsed), so item 1
         missed **1,919 scored DED starts (153 would change)** and 181 at
         CT/GP/MNR (57). The statement that no other scored row has a PP line
         was wrong. Whether to match by track, date, race and name as well is
         Doug's decision.
       * **ITEM 1 MATCHING RULE, REGISTERED 2026-11-30 (Doug: YES), before any
         full-bundle result exists (B, D and C not trained).**
         * **Keys:** a `pp_entries_raw` row goes to the entry with the same
           track, race date, race number and horse. The horse is the DB horse
           id that the candidate card load would resolve
           (`horse_resolve_cand.resolve`): the card loader's key
           (lower case, letters and digits only) matched exactly to
           `horses.normalized_name`, then the approved 11/27 suffix fallback
           (no exact match and no suffix read: exactly one country-suffixed
           twin, and the sires agree where both are known). The stored PP name
           has no suffix and `pp_sire` is the sire. The entry must be that
           horse id in that race. `entry_id` in `pp_entries_raw` is not used;
           it must agree wherever it is filled.
         * **No match** (race not in the DB, horse not resolved, or that horse
           not in the race): no change, logged. **More than one** (two entries
           for one PP row, or two PP rows for one entry): no change for any of
           them, logged.
         * **Value:** `pp_days_off` (race date minus the PP's most recent race
           date), only if > 0 and less than the DB's days since last race, or
           the DB has no last race for the horse. Otherwise unchanged.
         * Every PP row is from 2026, so item 1 changes only 2026 rows. The
           2026 fold trains on earlier years, so it changes scored rows and
           never a training row.
       * **ITEM 1 CORRECTION FILE, REGISTERED 2026-11-30 (Doug), before any
         full-bundle result exists (B, D and C not trained).** Scratch only:
         `candidate_1_4/registered/item1_pp_corrections.csv`, read by item 1.
         `pp_entries_raw` is not edited anywhere.
         * DED 2026-10-14 R5 **#3 Here Comes Hellcat**: 55 -> **59** days off.
         * DED 2026-10-14 R5 **#4 Olympiad's Choice**: stored 102, a debut ->
           **left unchanged** (no PP race line, no last race).
         * Reason: the card was stored before the 10/15 PP parser fix
           (87ee6fa: a horse's block could run into its neighbour's). Confirmed
           by re-reading the PP file (59; debut) and by the chart's own Last
           Raced (16Aug26 ARP; none).
         * All 4,873 matched rows were re-read with the current parser; these
           are the only 2 that differ in days off.
       * Each item is built on scratch only, with an OFF switch that
         reproduces 1.3.2 and its own PHASE_6E entry. Order: item 1, item 3,
         item 5 (with proofs), then B and D rebuilt and retrained, the B vs A
         verdict, the odds-only diagnostic, and arm C last (memory fix
         approved, identical-output proof first).
5. **Same-day features as of start of day** (added 2026-11-09, Doug). Compute
   `days_since_jockey_last_win` and `days_since_trainer_last_win` from wins
   on dates **strictly before** the race date, the rule every other
   connection feature already follows (`_prior_days_to_event` currently
   reads earlier entry ids on the same day). Read-only audit:
   `tracking/same_day_audit_2026-11-09.md`.
   * **Rows affected.** In training these are NULL where a start-of-day value
     exists on 35,192 rows (19.2%, jockey) and 15,323 rows (8.3%, trainer).
     That is 90% and 68% of those features' training NULLs.
   * **Those rows are hot connections.** ITM 43.6% and 46.1%, against 27-30%
     for the other NULL rows. Their start-of-day value has a median of 4 and
     6 days.
   * **Target leakage (trainer, same race).** In 2,690 training rows, the
     trainer had two starters in the race, the stablemate with the lower
     entry id won, and so this row's `days_since_trainer_last_win` is NULL.
     * The NULL is caused by **this race's own result**. It tells the model
       "this horse did not win", which is part of the ITM label the model is
       fitted to. These rows run ITM 37.0%.
     * This is target leakage, not just same-day leakage: no pre-race value
       could produce this NULL. It is a missingness-derived leak: the
       `__missing` indicator carries it into the model.
     * Live cards cannot reproduce it, because a card has no results.
     * The item 5 fix removes it, because only earlier dates count. Check
       after the rebuild: 0 rows where a same-race result changes a feature.
       Add this to `validate_dpv1_features.py` as a standing check.
     * Also found: 50 trainer rows and 2 jockey rows read a win from a
       **later** race on the same day. These come from 24 race days where
       entry-id order is not race order.
   * **Live rows unchanged.** A card has no results when it is scored, so the
     OFF switch reproduces 1.3.2 by construction. Live, the `__missing`
     indicator means "no earlier win". In training it mostly meant "won
     earlier today" (trainer missing coefficient −0.047).
   * Every other jockey/trainer rate was recomputed as of start of day and
     matched exactly (0 rows differ).

Why bundled: items 2 and 3 change every speed figure, and with them
`last_race_speed_figure`, track bias and the class/cross-track terms that
use figures; items 1 and 4 change the inputs for the same shipper horses.
Testing them one retrain at a time would cost four paired comparisons on
the same small DED sample. Item 5 changes only training and charted rows (not
live card rows) and rides on the same retrain.

### RESULT 2026-11-30: the 1.4 registered bundle (items 1-5) FAILED the 11/22 pass mark

Deciding comparison, B (full bundle, live 8 + 10 feeder tracks) against A
(1.3.2 control), 105,444 scored starts in 14,027 races (shipper subset
16,273). Files: `candidate_1_4/results/comparison.json`, `results/B`,
`results/D`, commit 009c29c.

| Pass mark (all four needed) | A | B | B - A (95% interval) | Met |
|---|---|---|---|---|
| 1 Overall log loss lower | 0.55416 | 0.55414 | -0.000020 (-0.000086, +0.000050) | yes |
| 2 Shipper log loss lower | 0.55912 | 0.55924 | +0.000124 (-0.000215, +0.000474) | **NO** |
| 3 Shipper calibration gap smaller | 0.01305 | 0.01387 | +0.00082 (no interval computed) | **NO** |
| 4 Rest not significantly worse | 0.55325 | 0.55320 | -0.000046 (-0.000095, +0.000006) | yes |

* **1.4 does not go live. `HOLD_STATUS.md` stays in effect.**
* All three registered log-loss differences have 95% intervals that include
  zero. Outside the pass mark, one B - A subset interval does not: starts
  with a data-track last race, -0.000058 (-0.000109, -0.000003), better.

Information only (none of it changes the verdict):

* **Arm D** (full bundle, live 8 only, 0f56eb4): overall 0.55414, shipper
  0.55915, rest 0.55322, shipper gap 0.01313. D - A: overall -0.000017,
  shipper +0.000032 (both intervals include zero); first-time starters
  +0.000069 (0.000013, 0.000128), worse. **B - D (what feeder history adds):**
  overall -0.0000025 (-0.000057, +0.000062), shipper +0.000092 (-0.000244,
  +0.000440), rest -0.000020 (-0.000051, +0.000011).
* **Overlay rules against betting every horse,** $2 ROI (95% interval):

| | A | B | D | Every horse |
|---|---|---|---|---|
| Rule A, show | -31.7% (-34.2, -29.1) | -31.1% (-33.6, -28.5) | -30.8% (-33.2, -28.3) | -22.5% (-23.1, -22.0) |
| Rule B, win | -24.7% (-27.5, -21.9) | -24.4% (-27.1, -21.6) | -24.5% (-27.4, -21.9) | -25.4% (-26.5, -24.1) |

* **Odds-only baseline** (46bbe6a): overall log loss 0.55444 against A's
  0.55416; A - odds-only -0.000287 (-0.000425, -0.000156). Raw Harville from
  the tote 0.55898; Harville with Platt fitted on train 0.55453.
* **Top pick in the money:** odds (raw Harville) 75.3%, A 74.9%, odds-only
  pipeline 74.8%, B 74.9%.
* **Arm C (full bundle, all 49 tracks): DROPPED (Doug 2026-11-30), NOT RUN.**
  Its feature build was killed for low memory in year 2024 (peak 3.1 GB) and
  not restarted. Not needed: C is information only and cannot change the
  verdict, and B vs D shows feeder history adds nothing.

### Queued after this (not started)

Updated 2026-11-08: the PP-date recency fix and the feeder-track question
moved into the 1.4 candidate above.

1. **Late jockey changes.** Thornton came off all his mounts on 10/28, 10/29
   and 10/30 (and Colby Hernandez off two on 10/29), after the pre-race run
   was logged with them listed. Investigate read-only how the listed-jockey
   features move these horses' predictions, and options for handling likely
   jockey changes. (Melancon off 3 listed mounts on each of 11/05–11/07:
   `tracking/late_jockey_changes.csv`.)
2. **Purse fix (b2):** the asymmetric drop cap, PHASE_6E follow-up #16.
3. **Shippers investigation** (read-only). Background is Gap #1 above; its
   diagnosis was reversed (the model over-rates unseen horses rather than
   burying them).
4. **Regular top-up of recent charts for the DB's tracks** (added
   2026-11-16, Doug). **Start only after the incremental side-by-side streak
   passes** (14 clean nights): every chart load makes that night fall back to
   a full build. Keep every track the live DB covers current, so horses
   shipping from them aren't counted as missing their last race.
   * **Tracks.** The live DB has 8: GP, CT, MNR, EVD, LAD, FG, ELP and DED.
     Latest chart day in the DB on 11/16: DED 11-14, MNR 11-04, GP and CT
     10-31, LAD 09-30, EVD 09-07, ELP 08-23, FG 03-22 (2026).
     **FP is not in the DB** (its charts are on disk but unloaded), so
     adding FP is a new track and a model-input change (1.4 item 4), not a
     top-up.
   * **What it would have fixed (read-only count, 2026-11-16).** The 21
     data-track missing-last-race starters, DED 11/04–11/13
     (`tracking/missing_last_race_tally.py --to 2026-11-13`):
     * **19 fixed by any regular top-up.** 13 EVD and 6 LAD lines, all on the
       11/04 card, raced Jul 10 – Sep 28 (37–117 days before the card). Their
       charts were loaded the next day (11/05, the 44-chart EVD/LAD load). Any
       cadence up to monthly would have had them in.
     * **1 fixed only with a completeness check.** 11/06 R9 Dat Hint, EVD
       6/11: the chart was in the DB but truncated. The re-download fixed it
       (a5b7f1e), so the top-up needs to compare race counts against the card
       or PP and re-download short charts.
     * **1 not fixable.** 11/05 R7 Wave Maker, MNR 10/05: the chart is
       corrupt at Equibase (`chart_archive/known_gaps.csv`, retry after
       11/21).
     * After 11/05 the data-track group is 2 horses in 6 cards, so most of
       the gap was the one-off EVD/LAD backlog. The top-up stops it coming
       back.
   * **Caution from the 11/14 fetch test** (1.4 item 4). Loading those same
     11/04 lines made that card's log loss **worse** (0.554 → 0.590, whole
     charts). "Fixed" here means the last race is in the DB, not that the
     picks get better. Measure the first top-ups the same way: log loss and
     #1 ITM on the affected horses, with the top-up vs without.
   * **How.** Doug downloads (chart_downloader, his rules). Load each chart
     with `load_chart.py`, one named chart at a time, after the card-night
     backup. Never use a folder load (the retrain guard holds archive charts,
     and `db_loader pipeline --pdf-dir` has no guard). Pars stay frozen.
     Charts for these tracks are already arriving through the chart archive
     (e.g. GP 11-01 to 11-14, held, `chart_archive/PLAN.md` section 12).

### Next session's list (read-only checks)

* **DONE 2026-11-08:** `tracking/name_matching_paired_2026-11-08.md`. ON
  reproduces the record runs exactly; on identical races ON is slightly
  better than OFF (log loss −0.0023 per starter, CI crosses 0); the rising log
  loss is the same in the OFF arm and comes from 3-1 to 9-1 horses running in
  the money (53% vs 41%), not name matching or long shots. No action.
* **Paired name-matching check, DED 11/05–11/07** (queued by Doug
  2026-11-07). Rescore each card from its pre-race backup with name
  matching OFF and ON, **one card at a time** (memory; backups
  `scripts/racing_full.db.ded1105-run.bak`, `.ded1106-run.bak`,
  `.ded1107-run.bak`), and compare #1 wins,
  #1 in the money, P(ITM) log loss and Brier **on identical races** (same
  starters in both arms). Read-only: backups are copied to scratch, the
  live DB and logged runs are untouched. Background: the ON cards' log loss
  rose 0.622 → 0.631 → 0.643 over the three nights (11/07 review), but the
  ON/OFF comparison so far is across different cards, not paired.

## Overlay test: does the model beat the tote? (read-only, 2026-11-20)

Full write-up: `tracking/overlay_test.md`. Scripts and numbers:
`tracking/overlay_test/`. Commits 282f9e0, 4aeeed2, b608742.

**Setup.**
* 1,055 out-of-sample races (in the live DB, not in the 10/21 training copy),
  scored on a scratch copy of the DB.
* The same-day jockey/trainer features were recomputed as of start of day.
* Only final tote odds and chart payouts were used.

**Results.**
* **Raw model vs the tote: no edge.**
  * Rule A ($2 show: model P(ITM) > 25%, tote < 20%): −39.1% (90%: −46 to
    −31), against −23.7% for a show bet on every horse.
  * Rule B ($2 win: model P(win) ≥ 1.2× tote and ≥ 10%): −33.2% (−43 to
    −23), against −25.0% for a win bet on every horse.
  * Where the model and the tote disagree, horses run to the tote's numbers.
    The tote has the better log loss.
  * DED's logged pre-race predictions agree.
* **The shipped blend vs the tote (final odds, so a best case): no edge.**
  * ITM log loss is 0.0041 better than the tote, but 0.0036 of that is the
    blend reshaping the tote's own numbers (correcting Harville). The model's
    own share is 0.0005.
  * Win log loss is 0.0037 worse than the tote.
  * Rules on the blend's probabilities: A fires 4 times; B is 88 bets at
    −39%.

**Consequences.**
* No betting rule built on raw model-vs-tote disagreement goes forward.
* Any future edge claim must show, out of sample, probabilities that beat the
  tote's, with the reshaping separated from the model's own share as in
  section 5 of the write-up.
* The live picks, the high-confidence forward test and the reranker review
  are unchanged. They measure ranking, not price.
* **Not run:** the tracks that are only in the archive (about 10,900
  charts). That needs a scratch load plus pars; see section 3 of the
  write-up.

---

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

**Corrections found during the explore run (2026-12-01; made after the first
explore table, before any holdout ticket).** Found because HOU Pick 3 showed +168%.
* MNR charts print every payout row twice; the second copy is dropped (it would
  double MNR's returns). Also dropped: exacta rows with a base under $1 and Pick
  rows with a $0.10, $0.60 or $5 base (misread or rare).
* In a consolation row such as `7-3-ALL`, ALL is any horse, not a correct leg. A
  combination is paid once, by the best row it matches.
* **Own money in the pool.** Small pools ($100-900) paid the replay more than the
  pool held. Each result is also given with the ticket's own money added (20%
  takeout assumed; races with no parsed pool left out of that column). The
  shortlist and the pass mark use this column, which is the stricter one.
* Exactas whose second does not match the official second are left out.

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

**HOLDOUT APPROVED by Doug 2026-12-01** for the shortlist exactly as written above,
with the registered pass mark (own-money column, holdout ROI > 0% and the 5th
percentile above -5%).
* Interpretation, set before the holdout: with 5 pairs, the chance that at least one passes by luck is roughly 10-20%. A PASS means a lead to paper-track for at least 3 months on new races. It doesn't mean real money. A FAIL with low power doesn't prove there's no edge, but nothing gets bet on it.

**HOLDOUT RESULT (2026-12-01): 0 of 5 PASS.** Run on 2025-01-01 to 2026-11-28 with
`exotics_study/holdout.py`. The grading functions are explore.py's own and
unchanged. Output: `results/holdout.txt`, `holdout.csv`. Own money in the pool.

| # | Pair | n | Hit | ROI | 90% interval | Needed to pass | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | Pick 4 c, SA | 443 | 7.2% | +6.8% | -33 to +52 | about +38% | FAIL |
| 2 | Pick 3 a, FON | 142 | 18.3% | +14.1% | -32 to +73 | about +47% | FAIL |
| 3 | Pick 3 a, MVR | 417 | 26.4% | +18.5% | -11 to +49 | about +25% | FAIL |
| 4 | Pick 3 c, CNL | 455 | 9.2% | +8.2% | -37 to +58 | about +42% | FAIL |
| 5 | Pick 3 c, BTP | 713 | 12.9% | +5.3% | -21 to +34 | about +23% | FAIL |

* All five fail on the 5th percentile; all five ROIs are above 0%. By year they
  swing hard: MVR +40% / -51%, CNL +51% / -47%, BTP -18% / +30%, FON -15% /
  +42%, SA +9% / +5% (2025 / 2026).
* No carry-in sequences in any pair.
* Luck under no edge, if each pair's true ROI is its rule's explore average (-10%
  to -13%): each passes 2-4% of the time (normal) or 0.2-2.4% (holdout bootstrap
  shifted). At least one of 5 passes 13% (normal) or 7.5% (bootstrap). If every
  true ROI were 0%: 33%.
* **Morning-line check.** None of the 5 tracks has a PP card, so it cannot be run
  on the pairs. On the 469 Pick 3 and 128 Pick 4 holdout sequences that do have
  PP cards (CT, DED, ELP, EVD, GP, MNR), the same rules ranked by morning line
  instead of final odds: Pick 3 a +4% -> -18%, Pick 3 c +3% -> -29%, Pick 4 c
  +34% -> -23% (`results/holdout_ml_check.txt`). Rule c singles far less often by
  morning line, so its cost rises 4-7 times. The final-odds look-ahead is worth
  about 20-55 ROI points. **This bias is in every result in this study.**
* Per the interpretation set before the run: FAIL with low power does not prove
  there is no edge, but nothing gets bet on it. No paper-tracking lead.
  HOLD_STATUS unchanged.

## First-time starter study (2026-12-03)

Doug's request, read-only, prompted by DED 12/03 R3 (#7 She's More Wicked, trainer
Allen Landry, debut, 6-1 ML -> 9-5 favourite, won) and R1 (#7 Rescue Squad, 8-1 ML
-> 8-5, 2nd). The model stays on HOLD and this study does not touch it, the live DB,
the runbook or the pipeline. Data: `scratch_wide/wide.db` (charts through
2026-11-28); PP cards from `pp_entries_raw` (read-only). Scripts and output:
`scripts_dpv1/debut_study/`.

**Split, written 2026-12-03 before any result was computed.**
* **EXPLORE = 2022-01-01 to 2024-12-31.** Steps 3-4 and every choice.
* **HOLDOUT = 2025-01-01 to 2026-11-28.** No debut result is graded on it until
  Doug approves the shortlist. Step 1 counts runners in all years; it grades nothing.
* Step 5 (odds movement) uses PP cards, which exist for 2026 only (all holdout
  years). It is a first look with no pass or fail, and it plays no part in the
  shortlist.

**Definitions, fixed before results.**
* **First-time starter (debut):** chart Last Raced is blank (`---`). Cross-check:
  no earlier start for the same horse_id in wide.db. Disagreements are counted both
  ways; the chart field is the definition.
* **Runners:** starters in Thoroughbred races (QuarterHorse and Arabian races out;
  races with no breed kept), non-betting starters out, runners with no final odds
  out. Coupled entries are graded per runner as charted.
* **Comparison group:** the other (non-debut) runners in the same races, i.e. races
  with at least one debut runner.
* **Grading:** official finish order. $2 win / place / show ROI from the chart's
  payouts (dead-heat payouts as charted). Implied win % = 1/(odds+1), normalised to
  sum to 1 within the race (takeout removed); the raw figure is also shown.
* **Final-odds bands:** under 2-1 (< 2.0); 2-1 to 4-1 (2.0 to < 4.5); 9-2 to 9-1
  (4.5 to < 10.0); 10-1+ (>= 10.0).
* **Trainer key:** last name + first name (middle initials dropped; "Last, First M"
  and "Last First M" forms joined). Trainer debut record is point-in-time: the
  trainer's debut runners at ALL tracks in wide.db, races in the 730 days before
  the race day (that day excluded). Bands: fewer than 10 debut starters =
  "unknown"; under 10%; 10-19%; 20%+. Tracks enter the archive from 2021-2022, so
  early-2022 records are short and lean to "unknown".
* **Odds movement (step 5):** ratio = final odds / morning line. Shortened a lot:
  < 0.5; shortened: 0.5 to < 0.8; about the same: 0.8 to 1.25; drifted: > 1.25.
  PP rows joined to chart runners by track, date, race and program number. Final
  odds are not known when the bet is made, so this is optimistic.
* **Interval:** 95% bootstrap by race day (track and date), 2,000 resamples, on the
  explore; the holdout uses the 5th percentile of the same bootstrap.

**Shortlist rule (Doug).** From steps 3-4 only. A rule = a bet type ($2 win, place
or show) on debut runners in one cell of scope (DED or all tracks) x trainer band
(or all) x final-odds band (or all). At most 3 rules, each with at least 200 explore
bets and a 95% lower bound above -10%. If more than 3 qualify: highest lower bound
first, at most one per bet type-and-scope pair unless fewer than 3 would remain.
**Pass mark on the holdout, each rule on its own:** ROI above 0% AND the 5th
percentile above -5%. Interpretation as in the exotics study: a PASS means a lead
to paper-track for 3 months on new races, not real money; a FAIL with low power
does not prove there is no edge, but nothing gets bet on it. HOLD_STATUS unchanged.
The shortlist is written here before the holdout is run.

**Step 1 counts (all years, no grading).** 50,285 debut runners 2022 to 2026-11-28
(5.5% of Thoroughbred runners); DED 1,343 (303 / 290 / 258 / 253 / 239). The DB
check agrees on 50,264. Chart debut but earlier DB start: 21, all horse names reused
(a 2019-20 GP horse and a different 2025-26 debutant share one horse_id); the chart
is right. Chart says raced before, no earlier DB start: 29,011, of which 18,824 are
2022 (archive start), about 2,000-3,300 a year after. Table: `results/step1_counts.txt`.

**Explore results (2022-2024, written 2026-12-03).** `results/step3_baseline.txt`,
`results/step4_trainer_bands.txt`.
* The crowd prices debut runners about right on win: all tracks 32,569 debut
  runners in 13,238 races win 10.2% against 10.2% implied (takeout removed); DED 851
  win 9.9% against 9.5%. $2 win ROI -23.3% (other runners in the same races -25.7%),
  place -27.7%, show -29.0%. At the same win % they finish in the money less often
  than other runners, so place and show are worse. Odds bands: debut runners under
  2-1 win 39.4% against 36.2% implied (-12.1% win ROI); 10-1+ -27.4% (other runners
  -36.2%).
* Trainer bands do sort win %: all tracks unknown 7.5%, under 10% 9.1%, 10-19%
  12.2%, 20%+ 17.8%, but the odds already carry it (implied 7.6 / 8.5 / 12.7 / 18.0%)
  and no band makes money. DED 10-19% +8.3% win on 201 (95% interval -31 to +46).
* 150 cells looked at, 93 with 200+ bets: 1 with ROI above 0%, 1 with a lower bound
  above -10%. Noise alone would give about that many.
* Allen Landry (information only): 65 debut runners 2022-24 (42 at DED), 21.5% wins
  (17.4% implied), ITM 52%, $2 win -23.1%, place -12.6%, show -0.6%.

**Step 5 first look (2026 PP cards, small sample, no pass or fail).** 339 debut
runners matched (DED 132). Debut runners whose final odds were under half their
morning line: 29, 5 wins, $2 win -48%. Drifted (over 1.25x ML): 172, $2 win -45%.
About the same: 78, -0.3%. Final odds are not known when the bet is made. Not used
for the shortlist. `results/step5_odds_movement.txt`.

**PROPOSED SHORTLIST (waiting for Doug; the holdout has not been run).** One rule
qualifies under the written rule; no second or third.

| # | Rule | Explore bets | ROI | 95% interval | Holdout bets (count only) |
|---|---|---|---|---|---|
| 1 | $2 show on debut runners at all tracks, final odds under 2-1, trainer debut record "unknown" (fewer than 10 debut starters in the prior 2 years) | 335 | -3.6% | -9.6 to +2.2 | 103 |

* Caution, stated before the holdout: 62% of the explore bets are 2022 runners,
  when "unknown" mostly meant a trainer whose history predates the archive. In
  2025-26 "unknown" is 27% of debut runners and means low-volume trainers, a
  different group. It is the best of 93 cells, so regression is expected.
* **Pass mark:** holdout show ROI above 0% AND the 5th percentile of the race-day
  bootstrap above -5%. With 103 bets the rule needs about +4% to pass.
  Interpretation as in the exotics study: a PASS = paper-track for 3 months on new
  races, not real money; a FAIL with low power does not prove there is no edge, but
  nothing gets bet on it. HOLD_STATUS unchanged.

**Holdout DECLINED on 2026-12-03, before running (Doug).** Only 1 of 93 eligible
cells met the bar (about what noise would produce), its explore ROI was negative
(-3.6%), and its "unknown trainer" group means something different in 2022 (history
before the archive) than in 2025-26 (genuinely low-volume trainers), so the holdout
wouldn't test the same rule. The tie-break wording above is accepted as written.

**Conclusions (study CLOSED 2026-12-03).**
* The crowd prices debut runners correctly on win: 10.2% actual against 10.2%
  implied (all tracks, explore).
* Trainer debut records sort win % but are fully priced: every band loses 22-28%
  on $2 win.
* Odds-movement first look (2026 PP cards only, small sample): heavily backed debut
  runners were overbet (62% ITM but -48% win ROI), and drifting debut runners
  rarely won (4.1%).
* No rule goes forward. Holdout never graded. HOLD_STATUS unchanged.

## Shadow forward test (registered 2026-12-05, before any shadow result)

Doug's wording, registered exactly as written (2026-12-05), before the shadow
DB existed and before any look-back (Part 3) result:

> "Shadow forward test, registered 2026-12-05. On each DED card from 12/05 on
> (if the shadow is ready before that card's first post; otherwise from the
> next card), the same 1.3.2 model is run on live and on shadow from the same
> PP file. After 20 cards: shadow 'helps' only if its ITM log loss is lower
> than live's overall AND on shippers, and not worse on non-shippers. Any
> other result means 'no clear benefit'. Low power: about 20 cards may not
> separate them. Information only; it can't lift HOLD_STATUS."

Working definitions, fixed with the registration (so neither can be chosen
after seeing results):
* **Shadow** = `D:/Benter Model_v2 Data/shadow/shadow.db`: a copy of the live
  DB on 2026-12-05 plus every archive and hand-downloaded chart on disk that
  the live DB lacks (all tracks, new tracks allowed), loaded with the live
  parser and load_chart.py's checks. Same model file, same frozen pars, same
  PP file, same card_picks call (`--pp-file`).
* **Live** = the card of record: the latest run in `logs/predictions.jsonl`
  for that card, skipping `tracking/excluded_runs.csv`. A card whose live run
  was built after post (generated on a later date than the race) is left out
  of the test, for both.
* **Shipper** = a starter whose last race in that card's PP file was at a
  track other than the live DB's 8 (CT DED ELP EVD FG GP LAD MNR); the same
  no-data rule as the 1.4 shipper group (2c, 2026-11-29) and
  `bet_type_hits.py`, read from the PP file so it is fixed before post.
  Non-shipper = every other starter (data-track last race or first-time).
* **ITM log loss** = mean over starters (scratches out; finish from the chart)
  of -[y ln p + (1-y) ln(1-p)], p = the logged pre-race P(ITM) (`p_itm` in the
  prediction log, the published value), y = finished 1st-3rd (official
  finish). Both sides joined and scored with `score_predictions.score_card`
  (same scratch and DNF rules as the live record), on the same starters.
  (Corrected 2026-12-05, before any shadow result: the first wording said
  "post-scratch P(ITM)", which the log does not hold.)
* "Lower" / "not worse" are point comparisons of the 20-card means, with no
  tolerance; a tie on non-shippers counts as "not worse".
* Script: `scripts_dpv1/shadow/shadow_card.py` (Doug runs it after the normal
  card build; not part of the pipeline). Per-card log:
  `scripts_dpv1/tracking/shadow_forward_test.csv`.

## Key race study (registered 2026-12-06, before any result)

Doug's request (2026-12-06): read-only KEY RACE / NEXT-OUT analysis. The model
stays on HOLD; nothing here touches the live model, the live DB, the runbook
or the pipeline. Data = `D:/Benter Model_v2 Data/shadow/shadow.db` (most
complete history), opened read-only, point in time: for a race on date D only
races dated strictly before D count. Information only; it can't lift
HOLD_STATUS.

**Split, fixed now (2026-12-06), before any backtest number was computed:**
EXPLORE = races dated 2022-01-01 .. 2024-12-31; HOLDOUT = 2025-01-01 ..
2026-12-05 (the last shadow chart). The holdout is not opened until Doug has
seen the explore results and the proposal below and says go. Key races and
next-outs may come from any earlier date (2021 key races count for a 2022
starter); only the starter's own race date decides explore vs holdout.

Working definitions (fixed with the registration):
* **Starter** = an entry in a Thoroughbred race (`races.breed='Thoroughbred'`)
  in the shadow DB. Finish = `official_finish_pos` (fallback `finish_pos`);
  DNF = behind every finisher.
* **Key race** of a starter on date D = that horse's most recent start in the
  shadow DB before D, kept ONLY if its date equals the last-race date the
  chart of today's race prints for the horse (`entries.last_raced_raw`,
  e.g. `3Feb244GP3` -> 2024-02-03). A mismatch (a chart missing from the
  shadow) or a first-time starter (`---`) = "last race not on file": no
  measure. (Nightly report: the last-race date comes from the PP file instead,
  D minus `pp_days_off`.)
* **Horses ahead** = starters in the key race with a better official finish.
  A last-out winner has none: no measure.
* **Next-out** of a horse ahead = its first start after the key race in the
  shadow DB, counted only if dated strictly before D. "Ran back" = has one.
* **Class of a race**: type code from `race_type` (CLM, MCL, MSW, MOC, ALW,
  AOC, STR/SOC, STK, OTH). **Next-out class vs the key race:**
  (1) if both races are claiming (CLM or MCL) with a claiming price: ratio
  next/key > 1.10 = higher, < 0.90 = lower, else same; (2) otherwise compare
  purses the same way (> 1.15 higher, < 1/1.15 lower, else same);
  (3) then the maiden step: key race maiden (MCL/MSW/MOC) and next-out
  non-maiden at "same" -> higher; key race non-maiden and next-out maiden ->
  lower. Missing price/purse on either side = unknown (not counted as same or
  higher).
* **Per starter counts:** n_ahead, n_ran (ran back), nw (next-out wins), nitm
  (next-out 1st-3rd), nw_sh and nitm_sh (the same, at same or higher class).
* **"Strong" key race (the nightly flag, fixed):** nw >= 2, OR (n_ran >= 2 and
  nitm_sh / n_ran >= 0.50).
* **Continuous measure (the model term):** KRS = (nitm_sh + 2*b) / (n_ran + 2)
  - b, where b = the explore-period mean of nitm_sh / n_ran over starters with
  n_ran >= 1, computed once on explore and frozen (reported with the results).
  KRS = 0 and KR_MISS = 1 when there is no measure (no key race on file, last-out
  winner, or n_ran = 0); KR_MISS = 0 otherwise.
* **Odds baseline:** q = 1/(final_odds+1), p = q normalised within the race
  over betting starters (`non_betting=0`, odds present). Baseline logistic
  model: y ~ logit(p) + ln(field size). Test model: baseline + KRS + KR_MISS.
  Run for y = ITM and y = win; on DED starters and on all-track starters.
  Report the KRS coefficient with a 95% interval (race-clustered sandwich
  SE), the in-sample log-loss change on explore, and an out-of-time check
  inside explore (fit 2022-2023, score 2024). A check with logit(p)^2 added
  to both models is reported too, so curvature in the odds is not credited
  to KRS.
* **ROI:** $2 win and $2 place on every betting starter with a "strong" key
  race, by final-odds band (< 2-1, 2-1 to < 5-1, 5-1 to < 10-1, 10-1 up), next
  to the same band's ROI for all betting starters with a measure (not strong)
  as the comparison. Payouts from the chart (dead heats as paid).

After the explore results: at most 2 rules or one model term, each with a
pass mark, written below, then STOP and send to Doug before the holdout.
Scripts: `scripts_dpv1/key_race/` (nightly report + backtest), read-only.

### Key race study: EXPLORE results (2026-12-06; holdout NOT run)

`key_race_backtest.py explore` -> `scripts_dpv1/key_race/explore_results.json`
(shadow.db read-only, sha256 cf95e247... unchanged before/after). b frozen =
**0.354579**.

Coverage, explore starters (all tracks, Thoroughbred): 581,703. First-time
32,621; key race on file 487,061; last race not on file 62,021 (11% of
non-first-timers); won last 67,669; measured (>= 1 horse ahead ran back
before the race) 250,774 (43%); strong 69,441. Horses ahead that ran back:
646,341, 98.4% of them the horse's true next start per the next chart's
last-raced field; class never unknown (purse fallback). Known gap: 8% of
claiming races carry no claiming price in the DB, so those comparisons use
purse.

KRS term (logistic, race-clustered 95% CI; ll gain = nats per starter, + = KRS
model better):

| scope | y | KRS coef [95% CI] | in-sample ll gain | out-of-time 2024 ll gain [95% CI] |
|---|---|---|---|---|
| all tracks (581,686) | ITM | +0.138 [+0.085, +0.191] | +0.0000227 | +0.0000181 [-0.0000137, +0.0000500] |
| all tracks | win | +0.069 [-0.005, +0.143] | +0.0000069 | +0.0000066 [-0.0000096, +0.0000228] |
| DED (17,097) | ITM | +0.298 [+0.020, +0.576] | +0.000120 | -0.0000517 [-0.000563, +0.000460] |
| DED | win | +0.110 [-0.314, +0.535] | +0.0000108 | +0.0000200 [-0.0000682, +0.000108] |

Adding logit(p)^2 to both models changes nothing (to 4 dp). Reading: on all
tracks the key race carries real but tiny ITM information beyond the final
odds (the coefficient is clear of 0; a strong-looking KRS of +0.2 moves the
logit by ~0.03). The out-of-time gain is about 1/25 of the model's share in the
11/20 overlay test (~0.0005 nats) and its interval includes 0. On DED alone the
2024 out-of-time check is slightly worse.

$2 ROI, strong vs measured-not-strong, by final odds (chart payouts):

| scope | band | strong n | win ROI | place ROI | not-strong n | win ROI | place ROI |
|---|---|---|---|---|---|---|---|
| all | <2-1 | 6,837 | -13.8% | -11.2% | 19,240 | -15.4% | -11.9% |
| all | 2-1 to <5-1 | 15,607 | -15.1% | -17.0% | 41,575 | -17.5% | -17.3% |
| all | 5-1 to <10-1 | 15,304 | -18.6% | -20.5% | 39,678 | -21.1% | -23.3% |
| all | 10-1 up | 31,689 | -31.3% | -33.5% | 80,836 | -36.8% | -35.8% |
| DED | <2-1 | 217 | -25.2% | -20.9% | 599 | -15.7% | -13.3% |
| DED | 2-1 to <5-1 | 504 | -3.7% (SE 8.0) | -6.7% | 1,305 | -16.9% | -18.1% |
| DED | 5-1 to <10-1 | 533 | -28.4% | -14.4% | 1,386 | -17.1% | -22.2% |
| DED | 10-1 up | 1,327 | -42.4% | -33.9% | 3,368 | -45.8% | -40.5% |

No strong cell is profitable. On all tracks, strong is 1-5 points less bad than
not-strong in every band (consistent with the small coefficient), never near
break-even. The DED 2-1 to <5-1 win cell (-3.7%) is the best of 16 DED cells
and within 1 SE of the all-track rate after allowing for the search: treat
as noise.

### Key race study: PROPOSAL for the holdout (2026-12-06; sent to Doug, NOT run)

Fixed before the holdout is opened; nothing below is re-tuned on holdout data.
Holdout = starters 2025-01-01 .. 2026-12-05, same code, same frozen b.

**Rule 1 (model term, the main proposal).** ITM ~ logit(p) + ln(field) + KRS +
KR_MISS, all tracks. Coefficients fitted on EXPLORE (2022-2024) and frozen;
scored on the holdout against the odds-only model also fitted on explore.
PASS only if BOTH: (a) holdout ITM log-loss gain per starter > 0 with its
race-clustered 95% interval above 0; and (b) the KRS coefficient refitted on
the holdout is > 0 with a 95% interval above 0. Even a pass means "key race
adds a little beyond the tote", not an edge: information only, a candidate
feature for a future version's own pre-registered test; it can't lift
HOLD_STATUS.

**Rule 2 (bet rule, offered but NOT recommended).** DED, strong key race,
final odds 2-1 to < 5-1, $2 win on every such betting starter. PASS only if
holdout ROI > 0 on >= 150 bets. Not recommended: it is the best of 16 DED
explore cells (selection), -3.7% with SE 8 points, and the all-track version
of the same cell is -15.1%. Doug decides whether it goes in; if not, Rule 1
alone is the holdout.

STOP here: the holdout runs only after Doug's go is written below this line.

### Key race study: Doug's decision (2026-12-06, before the holdout was run)

Doug: run the holdout for **Rule 1 only** (odds + KRS + KR_MISS ITM term, all
tracks, coefficients frozen on explore), pass mark exactly as written above.
**Rule 2 is DROPPED as data-mined:** it was the best of 16 DED explore cells,
and the all-track version of the same cell loses 15%. It will not be tested.
Either way `key_race_report.py` stays as a handicapping tool Doug runs after
card builds (not a model input).
Holdout implementation (fixed now): explore = 2022-2024 starters, holdout =
2025-01-01..2026-12-05 starters; b = 0.354579 (frozen, not recomputed);
odds-only and KRS models fitted on explore, scored on holdout; gain = mean
per-starter ITM log-loss difference, 95% interval from race-level sums
(same method as the explore out-of-time check); (b) = KRS coefficient refitted
on holdout with race-clustered 95% interval. PASS = (a) interval above 0 AND
(b) interval above 0; anything else = FAIL.

### Key race study: HOLDOUT RESULT, Rule 1 (2026-12-06) = **FAIL**

`key_race_backtest.py holdout` -> `scripts_dpv1/key_race/holdout_results.json`
(shadow.db read-only, sha256 cf95e247... unchanged). Holdout 334,861 starters
in 45,266 races (2025-01-01..2026-12-05), 148,396 with a measure. Explore fit
frozen: KRS +0.138 (same as the explore report, so the code path matches).

* (a) ITM log loss on holdout: odds-only 0.556403, odds+KRS 0.556390; gain
  **+0.0000126 nats per starter, 95% interval [-0.0000097, +0.0000350]**,
  which includes 0 -> **fails**.
* (b) KRS refitted on holdout: **+0.111 [+0.042, +0.179]** -> passes.

Verdict per the pass mark: **FAIL** (both were required). Reading: the key
race's ITM signal is real and in the same direction in both periods, but it is
too small to improve on the final odds by a measurable amount (about 1/40 of
the model's ~0.0005-nat share in the 11/20 overlay test). No model term, no
bet rule. The study is closed; `key_race_report.py` stays as Doug's
handicapping tool (run by hand after card builds; not a model input).

## Doug feature-set test (registered 2026-12-08, before any build or training)

Doug's request (2026-12-08): a PARED-DOWN model on the factors he uses when
handicapping (ticked on `tracking/feature_checklist.html`). Read-only test.
The model stays on HOLD; nothing here touches the live model, the live DB,
the runbook or the pipeline. **Information only: it can't lift
HOLD_STATUS.** A pass means B is worth running nightly alongside live, on
paper. Scripts: `scripts_dpv1/doug_feature_set/`. Data:
`D:/Benter Model_v2 Data/scratch_doug_fs/` (a verified copy of
`shadow/shadow.db`; shadow.db itself is not written, sha256 checked before
and after).

### Doug's factors mapped to features (arm B)

| Doug's factor | Feature(s) |
|---|---|
| Where he finished last time | `last_race_finish_pos` |
| Won last time out | `last_race_won` |
| Last race was a maiden race | `last_race_was_maiden` |
| Career starts | `career_starts` |
| Kind of race | `race_type` |
| Claiming price | `claiming_price` |
| Up, same or down in class from last race | `class_change_from_last` |
| How big that class move is | `class_score_change_from_last` |
| Figures improving or declining over last 3 | `speed_trajectory_3_races` |
| Par time for this track, distance and surface | `track_distance_par_time_sec` |
| How sharply he breaks | `gate_break_avg_last_3` |
| Days since his last race | `days_since_last_race` (the identical `last_race_days_ago` dropped) |
| Second start back off a layoff | `second_race_back_pattern` |
| Today's distance in furlongs | `distance_furlongs` |
| Longer or shorter than last time | `distance_change_from_last_race` |
| Sprint to route, route to sprint | `distance_change_bucket` |
| Track condition | `track_condition` |
| Different track condition than last time | `condition_change_from_last_race` |
| Which track | `track_code` |
| His starts at this track | `starts_at_track` |
| His wins at this track | `wins_at_track` |
| Shipping in | `is_shipping_today` |
| Blinkers on or off today | `blinkers_change_flag` |
| First time blinkers | `is_first_time_blinkers` |
| First time Lasix | `is_first_time_lasix` (the identical `lasix_first_time` dropped) |
| Lasix taken off today | `lasix_off` |
| Brisnet speed figures | **SUBSTITUTE** (below): `last_race_speed_figure` + NEW `best_fig_last3` |
| Class context | `avg_class_recent`, `low_finish_variance`, `class_drop_signed`, `class_direction`, `class_context_missing` (definitions below) |
| Turf rail setting | NEW `rail_feet` (missing allowed) |

34 columns (count corrected 2026-12-08 before any training; it first read 32). The two dropped duplicates were checked equal on every row of
shadow.db's feature table (32,176 of 32,176) before registration.

* **Brisnet speed figure substitution.** Brisnet figures are PP-only (PP
  files from May 2026; no 2023-25 history), so B uses our own chart-based
  figures (`computed_speed_figures_dpv1`, the frozen pars 1.3.2 uses):
  `last_race_speed_figure` (existing) and **`best_fig_last3`** = the highest
  non-NULL figure among the horse's 3 most recent starts dated strictly
  before today's race date (any track); NULL if none of the 3 has a figure.
  Known limit: shadow.db's 43 added tracks have no pars, so a start there
  has no figure (it still counts as one of the 3).
* **Class context, exact point-in-time definitions** (the 6D Gap #10/#11
  definitions, `new_features/class_context_features.py`, built by the
  unchanged feature builder). Window = the horse's prior **finished** starts
  (`finish_pos` not NULL) dated **strictly before** today's race date, any
  track: the last 5, or the last 3 when only 3 or 4 exist; fewer than 3 =
  no window. Class = `dpv1_common.class_score_vec` ladder.
  * **Average class over the last 5** = `avg_class_recent` = mean class of
    the window's starts (no window: imputed with today's class, and
    `class_context_missing` = 1).
  * **Steady finishes** = `low_finish_variance` = 1 if the sample SD of the
    window's finish positions is <= 1.5, else 0 (0 with no window).
  * **True drop** = `class_direction` = DROPPING when today's class is more
    than 0.5 ladder points below the window average (RISING above, SAME
    within, NO_HISTORY with no window); `class_drop_signed` = today minus
    the window average (its size).
  * **Proof required before training:** an independent recomputation (own
    code, from the raw tables, using only starts dated before the race date)
    equals the built columns on every target row; and for a sample of race
    dates, recomputing with every race on or after that date removed gives
    the same values.
* **Turf rail setting** = `rail_feet` = `races.temporary_rail_feet` of
  today's race (known before the race), NULL where not charted (dirt races
  and most turf races); the preprocessor's missing indicator applies.

### Arms

* **A** = 1.3.2's pinned 96 features (`candidate_1_4/registered/fund_cols_1_3_2.json`), the control.
* **B** = Doug's 34 columns above.
* **C** = odds only: the market block (`prepare_training_dpv1.DPV1_MARKET_FEATURES`)
  as the only inputs, same fold code and blend (as `candidate_1_4/odds_baseline.py`).
* **D (information only)** = B + `jockey_365d_winrate_shrunk` +
  `trainer_365d_winrate_shrunk`. The jockey/trainer combo is NOT in the
  built feature table (config-inactive), so it is not available and not added.

### Data, training and scoring (same as 1.4 except the two points marked)

* **All arms from one feature build on the shadow.db copy** (so shippers have
  their history): `candidate_1_4/feature_builder_targets.py --targets
  CT,DED,ELP,GP,MNR --years 2022,...,2026 --bundle off --lowmem` (1.3.2's
  rules: frozen pars, no 1.4 items). (**Different from 1.4**, which used
  wide.db.)
* **Training rows:** 2023+ at the 5 model tracks, restricted to the live DB's
  own rows (entry ids that came from the live copy, not from charts added to
  the shadow), as in 1.4. 1.3.2's fixed settings: half-life 913.125 days, l2
  0.001, max_iter 400, no interaction terms. Folds validate 2024, 2025, 2026
  (train on all earlier years from 2023).
* **Scored:** the registered 105,453 starts
  (`candidate_1_4/registered/scored_starts_2024_26.csv`, sha256 3a6ca6ca...)
  with the fixed shipper list (group `no_data_shipper`); non-shippers =
  `data_track` + `first_time`. The 9 GP 2025-03-30 starts with no odds are
  dropped from every arm, as in 1.4.
* **Blend fitted on EARLIER years only (the 1.5 rule; different from 1.4).**
  The 3-parameter model-plus-odds blend for year Y is fitted on year Y-1's
  out-of-sample predictions, never on Y: 2025 on the 2024 fold's, 2026 on
  the 2025 fold's. For 2024, a blend-only fold trains the same arm on 2022
  rows (live DB's own) and predicts 2023; 2024's blend is fitted on those
  2023 predictions. That 2022 fold is used for nothing else.

### Pass mark for B (both needed; information only)

1. **B on its own (no odds) is no worse than A on its own:** B's own ITM log
   loss (`p_fund`) is <= the upper end of A's own log loss 95% interval
   (race-clustered bootstrap, 2,000 resamples, seed 20261129). The paired
   B - A difference with its interval is reported alongside.
2. **B blended improves on odds-only (C) by at least as much as A blended:**
   (C - B_blended) >= (C - A_blended) in ITM log loss (point estimates,
   blended `y_pred`), i.e. B_blended <= A_blended. Paired interval reported.

Reported for every arm (not deciding): own and blended ITM log loss overall,
shippers, non-shippers; top pick (highest blended P(ITM), and highest own
P(ITM)) win % and ITM %; top-pick $2 win ROI from the charted win payouts;
B's 10 most heavily weighted inputs (coefficients on standardised inputs of
B's 2026-fold model).

### Doug feature-set test: RESULT 2026-12-08 = **B FAILS** (information only)

`doug_feature_set/arms.py score` -> `doug_feature_set/out/scores.json`. 105,444 scored
starts in 14,027 races (the 9 no-odds GP 2025-03-30 starts dropped from every arm, as in
1.4). PIT proof PASS before training (`out/pit_proof.json`). shadow.db untouched.

ITM log loss (lower = better):

| Arm | Own, overall | Own, shippers | Own, non-shippers | Blended, overall | Blended, shippers | Blended, non-shippers |
|---|---|---|---|---|---|---|
| A (96, 1.3.2) | 0.61069 | 0.62756 | 0.60762 | 0.55423 | 0.55916 | 0.55333 |
| B (Doug's 34) | 0.64172 | 0.66664 | 0.63717 | 0.55438 | 0.55915 | 0.55350 |
| C (odds only) | 0.55940 | 0.56459 | 0.55845 | 0.55448 | 0.55946 | 0.55357 |
| D (B + jockey, trainer) | 0.63148 | 0.65204 | 0.62773 | 0.55450 | 0.55925 | 0.55363 |

Top pick (highest blended P(ITM)), 14,027 races: A win 39.1% / ITM 74.9% / $2 win ROI
-15.7%; B 39.0% / 74.8% / -16.0%; C 38.9% / 74.8% / -16.1%; D 39.0% / 74.9% / -16.0%.
Own-model top pick: A 29.7% / 65.7% / -19.5%; B 27.2% / 62.4% / -16.6%; C 38.8% /
74.5% / -14.7%; D 28.6% / 64.1% / -19.4%.

Pass mark:
1. B own 0.64172 vs A own 95% interval [0.60871, 0.61255]: **NOT MET** (paired B - A
   +0.0310 [+0.0295, +0.0325]).
2. Gain over odds-only: B 0.00010 vs A 0.00025: **NOT MET** (paired B - A blended
   +0.000146 [+0.000025, +0.000277], worse; on shippers -0.000008 [-0.00041, +0.00041]).

B does not go on paper nightly. HOLD_STATUS unchanged. Not deciding: D's own model beats
B's (-0.0102), but blended D is worse than B (+0.000124 [+0.000061, +0.000190]); the
jockey/trainer rates add information the odds already carry.

## Doug short-price test (registered 2026-12-08, before any new result)

Doug's request (2026-12-08), after the read-only check that day: across DED 10/21-12/05
(208 races), Doug's post-scratch top picks under 2-1 won 47.2% against 38.1% implied
(+9.1 points, 95% interval -1.0 to +19.5). That check is the reason for this test, not
evidence for it: **those 208 races, and every card through 2026-12-05, don't count.**
**Paper only:** no money, no model change. HOLD_STATUS is unchanged.

**Races in the test.** From the first DED card after 2026-12-05 onward, every race where:
* Doug's **top pick** is the first horse in his listed order (`doug_picks.csv`) that ran
  (post-scratch; his list only, no alt; non-betting starters are not picks);
* his picks were **logged before post** (sent before that race's chart off time). A race
  that went off before the picks arrived is left out (`--late`). MISSING, PASS and blank
  rows have no pick and are left out;
* that horse goes off **under 2-1** at final odds (chart `final_odds` < 2.0).

**Recorded per race** (`tracking/short_price_test.csv`, via
`tracking/short_price_test.py add --date D` after the card is scored): final odds; implied
win chance = 1/(odds+1) divided by the sum of 1/(odds+1) over the race's betting runners
(the normalisation used in the 12/08 check); official finish; won (a $2 win payout; a
dead heat counts and pays as charted); the $2 win payout.

**Stop:** at 100 races, or at the end of the meet if fewer.

**Pass mark (all three):**
1. actual win % minus mean implied win chance is **above 0**;
2. the **90% interval** of that difference has its **lower end above -2 points**
   (bootstrap over races, 10,000 resamples, seed 20261208);
3. **$2 win ROI above -5%** (total win payouts / ($2 x races) - 1).

**Reporting:** running totals at every card scoring (`short_price_test.py status`). A
running total is not a verdict; the verdict is at 100 races (or the meet's end).

**Information only, same records: the model's over-5-1 top picks** (does 1-for-44 hold
up?). Model #1 = highest logged P(ITM) among horses that ran, from the record run
(`excluded_runs.csv` rules; a run built after post is left out), final odds > 5.0.
Same columns (arm `MODEL_LONG`), reported with a 95% interval; no pass mark.

## Final-fraction study (2026-12-16, read-only): PARKED

Doug's question: does the starter whose last race had the fastest final fraction win or
hit the board more often, and is that already in the odds? Registered before any result
(e114f72, `scripts_dpv1/analysis/final_fraction.py`): figure = leader's final split +
0.2 s per length gained or lost from the call nearest the last fraction to the finish,
in seconds per furlong; fastest closer = lowest last-race figure in the field (at least 2
starters with one); shadow.db, Thoroughbred races; discovery 2019-23, holdout 2024-26.

**Result (c62a549):** passed the market check by a hair (+0.2 pts, ROI -23%); not a
betting edge; candidate feature for a future version only if the overlap with
last_str_gain is low.
* Holdout, 68,736 races: fastest closer won 17.6% vs 17.4% implied, actual - implied
  +0.22 pts (90% interval +0.0002 to +0.44); $2 win ROI -23.0% vs -25.7% betting every
  starter. Discovery (59,303 races): +0.5 pts (+0.3 to +0.8), ROI -19.9% vs -24.9%.
* Last race on a different surface: -0.5 in the holdout. DED alone (about 1,900 races a
  period) is too small to tell (+0.1, interval about +-1.3).

**Redundancy check (2026-12-16, `analysis/final_fraction_overlap.py`):** the overlap
with the model's own stretch-run pair is HIGH.
* Figure vs `last_str_gain`, per starter: Pearson 0.77, Spearman 0.72 (DED 0.77 / 0.75).
* Within-field rank vs `last_str_gain_rank_pct`: 0.994 (DED 0.999). Inside one race
  everyone shares the leader's split, so the rank is the stretch-gain rank whenever the
  last fraction falls at the stretch call (64% of races).
* The fastest closer is also the top `last_str_gain` horse in 54.4% of races (chance
  19.9%; DED 52.7% vs 17.4%). What the figure adds is mainly the race's final-split
  time, i.e. comparing closers across different last races.

**Status: PARKED** (Doug, 2026-12-16). No feature test registered or run. Revisit only
for a future version, and only as the cross-race part (the final-split time), since the
within-field part duplicates `last_str_gain_rank_pct`. Model on HOLD; nothing changed.
