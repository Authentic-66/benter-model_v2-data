# Phase 6E — what got built

**Phase 6E is complete.** Piece 1 (prediction logging), Piece 2
(`score_predictions.py`), Piece 3 (`model_health.py`) and Piece 4
(`retrain_pipeline.py`), in that order below, plus the Phase 6D groundwork
addendum. Nothing here promotes a model; that stays a human decision.

## Piece 1: Prediction logging (done)

`card_picks.py --save` now writes a third artifact alongside the `.txt` and
`.csv` in `picks/`: one JSON line per horse appended to
`scripts_dpv1/logs/predictions.jsonl`. The directory is created on demand.

### Row schema

| field | type | notes |
|---|---|---|
| `prediction_id` | str | `{TRACK}_{date}_R{race}_pgm{pgm}_{YYYYmmdd-HHMMSS}` |
| `generated_at` | str | ISO 8601, second resolution, local time |
| `track` | str | uppercased |
| `race_date` | str | `YYYY-MM-DD`, as passed to `--date` |
| `race_num` | int | |
| `pgm` | str | program number — **string**, not int (coupled entries are `1A`, `5B`) |
| `horse_name` | str | |
| `p_itm` | float | model P(top 3), 4dp |
| `p_win` | float | Harville-inverted P(win), 4dp |
| `coverage` | float | **per-horse** feature coverage, 0–1 |
| `race_coverage` | float | race-level coverage — extra field, not in the spec; piece 3 buckets by race |
| `ml_odds` | str/null | morning line, null unless `--pp-file` was passed |
| `prime_power` | float/null | Brisnet Prime Power, null unless `--pp-file` was passed |
| `model_version` | str | e.g. `dpv1.2.0-4track` |
| `model_pkl` | str | basename of `--model`, e.g. `dpv1.pkl` / `dpv1_3track.pkl` |
| `rank` | int | 1 = top pick, by descending `p_itm` |
| `n_horses_in_race` | int | |
| `picks_file` | str | path relative to `scripts_dpv1/`, posix separators |

Missing values are `null` — NaN and the display table's empty-string
"no morning line" both normalise to `null` so downstream code has one case
to handle.

### Design decisions worth knowing

**`prediction_id` is stamped to the second, the picks filename to the minute.**
The filename convention was already minute-resolution and re-running a card
inside one minute (a late scratch, say) is routine — harmless for a file that
gets overwritten, fatal for an id that has to stay unique. Verified: a full
card plus a same-minute single-race re-run produced 121 rows and 121 distinct
ids.

**Append-only, never fatal.** `append_predictions()` catches `OSError` and
`prediction_rows()` is wrapped in a bare `except` at the call site. A full disk
or a locked file costs one log row and prints a warning; it never takes down
pick generation.

**Both models log.** `model_pkl` and `model_version` come from whatever
`--model` pointed at, so 4-track and 3-track runs land in the same file and are
separable at read time.

**`pgm` is a string.** The spec example shows `4`; program numbers are not
always integers. Piece 2 should join on `(track, race_date, race_num, pgm)`
with `pgm` compared as text.

### New flag

`--log-file PATH` overrides the default `logs/predictions.jsonl`. Only
consulted when `--save` is passed. Added for testing; not needed in normal use.

### Verification

```
python scripts_dpv1/card_picks.py --track CT --date 2026-08-28 --save
```
→ 112 rows across 13 races, 7–11 rows per race, all ids unique.

```
python scripts_dpv1/card_picks.py --track CT --date 2026-08-28 --race 5 \
    --pp-file CharlesTown/ct-pps-files/ctx0828y.pdf --save
```
→ 9 more rows appended, `ml_odds` and `prime_power` populated.

---

## Piece 2: Post-race scoring (done)

`scripts_dpv1/score_predictions.py` reads `logs/predictions.jsonl`, joins it to
the finishing positions in `racing_full.db`, and writes
`logs/scored_predictions.jsonl`.

```
python scripts_dpv1/score_predictions.py --track CT --date 2026-07-25
python scripts_dpv1/score_predictions.py --all            # retro-score everything
python scripts_dpv1/score_predictions.py --all --dry-run  # summarise, write nothing
```

Flags: `--track`, `--date`, `--all`, `--db`, `--pred-file`, `--out-file`,
`--dry-run`. `--all` scores every card present in the prediction log (narrowed
by `--track` if given) — that is the "retro-score all recent cards" path.

### Scoring fields (added to every predictions.jsonl field)

| field | type | notes |
|---|---|---|
| `actual_finish` | int/null | `finish_pos`; null for DNF |
| `hit_itm` | bool | finished 1-3 |
| `hit_win` | bool | finished 1 |
| `was_top_pick` | bool | `rank == 1` in this run |
| `top_pick_hit_itm` | bool/null | did *this race's* top pick hit; **null if it had no outcome** |
| `show_payoff` | float/null | `entries.show_payout`, per $2; non-null only for ITM horses |

Extra fields beyond the spec, all cheap and all wanted downstream:

| field | why |
|---|---|
| `top_pick_scratched` | makes the `top_pick_hit_itm` null case explicit for Piece 3 |
| `finish_status` | the only way to tell DNF from scratched from not-loaded |
| `final_odds` | Piece 3's ROI section, and any market comparison |
| `n_starters` | horses that actually ran, vs `n_horses_in_race` at prediction time |
| `scored_at` | when the join ran |

### The three ways a horse has no outcome

These are not interchangeable and the summary counts them separately:

* **scratched** — name appears in `races.scratched_horses`. No scored row.
* **no result recorded** — an `entries` row exists with `finish_status` NULL.
  In this corpus that is normally a disqualification: the loader renames the
  horse `DQ-<name>` and leaves `finish_pos` NULL, so the race ends up with no
  recorded winner at all. **168 of 29,020 results-loaded races (0.58%) have no
  `finish_pos = 1`.** Pre-existing corpus issue, not a scoring one, but it
  depresses measured win rate slightly and Piece 3 should know. No scored row.
* **unmatched** — no `entries` row and not on the scratch list. A real join
  failure; warns loudly. Zero of these across 131 rows scored so far.

A **DNF** (`finish_status = 'DNF'`, `finish_pos` NULL) *is* scored: the horse
ran and did not hit the board, so `hit_itm` is false with `actual_finish` null.

### Why a scratched top pick is null, not false

Counting a scratched top pick as a miss biases the model's headline metric
downward by however often the top pick scratches. When rank 1 has no outcome,
the race carries `top_pick_hit_itm = null` and `top_pick_scratched = true`.
**Piece 3 must exclude those races from the denominator, not count them as
misses.** This matches how the CT 2026-08-28 card was checked by hand (7 of 12
non-scratched top picks, from a 13-race card).

### Idempotency

Re-scoring rewrites that card's rows rather than appending. Every row matching
the `(track, race_date)` being scored is dropped from
`scored_predictions.jsonl` and replaced; other cards pass through untouched.
The rewrite goes via a `.tmp` file and `os.replace`, so an interrupted run
cannot truncate the history. Verified: scoring CT 2026-07-25 three times leaves
131 rows and 131 distinct `prediction_id`s, with the ELP rows intact.

### Grouping

Rows group by `(generated_at, model_pkl, race_num)`, not by race alone. A card
can be run more than once — a different model, or a re-run after a scratch —
and each run is a separate opinion with its own rank 1.

### Verification

| card | races | rows | top pick ITM | top pick WIN | show ROI |
|---|---|---|---|---|---|
| CT 2026-07-25 | 9 | 56 | 6/9 = 66.7% | 2/9 = 22.2% | -23.3% |
| ELP 2026-08-21 | 9 | 75 | 4/9 = 44.4% | 3/9 = 33.3% | -27.0% |

All 131 scored rows were cross-checked against a second independent SQL query:
zero mismatches on `actual_finish`, `hit_itm`, `hit_win`, `finish_status` and
`show_payoff`. 17 of 18 race-runs contain exactly 3 ITM horses; the 18th is the
`DQ-Oscor` race described above. Every race-run has exactly one `was_top_pick`.

**These two cards are inside the training corpus** (`dpv1.pkl` was trained
2026-08-22), so the rates above verify the plumbing, not the model. They are
not out-of-sample performance and must not be read as such.

### ~~Blocked~~ RESOLVED 2026-08-29: CT 2026-08-28

The card the spec asks to score has **no results in `racing_full.db`** — all
112 entries have `finish_pos` and `finish_status` NULL. `CT082826USA.pdf` is on
disk in `CharlesTown/ct-results-2026/` but has never been parsed; the newest
row in `parsed_files` is ELP 2026-08-21, loaded 2026-08-22. The same is true of
CT 2026-08-29, ELP 2026-08-22 and ELP 2026-08-23 — these are the four
"upcoming card" days, loaded from entries with no outcomes.

The scorer handles this correctly (skips the races, warns, writes nothing), but
the 58% sanity check cannot be reproduced from the database until the results
PDF is loaded. **Loading it is Piece 4 step 1**, which also has to guard the
NaN-as-False labeling bug on exactly these upcoming-card rows.

---

## Result load, 2026-08-29 (manual Piece 4 step 1)

Ran `scripts_dpv1/_load_pending_results.py`. Backup at
`scripts/racing_full.db.pre6e.bak` (taken before any write).

| card | purged | loaded |
|---|---|---|
| CT 2026-08-28 | 112 entries / 13 races / 224 derived | 13 races, 100 entries, 62 exotics |
| ELP 2026-08-22 | 105 / 9 / 210 | 9 races, 84 entries, 55 exotics |
| ELP 2026-08-23 | 101 / 9 / 303 | 9 races, 85 entries, 55 exotics |

Post-load integrity: zero duplicate `(race_id, program_num)`, zero orphaned
rows in `entry_features_dpv1` or `computed_speed_figures_dpv1`.

### The purge is mandatory, and it is not just a retrain concern

`entries` carries `UNIQUE(race_id, program_num)`; `db_loader` inserts with
`INSERT OR IGNORE` and `ingest_race_day`/`ingest_race` return the *existing*
row when the day is present. Loading a chart onto a day already loaded as an
upcoming card therefore **silently drops every result row and reports
success** — the NULL `finish_pos` entries survive and the race rows never get
their chart fields. Piece 4 must purge before it loads, not just before it
trains.

### Side effect: feature tables are emptied

The purge deletes `entry_features_dpv1` / `computed_speed_figures_dpv1` rows
for those entries (they key on `entry_id` and would otherwise orphan). The
reloaded entries have **no feature rows**, so `card_picks.py` cannot score
those three cards until the DPv1 feature pipeline is re-run — it warns
`race_id=N has no rows in entry_features_dpv1` and produces nothing.

This does not affect the scoring below: those predictions were logged *before*
the purge and the results were loaded after. But **Piece 4 must rebuild
features after its purge/load step**, or the freshly loaded cards are
unpredictable.

### Validation against manual scoring

| card | scorer | manual | match |
|---|---|---|---|
| CT 2026-08-28 | top pick ITM **7 / 12 = 58.3%** | 7 of 12 | yes |
| ELP 2026-08-23 | top pick ITM **8 / 8 = 100%** | 8/8 | yes |
| ELP 2026-08-22 | top pick ITM 5 / 9 = 55.6% | — | — |

CT 2026-08-28 detail: 13 races, 12 scratches, 1 DNF, 109 scored rows. R13's top
pick was scratched and is excluded from the denominator, giving 12 not 13.

ELP 8/22 and 8/23 were scored from the **original pre-race picks CSVs** in
`picks/`, joined to the DB directly — those cards predate Piece 1, so they have
no rows in `predictions.jsonl`. They cannot be re-predicted into the log until
features are rebuilt (see above).

### Bug found and fixed: re-run races were double-counted

The first scored pass reported CT 2026-08-28 as **8/13 = 61.5%**, not 7/12.
The scored rows were correct; `print_summary` was wrong. R5 had been predicted
twice (once with the whole card, once alone with a PP file), and both runs'
top picks were counted — inflating both numerator and denominator.

Fixed with `latest_run_only()`: the scored file still keeps every run, because
the audit trail is the point, but rates are computed from the most recent run
per race and the summary reports how many rows were superseded.

**Piece 3 must call `latest_run_only()` before aggregating anything.** Without
it, any card that gets re-run pulls the rolling average toward its own result,
weighted by how many times it happened to be re-run.

## Queued: CT backlog (Part 2, not executed)

`scripts_dpv1/_load_ct_backlog.py` — defaults to `--dry-run`, needs
`--execute`. Dry run verified: **14 unparsed files, 13 unique charts**, CT
2026-07-30 through 2026-08-27, 106 races and 749 entries. None of the 13 dates
exist in the DB, so no purge is expected; the guard runs anyway and would purge
rather than silently no-op.

The duplicate: `20260801-usa-ct-a-d.standard.pdf` and
`20260801-usa-ct-a-d.standard (1).pdf` are byte-identical — 125,161 bytes,
sha256 `45f7df71b568…`. The **file without the `(1)` suffix is canonical**; the
`(1)` copy is a browser re-download one minute newer and is skipped, with no
`parsed_files` row.

Dedup is by sha256 with the canonical file chosen **by name, not sort order** —
`(1)` sorts *before* the clean name, so a naive `sorted(glob('*.pdf'))` walk
keeps the copy and discards the real filename.

---

## CT backlog load + feature rebuild, 2026-08-29

Backup taken first: `scripts/racing_full.db.pre-backlog.bak`.

`_load_ct_backlog.py --execute` loaded **13 charts, 108 races, 749 entries,
535 exotics** (CT 2026-07-30 → 2026-08-27). The `(1)` duplicate was skipped and
not recorded in `parsed_files`. No date needed a purge.

Feature rebuild, in this order — both are whole-corpus drop-and-replace, there
is no per-date rebuild:

```
python scripts_dpv1/speed_figures_dpv1.py compute    # 220,581 rows, 84.7% with a figure
python scripts_dpv1/feature_builder_dpv1.py build    # 220,581 rows x 107 cols, 66s
```

Confirmations:

* All 16 dates present (13 backlog + CT 8/28, ELP 8/22, ELP 8/23).
  `parsed_files` success rows 3,284 → 3,300 (+16).
* `entry_features_dpv1` complete for all three reloaded cards — CT 8/28
  100/100, ELP 8/22 84/84, ELP 8/23 85/85 — and for the backlog. Zero orphans.
* Re-scoring picked up nothing new: the only card still skipped is CT
  2026-08-29, whose chart has not been published yet.

### Rolling totals

| | |
|---|---|
| scored rows | 240 (240 distinct `prediction_id`) |
| cards covered | 3 — CT 2026-07-25, CT 2026-08-28, ELP 2026-08-21 |
| rows after run-dedupe | 231 (9 superseded) |
| distinct races scored | 31 |
| pooled top pick ITM | 17 / 30 = 56.7% |
| pooled top pick WIN | 8 / 30 = 26.7% |
| pooled show ROI | $40.54 on $60.00 = **-32.4%** |

Pooled figures mix in-corpus and out-of-corpus cards and are **not** a
performance measurement. Piece 3's job is to separate them.

Per card, unchanged from the previous pass:

| card | top pick ITM | in log? |
|---|---|---|
| CT 2026-08-28 | **7 / 12 = 58.3%** | yes |
| ELP 2026-08-23 | **8 / 8 = 100%** | no — scored from the original picks CSV |
| ELP 2026-08-22 | 5 / 9 = 55.6% | no — scored from the original picks CSV |
| CT 2026-07-25 | 6 / 9 = 66.7% | yes |
| ELP 2026-08-21 | 4 / 9 = 44.4% | yes |

ELP 8/22 and 8/23 predate Piece 1 and have no rows in `predictions.jsonl`, so
they sit outside the scored log. Now that features are rebuilt they *can* be
re-predicted into it — but the field would be the post-scratch starter list
from the chart, not what was on the board pre-race, so the ranks would not
necessarily reproduce the originals. Back-filling from the picks CSVs would be
faithful; neither has been done.

---

## Piece 3: Model health dashboard (done)

`scripts_dpv1/model_health.py`. Reads `logs/scored_predictions.jsonl`, joins
race metadata from `racing_full.db`, prints. Never writes.

```
python scripts_dpv1/model_health.py                      # rolling summary
python scripts_dpv1/model_health.py --out-of-corpus      # the real number
python scripts_dpv1/model_health.py --track CT
python scripts_dpv1/model_health.py --model dpv1.pkl
python scripts_dpv1/model_health.py --last-n 100
python scripts_dpv1/model_health.py --since 2026-08-01
```

Also `--until`, `--in-corpus`, `--training-cutoff DATE`, `--model-file`,
`--db`, `--scored-file`. Output is ASCII — the Windows console mangles box
drawing the same way it mangles em-dashes.

### Constraints from Pieces 1-2, all enforced

* `latest_run_only()` is applied **before anything is counted**. Without it CT
  2026-08-28 reads 8/13 instead of 7/12.
* Races with `top_pick_scratched` leave the ITM **and** WIN denominators.
* Races with no recorded winner (DQ) leave the **WIN** denominator only; the
  board is still well defined, so they stay in ITM. Detected from the DB
  (`EXISTS finish_pos = 1`), not inferred from the scored rows.
* Uses `race_coverage` for coverage buckets, `n_starters`, `final_odds`,
  `show_payoff`, `finish_status` via Piece 2's fields.

### The corpus split is data-driven, and the spec's date rule is wrong

The spec says out-of-corpus is `race_date > 2026-08-22`, then lists ELP
2026-08-22 as out-of-corpus. Both cannot hold. The chart load times settle it:

| card | chart parsed_at | vs trained_at 2026-08-22T14:20Z | corpus |
|---|---|---|---|
| CT 2026-07-25 | 2026-07-31 17:07 | before | in |
| ELP 2026-08-21 | 2026-08-22 01:47 | before | in |
| ELP 2026-08-22 | 2026-08-29 18:32 | after | **out** |
| ELP 2026-08-23 | 2026-08-29 18:32 | after | **out** |
| CT 2026-08-28 | 2026-08-29 18:32 | after | **out** |

ELP 2026-08-22 ran *on* the cutoff date but its chart was not loaded until a
week after the model was trained, so it is genuinely out-of-sample. The
inventory in the spec is right; the date rule is not.

Default behaviour therefore compares `parsed_files.parsed_at` against the
reference pickle's `trained_at`. `--training-cutoff DATE` forces the date rule;
running it with `2026-08-23` reproduces the spec's error and moves ELP 8/22
into the in-corpus bucket, which is a useful demonstration of why the default
is not that.

### Alert thresholds

Spec bands, with a floor: a bucket under **20 races** is printed as `(thin)`
and never alerted on. The bands were written for ~100-race windows and firing
them on nine races manufactures alarms out of noise. All four rules were
exercised against synthetic windows and fire correctly; a thin window prints
`window too thin to alert on`, not `all metrics within expected bands`.

### Back-fill: ELP 8/22 and 8/23 (`_backfill_picks_csv.py`)

Those cards predate Piece 1 and existed only as `picks/*.csv`. Re-predicting
them today would not reproduce them — the charts are loaded now, so the field
is the post-scratch starter list and the Harville inversion renormalises over a
different set of horses. The CSVs are the actual pre-race opinion, so 206 rows
were back-filled from them and scored. They reproduce the manual numbers
exactly: ELP 8/22 **5/9**, ELP 8/23 **8/8**.

**Model attribution: `dpv1.2.0-4track`, from the picks-file header.** The CSV
carries no model version but the `.txt` beside it does — the runner writes
`DPv1 <version> -- <TRACK> <date>` as its second line. Both back-filled cards
read `dpv1.2.0-4track`, so that is written to `model_version` with
`backfill_attribution: "picks_file_header"` recording where it came from.
`model_pkl` stays null: the header records a version, not an artifact filename.

**A timezone trap worth remembering.** `dpv1.pkl` has
`trained_at = 2026-08-22T14:20:19Z` and these cards were generated at 09:24 and
09:44 *local*. Read side by side that looks like the picks predate the model —
but local time here is **UTC-5**, so training finished at 09:20 local and the
cards were predicted minutes later on the freshly trained 4-track model. An
earlier version of this document drew the wrong conclusion from exactly that
comparison. Convert before inferring.

The *earlier* runs of both cards — ELP 8/22 at 08:13, ELP 8/23 the night before
at 23:30 — do carry `dpv1.1.0` in their headers. The back-fill names the
09:24/09:44 files explicitly rather than globbing, so it picks the 4-track pair.

`_backfill_picks_csv.py --replace` rewrites previously back-filled rows for
these cards instead of skipping them as duplicates; that is the one sanctioned
exception to the log being append-only, and it goes via a temp file.

### Verification

| filter | result | target |
|---|---|---|
| `--track CT --since/--until 2026-08-28` | ITM **7 / 12 = 58.3%** | 7/12 |
| `--track ELP --since/--until 2026-08-23` | ITM **8 / 8 = 100%** | 8/8 |
| `--track ELP --since/--until 2026-08-22` | ITM **5 / 9 = 55.6%** | 5/9 |
| `--in-corpus` | 18 races, ITM 55.6% | CT 7/25 + ELP 8/21 |
| `--out-of-corpus` | 31 races, ITM **20/29 = 69.0%** | CT 8/28 + ELP 8/22 + 8/23 |
| `--model dpv1.2.0-4track --out-of-corpus` | 31 races, ITM **20/29 = 69.0%** | all attributed to one model |
| `--model dpv1.pkl --out-of-corpus` | 13 races, ITM **7/12 = 58.3%** | CT 8/28 only (back-fill has no `model_pkl`) |

### How to read the current numbers

The `--out-of-corpus` figure is **20 / 29 = 69.0%**, and all 29 races are
`dpv1.2.0-4track` — 12 logged by the runner (CT 8/28) plus 17 attributed from
picks-file headers (ELP 8/22, 8/23). It is a single-model, genuinely
out-of-sample number.

It is also 29 races. It sits **above the 68% alert ceiling**, and one card
carries it: ELP 2026-08-23 went 8-for-8. Drop that card and the remaining 21
races run 12/21 = 57.1%, which is squarely in the target band. The honest read
is that the model looks fine and the sample is far too small to say more.

Per card, out-of-sample: CT 8/28 **7/12 = 58.3%**, ELP 8/22 **5/9 = 55.6%**,
ELP 8/23 **8/8**. Piece 4 should not use any of this as a promotion criterion
until the window is several hundred races.

Note `--model dpv1.pkl` matches only CT 8/28, because the back-filled rows have
no `model_pkl`. Use `--model dpv1.2.0-4track` to select all 29.

### Mixed-window banner

The header names the model. It appends `(MIXED -- rates below span more than
one model)` only when the window genuinely spans models:

| window | banner |
|---|---|
| runner-logged + attributed, same version | no banner |
| attributed row with a *different* version | **MIXED** |
| any row with no version at all | **MIXED** |

An attributed back-fill is a recorded fact about a known model, not a gap, so
it counts as the version it names. A `=== Provenance ===` block reports how
many races were attributed and from where, so the header's confidence is always
traceable to its source.

`By Model` groups by **version**, not by pickle filename — an attributed
back-fill has a version but no filename, and version is the model's identity.

### No-bridge runs in the live log (recorded 2026-10-02)

Three logged runs were made **without `--pp-file`**, so the PP feature bridge
(`apply_to_card`) was skipped. The PP reranker still fired, because it reads
`pp_entries_raw` from the DB, but the fundamental P(ITM) is not the standard
bridged run:

| card | run (`generated_at`) | status |
|---|---|---|
| GP 2026-09-04 | logged run | **no-bridge, scored, is the record** |
| CT 2026-10-01 | `2026-10-01T18:31:58` | **no-bridge, scored, is the record** (kept deliberately; not re-logged) |
| GP 2026-10-02 | `2026-10-02T08:49:44` (morning) | no-bridge, **superseded** pre-race by the bridged `2026-10-02T09:15:31` run |

How to spot one in the log: `coverage == corpus_coverage` for every horse on
the card (the bridge lifts coverage on most horses, e.g. 55/68 on GP 10/2).

Measured effect on CT 10/1, re-scored read-only both ways at the same seed:
131/134 P(ITM) values move (max ±0.10), and the top pick differs in R4
(Celtic Diva → Collective Bargain) and R7 (Hammer → Re Markably). GP 10/2: no
top pick changed. When reading `model_health`, treat GP 9/4 and CT 10/1 as a
slightly different scoring path from the bridged cards. `model_health.py`
(Piece 3) was not modified to flag them.

`card_picks.py` now warns in the page header and on stderr when a card has
staged PP rows but no `--pp-file` (commit `2359201`). Standing procedure:
**always pass `--pp-file`.**

### Post-time logs in the live log (recorded 2026-10-15)

Some races were logged after they had gone off. Their results were not loaded,
so the model could not see them and the Piece 1 guard correctly let them log.
Even so, they are not strictly pre-race predictions. Keep them in the record,
but read them as flagged.

| card | run (`generated_at`) | post-time races | pre-race races |
|---|---|---|---|
| DED 2026-10-14 | `2026-10-14T18:22:02` (page header 18:19) | R1–R4 | R5–R8 |

`model_health.py` does not flag these. Card review:
`tracking/DED_2026-10-14_review.md`.

### Pre-fix logs in the live log (recorded 2026-10-15)

The PP text reader guard (`2398a72`) and three parser fixes landed on
2026-10-15: horse-block boundaries (`87ee6fa`), the career-record header box
(`c1143dd`) and the Prime Power map (`02c0163`). The two DED cards below were
logged before them. They stay in the record as **pre-fix** and are **not
re-logged**. Read them as produced by the older parse:

| card | run (`generated_at`) | bridged with | what the fixes would change |
|---|---|---|---|
| DED 2026-10-10 | both logged runs | **pdftotext** (Git's Xpdf; inferred, 12–1) | the whole text path. pdftotext is no longer the standard reader |
| DED 2026-10-14 | `2026-10-14T18:22:02` | pdfplumber (confirmed) | block bleed (R5 #4 Olympiad's Choice phantom last race; R5 #3 Here Comes Hellcat read the previous horse's line), blank surface/distance records, blank Prime Power on R6 #8 |

Re-scoring DED 10/14 with all three fixes on the pre-results backup DB at the
same seed: 58 of 80 P(ITM) values move, 18 by more than 1pp, and no race's top
pick changes. The largest move is R5 #3 Here Comes Hellcat, 27.6 → 40.7. Most
of that comes from follow-up #10: her real last race was beaten 49 lengths,
and the coefficient on that feature is positive.

**First post-fix card: DED 2026-10-15** (`generated_at 2026-10-15T16:52:08`,
`picks/DED_2026-10-15_20261015-1652.txt`, 88 rows).
* **Code:** it ran on commit `2d574f1`, with no uncommitted code changes. That
  includes the reader guard, the three parser fixes, #10 option (c), the #9
  label and #11 (today's weight bridged; equipment flag not bridged).
* **How it was run:** `load_pp_card.py load`, then the speed-figure and
  feature rebuilds, then `card_picks.py --pp-file ... --save` at the default
  seed 6001.
* **DB:** before the load, `racing_full.db.pre-ded1015.bak`; as it stood at
  run time, `racing_full.db.ded1015-run.bak`.
* **Reproduced:** re-scoring the card from the run-time DB into a scratch log
  gave all 88 rows identical in every field except `generated_at`,
  `picks_file` and `prediction_id`.
* **Still affected by #12:** the pre-race equipment-flag skew, which shows as
  "blinkers change" in most reasons.

### Results catch-up, 2026-10-18

* **Backup:** `scripts/racing_full.db.pre-results1018.bak`, verified: same
  sha256 as the live DB at copy time, `integrity_check` ok on both, and the
  same counts in races, entries, horses, exotic_payouts,
  entry_features_dpv1 and parsed_files.
* **Loaded 31 charts** with `retrain_pipeline.load_charts`, after a dry
  parse found no duplicate dates:
  * CT 10/1–10/3, 10/8–10/10, 10/14–10/17;
  * GP 9/5, 9/6, 9/11–13, 9/18–20, 9/25–27, 10/2–10/4, 10/9–10/11,
    10/16–10/18;
  * DED 10/17.
  * Totals: 279 races, 1,970 entries, 1,384 exotic rows, 0 errors. The three
    pre-race cards (CT 10/1, GP 10/2, DED 10/17: 235 entries) were purged
    first.
  * Parser warnings: DQs on CT 10/3, 10/9 (2), 10/10 and GP 9/12, 9/20,
    10/4, 10/9, 10/18; dead heats on CT 10/8, GP 9/11, 10/3 and 10/4. None
    of them is on a logged card.
* **Scored** (official `score_predictions.py` figures; re-ranked = the model's
  order among horses that ran):

  | card | logged run | official #1 ITM | re-ranked #1 ITM (W) | top-3 overlap | top-3 wheel | super box |
  |---|---|---|---|---|---|---|
  | CT 10/1 | 18:31:58, **no-bridge record** | 3/8 | 3/8 (0) | 11/24 | 1 (R8) | 0 |
  | GP 10/2 | 09:15:31, bridged (08:49 run superseded) | 4/8 | 5/9 (1) | 17/27 | 1 (R4) | 1 (R2) |
  | DED 10/17 | 07:58:47, bridged | 6/9 | 7/10 (5) | 16/30 | 1 (R10) | 1 (R6) |

  The other 28 charts are not logged cards. They are new corpus rows only,
  which the live model sees as history at scoring time and as labels only at
  the next retrain. DED 10/17 review: `tracking/DED_2026-10-17_review.md`.
* **Rebuilt once at the end:** speed figures, then features (318,724 rows =
  entries).

### DED meet tracking files (recorded 2026-10-15)

All files are in `scripts_dpv1/tracking/`. None of them feeds the model.

| file | what | when |
|---|---|---|
| `don_picks.csv` | Don's four picks plus the alt, per race | as he publishes them |
| `don_bets.csv` | Don's Pick of Destiny (POD) and Pick 4 part wheels. At DED, EP4 = R2–R5 and LP4 = R5–R8; on 10/15 the legs matched his race picks | as he publishes them |
| `watch_list.csv` + `check_watch_list.py` | watch-list horses, trainers and jockeys; the script lists every race with one | after each PP card load |
| `watch_people_tally.py` → `watch_people_tally.csv` | DED tally for watch-list trainers and jockeys, see below | after each results load |
| `doug_picks.csv` (added 2026-10-22) | Doug's own picks, up to four per race (blank = "Pick 'em"); third benchmark beside the model and Don. Made on race day with scratches and odds known, unlike Don's and the model's. Scratched picks drop; no alt | as Doug sends them |
| `doug_bets.csv` | Doug's own bets (`note` column; amount "unknown" until TwinSpires history is added) | as Doug sends them |
| `DED_<date>_review.md` | card review: model vs result vs Don | after each results load |

* **People matching:** last name plus first name, and the middle initial only
  when both sides have one. "Ward, Ronnie" on a chart and "Ward Ronnie P" on
  a PP are the same trainer.
* **Watch list on 2026-10-15:**
  * horse Discerner;
  * trainers Ronnie P. Ward, Rylee Magnon and W.B. Calhoun;
  * jockey Devin H. Magnon.
* **The tally**, for this meet and for all DED results in the DB:
  * starts, wins, ITM, and $2 win ROI;
  * ITM against the summed P(ITM) the model gave their starters.
* **That model comparison uses logged record runs only.** Older DED charts
  are in the training data, so re-scoring them would flatter the model. It is
  meant to show whether the model under-rates a trainer or jockey, or whether
  they simply stand out, and it needs many more logged starts before it can
  say either.

### Bet terminology (Doug, 2026-10-15). Use it in every doc and report.

* **Box:** N horses in all orders. For example, a 4-horse superfecta box is 24
  combos.
* **Wheel:** ALL in one or more positions. For example, 1,2,3/1,2,3/1,2,3/ALL.
* **Part wheel:** specific horses in each position, with no ALL. For example,
  Don's Pick 4 tickets.

Corrected 2026-10-15: the bet tracked as "tri-box key" (the model's top 3 in
1st–3rd, ALL 4th) is a **superfecta wheel**, now called the "top-3 wheel".
It was mislabelled in `tracking/DED_2026-10-14_review.md` and in the
hindsight table below. "Super box" was correct.

### HINDSIGHT DIAGNOSTIC: shadow re-score of the logged cards (2026-10-15)

> **This is not a re-log, and the logged runs remain the record.** It asks how
> the logged picks would have differed on the fully fixed code. Nothing was
> written to `logs/predictions.jsonl`.

**Method**
* Code: commit `634be74`, the reader guard plus every fix through #12.
* Model: the live model `dpv1.3.0-5track`, seed 6001, 10,000 iterations.
* Data: a scratch copy of the live DB.
  * Every PP card was re-staged with the current parser.
  * CT 10/1 and GP 10/2, which have no results, were re-loaded with the
    current loader.
  * Speed figures and features were rebuilt.
* Logged side: each card's record run, meaning the latest run per race of
  the model that was live then (the `score_predictions` rule).
* Scoring: both rankings are re-ranked among starters, with DNF last.
  * top-3 wheel: a superfecta wheel 1,2,3/1,2,3/1,2,3/ALL on the model's top
    3. It hits when the top-3 set equals the actual 1-2-3. This column was
    first published as "tri-box"; it is a wheel.
  * super box: a 4-horse superfecta box of the top 4 (24 combos). It hits
    when the top-4 set equals the actual 1-2-3-4.
* Script and logs: session scratch (`shadow/`).

**Read the totals with three caveats.**
1. **Jul–Sep cards are in-sample for the fixed run.** `dpv1.3.0-5track` was
   trained 2026-09-19 on a corpus that already held those charts, while the
   logged runs used `dpv1.2.0-4track` before the races. Their "fixed" numbers
   are flattered, and they mix a model change with the code fixes.
2. **Cards with results score on chart rows.** Today's weight and equipment
   come from the chart, not the PP, which is also a hindsight advantage.
3. **Some logs were written after the race date:** CT 7/25, ELP 8/21 and
   CT 8/28. The CT 8/29 record run under the rule is an 8/31 re-run.

| card | logged record run | races | #1 ITM | #1 win | top-3 hits | top-3 wheel | super box | top-pick changes |
|---|---|---|---|---|---|---|---|---|
| CT 7/25 | 08-29 13:19 (after race day) | 9 | 6 → 6 | 2 → 2 | 17 → 17 | 1 → 1 | 4 → 4 | 0/9 |
| ELP 8/21 | 08-29 13:19 (after race day) | 9 | 4 → 4 | 3 → 3 | 14 → 15 | 1 → 1 | 0 → 1 | 3/9 |
| ELP 8/22 | 08-22 09:44 | 9 | 5 → 6 | 1 → 2 | 12 → 13 | 0 → 1 | 0 → 0 | 5/9 |
| ELP 8/23 | 08-22 09:24 | 9 | 9 → 8 | 4 → 3 | 14 → 16 | 2 → 2 | 0 → 2 | 3/9 |
| CT 8/28 | 08-29 08:34 (after race day) | 13 | 8 → 9 | 3 → 4 | 24 → 20 | 2 → 1 | 1 → 2 | 3/13 |
| CT 8/29 | 08-31 08:17 (re-run after race day) | 8 | 3 → 5 | 1 → 2 | 14 → 18 | 0 → 2 | 2 → 2 | 2/8 |
| GP 9/4 | 09-03 20:17 | 9 | 7 → 7 | 2 → 3 | 16 → 16 | 1 → 1 | 2 → 4 | 2/9 |
| DED 10/10 | 10-10 12:27 | 9 | 5 → 5 | 4 → 4 | 12 → 13 | 0 → 0 | 1 → 1 | 4/9 |
| DED 10/14 | 10-14 18:22 | 8 | 3 → 2 | 1 → 2 | 13 → 14 | 0 → 1 | 0 → 0 | 4/8 |
| CT 10/1 | 10-01 18:31 | no results loaded | | | | | | 2/8 |
| GP 10/2 | 10-02 09:15 | no results loaded | | | | | | 3/9 |
| DED 10/15 | 10-15 16:52 | no results yet | | | | | | 4/8 |
| **Total, all scored** | | **83** | **50 → 52** | **21 → 25** | **136 → 142** of 249 | **7 → 10** | **10 → 16** | |
| **Out-of-sample only (DED 10/10 + 10/14)** | | **17** | **8 → 7** | **5 → 6** | **25 → 27** of 51 | **0 → 1** | **1 → 1** | |

**Reading.**
* The only clean comparison is the two October DED cards: 17 races, where
  the fixed code is about level with the logged picks (one fewer #1 ITM, one
  more win, two more top-3 hits).
* The all-card gain is mostly from in-sample cards and should not be taken
  as an estimate of the fixes' value.
* The top pick differs in 35 of the 108 races compared, including races with no results yet.

Every earlier card is also pre-fix: CT 8/28, CT 8/29, ELP 8/22 and ELP 8/23
were staged with pdftotext, and GP 9/4, CT 10/1 and GP 10/2 have the
pdfplumber block bleed. Only the two DED cards were asked to be marked; the
reader per card is in `PP_READER_AUDIT.md` §4.

---

## Carry-forward notes for Piece 4

Three constraints established while building Pieces 1-3. All have already
caused a wrong number once.

**1. Filter candidate-vs-current by `model_version`, never `model_pkl`.**
`model_pkl` is null for every back-filled row, so filtering on it silently
drops legitimate baseline data — `--model dpv1.pkl` returns 12 races where
`--model dpv1.2.0-4track` returns 29. A promotion comparison run on the
filename would be judged against less than half the available baseline.

**2. Normalise every timestamp to UTC before comparing.** `parsed_files.parsed_at`
is UTC, the pickle's `trained_at` is UTC with an offset, picks-file stamps and
file mtimes are local (UTC-5 here). Comparing across those unconverted is what
produced the wrong provenance conclusion for ELP 8/22-8/23. Piece 4 compares
timestamps in at least three places — new-PDF detection, the corpus cutoff, and
model-artifact age — so it should add a `to_utc()` helper to `dpv1_runtime.py`
and route every comparison through it rather than repeating the fix.

**3. Expected baseline is ~57%, not 69%.** The out-of-corpus aggregate is
20/29 = 69.0%, and it is honest, but ELP 2026-08-23's 8-for-8 carries it.
Excluding that card, the remaining 21 races run **12/21 = 57.1%** — the more
realistic figure for Piece 4 to treat as the expected baseline. Neither number
is enough sample to gate a promotion on. Piece 4 should require a materially
larger window before its recommendation means anything, and should say so in
its output rather than reporting a delta on 29 races as if it were decisive.

---

## Addendum: `shipper_flag` and `corpus_coverage` (Phase 6D groundwork)

`card_picks.py` gained two more logged fields on 2026-08-29. Piece 3 does not
read them yet; they are logged now so that a window exists to analyse later.

| field | type | notes |
|---|---|---|
| `shipper_flag` | bool | corpus coverage < 60% **and** < 2 prior starts across CT/ELP/GP/MNR |
| `corpus_coverage` | float | per-horse coverage **before** the PP bridge runs |
| `maiden_flag` | bool | **race-level**, repeated on every row in the race: race type starts with `MAIDEN` **and** ≥1 starter has < 3 corpus career starts (NULL counts as under) |

`coverage` remains the post-bridge figure shown in the table, so a row can
legitimately read `shipper_flag: true` with `coverage: 0.64` — the flag was
decided on `corpus_coverage: 0.46`. The two are different measurements and
both are kept.

Rationale and the underlying gap are in `PHASE_6D_ROADMAP.md`. When enough
cards accumulate, the question worth asking is the ITM rate of flagged horses
against unflagged — that is the empirical case for or against wiring
`pp_entries_raw` into the feature builder.

---

## Piece 4: Weekly retrain pipeline (done)

`scripts_dpv1/retrain_pipeline.py`. Dry run is the default; `--execute` does the
work. **It never promotes** — it prints the copy command and stops.

```
python scripts_dpv1/retrain_pipeline.py              # dry run, touches nothing
python scripts_dpv1/retrain_pipeline.py --execute    # load, rebuild, train, compare
```

Flags: `--db`, `--model`, `--all-tracks`, `--skip-load`, `--version`, `--keep`.

Eight phases: discover charts → report loaded upcoming cards → purge+load →
rebuild features → label guard → train candidate → compare → prune + log.

### The three orderings it enforces

1. **Purge before load** — `entries` has `UNIQUE(race_id, program_num)` and the
   loader uses `INSERT OR IGNORE`, so a chart loaded onto an already-populated
   day is silently discarded while reporting success.
2. **Rebuild features after load** — purging cascades to `entry_features_dpv1`
   and `computed_speed_figures_dpv1`; skip it and `card_picks.py` refuses the
   reloaded cards.
3. **Dedupe by sha256, not filename** — inherited from the backlog-loader fix.
   Every candidate chart is checked against `parsed_files.file_sha256`.

### Deviation: the label guard checks the labels, not the row count

The spec says to refuse the retrain when loaded upcoming cards are found. Taken
literally that blocks every retrain in normal operation, because a card loaded
for tonight's picks *is* an upcoming card and is supposed to be there. And
`prepare_training_dpv1.drop_unrun_races` has removed them from the labels since
Phase 6C.

So the guard checks the thing that actually matters instead of the proxy: it
builds the training frame and asserts that no race in it has zero finishers.
If one survives, it refuses with exit code 2. Upcoming cards are still listed
in phase 2, and any with a chart on disk get purged and reloaded in phase 3.

### Deviation: `model_health --model <new>` cannot work as specified

The spec asks for `model_health.py --model <candidate>` against the current
model. `model_health` reads *scored live predictions*, and a model trained
ninety seconds ago has never made a pick — its live sample is zero by
construction and stays zero for weeks.

The primary comparison is therefore **cross-validated fold predictions**: the
out-of-sample predictions `train_dpv1.py final` writes for every race, on the
same year-fold splits, restricted to races both models scored. Ranked by
`p_fund`, because that is what `card_picks.py` ranks by — using the blended
`y_pred` would measure a model nobody picks horses with.

The live block is still printed, filtered **by `model_version`, never by
`model_pkl`** (null on back-filled rows), and reports its true `n`. For a fresh
candidate it says "no scored races" rather than dressing up an empty set.

### Sample-size gate

No promote recommendation below **500 shared fold races**, and a metric must
move more than **0.5pp** to count as changed rather than fold noise. Outcomes
are `insufficient_evidence`, `do_not_promote`, `no_material_change`, or
`candidate_better` — and even the last one only prints a copy command.

### Track scope

Only the four training tracks are loaded by default. The repo also holds 607
charts for Delta Downs, Evangeline, Fair Grounds and Fairmount Park; loading
those would expand the corpus into tracks the model does not train on, which is
a human's decision. They are reported as skipped, with `--all-tracks` to
include them.

*(Loading them would materially reduce Gap #1 — many CT/ELP shippers come from
exactly these tracks. That is an argument for doing it deliberately, not for
doing it as a side effect of a retrain.)*

### First execute run — 2026-08-31

Backup at `scripts/racing_full.db.pre-retrain.bak`.

| | |
|---|---|
| charts pending | 16 (GP 15, MNR 1) |
| charts loaded | **12** — +118 races, +830 entries |
| load errors | **4** (see below) |
| features rebuilt | yes, 221,399 rows |
| label guard | PASSED — 151,902 rows / 20,380 races, no unrun race in labels |
| candidate | written as `dpv1_20260831.pkl` (`dpv1.2.1-4track`); **now at `dpv1_20260831_corpus_only.pkl`** — see the correction under *Promotion decision, 2026-08-31* |
| elapsed | 165s |

Comparison on 15,561 shared fold races:

| Metric | Current | Candidate | Delta |
|---|---|---|---|
| ITM (top pick) | 64.0897% (9973/15561) | 64.1090% (9976/15561) | +0.019pp |
| Win (top pick) | 28.4865% (4406/15467) | 28.5252% (4412/15467) | +0.039pp |
| Fundamental log loss | 0.615307 | 0.615292 | -0.000015 |

**Outcome: `no_material_change`. Not promoted.**

The candidate is a hair better on all three, and the movement is far below the
0.5pp floor. That is the expected result: 830 new entries on 151,902 is +0.55%
more data. The predictions genuinely differ — mean absolute change in `p_fund`
is 0.0019 with a maximum of 0.278 — so this is a real comparison, not two reads
of the same file.

Worth noting separately: the candidate's corpus carries **265 more races** than
the current model's fold set. 118 are the GP charts loaded here; the other 147
are the CT backlog, CT 8/28-8/29 and ELP 8/22-8/23 loaded across the previous
sessions. The corpus grew by 265 races and the model barely moved.

The current model's live record now reads 33/55 = 60.0% ITM, ROI -9.6%, up from
the 29-race baseline in the carry-forward notes now that CT 8/29 is scored.

### The four charts that failed to load

They are on disk, unparsed, and will be retried on every future run:

| file | problem |
|---|---|
| `20190214-usa-gp-a-d.standard.pdf` | valid PDF, Ascii85 stream corruption |
| `20240314-usa-gp-a-d.standard.pdf` | valid PDF, Ascii85 stream corruption |
| `20240518-usa-gp-a-d.standard.pdf` | valid PDF, Ascii85 stream corruption |
| `20260426-usa-mnr-a-d.standard.pdf` | **0 bytes** — failed download |

None of those four race days has any data in the database, so those cards are
genuinely missing from the corpus. The MNR one just needs re-downloading. A
loader failure does not abort the run — the other 12 charts loaded fine — but
nothing currently records the failure, so they are retried forever. Options for
later: record them in `parsed_files` with `success=0` so a resume skips them,
or fix the source files.

### Audit trail

Every `--execute` run appends to `logs/retrain_history.jsonl`: start/finish
times (UTC), duration, charts pending/loaded/errored, races and entries added,
entries purged, whether features were rebuilt, training rows and races, guard
result, shared fold races, outcome, `promoted: false`, and pruned models.

Dated artifacts are pruned to the newest 5. `dpv1.pkl` and `dpv1_3track.pkl`
are never candidates for deletion.

### `to_utc()` added to `dpv1_runtime.py`

Per the carry-forward note. Three clocks meet in this codebase —
`parsed_files.parsed_at` (naive UTC), `DPv1Model.trained_at` (offset-aware
UTC), and picks stamps / file mtimes (naive **local**, UTC-5 here) — and
comparing them unconverted is what produced the wrong provenance conclusion on
2026-08-29. Naive input is assumed UTC, so convert local values at their source
rather than passing a naive local timestamp in.

### Promotion decision, 2026-08-31: HELD

`dpv1.pkl` stays at **`dpv1.2.0-4track`** (trained 2026-08-22). The candidate
`dpv1.2.1-4track` was not promoted.

Doug's reasoning, recorded because it is the precedent for future runs:

* +0.019pp on ITM is noise, not signal.
* The 55-race live baseline on `2.0-4track` is worth more than banking a
  non-material update. Promoting resets that window to zero, because Piece 3
  filters the scored log by `model_version`.
* Save the baseline reset for a retrain that earns it — the Phase 6D work
  (field-experience features, PP ingest) is the change that should carry a
  version bump.

**The candidate artifacts are kept, not deleted.** Not for rollback safety —
nothing was promoted, so there is nothing to roll back from. They are kept as a
**control for the Phase 6D comparison**: `dpv1.2.1-4track` is "same features,
bigger corpus". When the Phase 6D retrain lands, comparing it against 2.1
isolates the effect of the new features, whereas comparing against 2.0
conflates features with 265 races of corpus growth. The fold-prediction CSV is
the artifact that actually enables that comparison, so both are retained:

| file | size | why |
|---|---|---|
| `dpv1_20260831_corpus_only.pkl` | 21 KB | the control model (`dpv1.2.1-4track`, 95 features) |
| `dpv1_fold_predictions_20260831_corpus_only.csv` | 15 MB | its out-of-sample predictions |

> **CORRECTION (2026-09-18).** This table originally named
> `dpv1_20260831.pkl` and `dpv1_fold_predictions_20260831.csv`. **Those files
> no longer hold the `dpv1.2.1-4track` control.** Two Piece 4 runs on
> 2026-08-31 wrote the same date-only candidate path:
>
> | run (UTC) | version | features | now at |
> |---|---|---|---|
> | 19:10–19:12 | `dpv1.2.1-4track` (this control) | 95 | `dpv1_20260831_corpus_only.pkl` |
> | 19:25–19:28 | `dpv1.3.0-4track` (Gap #6 Option C main effects) | 102 | `dpv1_20260831_gap6_main.pkl` (renamed from `dpv1_20260831.pkl` 2026-09-18) |
>
> The control was renamed out of the way before the second run, per the
> collision workaround in *Follow-ups* item 4. This table was not updated
> when that happened; git first saw both files in `6ba48f9` (2026-09-03),
> after the overwrite, so no commit ever held the 2.1 model under the plain
> name. Identity is verified, not inferred:
>
> * `_corpus_only.pkl` reports `dpv1.2.1-4track` and
>   `trained_at 2026-08-31T19:12:54Z`, which matches the first run's
>   `retrain_history.jsonl` record (finished 19:12:57Z).
> * Re-scored with Piece 4's own `fold_metrics` on the same 15,561 shared
>   races, `_corpus_only.csv` reproduces the table above **exactly** — ITM
>   9976/15561 = 64.1090%, win 4412/15467, log-loss 0.615292. The plain-named
>   CSV gives 9969/15561 = 64.0640%, which is Gap #6's −0.045pp.
>
> `PHASE_6D_ROADMAP.md` already uses the correct names for both
> (`dpv1_20260831_gap6_main.pkl` = `dpv1.3.0-4track`, `_corpus_only` = control), so
> the Gap #6 result stands.
>
> **Status of the control's purpose.** It did the job it was kept for: it is
> the control that exposed Gap #6's apparent maiden gain as corpus growth. It
> is **not** a usable control for any new comparison. The feature table has
> changed twice since (`d317f76` `running_style_last_3` tie-break, `5344478`
> trailing-window fix), and the practice since Step 3 is to train a matched
> control on the current table per experiment (`_gap4fix/dpv1_c95_ctrl.pkl`
> is the current one for the live configuration). Keep it as Gap #6
> evidence. Do not compare new candidates against it.

Storage is not a concern at this size, and `prune_models` already caps dated
artifacts at the newest 5 automatically, so the store cannot grow without
bound whatever we decide here. (`_corpus_only` has a non-numeric suffix and is
protected from pruning. The Gap #6 main-effects model was renamed from the
pipeline-shaped `dpv1_20260831.pkl` to `dpv1_20260831_gap6_main.pkl` on
2026-09-18 for the same protection. Its fold CSV keeps the name
`dpv1_fold_predictions_20260831.csv`; the pruner only globs `.pkl`.)

### Promotion decision, 2026-09-18: PROMOTED `dpv1.2.2-4track-g4fix`

`dpv1.pkl` is now **`dpv1.2.2-4track-g4fix`** (trained 2026-09-18). It
replaces `dpv1.2.0-4track`. This was a manual promotion of a bug-fix retrain,
not a Piece 4 run. Full evaluation is in `PHASE_6D_ROADMAP.md`, *Option C*.

* **What it is.** Live's exact 95-feature configuration, retrained on a feature
  table with the trailing-window contamination fixed (`last_3_avg_finish`,
  `gate_break_avg_last_3`, 53k rows each at a horse's 1st/2nd start).
* **Measured vs a matched control:** top-pick ITM +0.175pp (p 0.193) overall,
  and +0.391pp (p 0.026, uncorrected) on races with an affected horse.
  Fundamental log-loss −0.00032 (z −4.6).
* **Why the 2026-08-31 precedent did not hold it.** That precedent held a
  non-material *refresh*. This is a *correction*, and the rebuild hazard
  decided it. With the fix in code, the next routine feature rebuild would have
  fed corrected values to a model trained on contaminated ones.
* **Bundled:** corpus growth since 2026-08-22 and the `running_style_last_3`
  tie-break fix (`d317f76`). **Not included:** any of the 24 held `dpv1.5.2`
  features.
* **Live baseline resets.** The 40/64 record belongs to `dpv1.2.0-4track`,
  and Piece 3's `model_version` filter starts a fresh window for the new
  version automatically.

Procedure, so it can be repeated or reversed:

| step | detail |
|---|---|
| DB backup | `scripts/racing_full.db.pre-g4fix.bak` |
| feature rebuild | `feature_builder_dpv1.py build`. The result is identical to the table the model was trained on (`_gap4fix/racing_cand.db`, 0 differing columns). Only the 2 fixed columns differ from the backup. |
| old model | `dpv1_20260822_142019_retired.pkl` (byte copy). It is named by its training timestamp plus a non-numeric suffix, so `prune_models` never reaps it. A bare `dpv1_YYYYMMDD_HHMMSS.pkl` name would count as a pipeline candidate and be pruned. |
| new model | `_gap4fix/dpv1_c95_cand.pkl` with only `version` rewritten. Coefficients and predictions are identical to the candidate. |
| verification | GP 2026-09-04, logged to a scratch file. All 9 races produce output with the same 9 top picks. `pp-reranker-1.0` is applied; `classctx-reranker-0.1` is shadow-only (applied=false). The pp, Z and W deltas are bit-identical to the pre-promotion run. `logs/predictions.jsonl` is untouched. |

**To roll back:** restore both the model and the feature table. The old model
must not read the fixed table (+1.28pp mean P(ITM) on affected rows, top pick
changed in 2.66% of races):

    copy scripts_dpv1\dpv1_20260822_142019_retired.pkl scripts_dpv1\dpv1.pkl
    copy scripts\racing_full.db.pre-g4fix.bak scripts\racing_full.db

Restoring the DB drops any card loaded since. A rollback after new cards are
loaded should instead revert the code fix (`5344478`) and rebuild features.

### Promotion decision, 2026-09-18 (second): PROMOTED `dpv1.2.3-4track-pacefix`

`dpv1.pkl` is now **`dpv1.2.3-4track-pacefix`**, replacing
`dpv1.2.2-4track-g4fix` the same day. It is the same configuration with the
duplicate pace column removed: **94 features**. Evidence is in
`scripts_dpv1/_pacefix/`, and `PHASE_6D_ROADMAP.md` Gap #2 has the corrected
side finding.

* **The original premise was wrong.** Gap #2 reported that
  `pace_pressure_in_race` and `expected_pace_shape` (the same Series under two
  names) gave the pace shape "double weight". It did not. The L2 fit split one
  effect evenly across the two copies (identical coefficients, e.g. −0.0374
  on each `__hot`), and the de-duplicated fit's single coefficient is roughly
  their sum (−0.0767). Corrected in this session.
* **What the duplicate really did.** It was cosmetic plus a mild
  regularization shift. Each displayed coefficient showed half the feature's
  true size, and the feature carried half its intended L2 penalty. It also
  used a slot.
* **Measured vs a control that reproduced live 2.2 bit-for-bit.** Top-pick
  ITM +0.013pp (p 0.908, 38/36); the top pick changes in 0.88% of races.
  Fundamental log-loss is **+0.00003, worse** (z +2.64); the blend is
  unchanged. The Gap #11 table is unchanged, and overall Gap #8 calibration is
  0.532 → 0.508. The log-loss cost is most likely optimizer termination, not a
  feature effect: both fits converged in under 100 of 400 iterations, and the
  de-duplicated fit reached a slightly *lower* training objective.
* **Why promote a change with no upside and a tiny measured cost.**
  * **Rebuild-hazard closure.** While the fix lived outside the tree as a
    patch, whoever applied it without a matching promotion would have dropped
    the column. `dpv1_runtime._ensure_columns` then fills it with NaN silently
    and scores every horse as "pace missing" (calibration-only, since the
    column is constant within a race).
  * **The record reset was free.** `dpv1.2.2-4track-g4fix` had **zero** logged
    or scored races.
* **Not included:** any held `dpv1.5.2` feature or other held work. The
  feature config moved to `dpv1.5.4` (123 active; `expected_pace_shape` is
  inactive with a reason). It was numbered 5.4 because `dpv1.5.3` already
  names the held g4fix research model.

| step | detail |
|---|---|
| old model | `dpv1_20260918_124608_retired.pkl` (byte copy; named by its training timestamp, pruner-protected) |
| new model | `_pacefix/dpv1_pace_cand.pkl`, byte copy; its version string was already `dpv1.2.3-4track-pacefix` |
| code/config | `_pacefix/pacefix.patch` applied: `pace_bias_features.py`, `dpv1_feature_config.json` |
| DB backup | `scripts/racing_full.db.pre-pacefix.bak` |
| feature rebuild | 131 → 130 columns. Versus the backup, only `expected_pace_shape` is gone and every shared column is identical. Identical to the training table `_pacefix/racing_cand.db`. |
| Piece 4 baseline | `dpv1_fold_predictions.csv` ← `_pacefix/folds_pace_cand.csv`. The 2.2 folds it replaced are in git at `77882cd`. |
| verification | GP 2026-09-04, scratch log. All 9 races produce output; top picks identical to the 2.2 run; max \|Δ P(ITM)\| 0.003. `pp-reranker-1.0` is applied and `classctx-reranker-0.1` is shadow-only; the pp, Z and W deltas are bit-identical. `logs/predictions.jsonl` is untouched. |

**To roll back to 2.2:** restore the model, the DB **and** the code/config,
because 2.2 needs the `expected_pace_shape` column.

    copy scripts_dpv1\dpv1_20260918_124608_retired.pkl scripts_dpv1\dpv1.pkl
    copy scripts\racing_full.db.pre-pacefix.bak scripts\racing_full.db
    git revert <this promotion's commit>   (restores the builder and config)

### Promotion decision, 2026-09-19: PROMOTED `dpv1.3.0-5track`

`dpv1.pkl` is now **`dpv1.3.0-5track`** (trained 2026-09-19T04:03:26Z, 94
features), replacing `dpv1.2.3-4track-pacefix`. It is Arm B of the Delta Downs
Stage 4 evaluation, copied byte-for-byte with only `version` rewritten. The
full evaluation is in `PHASE_6D_ROADMAP.md`, *Delta Downs: fifth training
track*; the evidence is in `scripts_dpv1/_ded/`.

The minor version moved 2.x → 3.0 because this is the first change to the
**training corpus shape** since Phase 6C added ELP. Everything before it was a
fix or a refit at four tracks.

**This promotion bundles four things.** They are separable in principle and
were not separated, so they are listed explicitly:

1. **The `TRACK_CODES` fix** (`f40d392`) — the hard-coded four-track dict is
   gone from DPv1. Required for DED to have features at all.
2. **DED added to the training corpus** — 3,690 races / 29,234 entries loaded,
   2022+ used for training (23,599 finished rows), validated 2023-2026.
3. **Three history-only tracks** — EVD, FG, LAD (64,737 entries), in the
   corpus for prior-race context only. Never trained on, never predicted.
4. **A full feature-table rebuild** — 222,362 → 316,333 rows.

**Why it was promoted against a failing rule.** Stage 4's Rule 2 required the
new track to gain in at least 3 of 4 validation years; DED gained in 2. Rule 1
passed (incumbents unharmed) and Rule 3 removed the specialist alternative.
The override rests on a measurement the rules did not take: on DED the
four-track model **under-predicts by 2.34pp on average**, and Arm B cuts that
to +0.30pp — mean absolute calibration error 2.340 → 0.607, fundamental
log-loss z −11.51, negative in all four DED years including both years where
top-pick ITM went the wrong way. The rules grade ranking; the output is
consumed as a probability. The roadmap carries the full argument, the
admission that the rules were authored in the same hour as the run they grade,
and the falsification condition.

**The live record resets, and the reset is free.** `dpv1.2.3-4track-pacefix`
had **zero** logged predictions and **zero** scored races
(`logs/scored_predictions.jsonl` holds 66 races for `dpv1.2.0-4track` and 17
for `dpv1.1.0`, and nothing for 2.2 or 2.3). Piece 3's `model_version` filter
opens a fresh window automatically. Nothing measured was thrown away.

Procedure, so it can be repeated or reversed:

| step | detail |
|---|---|
| DB backup | `scripts/racing_full.db.pre-ded-rebuild.bak` — the four-track feature table and four-track speed figures, plus DED raw rows the old model never reads. See the caveat below. |
| corpus load | `db_loader.py pipeline` for EVD / FG / LAD against the existing `scripts/ct_cache`. Totals reproduce the experiment load exactly: EVD 2,774 r / 21,373 e, FG 27,246 e, LAD 2,329 r / 16,118 e. Two charts fail to parse (`20230810-usa-evd`, `20250215-usa-fg`, `Non-Ascii85 digit`); they are absent from the experiment DB too, so the two agree. |
| speed figures | `speed_figures_dpv1.py compute`. Output is line-for-line identical to the experiment run (`_ded/speed_la.log` vs `_ded/speed_live.log`): 41,429 races with distance+surface, 353 par cells (170 fine / 162 coarse / 21 insufficient), 268,427 figures, identical per-track counts. |
| feature rebuild | `feature_builder_dpv1.py build`, `PYTHONHASHSEED=0`. 316,333 rows × 130 columns, config `dpv1.5.4`. |
| old model | `dpv1_20260918_180128_retired.pkl` (byte copy; named by its own `trained_at`, so `prune_models` never reaps it) |
| new model | `_ded/dpv1_armB.pkl` via `_ded/promote_armB.py --apply`, which asserts the 94-feature lists match and that alpha/beta/gamma survive the rewrite |
| Piece 4 baseline | `dpv1_fold_predictions.csv` ← `_ded/folds_armB.csv` (md5 `d57d6b67…`, 137,908 rows, up from 119,535). The 2.3 folds it replaced are in git at `a7b56f8`. |
| verification | `_ded/verify_live_rebuild.py` → `_ded/verify_live_rebuild.txt`, plus the two card runs below |

#### Verification

**1. The rebuilt live table reproduces the table Arm B was fitted on, exactly.**
Compared on natural keys (track, date, race number, program number) rather than
row ids, so a different load order could not fake a match: **316,333 shared rows
× 129 shared columns, zero differing cells.** This is the check that matters —
the model is not being served a table that differs from its training table.

**2. Existing-track movement is confined to what a wider corpus must move.**
Against the pre-rebuild backup, on the 222,362 pre-existing-track rows,
**72 of the 94 live model features changed** — independently the same figure
`_ded/stage275_compare.txt` predicted. By family:

| family | cols | largest mover |
|---|---|---|
| connection rates (jockey/trainer) | 28 | `jockey_at_other_tracks_winrate` 14.72% |
| career / field-experience | 18 | `field_avg_career_starts` 14.18% (not a model feature) |
| class | 9 | `class_score_change_from_last` 0.74% |
| speed / pace | 6 | `pace_pressure_in_race` 1.13% |
| track-keyed | 1 | `track_specialist_flag` 0.78% |
| other | 34 | `horse_shipping_starts` 2.00% |

One cause explains all of it: four more tracks of history make prior starts
visible that were not visible before. That widens every pooled jockey/trainer
denominator (the 7-15% band) and lengthens some horses' known careers, which
moves the field-relative experience columns. Everything outside those two
families moves on under 2% of rows. **22 of the 94 model features did not move
at all.**

**3. No INT64_MIN garbage.** No numeric `|value| > 1e12` anywhere in the live
table — the standing assertion from the `TRACK_CODES` bug.

**4. GP 2026-09-04 is unchanged in ordering.** New model on the new table vs
the retired model on the backup DB — a true before/after, not a re-run against
a table the old model was never trained on. All 9 races produce output;
**the top pick and the full running order are identical in 9 of 9 races**;
max |Δ P(ITM)| **2.1pp**. `pp-reranker-1.0` is applied (base ≠ reranked
P(ITM) on the card) and `classctx-reranker-0.1` is shadow-only, exactly as
before; neither artifact was touched and neither emitted a load warning.
`logs/predictions.jsonl` is byte-identical before and after
(md5 `d3e267e300c6725515b492b48e3a9ea1`).

**5. A DED card runs clean.** No live DED PP file exists, so verification used
a corpus card, **DED 2026-02-21** (10 races, in `fold_val2026`, so
out-of-sample for the model). All 10 races produce output at 60-96% feature
coverage (median ~92%), one race correctly flagged under 60%. `base` equals
reranked `P(ITM)` throughout, which is right — no PP file, so the PP reranker
has nothing to apply. The contrast is the point: **the retired model on the
backup DB produces the "DED is outside that set" note and zero races.**

On results, that card's top pick hit the board in 4 of 10 — below the 62.96%
validation figure. Ten races is not a measurement and this is recorded so it
is not later mistaken for one; it is a smoke test that the pipeline runs, and
nothing more.

#### Caveats recorded with this promotion

* **A backup was overwritten during this work.** An earlier
  `racing_full.db.pre-ded.bak` (2026-09-18 13:12, the genuine pre-DED-load
  snapshot) was clobbered by the backup taken for this promotion, which was
  then renamed `racing_full.db.pre-ded-rebuild.bak` so the name matches the
  contents. No rollback capability was lost: `pre-pacefix.bak`,
  `pre-ded2526.bak` and `pre-ded-rebuild.bak` all carry the identical
  four-track feature table (222,362 rows) and four-track speed figures, which
  is all `dpv1.2.3` reads. What was lost is provenance, not function.
* **The rerankers were trained against the *old* fold file.**
  `dpv1_pp_reranker_train.py` and `dpv1_classctx_reranker_train.py` both read
  `dpv1_fold_predictions.csv`, which now holds Arm B's 5-track folds. The
  shipped artifacts are unchanged and still valid, but **any future reranker
  retrain will sit on a different basis than the current artifacts do.** That
  is a decision to take deliberately, not to discover.
* **149 extra empty race rows on FG.** The live load produced 3,653 FG race
  rows against the experiment DB's 3,504. All 149 extras are QuarterHorse
  race shells with no entries, NULL `distance_yards` and NULL `final_time`, on
  15 Aug-Sep 2024 cards. They cannot reach a par cell (the speed calculator
  requires distance + surface) and cannot produce a feature row (no entries),
  which the identical speed-figure output and the zero-cell table diff both
  confirm. Entry counts are equal in both DBs at 316,333.

**To roll back:** restore the model, the fold baseline and the DB. The old
model must not read the new table — it has no DED coefficients and the
existing-track features have moved under it.

    copy scripts_dpv1\dpv1_20260918_180128_retired.pkl scripts_dpv1\dpv1.pkl
    copy scripts\racing_full.db.pre-ded-rebuild.bak scripts\racing_full.db
    git revert <this promotion's commit>        (restores dpv1_fold_predictions.csv)
    git revert f40d392                          (restores the TRACK_CODES source)

Restoring the DB drops any card loaded since. A rollback after new cards are
loaded should instead revert both commits and rebuild features — but note that
reverting `f40d392` reinstates the hard-coded four-track dict, so DED, EVD, FG
and LAD must be dropped from the database as well or the builder will silently
produce the INT64_MIN values again on every non-GP/CT/MNR/ELP row.

### Promotion decision, 2026-10-19: PROMOTED `dpv1.3.1-5track-clean`

*Superseded 2026-10-21 by `dpv1.3.2-5track-stretch` (below); 1.3.1 ran one card, DED 10/21.*

**Live from 2026-10-19 ~19:40 CDT. The first card it runs is Wednesday
2026-10-21; every prediction from then on is tagged `dpv1.3.1-5track-clean`.
The DED meet's record splits here:** 10/10-10/17 (six cards) under
`dpv1.3.0-5track`, 10/21 onward under `dpv1.3.1-5track-clean`. Piece 3
filters by `model_version`, so `model_health.py --model dpv1.3.1` opens a
fresh window; `--model dpv1.3.0` keeps the old one. A window holding both is
labelled MIXED.

**What it is.** Arm (a) of the purse-change ablation (`_purse15/`, rules
`40c0b6b`, results `c06a018`): live's 94 features, same code path, retrained
on the cleaned corpus (#13 dead heats, #14 A/B/D DQs and dropped rows, the 35
starters, the #15 DQ'd-winner labels, and every feature rebuild since
2026-09-19). Installed byte-for-byte (the arm was trained with this version
string; nothing rewritten). Arm (b), P1 purse representation, is HELD (see
follow-up #16).

**Evidence (vs `dpv1.3.0-5track` on the same 18,220 held-out races, cleaned
labels):** top-pick ITM +0.23pp (64.56 → 64.79, 149/108, McNemar p 0.012),
positive in 4/4 years, every track up or flat; fundamental log-loss z -9.15,
blended z -5.77. Rules 1 and 2 PASS; Gate 0 determinism PASS.

**Reranker check before installing (`_purse15/reranker_check.txt`).**
* `pp-reranker-1.0` still helps on top of (a), at least as much as on 1.3.0:
  shipped artifact on the 268 common PP races +5.2pp over (a) alone (20/6,
  p 0.009) vs +4.1pp over 1.3.0 (19/8, p 0.052); its 5-fold race-grouped CV
  refit +2.6pp vs +1.1pp (n.s. both); log-loss -0.0054 (z -2.89) on both
  bases. 259 of those 268 races are its own training period, so read the
  shipped numbers as relative only. Out of sample for both (61 PP races after
  2026-09-18, CT/DED/GP): +6.6pp (6/2, p 0.29), log-loss slightly better.
* `classctx-reranker-0.1` (shadow): +0.6pp over (a) (647/535, p 0.001),
  log-loss z -10.56; DED (never in its training) +0.4pp, z -3.87. Same as on
  1.3.0. Still shadow-only.

**Artifacts and hashes (`_purse15/promotion_hashes.txt`).**

| file | sha256 |
|---|---|
| `dpv1.pkl` (now dpv1.3.1-5track-clean, = `_purse15/dpv1_arm_a.pkl`) | `e639c86a…d281` |
| `dpv1_20260919_040326_retired.pkl` (dpv1.3.0-5track, = old live) | `70b529db…7ff1` |
| `dpv1_fold_predictions.csv` (now arm (a)'s folds) | `e27ae48b…561b` |
| `dpv1_fold_predictions_dpv1.3.0.csv` (1.3.0's folds, frozen) | `e6473dd2…0092` |
| `dpv1_pp_reranker.pkl`, `dpv1_classctx_reranker.pkl` | unchanged |

The investigation and ablation scripts were pinned to the frozen 1.3.0
files and re-run: identical output.

**Smoke test.** `card_picks.py --track DED --date 2026-10-17 --pp-file
ded1017y.pdf --save` into a scratch outdir and `--log-file`: all 10 races,
84 rows, every row tagged `dpv1.3.1-5track-clean`, PP reranker applied on
all 84, classctx shadow delta logged and not applied, coverage 54-100%
(median 94%), no warnings. Live `predictions.jsonl` and
`scored_predictions.jsonl` byte-identical before and after; `picks/`
untouched. Top pick changed in R3 and R10; not a measurement: (a)'s final
refit includes 10/17's results, and this is a post-scratch re-read (R10's
1.3.0 pick scratched).

**Also changed with the cutover.** `tracking/watch_people_tally.py` reads
logged runs from both meet models (`LIVE_MODELS`), since it hard-coded 1.3.0.

**Caveats.** The rerankers sit on the older fold basis (as at Stage 4); any
reranker retrain now reads arm (a)'s folds. DED calibration on deciles is
slightly worse than 1.3.0 (0.621 → 0.839; mean pred - actual +0.26 →
+0.35pp) while ranking and log-loss improve.

**To roll back** (no DB change needed: both models read the same 94 columns
of the current table):

    copy scripts_dpv1\dpv1_20260919_040326_retired.pkl scripts_dpv1\dpv1.pkl
    copy scripts_dpv1\dpv1_fold_predictions_dpv1.3.0.csv scripts_dpv1\dpv1_fold_predictions.csv

### PP purse bug: claiming races loaded with the claim price as purse (fixed 2026-10-21)

**What was wrong.** `load_pp_card.parse_purse` never read the race header's
"Purse $X". It took a `NNk` token from the conditions, else the parser's
`class_money`, and in claiming, maiden-claiming, starter and optional-claiming
races `class_money` is the claim/condition number. So "Clm 5000n2L" with a
$14,000 purse loaded as `races.purse = 5000`; MC 50000 for $39,000 loaded as
50000. Allowance, MSW and stakes races were right. The chart load later
overwrote the purse with the correct value, so the corpus and the training
data were never affected: the wrong purse existed only on the pre-race card,
in the features the model scored live.

**What it changed at scoring time.** `purse_change_from_last` and the
non-claiming `class_score` offset (log purse), with everything derived from
them (`class_score_change_from_last`, `class_change_from_last`,
`class_drop_signed`, `last_class_move_clipped`, `trainer_dropping_class_win_pct`
gating). In a claiming race the whole field showed a fake purse drop of
roughly 55-95%, so mostly a race-level (calibration) shift, but not exactly
constant within a race: each horse's drop depends on its own last purse.

**Earlier PP-loaded cards ran with wrong purses in their claiming races.**
The purse call is unchanged since `load_pp_card.py` was added (`3f25844`,
2026-08-21), so treat every logged GP, CT and DED card as affected, including
the whole DED meet through the 09:35 10/21 run; only the eight cards below
were re-parsed and verified. Re-parsed for the regression: CT 10/1 (5 races), GP 10/2 (4), DED 10/10 (2), 10/14 (4),
10/15 (5), 10/16 (5), 10/17 (5), 10/21 (6 purses + R7 race type). After the
fix, every PP-loaded purse equals the chart purse on all 57 races with a
chart, and nothing else in `build_card` output moved. **Old cards are NOT
re-logged:** their logged predictions stay the predictions of record, read
with this caveat.

**The purse investigation's DED-log part may be affected.** Section 3 of
PHASE_6D_ROADMAP "`purse_change_from_last` representation" (`pc3_ded_cards.py`:
31 logged DED horses whose largest negative reason was purse change, ITM 11
vs 6.6 expected) was computed from card reasons on these cards. Their
purse-change contributions, and which horses were selected, came from the
wrong claiming-race purses. Read that result as unreliable. The corpus
parts (sections 1, 2, 4) and the retrain ablation used chart purses and are
not affected.

**Also fixed:** PP class token `RHP` (ratings handicap, "RHP 65-85") now maps
to `Ratings Handicap`, the chart spelling, which the class ladder already puts
at the HANDICAP tier. Before, race_type was NULL and the class features were
blank for the race (DED 10/21 R7).

**Re-run.** DED 10/21 re-logged at 10:25 (still pre-race), superseding the
09:35 run as the record. Per-race max |ΔP(ITM)|: R1 3.8, R2 1.4, R3 1.9, R4 0
(purse was right), R5 0.4, R6 3.4, R7 4.2, R8 1.1pp. One top-4 change: R2
#4 Emily's Boy and #7 Prince Perfecta swap 3rd/4th. Historical feature rows
hash-identical before and after the rebuild. Backup
`racing_full.db.pre-ppfix1021.bak`.

### Promotion decision, 2026-10-21: PROMOTED `dpv1.3.2-5track-stretch`

**Approved by Doug 2026-10-21; installed ~20:35 CDT, after the DED 10/21
card had run. Cutover: `dpv1.3.1-5track-clean` covers DED 10/21 only (its
one card, logged 10:25 after the purse fix); `dpv1.3.2-5track-stretch`
starts with the next card. Every prediction carries its `model_version`, so
`model_health.py --model dpv1.3.2` opens a fresh window and `--model
dpv1.3.1` holds the single 10/21 card.** The DED meet record is now split
three ways: 10/10-10/17 on 1.3.0, 10/21 on 1.3.1, the rest on 1.3.2.

**What it is.** Arm s1 of the stretch-run ablation (`_stretch/`, rules
`a62eabe` before training, results `6bb9c3c`): live 1.3.1's 94 features plus
`last_str_gain` (lengths gained from the stretch call to the finish in the
previous corpus race, clipped +-15) and `last_str_gain_rank_pct` (its rank
in that field, 0 = best). Definition: `scripts_dpv1/stretch_run.py`.

**Evidence (vs 1.3.1 on the same 18,542 held-out races):** top-pick ITM
+0.49pp (64.72 -> 65.20, 501/411, McNemar p 0.003), positive in 4/4 years
and on every track but ELP (0.00); fundamental log-loss z -6.18, blended
z -5.90. Horses with last race's fastest stretch run go from +3.08pp
under-predicted to +0.82pp. Overall own-decile calibration slightly worse
(0.483 -> 0.547pp). The pace-adjusted arm s2 passed only marginally and
lost to s1 head to head (p 0.005). Both rerankers still help on top of s1
(`_stretch/reranker_check.txt`).

**Live path (`d61ef0d`).** `feature_builder_dpv1` computes the two columns
via `stretch_run.compute_for_builder` (config `dpv1.5.5`, 125 active).
Verified after a full rebuild on the live DB: both columns identical to the
ablation table `_stretch/racing_s.db` on all 318,797 rows; the other 130
columns unchanged vs the backup. **Never bridged** (Doug): a PP line gives
the gain but not the rank, and in training both are NULL together, so a
horse with no previous charted race keeps both NULL
(`pp_feature_bridge.NEVER_BRIDGED`, asserted disjoint from `BRIDGEABLE`).
Also NULL, as in training, when the previous race's stretch and finish
calls cannot be read for the whole field (about 9% of charted races).

**Install.** s1 retrained under its promotion name (training is
deterministic, Gate 0): folds md5 `a2ef4cc6…` and coefficients identical to
the evaluated arm, only the version string differs. Installed byte-for-byte
from `_stretch/dpv1_s1_install.pkl`.

| file | sha256 |
|---|---|
| `dpv1.pkl` (now dpv1.3.2-5track-stretch) | `33bfb329…a918` |
| `dpv1_20261019_191513_retired.pkl` (dpv1.3.1-5track-clean, = old live) | `e639c86a…d281` |
| `dpv1_fold_predictions.csv` (now s1's folds) | `cef3d28f…9926` |
| `dpv1_fold_predictions_dpv1.3.1.csv` (1.3.1's folds, frozen) | `e27ae48b…561b` |
| `dpv1_pp_reranker.pkl`, `dpv1_classctx_reranker.pkl` | unchanged |

Full hashes: `_stretch/promotion_hashes.txt`. DB backup before the feature
rebuild: `racing_full.db.pre-stretch132.bak` (sha256 `3ad2c089…f881`).

**Smoke test.** `card_picks.py --track DED --date 2026-10-21 --pp-file
ded1021y.pdf --save` into a scratch outdir and `--log-file`, first with
`--model _stretch/dpv1_s1_install.pkl`, then with the installed default:
8 races, 73 rows, all tagged `dpv1.3.2-5track-stretch`, identical P(ITM)
between the two runs, no warnings (R5 is the usual under-60% race). After
the bridge: 51 horses with DB history have both columns; the 17 with no DB
history have neither (the bridge changed 0 values); 5 with history are NULL
because their previous race's calls were unreadable for the field. Live
`predictions.jsonl` and `scored_predictions.jsonl` byte-identical before
and after; `picks/` untouched.

**Also changed.** `tracking/watch_people_tally.py` `LIVE_MODELS` includes
1.3.2. `_stretch/train_arm.py` takes an optional version (the install build)
and still asserts the live model is 1.3.1, so it will not rerun as-is now;
it is a record of the ablation.

**To roll back** (no DB change needed: 1.3.1 reads 94 of the table's
columns and ignores the two stretch columns):

    copy scripts_dpv1\dpv1_20261019_191513_retired.pkl scripts_dpv1\dpv1.pkl
    copy scripts_dpv1\dpv1_fold_predictions_dpv1.3.1.csv scripts_dpv1\dpv1_fold_predictions.csv

### Pick 3/4/5/6 payouts with scratch substitutes, fixed 2026-10-22

**Symptom.** A multi-race payout whose leg lists alternatives (a scratch
substitute, e.g. the DED 10/22 R8 Pick 4 `2-9-5/7-9`: 5 or 7 counted after
#7 scratched) never reached `exotic_payouts`. First noticed on DED 10/15 and
10/16; read by hand from the chart on 10/21 and 10/22.

**Cause.** In `equibase_pdf_parser._parse_payouts` the line splitter
already allowed `/`, but the exotic regex's `nums` group was
`[\d\-A-Za-z()]`, so the whole row failed to match and was dropped without
a warning. A second, smaller fault: a long ticket wraps its `(Ncorrect)`
onto the next line (`...-5(4` + `correct)`, or `...-6/11` + `(5correct)`),
which left `(5` on the numbers and no qualifier.

**Fix.** `/` added to `nums`; the wrapped qualifier is rejoined from the
next line. Before/after re-parse of 54 charts (all 38 DED 2026 charts, CT
10/1-10/17, GP 4/10 and 10/1-10/18): 143 rows recovered, 1 existing row
repaired (DED 1/24 R2 Pick 5 `3-6-ALL-ALL-ALL(5` -> qualifier `5correct`),
0 rows lost, 0 differences outside the payout rows. Left as printed: GP's
`$1 Place Pick8` numbers, which the chart itself cuts off (`...-4/`); the
payoff and pool are right.

**DB backfill (DED fall meet only).** Backup
`scripts/racing_full.db.pre-pick4fix.bak` (sha256 `01466787…9a7f`, verified
like the others). 24 rows inserted, insert-only, for 7 of the 8 meet cards
(10/9, 10/10, 10/14, 10/15, 10/16, 10/21, 10/22; 10/17 had no
substitutes); every existing row on those cards already equalled the new
parse. `scripts/ct_cache/DED10*26USA.json` refreshed (the loader reuses a
cached parse whenever the PDF hash matches, so a stale cache would undo the
fix on a reload).

**No model effect.** Pick rows are read by nothing that trains or grades:
`payout_model` and `dpv1_metrics` filter to the ordered wagers, and the
official-finish logic (#14 C) uses only Exacta/Trifecta/Superfecta/SHF.

**Not done (Doug's call).** The rest of the corpus still lacks these rows
(about 2-3 per affected card in the sample, across DED, CT and GP back
years), and the other ~2,480 `ct_cache` files hold the old parse. Either
re-parse those charts and insert the missing rows the same way, or leave
them: no model input depends on them.

### Corpus backfill of Pick 3/4/5 rows, 2026-10-22 (evening)

Doug approved an add-only backfill for every loaded DED, CT and GP chart
(MNR, ELP, EVD, FG and LAD were not in scope). Scripts:
`scripts_dpv1/_pickbackfill/reparse_all.py` (re-parse, read-only, 6
workers, 829 s) and `backfill_compare.py` (report; `--insert` writes).

* **Charts:** 2,918 re-parsed (deduplicated by sha256, then by card):
  GP 1,528, CT 968, DED 422. 0 parse errors. One loaded DED chart file is
  gone from disk (`ded-results-2024/20240426-usa-ded-a-d.standard.pdf`) and
  was skipped.
* **Backup:** `scripts/racing_full.db.pre-pickcorpus.bak` (sha256
  `2d6a79af…622a`), verified: same hash as the live DB, `integrity_check`
  ok on both, same counts in six tables.
* **Added: 10,406 rows** (exotic_payouts 236,568 -> 246,974), every one a
  Pick 3/4/5 with a `/` leg:

  | track | Pick 3 | Pick 4 | Pick 5 | total |
  |---|---|---|---|---|
  | GP | 1,615 | 2,135 | 3,843 | 7,593 |
  | CT | 10 | 1,038 | 773 | 1,821 |
  | DED | 2 | 463 | 527 | 992 |

  No missing Pick 3/4/5 row lacked a `/`. None of the added rows had the
  same payoff and pool already present under another wager name (old
  parses sometimes folded the numbers into the name).
* **Existing rows unchanged:** a sha256 fingerprint of all 236,568
  pre-existing rows (ordered by id) is identical before and after
  (`c0c71b5e…`); integrity ok. A second report run finds 0 rows to add.
* **Left as they are (add-only), for Doug to decide:**
  * 60 existing rows differ from the new parse only in a wrap problem: 52
    carry a dangling `(N` with no qualifier (GP 45, DED 6, CT 1), 7 have
    the right numbers but a NULL qualifier (GP "TROPICALTURF..." Pick 3s,
    one CT `(RACES5-8)` Pick 4), and 1 GP 2020-01-18 Super High Five row
    has its numbers folded into the wager name.
  * Missing non-Pick-3/4/5 rows that the fix would also recover: Pick 6
    Jackpot (GP 1,171, CT 712), Consolation (GP 20, CT 15, DED 8), Place
    Pick 8 / Pick 8 (GP 18), Super High Five variants (GP 26), Daily Double
    (CT 1, DED 1), Roulette (GP 1).
  * **Parse cache:** `scripts/ct_cache/*.json` (git-ignored, 2,493 files)
    still holds the old parse for every chart except the DED fall meet.
    `retrain_pipeline.load_charts` reuses a cached parse whenever the PDF
    hash matches, so **reloading an old chart would drop its Pick rows
    again**. Fix options: delete the stale cache files (they are rebuilt on
    demand) or key the cache on parser version too.
* **No model effect** (as for the meet backfill): nothing that trains,
  scores or grades reads Pick rows. The DED ticket replay re-ran identical.

### Results load, 2026-11-01 (DED 10/31 + GP/CT catch-up)

* **Backup:** `scripts/racing_full.db.pre-charts1101.bak`, verified: same
  sha256 as the live DB (8d191ea2…), `integrity_check` ok on both, same
  counts in races, entries, horses, exotic_payouts, entry_features_dpv1
  and parsed_files.
* **Loaded 14 charts** with `retrain_pipeline.load_charts` (standard
  pdfplumber chart parser), after a dry parse: every race count matched
  the chart header and every race had one official winner.
  * DED 10/31: **results only.** No card was run or logged that night, so
    there were no pre-race entries, no `predictions.jsonl` rows and nothing
    to score.
  * GP 10/23, 10/24, 10/25, 10/30, 10/31.
  * CT 10/21, 10/22, 10/23, 10/24, 10/28, 10/29, 10/30, 10/31. (CT 10/21
    and 10/22 had been on disk since 10/22-10/23 but were never loaded.)
  * Totals: 123 races, 865 starters, 654 exotic rows, 0 errors, 0 purged.

  | chart | races | starters | DH | DQ | scratches | DNF | warnings |
  |---|---|---|---|---|---|---|---|
  | DED 10/31 | 9 | 74 | 0 | 0 | 9 | R1 #1 | 0 |
  | GP 10/23 | 9 | 61 | 0 | 0 | 12 | R5 #2 | 0 |
  | GP 10/24 | 10 | 89 | 0 | 0 | 10 | R3 #3, R8 #8 | 0 |
  | GP 10/25 | 10 | 73 | 0 | 0 | 8 | — | 0 |
  | GP 10/30 | 10 | 79 | 0 | 0 | 6 | — | 0 |
  | GP 10/31 | 11 | 67 | 0 | R7 (#3 1st→2nd, #9 up) | 22 | — | 2 (DQ) |
  | CT 10/21 | 8 | 54 | 0 | 0 | 8 | R1 #4 | 0 |
  | CT 10/22 | 8 | 49 | 0 | R7 (#3 1st→2nd, #7 up) | 7 | — | 2 (DQ) |
  | CT 10/23 | 8 | 52 | 0 | 0 | 6 | — | 0 |
  | CT 10/24 | 8 | 64 | 0 | 0 | 4 | — | 0 |
  | CT 10/28 | 8 | 49 | 0 | 0 | 7 | — | 0 |
  | CT 10/29 | 8 | 55 | 0 | 0 | 2 | — | 0 |
  | CT 10/30 | 8 | 53 | 0 | 0 | 4 | — | 0 |
  | CT 10/31 | 8 | 46 | 0 | 0 | 5 | — | 0 |

  The only parser warnings are the two standard DQ markers per DQ race
  (`disqualified:pgm=3`, `official:1of1_applied:tote`). No non-betting
  starters. Doug's CT 10/22 bets were already graded from the chart on
  10/23 (`456c8e3`). His CT 10/24 (R5, R7) and 10/29 (R2) personal bets
  had been graded from his report; the charts now confirm them (official
  7-6-3-1, 4-1-6-5, 3-1-2-4; all three lost as logged). `doug_bets.csv`
  not edited (its CT 10/29 `finish` cell is still blank).
* **After:** integrity ok; races 43,005, entries 320,087 (+865), horses
  49,310, exotic_payouts 247,851, parsed_files 4,905. **Features NOT
  rebuilt** (entry_features_dpv1 still 319,136); the next card's routine
  speed-figure + feature rebuild picks these rows up. No model, reranker or
  scoring change.

### DED paired comparison, 2026-11-01 (pointer)

Write-up: `tracking/DED_paired_comparison_2026-11-01.md` (`da2ea23`). The
decision and the reranker review rule are in PHASE_6D_ROADMAP.md, last
section (`735671e`). Two things learned that matter for any future re-score:

* **A `.dedMMDD-run.bak` is the DB from just *before* that card's PP load.**
  It does not contain the card. To re-score, copy it and re-run
  `load_pp_card.py load <pdf> --db <copy>`, `speed_figures_dpv1.py compute
  --db <copy>` and `feature_builder_dpv1.py build --db <copy>`. That
  reproduced the logged record run row for row on all five cards.
* **Never reset `card_picks._RERANKER` between runs in one process.**
  `get_reranker` caches behind `_RERANKER_TRIED`, so after a reset it
  returns None, and the run silently falls back to base only. This was a
  harness-only trap (one run per process, as `card_picks.py` normally runs,
  is fine). A checker in a harness should assert that `reranker_pp_delta`
  is populated on "+reranker" runs.

### Input change, 2026-11-04: PP name matching ON from the next DED card

**Approved by Doug 2026-11-04, after the DED 11/04 card had run. Treated
like a model change. First card: the next DED card, i.e. the first DED card
dated on or after 2026-11-05. DED 11/04 stays OFF as logged (record run
`picks/DED_2026-11-04_20261104-1014.*`).** The model (`dpv1.pkl`,
`33bfb329…a918`) and the rerankers are unchanged, so `model_version` and
`reranker_version` do not change; the split is the new per-row field below.
Validation and the decision basis: `tracking/name_matching_validation_2026-11-04.md`
(`07db5b0`, follow-up `f4da612`).

**What changes.** On PP-loaded cards, jockey and trainer names are matched to
the charted person instead of creating an empty row when the spelling
differs ("Barrera Elio J" vs "Barrera, Elio", "Ramirez, Jr. Julio",
"Nava-Marin Jose", "Calhoun W. Bret" vs "Calhoun, W."). Before this, about
58% of PP-card horses were scored with jockey/trainer priors and
`new_trainer_flag = 1`, which never happens in the chart rows the model was
trained on; Ward, Devin Magnon and Calhoun were unmatched on every DED PP
card this meet. On 10/23-11/04 it moves P(ITM) 2.5pp per horse on average and
changed the #1 in 12 of 43 races; log loss 0.6007 -> 0.5985, Brier
0.2070 -> 0.2062 (within noise; Doug's condition was "not worse").

**Mechanism.**

* `scripts_dpv1/name_match_config.json`: `on_from_card_date` 2026-11-05,
  `tracks` ["DED"]. `name_match.state(track, date)` reads it; the PP parser
  calls `name_match.set_card` as soon as it knows the card's track and date,
  `load_pp_card` and `card_picks` do the same at start, so the loader, the
  PP bridge parse and the header always agree. No environment variable is
  needed for live runs.
* Comparison override: `BENTER_NAME_MATCH=0` forces OFF, `=1` forces ON, for
  any card (the header says "override"). Other tracks stay OFF until added
  to `tracks`.
* Matching rule, Jr./Sr. tie-break and the alias table
  (`scripts_dpv1/name_aliases.csv`): `name_match.py` docstring. Every
  resolution is appended to `scripts_dpv1/logs/name_matches.jsonl`.
* `load_pp_card.py load` prints `name matching: ON|OFF (reason)` and, when
  on, the alias / new-person / ambiguous counts.
* `card_picks.py` (Piece 1, additive only; Doug asked for both) prints
  `name matching: ON|OFF (reason)` in the header and, when on, the alias
  matches and new-person rows from the card's latest load. It warns if the
  card was loaded in the other state. Every logged row now carries
  **`name_matching`: "on" / "off"**; rows logged before 2026-11-04 17:00 have
  no key and mean "off". `score_predictions` copies the field into
  `scored_predictions.jsonl` (it copies whole rows), so analyses can split
  on it. `model_health` does not group by it yet.

**Verification.** Re-running DED 11/04 with the new code (config, no
override) into a scratch log reproduced the logged record run on all 77
rows and every field, plus `name_matching: "off"`; the live DB and
`predictions.jsonl` were byte-identical before and after. Header and loader
lines checked in all states (config OFF, override ON with and without a
match log) on scratch copies. Validation harness OFF arm now sets
`BENTER_NAME_MATCH=0` explicitly.

**After each load, while it beds in:** skim the `new` and `ambiguous` lines
for the card in `logs/name_matches.jsonl`; a person the rule cannot link
goes into `name_aliases.csv`.

**To turn it off:** set `on_from_card_date` to a later date (or empty) in
`name_match_config.json`, or run with `BENTER_NAME_MATCH=0`. Cards already
loaded ON keep their linked ids until reloaded.

### Results load, 2026-11-05 (EVD/LAD catch-up for the DED cards)

* **Backup:** `scripts/racing_full.db.pre-charts1105.bak`, verified: same
  sha256 as the live DB (d44e347f…), `integrity_check` ok on both, same
  counts in races, entries, horses, exotic_payouts, entry_features_dpv1,
  parsed_files, race_days and pp_entries_raw.
* **Files.** The three chart folders (EVD 2025, EVD 2026, LAD 2026) hold 202
  files, one per track/date: 158 already charted, 44 new. The 44 are exactly
  the list in `tracking/missing_charts_2026-11-04.md`, all in the Equibase
  standard name (`YYYYMMDD-usa-evd-a-d.standard.pdf`). No date exists under
  both names (`EVD062526USA.pdf` style and standard).
* **Dry parse first** (scratch; filename vs header track/date, races
  numbered 1..N, one official winner per race or two on a dead heat for win,
  field size = rows, odds on every betting row, every warning classified).
  Four charts carried non-standard warnings. None is a silent fallback;
  each was read against the chart text before loading:
  * EVD 7/31 R6 #6 Alvarado Cat and LAD 9/23 R1 #6 My Lil Poker Face were
    **declared non-starters** by the stewards (`no_odds_left_out`,
    `field_size_from_trainers`). Left out, per the 2026-10-16 rule
    (non-starters stay out, as scratches do). Positions keep the chart's
    crossing order, so LAD 9/23 R1 has no 2nd: Parisi is 3rd (paid place)
    and Hot Pink 4th (paid show, so ITM label 0 although she paid show).
  * EVD 9/7 R3 (#8 Kathleen's Ace DQ 5th → 6th) and LAD 9/28 R4 (#9 Baby's
    Last Dance DQ 1st → 4th, "placed fourth" in the ruling):
    `official_tote_mismatch:1`. The official order agrees with the
    stewards' text, the WPS payouts and the exacta/trifecta/superfecta.
    The 1 is the `$0.50 Consolation Pick 3` line read as a WPS row (pgm
    text, no matching horse); it is not loaded anywhere. Parser not changed.
* **Loaded 44 charts** with `retrain_pipeline.load_charts`
  (`PRAGMA foreign_keys = ON`): **372 races, 2,948 starters, 1,962 exotic
  rows, 0 errors, 0 purged.** horses +78. Entries 320,156 → 323,104.
  * Dead heats: EVD 7/18 R3 for **win** (#1 Army Running Bayou, #2 Starof
    Bethlehem), EVD 7/24 R4 for 3rd (#4, #6), EVD 8/8 R6 for 8th (#6, #9).
  * DQs: EVD 5/7 R8 #11 Shadow Dancer (commission ruling, medication, after
    the race: wagering stood, kept 1st as run, `0of1_applied:tote`);
    EVD 7/2 R5 #2 Precious Money 2nd → 3rd; EVD 8/14 R2 #5 Maxxus 5th → 7th;
    EVD 9/7 R3 and LAD 9/28 R4 above.
  * 14 DNFs (lost rider, pulled up, eased, fell, refused to break), all
    with a matching trip comment: EVD 6/20 R3 #5, R8 #7; 6/26 R9 #12;
    6/27 R6 #4; 7/4 R9 #1; 7/25 R4 #6; 8/20 R7 #2; 8/21 R4 #5;
    8/22 R2 #4, #6; 8/27 R6 #4; 8/28 R9 #8, #9, #10.
* **Missing-charts rerun** (same script as 11/04, DED cards 10/23-11/04):
  stale last races **251 → 38**. All 213 EVD/LAD ones are fixed; the 38
  left ran last at tracks not in the corpus. No corpus-track date is missing
  on any PP line of those cards. Details appended to
  `tracking/missing_charts_2026-11-04.md`.
* Doug's `chart_download_log_20261105.csv` (left uncommitted) has 151 EVD
  `HTTP 403` rows; 82 of those dates are not charted (April-August, many
  probably dark days). No DED horse's PP line points at any of them.
* Features rebuilt as part of the DED 11/05 card routine (323,173 rows =
  323,104 + 69 PP entries). EVD 2026 now runs 4/3-9/7 (73 days), LAD
  5/2-9/30 (56).

### Input fix by hand, DED 2026-11-06 R4 (starter allowance)

* `load_pp_card.py` maps the PP class token "Alw" to ALLOWANCE and only
  "Str" to STARTERALLOWANCE, so a Brisnet starter allowance written
  "Alw 5000s" loads as ALLOWANCE. The charts call these STARTERALLOWANCE.
  Three earlier logged cards ran with the wrong label: DED 10/21 R1, 10/22
  R5 and 11/04 R7 (not re-logged).
* For the 11/06 card (Doug, option 1): after the PP load, R4 (race id
  43628, "Alw 5000s 6½ Furlongs 3&up") was set to STARTERALLOWANCE in
  `races` by hand, then speed figures, features and `card_picks --save`
  ran as usual (record run 08:55 CDT). Backup taken before the PP load:
  `racing_full.db.ded1106-run.bak` (verified).
* Next (Doug, option 3): fix the loader mapping, regress it against the
  earlier PP files (only those starter-allowance races should change) and
  record it here as an input change.
* Done 2026-11-06 night: see the next entry.

### Input change, 2026-11-06: starter allowances load as STARTERALLOWANCE

**Doug's option 3, made after the DED 11/06 card was scored (`21b3cd8`).
From the next PP card loaded.** The model (`dpv1.pkl`) and the rerankers
are unchanged, so `model_version` and `reranker_version` do not change.
Logged cards are not re-run.

**What changes.** `load_pp_card.parse_race_type` now maps an allowance
whose starter tag ends in "s" ("Alw 5000s", "Alw5000s", "Alw 25000s/n1x")
to STARTERALLOWANCE, the charts' name for these races. Before, only the
"Str" token did, and "Alw 5000s" fell through to ALLOWANCE. Every other
token maps as before.

**Why it matters.** `CLASS_TIERS` (`dpv1_common.py`) puts ALLOWANCE at
tier 5 and STARTERALLOWANCE at tier 3, so on a mislabelled card every
horse in the race read about two tiers too high in today's class and the
class-change features. The training rows come from charts, which already
say STARTERALLOWANCE, so the fix brings PP cards in line with training.

**Regression (read-only, scratch script).** Every PP file on disk was
parsed with `build_card`, and each race header was run through the old
`parse_race_type` (the committed version, loaded from git) and the new
one. 87 files, 85 parsed, 753 races:

* **8 races change, all "Alw …s", ALLOWANCE → STARTERALLOWANCE:** DED
  10/21 R1, 10/22 R5, 11/04 R7, 11/06 R4; ELP 8/22 R7 ("Alw 30000s"); CT
  6/20 R4 ("Alw 12500s"); FP 5/19 R8 and 6/23 R8 ("Alw 5000s").
* Where a chart is in the DB (the four DED races and ELP 8/22 R7), the
  chart says STARTERALLOWANCE in every case. CT 6/20 and the two FP races
  have no chart loaded.
* Nothing else changes: claim prices are identical in all 753 races,
  and the other 68 ALLOWANCE races are ordinary allowances ("n1x",
  "n2L", "nc", "b"), none with an "s" tag.
* The 2 files that did not parse fail the same way before and after,
  for unrelated reasons: `kee1031y.pdf` (unrecognised track prefix) and
  `CT20260618()_4x9PPs.pdf` (no race date; `success = 0` in
  `pp_parsed_files` since it was first tried).

**Logged cards that ran mislabelled** (not re-run; the DB rows were since
replaced by the charts' rows, which are correct): DED 10/21 R1, 10/22 R5,
11/04 R7. DED 11/06 R4 was relabelled by hand before its run (entry
above), so it ran correctly.

**First card under the fix: DED 2026-11-07** (logged 09:54 CDT). It has no
"Alw …s" race (R4 "Alw 45000n3x" and R8 "Alw 44000b" are ordinary
allowances), so the fix changed nothing on that card.

### Results load, 2026-11-07 (chart audit replacements + MNR Aug-Nov 2026)

* **Backup:** `scripts/racing_full.db.pre-charts1107.bak`, verified (same
  sha256 as live, `integrity_check` ok on both, same counts in races,
  entries, horses, exotic_payouts, entry_features_dpv1, parsed_files). Taken
  after the DED 11/07 card was logged; that card was not touched or re-run.
* **Replacements for the 11 files in `tracking/chart_audit_2026-11-07.md`.**
  Each new file was compared with the bad copy in `_bad_charts/` (sha256)
  and its pages read for "Race N" headers before loading. **Three came back
  fixed and were loaded:** CT 2026-05-01 (9 races, was 7), EVD 2026-06-11
  (8, was 7), FG 2025-02-15 (14, was 0: the old file was damaged).
  **Eight came back byte-identical** and were not loaded (it would only
  reload the same partial data); they stay as known gaps in the audit.
* **MNR 2026:** 52 new charts 8/02-11/04 (none in the DB). **10/05 is
  damaged** (`Unexpected EOF`), not loaded, re-download. The other 51
  dry-parsed clean. Warnings checked against the chart text:
  * MNR 9/09 R2-R8 and 9/21 R7-R8 are **cancelled races** ("Cancelled -
    Weather" / "Cancelled - Management Decision"); they load as races with
    no entries, like the 1,041 already in the DB. 9/21 has no R6 page and
    no later chart names one.
  * `horse_row_unparsed` (6 races, all 2 furlongs): trailing Final Time /
    Run-Up / Winner lines; every field parsed in full (rows = field size).
  * MNR 8/04 R4 `official_tote_mismatch`: #7 Legacy Trail disqualified
    2nd to unplaced after the race (positive test). The tote paid 9-7, so
    official finish = as run (#14 C rule). Correct as parsed.
* **Loaded 54 charts in one `retrain_pipeline.load_charts` batch**
  (`PRAGMA foreign_keys = ON`): 439 races, 3,056 starters, 1,828 exotic
  rows, 0 errors. CT 5/1 and EVD 6/11 were purged first (53 + 50 entries)
  and replaced; no duplicate race days. Races 43,411 -> 43,836; entries
  323,329 -> 326,282; horses 49,414 -> 49,640.
* **Rebuilt** speed figures and features: 326,282 rows.
* **Audit rerun:** only the known gaps remain (7 image-page/short files
  that came back identical, EVD 2023-08-10 still damaged, MNR 2026-10-05
  damaged).

### DED 2026-11-07 night: scoring and session wrap-up

* **Card scored** (`376f8d0`, review `tracking/DED_2026-11-07_review.md`).
  Chart `DED110726USA.pdf` loaded with `retrain_pipeline.load_charts`
  (9 races, 75 starters, 87 pre-race entries purged first, 0 errors);
  backup `scripts/racing_full.db.pre-ded1107res.bak` verified (sha256,
  integrity, row counts). No DQs, dead heats or DNFs. Speed figures and
  features **not** rebuilt after this load; the next card's build does it.
* **Reranker review rule:** R6 is a post-scratch change (judged on the
  horses that ran); **Doug confirmed it counts** (`59e8a46`). Count **4/40**
  (11/05 R4, 11/06 R4, 11/07 R6, R9). R2 does not count (reranked #1
  scratched; same #1 among runners).
* **Doug's decisions (`59e8a46`, PHASE_6D_ROADMAP "Queued after this"):**
  PP-date recency fix moved to #1, ahead of the feeder-track (non-corpus
  tracks) question; still needs the OFF/ON validation before going live.
* **Next session (read-only):** paired name-matching check on 11/05–11/07,
  each card rescored from `racing_full.db.ded1105-run.bak`,
  `.ded1106-run.bak`, `.ded1107-run.bak` with name matching OFF and ON, one
  card at a time; compare #1 W, #1 ITM, P(ITM) log loss, Brier on identical
  races (PHASE_6D_ROADMAP "Next session's list"). Doug will also go over the
  other open items.
* **Still open:** MNR 2026-10-05 chart is corrupted at Equibase; **retry
  after 11/21** (`tracking/chart_audit_2026-11-07.md`). Par policy decision
  (freeze vs point-in-time) from `PHASE_7_SCALING_PLAN.md` before any
  incremental feature work.
* Nothing pushed; all of 11/07's commits are local.

### Code change, 2026-11-08: `card_picks` reads the PP PDF once (no output change)

**Doug, 2026-11-08 (PHASE_7_SCALING_PLAN quick win). No model, reranker,
input or output change.** `card_picks` used to parse the PP PDF 10 times per
run: once for the morning line (`ml_lookup`) and again inside every race's
PP bridge (`apply_to_card` → `pp_index`), about 39 s each.

* **What changed.** `card_picks._pp_bundle` parses the PDF once per run and
  hands each caller a deep copy. The cache key is the resolved path, file size
  and mtime, the effective track code, and the name-matching state, which is
  everything the parse depends on (`parse_pp_file` uses `track_code` only to
  choose the track, falling back to the file name). `pp_feature_bridge.
  apply_to_card` / `apply_bridge` take an optional `bundle=`; without it they
  parse as before, so other callers are unchanged. A missing file still
  reaches the parser and fails the same way.
* **Proof (output-identical).** DED 11/04, 11/05, 11/06, 11/07 rebuilt from
  `racing_full.db.dedMMDD-run.bak` on scratch (load, speed figures,
  features), then `card_picks --pp-file … --save --log-file <scratch>` run
  from the old code (a worktree at `1602e88`, identical to HEAD) and the new
  code on the same DB. **Every logged field identical on all 322 rows** (77 /
  69 / 89 / 87; all fields except the run stamp: `generated_at`, the
  `prediction_id` stamp, `picks_file`), and **the picks page identical line for
  line** apart from its "generated" line (577 / 516 / 679 / 662 lines).
* **Time:** `card_picks` 326 / 270 / 403 / 385 s → 41 / 35 / 46 / 44 s;
  **about 5 minutes (305 s, 88%) saved per card.** The nightly build is now
  about 5.5 minutes instead of 10.6.
* Harness (scratch, not committed): `build_card_db.py`, `run_picks_pair.py`.

### Input change (interim), 2026-11-08: speed-figure pars frozen as `pars-v1-20261108`

**Doug, 2026-11-08 (PHASE_7_SCALING_PLAN, par policy, interim freeze).
Model and rerankers unchanged. No figure changes today; old figures stop
drifting from here on.** Until now `speed_figures_dpv1 compute` recomputed
every par (median final time per track / surface / distance / condition)
from the whole DB on each run, so loading any chart moved old figures and,
through them, `last_race_speed_figure`, track bias and class-context terms
(the 11/07 54-chart load moved 41,311 figures). Point-in-time pars (no
look-ahead) are item 2 of the 1.4 candidate (PHASE_6D_ROADMAP) and will
replace this.

* **What changed.**
  * New tables `par_versions_dpv1` (one row per version: created_at UTC,
    races used, cell counts, last race date, note) and `par_times_dpv1` (the
    raw cell statistics, median and count, for every fine and coarse cell).
  * `speed_figures_dpv1.py freeze --version V` stores the current whole-DB
    statistics as V and refuses to overwrite a version.
  * `compute` now reads the version named in `scripts_dpv1/speed_par_config.json`
    and applies the same fine (n ≥ 20) / coarse (n ≥ 10) / none rule to the
    frozen statistics. A cell that has a timed race but did not exist at freeze
    time falls back to its frozen coarse cell (else no figure). If the DB lacks
    the version, `compute` **stops** with a message (no silent fallback).
  * `compute --recompute-pars` is the old behaviour; use it to rebuild a
    backup taken before 2026-11-08 (those have no par table), which is what
    reproduces their logged runs. `--par-version` overrides the config.
* **Live.** Backup `scripts/racing_full.db.pre-parfreeze.bak` (sha256
  acf21ecb…, integrity ok, same counts as live). Froze **`pars-v1-20261108`**
  on live: 42,161 timed races, 354 fine and 114 coarse cells, data through DED
  2026-11-07. Live speed figures and features were **not** rebuilt (still one
  chart behind since 11/07, as logged; the next card build does it).
* **Proofs (scratch copies, all deleted afterwards).**
  * Live copy: default `compute` (frozen `pars-v1-20261108`) vs
    `--recompute-pars`: all 326,270 rows, all 8 columns identical.
  * Card: DED 11/07 rebuilt from `.ded1107-run.bak` (current build), then on a
    copy pars frozen, speed figures and the full feature table rebuilt from
    them: speed table 323,329 rows identical; feature table 323,329 rows × 131
    columns, 0 differing cells; `card_picks --pp-file … --save` gives the same
    87 logged rows as the current build (every field but the run stamp).
  * Drift: on `.pre-ded1107res.bak` (before the 11/07 chart), load
    `DED110726USA.pdf` (9 races, 75 starters) and recompute. **Whole-DB pars:
    10,095 old figures changed** (max 0.025 points; 11,679 par times).
    **Frozen pars: 0 old figures changed** (all 326,195 entries common to
    both states identical in every column).
* **Refreshing the pars** is a decision, not routine: `freeze --version <new>`,
  change `speed_par_config.json`, rebuild figures and features, and record it
  here as an input change. `retrain_pipeline` does not refresh them.
* **Harness note.** The 11/04 and 11/08 name-matching harnesses
  (`tracking/name_matching_*/nm_card.py`) call `compute` without
  `--recompute-pars`; on pre-freeze backups they now stop with the message
  above. Add the flag before rerunning them.

**Pre-freeze backups need `--recompute-pars`.** Every DB backup taken before
2026-11-08 17:18 CST (all `*.bak` up to and including `.pre-parfreeze.bak`,
the `.dedMMDD-run.bak` pre-race backups among them) has no par table. To
rebuild one (and reproduce its logged run) use
`speed_figures_dpv1.py compute --recompute-pars`. Plain `compute` on such a DB
stops with a message saying so. Backups taken from the live DB after the
freeze carry `pars-v1-20261108` and need no flag.

### Code change, 2026-11-08: card input snapshots (no output change)

**Doug, 2026-11-08 (PHASE_7_SCALING_PLAN section 3, layer 1). Model,
rerankers, inputs and predictions unchanged.** Every `card_picks --save` now
also writes `logs/card_snapshots/<TRACK>_<date>_<stamp>.json.gz` (next to the
prediction log it belongs to; with `--log-file`, next to that file). About
0.03 MB a card.

* **What is stored** (`card_snapshot.py`): per race, the card frame before
  the PP bridge (the stored feature rows) and after it (the vector the model
  scored), race conditions, pre-bridge coverage, shipper flags, the PP
  reranker's `pp_entries_raw` rows and the morning-line display values; per
  run, the stamp, iterations / seed / flags, picks file, PP file sha256,
  name-matching state, and version tags (model version + sha256, PP and
  class-context reranker versions + sha256, feature config version + sha256,
  `par_version`, git commit and dirty flag). Floats are stored with their exact
  repr and dtypes are kept, so a frame round-trips bit for bit.
* **Code.** `card_picks.one_race` now reads everything from the DB first
  (card, PP bridge, PP rows, shipper flags) and then calls the new
  `score_race`, which does all the scoring with no DB access.
  `rerank_probabilities` takes an optional `pp_rows=`. The snapshot is written
  best-effort after the log rows (a failure is a warning, never a lost card).
  `python scripts_dpv1/card_snapshot.py rescore <snapshot>` re-scores a
  snapshot through the same `score_race` + `prediction_rows` and compares it
  with `logs/predictions.jsonl`; exit 0 only if every logged field is equal.
* **Output unchanged.** DED 11/07 rebuilt from `.ded1107-run.bak`: the new
  code's 87 logged rows are identical to the Step 3 run (every field but the
  run stamp), and re-scoring the snapshot that run wrote reproduces all 87 rows
  on every field.
* **Backfill (11 cards, all exact).** Each card rebuilt from its pre-race
  backup with the code that made its logged run, its inputs captured during
  that code's own `one_race`, then the snapshot re-scored with today's code
  against `logs/predictions.jsonl`. Every logged field identical on every
  row: 10/21 (73 rows, 1.3.1, code `7bbe3ab`), 10/22 (75, `2b8336e`), 10/23
  (82), 10/24 (79), 10/28 (82), 10/29 (75), 10/30 (100), 11/04 (77,
  `6515182`), 11/05 (69), 11/06 (89), 11/07 (87); unmarked = today's code.
  822 rows in all. Harness: `tracking/card_snapshot_backfill_2026-11-08/`.
* **1.3.0 cards (added after the first commit, same proof).** The October
  backups follow an older naming: `.ded1015-run.bak` and `.ded1016-run.bak`
  are the DB *at run time* (card loaded and features built), so they were
  captured directly from a copy, no rebuild. `.ded1017-run.bak` is
  byte-identical to `.ded1016-run.bak` (see the next entry); rebuilt from it,
  636 logged fields differ, so it was not used. 10/17 was captured from
  `.pre-results1018.bak` (10/17 07:50: 10/16 chart in, 10/17 card loaded and
  built, run at 07:58). All three exact: 10/15 (88 rows, code `2d574f1`),
  10/16 (99, `d4f6d62`), 10/17 (101, `5ffbbf3`), 1.3.0 model (70b529db…).
  **All 14 cards with a pre-race backup now have a snapshot; 1,110 rows,
  every logged field reproduced; no known gaps.**

### Procedure change, 2026-11-08: checked pre-race backup before every card load

**Doug, 2026-11-08. No model, input or output change.**

* **Why `.ded1017-run.bak` = `.ded1016-run.bak`.** Backups were made by
  hand, and the name's meaning moved. 10/15 and 10/16: `-run.bak` = DB at run
  time (card in). From 10/17: DB just before the PP load. On 10/17 the copy
  was made at 07:43, *before* the 10/16 chart was loaded (`.pre-ded1016res.bak`
  07:46). Nothing had written to the DB since the 10/16 run at 15:21, so the
  copy was byte for byte the 10/16 backup (sha256 010d0937…). The state the
  10/17 run actually used is `.pre-results1018.bak` (07:50).
* **New: `scripts_dpv1/pre_race_backup.py --track DED --date YYYY-MM-DD`.**
  Run it after the previous card's chart is loaded and before
  `load_pp_card.py load`. It writes `scripts/racing_full.db.dedMMDD-run.bak`
  and a manifest `….bak.json` (sha256, integrity, previous backup and its
  sha256, previous card date and whether its results are in). It **refuses**,
  leaving nothing behind, if
  * the DB already contains that night's card (entries or staged PP rows);
  * the copy has the **same sha256 as the previous card's backup**;
  * the copy fails `integrity_check`;
  * the backup exists (`--replace` to retake; the checks still apply).

  It **warns** (does not refuse) if the previous card still has no results
  loaded, since charts sometimes come late.
* **`load_pp_card.py load` on the live DB now requires it.** The load stops
  unless the card's `-run.bak` and manifest exist and the live DB still has
  the manifest's sha256, i.e. nothing was written after the backup. About 3 s
  of hashing. `--no-backup-check` skips it. On other DBs it is off unless
  `--require-backup` is given, so scratch harnesses are unaffected.
* **Tests (scratch copies, deleted; live DB mtime unchanged).**
  * 10/17 replay (DB = `.ded1016-run.bak`, previous backup recorded at its
    sha): refused, byte-identical.
  * `.pre-results1018.bak` for 10/17: refused, card already in (101 + 101).
  * 11/07 from `.ded1107-run.bak` with the previous 11/06 backup recorded:
    * load before any backup: refused;
    * backup: taken, integrity ok, 11/06 results in, copy byte-identical to
      the real `.ded1107-run.bak`;
    * retake without `--replace`: refused;
    * load: verified, then loaded (9 races, 87 entries);
    * second load: refused (DB changed);
    * `--replace` after the load: refused (card in DB), and the original
      backup was kept.
* **Nightly order from the next card:** load the previous chart →
  `pre_race_backup.py` → `load_pp_card.py load` → `speed_figures_dpv1.py
  compute` → `feature_builder_dpv1.py build` → `card_picks.py --pp-file …
  --save`.
* Earlier backups have no manifest. The first run for each track hashes the
  most recent `-run.bak` instead (`.ded1107-run.bak` for DED).

### Code change, 2026-11-08: fixed feature-table column types + incremental build (7b-1, in progress)

**Doug, 2026-11-08 (PHASE_7_SCALING_PLAN 7b-1). No model, reranker, input
or prediction change. Stopped mid-proof at Doug's request.**
Write-up: `tracking/incremental_build_2026-11-08.md`.

* **Live effect from the next full build:**
  * `write_table` creates `entry_features_dpv1` with the fixed types in
    `dpv1_feature_schema.json`. Only `weight_lbs` changes: it stays INTEGER
    on card nights instead of flipping to REAL. Values unchanged.
  * Proof: DED 11/07 rebuilt from `.ded1107-run.bak`; `card_picks`
    reproduces the 87 logged rows of the 09:54 record run exactly.
  * `build` also records an input fingerprint (`feature_input_hashes`,
    `feature_build_log`), best-effort, about 9 s.
* **`feature_incremental.py`** (not in the nightly flow yet):
  * Proved on scratch copies against a full rebuild after every step:
    the 11/04-11/07 replay (4 cards, 4 charts), scratch, also-eligible,
    remove and backfill an old day, DQ flip, jockey merge.
  * Every step identical (cells, cell types, table hash); `card_picks`
    identical on all 6 card states.
  * About 45-50 s per card or chart step against about 160 s for a full
    build. Big backfills and old merges fall back to a full build.
* **Stopped here.** The replay steps ran before the same-day fix (the DQ
  test found that `days_since_*_last_win` reads earlier races of the same
  day), so the replay needs one rerun on the final code. The adversarial
  edits not yet run are sire/foaled change, race_type relabel, purge and
  reload of an old day, and config change. Also for review: that same-day
  read is a mild same-day leak in training rows (not changed).

### Code change, 2026-11-11: loading a chart over a loaded day refuses or purges

**Doug, 2026-11-11 (Step 1). No model, input or output change. Live from
the next load (11/12 morning results load).**

**Which paths kept the card silently.** Every chart load ends in
`db_loader.ingest_parsed_pdf`. Given a day that is already in the DB, it
reuses the `race_days` row and each `races` row (`ingest_race_day` /
`ingest_race` return the existing id), inserts entries with
`INSERT OR IGNORE` on (race_id, program_num), and appends exotics. So:

| path | before | now |
|---|---|---|
| `db_loader.py ingest` / `pipeline` (corpus loads) | **silent**: kept every card row, added no results, appended exotics, recorded the chart as a success | refuses that file (`REFUSED ...`, exit 2, nothing written, `parsed_files` untouched); `--replace` purges the day first and says so |
| `retrain_pipeline.load_charts` (runbook via `load_chart.py`, every batch since 10/16, Piece 4) | purged only when the day had **entries**; a day with races and no entries kept its old race rows silently | purges any existing day; the line says what it replaced (`[replaced a pre-race card]` / `[replaced a chart]`) |
| `_load_pending_results.py`, `_load_ct_backlog.py` (one-offs, not in use) | purge first (backlog: only when entries exist) | unchanged; the `ingest_parsed_pdf` refusal now stops the backlog case loudly |
| `run_validation.py` | fresh DB | unchanged |

Shown on a copy of `.pre-ded1107res.bak` (11/07 card loaded, 87 entries):
* old `db_loader ingest` of the 11/07 chart: "1 ok, 9 races, 75 entries",
  exit 0. The DB still had the 87 card entries, 0 with a finish, races
  without final times, 46 exotics added, and `parsed_files` success = 1.
* new: refused, exit 2, card and `parsed_files` unchanged. `--replace`:
  purged (87 entries, 174 derived rows), then 75 entries all with a finish.
* old `load_charts` on the 11/07 day with its entries removed: kept all 9
  old race rows. New: purged and reloaded.

**One purge.** `db_loader.purge_day` replaces the two copies
(`retrain_pipeline.purge_card` now calls it). It deletes the entry-grain
derived tables (as before, plus any `entry_features*` side table), entries,
exotics, races and the day. It **refuses** if an entry-grain table it does
not know exists. It keeps `feature_input_hashes` (the incremental build
reads removed entries' keys from it) and `pp_entries_raw` (a pre-race card's
PP rows have no `entry_id`; links from older PP rows into a purged chart day
are counted and warned about).

### Procedure change, 2026-11-11: official chart loader `scripts_dpv1/load_chart.py`

**Doug, 2026-11-11 (Step 2). No model, input or output change. First live
use: the 11/12 morning results load.**

* Replaces `tracking/incremental_build_2026-11-08/load_chart.py` (removed;
  the replay harness now calls the new one). Same load path:
  `retrain_pipeline.load_charts`.
* **Checked backup**, like `load_pp_card`: on the live DB (or with
  `--require-backup`) it copies the DB to `racing_full.db.pre-<trk><MMDD>res.bak`,
  checks the copy's sha256 equals the DB and `integrity_check`, and writes a
  manifest `.json`. An existing backup is reused only while its sha256 still
  equals the DB. `--no-backup-check` skips this.
* **No silent fallback; refuses and writes nothing** when the file is not a
  chart, header and file-name dates disagree, the track is unknown (would be
  created), the day already holds a chart (`--reload` to replace), the chart
  has fewer races than the card, or the existing backup no longer matches.
  After the load it checks races and entries against the chart (`FAILED` /
  `CHECK FAILED` otherwise).
* **Proof, on copies of `.pre-ded1107res.bak` (11/07 card in, 87 entries):**
  * new loader: backup taken (byte-identical to `.pre-ded1107res.bak`),
    purged 87, loaded 9 races / 75 entries, all with a finish;
  * old path (HEAD `retrain_pipeline` + `db_loader`, as the test-folder
    script ran it for the 11/07 scoring): **all 25 tables identical** to the
    new loader's DB (`parsed_files.parsed_at` ignored);
  * and the new loader's race_days, races, entries, exotic_payouts, horses,
    sires, dams, jockeys, trainers, owners, tracks and parsed_files equal the
    real record `.ded1111-run.bak` (taken after CC's 11/07 load);
  * refusals checked: chart over chart, `--reload`, stale backup, backup
    taken before a change, a PP file, a 7-race chart for the 9-race card,
    header/file-name date mismatch.
* Runbook section A uses it; the hand `Copy-Item` backup step is gone.

### Input change (1.4 candidate only, NOT live), 2026-11-22: candidate chart parser recovers 580 final times on the live tracks

**Doug, 2026-11-22 (scoping step 1, option 1).** This applies to the 1.4
candidate only. **The live parser `scripts/equibase_pdf_parser.py` (0.1.0) is
unchanged**, and the nightly pipeline, live DB, model and runbook still use
it. The fix lives only in `scripts_dpv1/candidate_1_4/equibase_pdf_parser_cand.py`
(0.2.0-cand1.4) until the go-live conditions in PHASE_6D_ROADMAP 1.4 item 4
are met. Build log: `tracking/feeder_tracks_scoping.md`, "Feeder tracks:
build log".

* **Known gap in the live pipeline, independent of 1.4.** When a chart has
  no matching `FractionalTimes … FinalTime:` line, the live parser drops
  the race's final time. With no final time, the race's entries get no
  speed figure. The live DB has **594 TB races with no final time**. The
  candidate's bare-`FinalTime:` fallback recovers **580** of them:
  * by track: GP 283, MNR 110, LAD 109, EVD 31, DED 30, FG 10, CT 7, spread
    over 2019–2026;
  * cause 1: **474 races have an `N/A` fraction**
    (`FractionalTimes:24.72 48.83 N/A FinalTime:1:21.36`). The pattern
    accepts only digits;
  * cause 2: **106 races have no fractions line at all** (MNR 105, almost
    all two-furlong races; GP 1).
  * **4,391 live-DB entries have no speed figure today** because of this.
    All of their `computed_speed_figures_dpv1` rows are NULL.
  * **Do not change the live parser as part of 1.4.** A live fix would be
    its own input change, with its own entry, backup and figure rebuild,
    decided separately.
* **What else the candidate changes.** The Fairmount 2022–24 "FanDuel" race
  header is now read, and "Forty" is read as a distance word. Both are
  identical on every live chart.
* **Identity on the live DB's 4,959 charts** (`candidate_1_4/reparse_identity.py`):
  4,548 are identical. The other 411 differ only in those 580 races going
  from no final time to a time, with no other field and no entry row
  changing.
* **Plausibility of the 580** (`candidate_1_4/plausibility.py`, outputs in
  `candidate_1_4/out/plausibility_*.csv`):
  * **Independent source:** the 2023 Equibase XML charts match all **29 of
    29** recovered 2023 times to the hundredth.
  * **Spot checks:** 15 of 15 match the printed final time (re-read through a
    second PDF text path), including 5 MNR two-furlong races.
  * **Against same track/surface/distance races:** median ratio 1.003,
    range 0.948–1.460.
  * **Flagged at more than 3 SD from their group: 21 races, kept, not
    dropped.** Most are hand-timed GP turf, all-weather or yielding races.
  * **Hand-timed:** 255 of the 580 say "hand timed" on the chart (GP 245).
    That is why the fractions are `N/A`. Their median ratio is 1.0043,
    against 1.0038 for the others.
  * **One likely chart misprint:** LAD 2022-07-16 R3 prints a final time of
    1:39.91 against a time from the gate of 1:31.10 (z = 6.2).
  * **One race with no distance:** MNR 2026-08-09 R6, 1¾ miles, 3:08.72. Its
    distance does not parse ("Three Fourth"), so it gets no par and no
    figure either way.
* **In the 1.4 comparison** the control arm uses the same candidate parser,
  so the feeder effect stays separate from this parser effect.
* **Exclusion, 2026-11-23 (Doug): LAD 2022-07-16 R3 is dropped from the
  candidate data** (whole race, 8 entries), listed in
  `candidate_1_4/excluded_races.csv` and removed by `apply_exclusions.py`.
  Misprint: FinalTime 1:39.91 against TimefromGate 1:31.10 on about 7½ f
  turf (a final time cannot exceed the gate time). The live DB and frozen
  pars are unaffected (live final time is NULL). Under the candidate it would
  have moved the LAD turf 1650-yd firm par by +0.005 s (coarse +0.015 s).
  Re-apply after any candidate re-load of LAD. Details: feeder_tracks_scoping.md,
  "Step 2".
* **0.2.1-cand1.4, 2026-11-23 (Doug): distance words.** Still candidate only;
  the live parser is unchanged. Every distance text on file now converts
  ("Fourth", Thirteen-Fifteen, the tens, and Hundred/Thousand yard counts).
  Identity rerun on the live DB's 4,959 charts: the only differences are the
  580 final times above and 185 races gaining a distance (TB 36: ELP 18,
  MNR 11, GP 5, DED 1, LAD 1; plus 149 FG QH races with no entries). **Known
  gap in the live pipeline, independent of 1.4: those 36 live TB races
  (1¼ and 1¾ miles) have no distance, so no par and no speed figure.** Not
  changed live; same rule as the final times. Details:
  feeder_tracks_scoping.md, "Step 3 and the distance-word fix".
* **0.2.2-cand1.4 + candidate horse identity, 2026-11-23 (Doug).** Candidate
  only; the live parser and loader are unchanged. Live-pipeline side of each,
  **logged for later, not changed live:**
  1. **W/P/S payouts filed in the wrong column.** The live parser reads every
     payout row from the right, so a winner showing fewer amounts than there
     are money columns (e.g. a lone $2.40 under "Win Place") gets its win
     amount stored as place (or show). **Live DB: 81 races** (MNR 37, GP 20,
     LAD 8, CT 7, ELP 4, EVD 2, FG 2, DED 1); their winner has no win payout.
     Final odds are unaffected, so model features are not; payout-based ROI
     work (overlay test, bet-type hits) is. The candidate reads the winner's
     row from the left, only when that row is the first line of the payout
     table and its horse was not disqualified (MNR 2025-10-20 R3: Landy, DQ'd
     from 1st, prints first with a place amount; PRM 2025-05-19 R2: an
     unparsed first line). All 277 re-filed amounts (81 live + 196 feeder) go
     to the horse that finished first.
  2. **Non-wagering races load with no horses.** Their horse table has no
     Odds column, so the header is not found. **Live DB: EVD 2022-07-14
     R5–R8, 4 races, 31 runners missing.** The candidate loads them as
     non-betting rows (final odds NULL). QH tables ("Fin Odds Ind.Time Sp.In.
     Comments") still do not match, as before.
  3. **580 final times** (entry above) and **36 TB distances** (0.2.1 above)
     are still missing live.
  4. **Horse identity ignores the country-of-foaling suffix.** db_loader keys
     horses on the name with "(BRZ)", "(IRE)", ... stripped, so a US horse and
     a foreign-bred horse of the same name share one horse id. **Live DB
     (read-only rekey report, `candidate_1_4/out/live_db_suffix_merges.csv`):
     19 horse ids are two horses each, 46 entries on the wrong horse**; 14 of
     the 19 carry a pedigree that may belong to either. Examples: Never Walk
     Alone / Neverwalkalone (BRZ), Science / Science (IRE) x5, Kukulkan /
     Kukulkan (MEX) x3, Gavea / Gavea (GER) x7. A further 1,104 foreign-bred
     horses would only change key (suffix added). The candidate keys horses
     on name + suffix (`candidate_1_4/horse_identity.py`, applied in
     `load_with_candidate.py`; scratch DB re-keyed with `rekey_horses.py`).
     Sires and dams still match without the suffix. **Follow-up for any live
     change:** `pp_entries_raw.horse_norm` (Brisnet PP matching) uses the
     suffix-free key.
  Identity reruns 11/23 (`candidate_1_4/out/live_vs_cand022*`,
  `feeder_cand021_vs_022*`): live 845 races differ = 580 final times + 185
  distances + 81 payouts + 4 no-Odds races, nothing else; feeders 207 races =
  196 payouts + 8 no-Odds races + 3 cancelled IND rows (header text only),
  nothing else.
* **No-contest races, 2026-11-23 (Doug).** A race the stewards declare a no
  contest is dropped from the candidate data entirely: no finish positions,
  no speed figures, not a start for any of its runners
  (`candidate_1_4/excluded_races.csv`, applied by `apply_exclusions.py`).
  Scan of every loaded chart, live and feeder (66,958 races in the scratch
  DB: footnotes, start notes and trip comments for "no contest" wording, Value
  of Race $0, races with odds but no payouts) found **3**:
  * **CD 2026-09-19 R2:** six-horse spill, voided by the stewards, straight
    wagers refunded (Doug confirmed with FOX19 and Horse Racing Nation; links
    in the CSV).
  * **CBY 2022-09-14 R4:** Mickey Dobbs dislodged his rider leaving the
    chute, and the outriders pulled up the field; "subsequently declared a no
    contest by the stewards".
  * **RP 2025-08-30 R1:** "Race declared no contest due to technical issues".
    The chart still prints a running order and a 59.36 final time.
  "No contest" in a trip note meaning "no match" (CT 2022-01-27 R2, FG
  2023-03-25 R3, LAD 2023-05-30 R3, LAD 2023-08-07 R2, CBY 2023-08-12 R1) is
  not a voided race; those are kept. **Live DB: none of the 3 is there** (two
  are feeder tracks; CD isn't live), and no live-track chart has a
  no-contest race. Live unchanged. **For any live-parser change:** the live
  parser has no no-contest rule. A voided race at a live track would load
  with finish positions and count as a start.

### Input changes (1.4 candidate only, NOT live), 2026-11-30: bundle items 1, 3 and 5

**Doug, 2026-11-30 (option b).** The deciding 1.4 test is the registered bundle,
so items 1, 3 and 5 are built into arms B, C and D with items 2 and 4
(PHASE_6D_ROADMAP 1.4, "FULL-BUNDLE DECISIONS"). Arm A is the unchanged 1.3.2
control. **Scratch only: the live parser, feature builder, model, DB, runbook
and pipeline are unchanged.** Code: `candidate_1_4/bundle_items.py`, switched
on by `feature_builder_targets.py --bundle 1,3,5` and `pit_pars.py build-cum`.
**OFF switch:** with `--bundle off` (the default) none of it runs. Proof on the
live-size `scratch_archive_impact/control.db`: the OFF build equals the live
builder's table on all 259,260 model-track rows and all 132 columns (values
and stored types). Proof files: `candidate_1_4/results/bundle/`.

* **Item 1, PP-date recency.** Where the PP (`pp_entries_raw`, matched by
  track, date, race and horse name since 2026-11-30; first build by entry id) shows a last race newer than the DB's (`pp_days_off` < the DB's
  days off, or the DB has none), `days_since_last_race` and
  `last_race_days_ago` take `pp_days_off`. **Corrected 2026-11-30:** the
  first build changed 503 rows, of which 159 were debut starters
  (`pp_days_off` 0) wrongly given 0 days off. Fixed (`pp_days_off` > 0, as
  the live bridge): ON vs OFF **only those 2 columns change, on 344 rows**.
  **Superseded the same day (Doug: YES, rule registered 5cee239; correction
  file for 2 stale rows registered cb5958e):** matched by track, date, race
  and resolved horse: 4,873 of 6,701 PP rows matched, 0 ambiguous, all 1,965
  filled entry ids reproduced. ON vs OFF: only those 2 columns change, on
  **557 rows** (GP 179, CT 160, DED 156, ELP 53, MNR 9). Value-level proof
  PASS: every changed value equals race date minus the PP file's most recent
  race date (files re-read) and the chart's own Last Raced date, is > 0 and
  newer than the DB's last race; the 300 PP debuts are unchanged; hand check
  20/20 (`candidate_1_4/results/bundle/item1/`).
* **Item 3, total lengths behind the winner.** `entries.beaten_lengths` is
  each horse's margin over the next horse to cross. Rules (Doug 11/30):
  summed in **crossing order** (`finish_pos`) from the horse that crossed
  first, which gets 0; the winner's own margin comes from
  `winning_margin_text`. The official order still decides placings, ITM and
  payouts. Dead heats share one total and their margin counts once. A
  missing margin ahead, or a gap in crossing positions, gives NULL from that
  point on; a horse's own margin is never needed, so last-placed horses now
  get a total. DNF: NULL.
  * Speed figure: horse time = the race's recorded final time + total
    lengths x SEC_PER_LENGTH, in `computed_speed_figures_dpv1_pit_cum`
    (wide.db). **Pars unchanged on all 982,842 rows**; **all 131,549
    crossing winners keep the same figure**. 816 official winners did not
    cross first (DQ); 719 of their figures changed, as expected (listed in
    `item3_dq_official_winners.csv`, not failures). Beaten horses: 781,463
    figures change (median -3.55 points); 123,070 gain a figure (mostly last
    place); 1,151 lose one (missing margin ahead). Coverage 80.6% -> 93.0%.
  * `last_race_beaten_lengths` = the previous race's total lengths behind
    the winner (Doug's decision 11/30). ON vs OFF with the same figure
    table: **only this column changes (183,747 rows)**.
  * Checks: the copied margin rule reproduces `beaten_lengths` for all
    282,144 beaten finishers in the live DB; 20 beaten horses checked by hand
    against their charts, **20/20** (`item3_spotcheck.md`, including dead
    heats, DQ races and last-placed horses).
* **Item 5, start-of-day connection features.**
  `days_since_trainer_last_win` / `days_since_jockey_last_win` count only
  wins on dates strictly before the race date. ON vs OFF: **only those 2
  columns change** (trainer 20,338 rows, jockey 51,114). Information only
  (Doug): in arm A's registered scored set, 24,718 of 105,444 rows carry the
  same-day effect (trainer 9,186, jockey 19,704; 1,939 are the trainer
  target leak). Arm A's log loss is 0.55416 on all scored rows, 0.54620
  without those 24,718 rows, 0.58015 on them; the target-leak rows run
  0.60073 (`item5_leak_info_armA.json`).

### Follow-ups, not started

Queued 2026-08-31. None of these are Phase 6E work; Phase 6E is complete.

1. ~~**Stop retrying the 4 unloadable charts.**~~ **RESOLVED BY DELETION,
   verified 2026-09-12.** All four files were removed from the repo in commit
   `7da37fd` ("GP Picks", 2026-09-03 20:18), before that evening's retrain,
   which is why the 2026-09-03 run logged `load_errors: 0`. `discover_charts`
   globs the disk, so a deleted file cannot be retried. No code change was
   made. Two facts for anyone who revisits this:
   * **The fix as originally written would not have worked.** The existing
     `success=0` rows for these charts carry `file_sha256 = NULL`, so a
     "skip shas recorded as failed" check would never match them. If a broken
     chart ever needs to live on disk again, the guard has to match failed
     rows by path/filename, or backfill the sha first.
   * **Deleting the files did not recover the data.** All four race days still
     have zero rows in `race_days`. They remain genuinely missing, which is
     what items 2 and 3 are about.
2. **Re-download MNR `20260426-usa-mnr-a-d.standard.pdf`** from Equibase. The
   0-byte copy is now deleted (see item 1), so it just needs a fresh download
   into `Mountaineer/mnr-results-2026/`; the next pipeline run picks it up.
   Still open.
3. **Decide the fate of the 3 corrupt GP charts** — `20190214-usa-gp`,
   `20240314-usa-gp`, `20240518-usa-gp`. The files are now deleted (item 1),
   which settles "stop retrying" but not "re-download or accept the gap". None
   of these three dates has any data in the corpus. **Still open, and a human
   decision.** A re-download dropped into the matching `gp-results-YYYY/`
   folder loads on the next run.
4. ~~**Piece 4 candidate-path collision.**~~ **RESOLVED 2026-09-02** — see below. `retrain_pipeline.py` names the
   candidate `dpv1_YYYYMMDD.pkl`, so a second retrain on the same day silently
   overwrites the first — including a control model one might be holding
   deliberately. Hit on 2026-08-31 when the Gap #6 field-experience retrain
   would have overwritten the corpus-only control; worked around by renaming
   the control to `dpv1_20260831_corpus_only.pkl` first. Fix with a
   `%Y%m%d-%H%M%S` suffix or a collision-detection rename. Not urgent. Note
   that `prune_models` only recognises artifacts whose stem after `dpv1_` is
   all digits, so whatever suffix is chosen should keep that property or the
   pruner will stop seeing them.
5. **Minor open lead (2026-10-02): morning-line parse is not stable.** CT
   2026-10-01 R1 #4 Hellenic Spirit is stored as `pp_ml_text = '2/1'` in
   `pp_entries_raw` (loaded from `ctx1001y.pdf`), but re-parsing the same PDF
   with `brisnet_pp_parser.parse_pp_file` today returns `ml = '?'`. All other
   CT 10/1 horses agree. Display-only (ML is not a model input). Not chased.
   DED 2026-10-10 (`ded1010y.pdf`) has four more `ml = '?'`: R5 #2, #4, #5
   and R7 #10.
   **Explained 2026-10-15 (see #8):** the result depends on the text path.
   pdftotext gives `ml = '?'` for Hellenic Spirit; pdfplumber gives `'2/1'`.
   Prime Power is 96.9 on both. The DB row was staged from a pdfplumber run,
   and the 10/02 re-parse ran under Git Bash, where pdftotext is on PATH.
6. **Open lead (2026-10-10): Prime Power bleeds onto first-time starters.**
   A horse whose PP block has no `Prime Power:` line can pick up the *next*
   horse's value. Confirmed against the text of `ded1010y.pdf` on two horses:
   R1 #5 Whisper Park is stored as 117.0, which is #6 Respected Mind's
   (`117.0 (1st)`); R3 #3 Brooke Town is stored as 88.1, which is #4 Special
   Rey's (`88.1 (4th)`, genuine for Special Rey). Other first-timers on the
   card correctly parse as NULL, so it is not every such horse; the two
   confirmed cases are each the block immediately before a horse that has a
   figure. Not display-only: the value lands in `pp_entries_raw`, which the
   PP reranker reads. Parser behaviour, not DED-specific; other cards not
   audited. Not fixed — the DED 10/10 record was logged with it.
   **Corrected 2026-10-15:** it IS display-only for scoring.
   `pp-reranker-1.0` reads `pp_entries_raw`, but its 12 inputs do not include
   `pp_prime_power`, and Prime Power is not in the bridge's `BRIDGEABLE` set.
   It is one of two failure modes of the same lookup, and it occurs under the
   pdftotext path; see #8 for the mechanism and the all-card count.
7. **Note (2026-10-10): CT 2026-10-01 R1 and R5 were scored with NULL
   `race_type`.** Same `` TM` `` header artifact fixed in `e81de79` for DED
   10/10 R6. Re-parsing `ctx1001y.pdf` with the fix gives CLAIMING (5000 and
   15000) for both; before it, `class_score` and the class features were NULL
   for those two races in the logged pre-race run. The CT 10/1 record was not
   re-logged. Other cards loaded before the fix were not audited.
8. **Open (2026-10-15, read-only, not fixed): PP parse output depends on the
   shell.** `brisnet_pp_parser.extract_text` uses `pdftotext -layout` when it
   is on PATH, and otherwise falls back to pdfplumber. It is on PATH in Git
   Bash (`/mingw64/bin`) but not in Doug's PowerShell.
   * **The two paths disagree a lot.** Across the 9 logged PP cards, they
     disagree on Prime Power, career starts, days off, last beaten lengths,
     last speed or ML for **519 of 754 horses**.
   * **Staging is mixed.** `pp_entries_raw` matches pdftotext on CT 8/28,
     CT 8/29, ELP 8/22, ELP 8/23 and DED 10/10. It matches pdfplumber on
     CT 10/1, GP 9/4, GP 10/2 and DED 10/14.
   * **DED 10/14 bridged through pdfplumber.** Re-running R5 with pdfplumber
     forced reproduces the logged reasons exactly (+0.383, +0.163). Through
     pdftotext they differ.
   * **Why pdfplumber differs.** Its text holds every page twice: the full
     layout, then a crop of the left 52%. Horse blocks anchor on the
     `Own:` line, and in the full layout that line is often garbled
     (vertical silks text). So the block is often taken from the cropped
     copy, where the header is cut off (`… B.f.4 Pr`).

   **Prime Power ground truth** is the value on each horse's own header line
   (`… Prime Power: 117.7 (3rd) Life: …`), checked against every logged card.

   | path | PDF has PP, parse blank | PDF has none, parse has one (bleed) | wrong value |
   |---|---|---|---|
   | pdftotext | 3 (ELP) | 29 | 2 |
   | pdfplumber | 13 | 0 | 0 |
   | as staged in the DB | 8 horses | 18 horses | 1 horse |

   **How the lookup fails.** Prime Power is found in two steps:
   * **The per-page map.** Its regex is
     `^\s*(\d{1,2})\s+[A-Z][A-Za-z].*?Prime Power:`. It needs a letter as the
     name's second character, so it skips "C C Short Drive", "E Z Shopping",
     "R Firebird", "D Orbie's Girl" and "I'm Chill". It also needs a single
     space, but pdftotext sometimes writes `Prime     Power:`; that is the ELP
     blanks and Added Touch.
   * **The block-scan fallback.** It searches from `own_idx-4` to the next
     `Own:` line. Under pdfplumber the block holds only the cropped header,
     so it finds nothing (**blank**). Under pdftotext the block reaches the
     next horse's header, so a horse with no figure takes the next horse's
     (**bleed**, #6).

   **The cases asked about:**
   * DED 10/14 R6 #8 C C Short Drive (PDF 117.7, 3rd) is the map regex plus
     the pdfplumber crop. The cause is related to Hellenic Spirit (#5) but not
     the same one: both depend on the text path, but Hellenic Spirit is the
     ML field and its Prime Power parses on both paths.
   * DED 10/14 R2 #10 Rocketeightyeight parsed correctly (111.3). It only
     looked like a bleed because pdftotext wrote `Prime  Power:` with two
     spaces.

   **Logged horses with a Prime Power in the PDF but blank in the DB:**
   8 horses (9 record-run rows):
   * ELP 8/22 R1 #13 Hyperlink
   * ELP 8/23 R2 #10 Problem Solved
   * ELP 8/23 R4 #8 Mo Biscuit
   * GP 9/4 R2 #2 E Z Shopping (both models)
   * GP 10/2 R2 #6 R Firebird, R4 #2 D Orbie's Girl, R4 #5 I'm Chill
   * DED 10/14 R6 #8 C C Short Drive

   The three GP 10/2 horses showed the right value on the logged page. Their
   DB rows were re-staged later by a pdfplumber run, so the logged page is
   right and the DB is blank. The other 5 were blank on the picks page.
   Display-only (see #6).

   **Not display-only: a phantom last race on first-time starters.**
   pdfplumber can attach the previous horse's oldest past-performance line to
   a horse with no starts. That gives it career starts, days off, beaten
   lengths and last speed it does not have. Of 96 true first-timers
   (`Life: 0`) on the 9 cards:
   * pdftotext gives 0 such cases. pdfplumber gives 4: CT 8/29 R3 #4,
     ELP 8/23 R9 #13, DED 10/10 R3 #7 and DED 10/14 R5 #4.
   * Only DED 10/14 R5 #4 Olympiad's Choice landed in a staged or logged run.
     It got 1 start, 102 days off and beaten 32 lengths, which is #3 Here
     Comes Hellcat's 04Jly26 LS line.
   * The other three cards were staged through pdftotext. Their bridge path
     at run time is inferred, not reproduced.

   This feeds the model, not just the display. `last_race_beaten_lengths` is
   bridged, and the reranker reads `pp_career_starts`, `pp_days_off` and
   `is_first_timer`. See #9.

   **Reader guard applied (2026-10-15).** The standard reader is now
   pdfplumber, whatever the shell. `extract_text` reads exactly one reader
   (`BENTER_PP_READER`, default `pdfplumber`; `BENTER_PDFTOTEXT` for an explicit
   pdftotext binary), and a missing or failing reader stops the run with
   `PP text reader error: ...`. There is no fallback. `load_pp_card.py` prints
   the reader and stamps it in `pp_entries_raw.pp_text_reader` (NULL on rows
   staged before this). The `card_picks` header shows the bridge and staged
   readers and warns when they differ.
   * Parse output is identical to the previous code on all 73 PP files under
     both readers.
   * P(ITM), base, rank and every other logged field are identical on
     CT 10/1, GP 9/4, GP 10/2 and DED 10/14 (backup DB), 273 rows, seed 6001.
9. **Open (2026-10-15, read-only, not fixed): "closeness to winner (last
   race)" on horses with no prior start.**
   * **The fill path for a first-time starter.** The DB value is NULL (no
     prior start). The bridge fills it only when the PP shows a run
     (`pp_career_starts > 0` or `pp_days_off > 0`), so it stays NULL. The
     preprocessor then median-imputes 1.25 lengths and sets
     `last_race_beaten_lengths__missing` (coefficient −0.079). Correctly
     parsed, a first-timer gets a *negative* push: Olympiad's Choice
     through pdftotext reads −0.22 on the value and −0.07 on the flag. Nothing
     in the fill path produces a large positive.
   * **The +0.38 on 10/14 R5 #4 is the phantom 32 lengths from #8.**
   * **The model's coefficient on `last_race_beaten_lengths` is positive.**
     It is +0.085 per SD, about +0.022 log-odds per length, with the other
     features held fixed. So the display label reads backwards: a "↑ closeness
     to winner" line means the horse was beaten by *more* lengths than the
     field average. R5 #1 Brilliant Deal's +0.16 is real data: the PP shows 2
     starts, beaten 22 lengths last out. He is not a first-timer; this is the
     sign of the coefficient, not a fill bug.
   * **Correction (same day, `PP_READER_AUDIT.md`):** the Brilliant Deal
     reading above is incomplete. His 22 is Brisnet *lengths behind the
     winner*, but the feature is trained on a different quantity; see #10.
     The +0.16 comes from that scale mismatch, not just from the sign.
   * **Affected logged predictions:** 1 (DED 10/14 R5 #4, P(ITM) 0.407
     reranked, 0.457 base; finished 2nd).
   * **First-timers overall look calibrated** (true `Life: 0` horses, scored
     record runs):

     | model | n | expected ITM | actual ITM |
     |---|---|---|---|
     | `dpv1.3.0-5track` | 12 | 3.6 | 3 |
     | `dpv1.2.0-4track` | 56 | 13.9 | 15 |
     | `dpv1.1.0` | 17 | 6.2 | 6 |
   **RESOLVED 2026-10-15 by #10.** The coefficient is positive because the
   training feature is the margin over the next finisher, and the bridge now
   fills that same definition. The reasons label now reads "margin over next
   finisher (last race)". That change is display-only: all 80 logged fields
   on DED 10/14 are identical. The phantom-last-race fill path for first
   timers went with the block fix (`87ee6fa`).
   * One quirk remains: the corpus stores 0.0 for a winner, not the winning
     margin. On this one feature a winner reads like a narrow 2nd;
     `last_race_won` carries the win separately. Nothing changed for it.
10. **Open (2026-10-15, read-only, not fixed): `last_race_beaten_lengths`
    means two different things.**
    * **In the corpus (training and DB features):** the chart parser stores the
      Fin-call superscript as `entries.beaten_lengths`. On an Equibase chart
      that is the horse's **margin over the next finisher**, and 0.0 for a
      winner. Training values: median 1.25, 90th percentile 6.5, 99th 21.25.
    * **In the PP bridge:** `pp_beaten_len_last` is Brisnet's **lengths behind
      the winner**.
    * **Example.** Finny, CT 08Aug26, finished 5th. The corpus has 1.0; the PP
      line has 3¼. On 18Jly26 he was 2nd: the corpus has 2.5 (margin over
      3rd), the PP has 1.
    * **Who it affects.** The bridge fills only NULL cells, so this hits horses
      with no corpus last race: shippers and new tracks. It puts large values
      in the tail of a feature with a positive coefficient (+0.022 log-odds
      per length). DED 10/14 R5 #1 Brilliant Deal (22) and #4 Olympiad's
      Choice (phantom 32) are examples.
    * **Scope.** It also means the corpus feature is not "beaten lengths" as
      its label and config description say.
    * **Fixing it is a choice for Doug,** because it changes P(ITM): map the
      bridge value to the corpus definition, stop bridging the feature, or
      recompute the corpus feature as lengths behind the winner and retrain.
    * The reader audit is in `PP_READER_AUDIT.md`; follow-up #8's reader
      question is answered there.

    **Options measured (2026-10-15, scratch only, nothing applied).**
    * **Can a PP line give the training value? Partly.**
      * The line has the finish position.
      * The Top Finishers column gives the 1st→2nd, 2nd→3rd and 3rd→4th
        margins.
      * So the corpus value is exact for a winner (0.0) and for 2nd and 3rd.
        For 4th or worse it needs the next finisher's line, which this
        horse's block does not have.
      * Checked against the corpus on 4 cards: finish position right on 114
        of 117. Margin over the next finisher right on 49 of 54 at 1st–3rd
        (3 wrong, 2 blank), once Brisnet's neck (0.3) is mapped to the
        corpus's 0.25.
      * The current bridged value matched the corpus on 0 of 88 non-winners.
    * **The three options**, each run on the 9 logged PP cards with today's
      parser (all three fixes), the standard reader, re-staged rows and
      seed 6001. DED 10/14 used the pre-results backup DB. Options:
      * (a) current behaviour (lengths behind the winner);
      * (b) don't bridge the feature, so it stays missing for horses with no
        corpus last race;
      * (c) the training value where the PP gives it exactly (1st–3rd),
        missing otherwise. 35–50% of bridged cells are kept per card.

      | | (b) vs (a) | (c) vs (a) |
      |---|---|---|
      | P(ITM) moved > 1pp | 266 | 262 |
      | top-pick changes (9 cards, 78 races) | 1 (ELP 8/22) | 1 (the same race) |
      | largest move | DED 10/14 R5 #3 Here Comes Hellcat 40.7 → 24.7 | same horse, → 24.3 |

      * Other big moves under both: CT 10/1 R5 #1 Moonlight Mistress 44.9 →
        30.3, ELP 8/22 R9 #12 Secret Meet 24.9 → 10.8, GP 10/2 R3 #5 Higher
        Self 36.0 → 22.2. One horse moves the other way: DED 10/14 R5 #4
        Olympiad's Choice 36.9 → 46.2 (b) / 45.6 (c). Under (a) the other
        first-timers' large beaten-lengths values outrank her.
    * **Outcomes (7 cards with results loaded; CT 10/1 and GP 10/2 have
      none):**
      * Top-pick ITM is 42 of 63 under all three.
      * Log loss over 526 starters: (a) 0.5857, (b) 0.5831, (c) 0.5829.
      * On the 280 starters the options actually move: summed P(ITM) is 106
        under each, against 109 ITM. Log loss (a) 0.572, (b) 0.567,
        (c) 0.567.
      * The direction favours (b)/(c), but the sample is far too small to
        call.
    * **Reading.** (b) and (c) are nearly the same in practice. Most bridged
      last races are 4th or worse, so (c) falls back to missing for them.
      (c) is more code (a Top Finishers reader in the parser) for little
      measured difference. A fourth option is to rebuild the corpus feature
      as lengths behind the winner and retrain, which is a model change and
      was not measured.

    **APPLIED 2026-10-15: option (c)** (Doug's decision). The parser now
    returns `pp_last_fin_pos` and `pp_margin_next_last`. These are bridge-only
    fields, not staged. The bridge fills `last_race_beaten_lengths` with the
    margin over the next finisher for a 1st–3rd finish and leaves it missing
    otherwise. `pp_beaten_len_last` (lengths behind the winner) is still
    parsed and staged, but no longer bridged.
    * Corpus check on 4 cards: margin exact on 52 of 57 top-three finishes
      (2 wrong, both corpus noses; 3 blank).
    * DED 10/14 against the three-parser-fix baseline (backup DB, seed 6001):
      * 58 of 80 P(ITM) values move, 29 by more than 1pp, and no top pick
        changes.
      * R5 #3 Here Comes Hellcat 40.7 → 24.3; R5 #4 Olympiad's Choice
        36.9 → 45.6; R5 #7 Uthinkshecanrun 66.6 → 73.0; R4 #7 Fiji's Deal
        37.2 → 31.3.

11. **APPLIED 2026-10-15 (Doug's decision; see the end of this item):
    today's weight and `equipment_change_flag`.** The header-box fix (`c1143dd`) can also read
    today's weight, and a full-width race-line read gives last race's weight.
    Both were built and checked against charts:
    * today's weight right on 184 of 205 starters; the rest are PP vs chart
      differences such as apprentice allowances and late rider changes;
    * last race's weight right on 72 of 77, 0 wrong, 5 blank.

    It was **left out of the commit**. Filling weight change turns on
    `pp_equipment_change`'s rule, "any blinkers/Lasix change OR a weight swing
    of 2 lb or more". The bridge copies that into `equipment_change_flag`.
    The corpus defines that flag as "the equipment string changed", with no
    weight term (`new_features/equipment_features.py`).
    * The rule fired on about a third of horses in the catalogue (1,838 of
      4,974 when tried).
    * It is worth −0.067 log-odds on each horse it flips.
    * It is already live for every card bridged through pdftotext (CT 8/28,
      CT 8/29, ELP 8/22, ELP 8/23, DED 10/10, and the GP 10/2 record run).

    Choice for Doug: keep the rule; bridge `equipment_change_flag` from the
    blinkers/Lasix flags only (matching the corpus) and bridge
    `weight_change_from_last_race` separately; or leave weight unread. The
    weight read is not in the repo. It is a regex on the box row that holds
    the Dis record (`L 122 2025 ...`), plus the most recent race line matched
    whole in the full-layout text, with whitespace ignored, for the jockey's
    weight superscript. It is about 60 lines to re-add.

    **Applied.**
    * **How training derives the flag**
      (`new_features/equipment_features.py`, `feature_builder_dpv1.PREV_COLS`):
      * `equipment_change_flag = (entries.equipment != previous corpus
        entry's equipment)`. `equipment` is the chart's combined M/Eqp
        string, e.g. `Lb`, `Lbf`, `Lf`, `b`.
      * It is NULL when the horse has no prior corpus entry with an
        equipment string.
      * There is no weight term.
    * **Can a PP give it? No, not reliably.**
      * For today, a PP shows Lasix (`L` before the weight) and a
        `Blnkr On`/`Blnkr Off` marker, but no front bandages (`f`) or the
        rarer letters.
      * Since 2022, 14,637 of 32,242 corpus equipment changes (45%) are in
        letters a PP cannot see for today.
      * So the bridge no longer fills `equipment_change_flag`. A horse with no
        corpus prior keeps it missing.
    * **Parser.** `pp_equipment_change` is now the blinkers/Lasix markers
      only; the 2-lb weight-swing rule is gone. Today's weight is its own
      field, `pp_today_weight`: bridge-only, not staged.
    * **Bridge.** It fills `weight_lbs` (a model input that is NULL on every
      pre-race card) from `pp_today_weight`, and fills
      `weight_change_from_last_race` from today's weight minus last race's.
    * **Chart check on 4 cards.** Today's weight is filled on 302 of 302 and
      matches the chart on 243 of 264; the rest are PP-vs-chart differences.
      Last race's weight is right on 109 of 119, with 0 wrong and 10 blank.
    * **DED 10/14** (backup DB, seed 6001) vs the #10/#9 state: all 80
      P(ITM) values move, 10 by more than 1pp, none by more than 3pp, and no
      top pick changes. The largest moves are ±1.8.

12. **APPLIED 2026-10-15, option (b) (Doug's decision; details at the end
    of this item): equipment flags on pre-race cards.**
    * **The cause.** A pre-race card loads with `entries.equipment`,
      `has_lasix` and `has_blinkers` NULL. The feature builder treats NULL
      today as "no equipment" and compares it with the horse's previous
      corpus race.
    * **The result.** On DED 10/14 (backup DB), every horse with a corpus
      prior has:
      * `equipment_change_flag = 1` (64 of 64);
      * `lasix_off = 1` (64 of 64; about 1.3% of historical rows);
      * `blinkers_change_flag = 1` where it wore blinkers last time (39).

      These are real DB values, so the bridge never touches them.
    * **The size.** Against 0, the three flags shift a horse's logit by
      −0.09 to +0.18. The within-race spread averages 0.24 and reaches 0.27,
      mostly from `blinkers_change_flag`.
    * **Scope.** It applies to every live card since the flags were added,
      not just bridged horses.
    * **Fix options for Doug** (a loader or feature-builder change, no model
      change):
      * (a) on resultless entries, set the three flags NULL instead of
        comparing with nothing;
      * (b) have `load_pp_card` write today's `has_lasix` from the PP's
        `L`, and today's `has_blinkers` from last race's `b` plus the
        On/Off marker. That gives `lasix_off`, `blinkers_change_flag` and the
        first-time flags exactly, but still not `equipment_change_flag`, for
        the reason in #11.

    **Measured 2026-10-15 (scratch only, nothing applied).**
    * **(b)'s inputs are reliable.** Read from the PP for today on 4 charted
      cards (DED 10/14, DED 10/10, CT 8/29, GP 9/4):
      * Lasix: the `L` before today's weight matched the chart on 260 of 261
        starters.
      * Blinkers: last race's `b`, flipped by `Blnkr On/Off`, matched on 222
        of 223. The other 38 had no last race to read blinkers from, mostly
        first-timers.
    * **Effect on DED 10/15**, re-scored from the run-time DB snapshot at
      seed 6001 against the logged run:

      | | (a) flags NULL | (b) flags from PP Lasix/blinkers, equipment flag NULL |
      |---|---|---|
      | P(ITM) moved > 1pp | 76 of 88 | 75 of 88 |
      | moved > 3pp | 16 | 17 |
      | top-pick changes | R2 #9→#2, R4 #3→#6, R6 #6→#1, R7 #5→#6 | the same four |

    * (a) and (b) differ by more than 1pp on only 2 horses tonight, because
      the PP shows almost no real Lasix or blinkers changes on this card.
      They would part on a card with real changes; only (b) can see those.
    * The logged 10/15 run is the record and is not re-logged.

    **Applied (b).**
    * **Parser.** It reads today's Lasix (the `L` before the weight) and
      blinkers (last race's `b`, flipped by `Blnkr On/Off`) into bridge-only
      fields.
    * **Loader.** `load_pp_card` writes them to `entries.has_lasix` and
      `entries.has_blinkers`, NULL where unreadable. `entries.equipment`
      stays NULL.
    * **Feature builder** (`new_features/equipment_features.py`), only for
      races with no result:
      * `equipment_change_flag` is NULL;
      * the Lasix flags are NULL where today's Lasix is unknown;
      * the blinkers flags are NULL where today's blinkers are unknown;
      * otherwise the flags are computed exactly as for training rows.
    * **Verification.**
      * Features were built with the old code and the new code on one copy
        of the live DB. All 316,561 rows for entries in races with results
        are identical in every one of the 130 columns, checked both ways.
        Only the 222 pre-race rows change.
      * The model and reranker files have the same sha256 as before.
    * **DED 10/15** (scratch copy, re-loaded and rebuilt, seed 6001) against
      the logged run:
      * 75 of 88 P(ITM) values move by more than 1pp, 17 by more than 3pp.
      * The top pick changes in R2 (#9 → #2), R4 (#3 → #6), R6 (#6 → #1)
        and R7 (#5 → #6).
      * Largest moves: R8 #6 Voodoo Lady 41.7 → 36.3; R7 #6 Ninth Ward
        Bobby O 40.8 → 45.7; R7 #1 I Gotthe Hint 36.3 → 41.2.
      * Real equipment changes left on the card: 2 Lasix off, 2 first-time
        Lasix, 7 blinkers changes (5 first-time on).
    * **Two unscored cards.** CT 10/1 and GP 10/2 were loaded before this
      change, and their results are not loaded. Their pre-race rows now
      build with the equipment flags NULL. They are not re-loaded.

13. **Open (2026-10-16, measured on scratch copies, nothing applied): the
    chart parser drops one co-winner of a dead heat for win.** Found on DED
    10/15 R7: #5 Slewssongofthenile and #9 Misdeal dead-heated for win, and
    Misdeal is in the DB with `finish_pos` NULL.
    * **Mechanism.** See `scripts/equibase_pdf_parser.py` around line 1185.
      * The WPS pass takes `forced_winner_pgm` as the *first* horse with a
        win payout.
      * The second pass then clears every other `finish_pos = 1` and logs
        `contradictory_winner_cleared`.
      * In a dead heat for win both co-winners have a win payout, so the one
        listed second is cleared.
    * **Ground truth.** The chart's `Dead Heats:` and `Disqualification(s):`
      lines were scanned with pdftotext in every result PDF in the DB. That
      is 4,798 race days and 41,343 of 41,494 races with results; the 151
      races whose header the scan did not match are not covered.
    * **Every cleared entry, classified.** There are 359 cleared entries in
      357 races, on 344 charts. (The 171 counted on 10/15 was `ct_cache`
      only.)

      | cause | entries |
      |---|---|
      | dead heat for win: the second co-winner is cleared | 72 |
      | horse disqualified from 1st (on-track DQ) | 245 |
      | last-place horse in a 10+ field with one entry row missing, so `field_size` is one short and a bare `11`/`12`/`13` Fin token reads as "1st by X" | 41 (first-pass count; 34 confirmed, see #14 D) |
      | small field with no win payout in the WPS table | 1 |

    * **Dead heats, by position.** Only dead heats for win are affected.

      | position | races | DB state |
      |---|---|---|
      | win | 73 | 72 co-winners NULL; 1 (GP 2019-02-18 R11 #4) stored as **11** (Fin `111/4` read as "11th by 1/4") |
      | 2nd | 106 | all correct, both at 2 |
      | 3rd | 119 | all correct, both at 3 |
      | 4th or lower | 255 | all correct, shared position |

      The 2nd/3rd case is safe because the forced-position pass only *sets*
      positions 2 and 3. Nothing clears a duplicate.
    * **Proposed fix (not applied).**
      1. **Parser.** Read the `Dead Heats:` block into `{pgm: position}`. A
         1st-place dead-heat horse is set to 1 with `beaten_lengths = 0.0`,
         and the second pass does not clear it. Everything else keeps the
         current rule. The chart block is exact (it was present in all 73
         cases), so no payout-based guess is needed.
      2. **Feature builder: required with the parser fix.**
         * `_track_speed_bias` (`new_features/aggregate_features.py:294`)
           keys "the winner's row" on `race_id`. With two winners, every
           entry in a dead-heat race comes out 4×: the build gave 318,499
           rows, not 316,771.
         * It needs one row per race, either the first co-winner or the
           mean of the co-winners' figures.
         * A uniqueness assertion on `entry_id` before `write_table` would
           catch this class of problem.
         * `scripts/feature_builder.py:873` has the same pattern. It is the
           frozen v1 reference and should not be touched.
      3. **DB.** Either update the 73 entries in place, or purge and reload
         those ~73 race days with the fixed parser. A reload also re-parses
         the rest of each chart with today's parser, so diff it before
         accepting.
    * **What would change.** Measured on two scratch copies of the live DB
      (one untouched, one with the 73 entries set to 1st), both rebuilt with
      speed figures and features, with the bias builder deduplicated:
      * **73 entries:** 72 go NULL → 1 and one goes 11 → 1, all with
        `beaten_lengths` 0.0. 52 of them are in the 2022+ training window,
        where the ITM label goes **0 → 1** (`finish_pos <= 3` is False for
        NULL).
      * **69 of them gain a speed figure.** The 11 → 1 horse moves from
        81.60 to 81.85.
      * **60 of the 73 horses have later races in the DB:** 559 entries,
        506 of them in 2022+. **All 559 shift**, in `career_wins`,
        `career_win_pct_shrunk`, `career_itm_pct_shrunk`,
        `wins_at_track`, the surface and condition win rates,
        `last_3_avg_finish`, `avg_class_recent` and `class_drop_signed`.
      * **The wider ripple is through people and track bias:**
        * Jockey and trainer win rates change on 87,433 entries, but only
          6,994 of them by more than 0.01.
        * `days_since_{trainer,jockey}_last_win` changes on 706 entries.
        * `rail_bias_flag` and `outside_bias_flag` flip on 2,492 entries.
      * The live model is unchanged until a retrain picks up the corrected
        labels and features.
    * **Separate, larger issue found on the way (Doug's call; not part of
      this fix).** In DQ races the DB stores the order of crossing, not the
      official placings:
      * **On-track DQ from 1st (249 races).** The DQ'd horse is NULL, and
        the promoted horse keeps its crossing position, usually 2. 245 of
        these races have **no winner at all** in the DB. They are 245 of
        the 260 races that have results but no `finish_pos = 1`, which is
        what `model_health` counts.
      * **DQ from 2nd or lower (330).** All are stored at the crossing
        position.
      * **Post-race DQ from 1st for a positive test (177).** These are
        stored as 1st. WPS paid as run, so for racing performance this is
        arguably right.
    * Scratch scripts and DBs are in the 2026-10-16 session scratchpad
      (`dh_classify.py`, `scan_charts.py`, `join_scan.py`, `build_dedup.py`
      and `diff_features.py`).
    * **APPLIED 2026-10-16 (Doug's decision: dead heats for win only, DB
      updated in place, not reloaded).**
      * **Parser (`3db3aeb`).** The `Dead Heats:` block sets the shared
        position, and dead-heat horses are never cleared. Each one logs
        `dead_heat:pos=N:pgm=X`.
        * Regression: 679 chart days were re-parsed (all 529 with a dead
          heat at any position, plus 150 random days), 48,208 entries.
        * Exactly the 73 co-winners differ from the DB.
      * **Feature builder (`115f22f`).** `_track_speed_bias` keeps one
        winner row per race (the first co-winner by `entry_id`), and
        `write_table` refuses duplicate `entry_id`s.
        * On scratch copies, a DB without dead heats builds bit-identical
          to the old code.
        * With them restored, the build is bit-identical to the simulated
          dedupe.
      * **DB.**
        * Backup: `scripts/racing_full.db.pre-dh13.bak`.
        * The 73 entries were set to the patched parser's exact values:
          `finish_pos` 1, `finish_status` 'finished', `beaten_lengths` 0.0
          and the token margin.
        * Checked row by row against the backup: in `entries` only those
          73 ids changed, and only in those four columns. Every other
          non-derived table is identical: `races`, `race_days`,
          `exotic_payouts`, `horses`, people, `parsed_files`, `pp_*`.
        * Speed figures and features were rebuilt:
          `computed_speed_figures_dpv1` and `entry_features_dpv1` have
          316,771 rows each, one per entry. This includes the DED 10/15
          result rows loaded that morning.
        * `dpv1.pkl`, `dpv1_pp_reranker.pkl` and
          `dpv1_classctx_reranker.pkl` have the same sha256 as before.
        * DED 10/15 R7 #9 Misdeal is now 1st, with speed figure 89.9, the
          same as his co-winner.
      * **Five of the 73 were dead heats where a co-winner was then
        disqualified:**
        * GP 2019-02-18 R11 #4 (DQ 1→2), plus four others: DQ 1→2 twice,
          1→6 and 1→7.
        * They were set to 1st, their crossing position. That is
          consistent with the crossing-order proposal in #14 below; their
          official placings would go in the proposed official column.
      * **Not re-scored:** the scoring log still has 75 rows for DED 10/15.
        Misdeal is absent, and the review already counted him as a
        dead-heat winner.

14. **Corpus cleanup before the next retrain. B, A and D APPLIED
    2026-10-16 (see "APPLIED" below); C is a proposal; the 75 missing
    starters were investigated.** It groups the #13 dead heats
    (already applied) with disqualifications and dropped chart rows. Doug's
    direction:
    * train on crossing order;
    * keep official placings separately for payout and ticket scoring;
    * give dropped-row horses their real position.

    Every number below was measured against the live DB after #13. Each
    change was applied to its own scratch copy, and speed figures and
    features were rebuilt.

    **A. DQ'd from 1st → crossing position 1st.**
    * **What changes in the DB:**
      * 245 entries go NULL → 1. These are the on-track DQs whose DQ'd
        winner the parser cleared.
      * Nothing else is needed for crossing order. DQs from 2nd or lower
        (330), post-race positive-test DQs (177) and the promoted horses
        are already stored at their crossing position, because the WPS
        pass only sets a position when the Fin token agrees.
    * **Labels:** ITM goes 0 → 1 for all 245, 191 of them in 2022+. Under
      official placings, 193 of the 245 were placed 2nd or 3rd anyway, so
      their current label is wrong under either rule.
    * **Features:** small, but they reach far.
      * `track_{dirt,turf}_bias_90d` move on about 173k entries. Those
        races gain a winner observation. The median move is 0.02 against a
        feature SD of 2.2; the largest is 0.77.
      * Jockey and trainer win rates move on 171k entries, 26k of them by
        more than 0.01.
      * `days_since_*_last_win` moves on 2,892 entries.
      * Rail and outside bias flags: 5,377 + 3,234 flips.

    **B. DQ'd horses are filed under a phantom horse: found during this
    measurement.**
    * The chart prints a DQ'd horse as `DQ-<Name>`, and the loader creates
      a horse record from that name. That gives 734 phantom `DQ-…`
      horses, and **all 756 DQ entries** point at them.
    * 716 of them match exactly one real horse by normalized name. 18 have
      no other record and would just be renamed. None is ambiguous.
    * **Effect today:**
      * The DQ race is missing from the real horse's career.
      * In the DQ race itself, the horse is built as a debut runner: 729
        of the 756 rows have `career_starts` 0.
    * **Re-link effect:**
      * 660 horses have 6,799 later entries (6,180 in 2022+). **All 6,799
        change**: career starts, win and ITM %, surface, condition and
        track records, `starts_at_track`, and the field-experience terms.
      * In the DQ rows themselves, `career_starts` 0 drops from 729 to 98.
        The median goes from 0 to 5.
      * Field-experience features (`field_avg_career_starts` and the
        rest) change on 43k other entries.
      * People win rates change on 33k entries (4k by more than 0.01).
      * No labels change.
    * Fix: the loader strips `DQ-` and records a DQ flag.

    **A + B together:** 266,812 entries change, 207,886 of them in 2022+.
    Almost all of it is the small track-bias and people-rate drift. The
    large per-row changes are the 245 labels, the 756 DQ rows and the
    6,799 later races.

    **C. Official placings column, for payout and ticket scoring only.**
    * Proposed: a new `official_finish_pos` column, populated from the
      `Disqualification(s):` lines (and dead heats). Training keeps
      `finish_pos`.
    * **On-track DQs:** 579 races, where WPS paid on the official
      placings. In those races 1,917 entries' official placing differs
      from crossing, and 469 differ in ITM status.
    * **Post-race positive-test DQs:** 169 races. These paid *as run*, so
      for betting the official column should equal crossing. **Decided
      (Doug, 2026-10-16): grade bets on the order the tote paid on.** The
      column is the betting-time placing: on-track DQs take the stewards'
      placing, post-race DQs stay as run. The later administrative ruling
      is not used.
    * **Source of the column, still a proposal:** the WPS table plus the
      `Disqualification(s):` / footnote placings, and dead heats from
      `Dead Heats:`. The tote's own record of who it paid is the WPS
      payouts, so the column can be checked race by race: every horse with
      a win payout must be official 1st, and so on. Since #14 B the parser
      also flags every `DQ-` horse (`disqualified:pgm=X`).
    * **Scheduled (Doug, 2026-10-16): build after the DED 10/16 card, not
      before.**
      * Payout and ticket grading leave out non-betting interests
        (`entries.non_betting = 1`, e.g. GP 2025-03-30 R5 Samaritano). They
        keep their crossing position for training.
      * Once the column is in, remove the interim guard below from
        `score_predictions.fetch_results` and `model_health.race_metadata`.
    * **Interim, already in (`2d96ea3`):** until the column exists,
      `score_predictions` treats a horse that crossed 1st without the win
      payout as having no recorded result, and `model_health` treats the
      race as having no recorded winner. That is what both did before #14 A.
      The promoted horse still scores at its crossing position (usually
      2nd), as it always has; C fixes that.
    * **Logged cards affected:** two races. CT 8/29 R3's model #4, #7,
      crossed 4th and was placed 3rd, so it becomes an ITM hit. CT 7/25
      R7's top 4 doesn't change. `score_predictions.py` would read the
      new column; exotic payouts are already official.
    * **APPLIED 2026-10-19 (`c33c897` column, `0ff82e9` scoring).** Backup
      `scripts/racing_full.db.pre-official14C.bak` (sha256 = live at copy,
      integrity ok, equal table counts).
      * **Column.** `entries.official_finish_pos`, written by the parser and
        loader. `finish_pos` (crossing) is unchanged and stays the label.
      * **Rule.** The parser reads the `Disqualification(s):` block and
        decides **per DQ** which order the tote paid on: every subset of the
        race's DQs is applied and checked against the WPS table and the
        ordered exotics (exacta, trifecta, superfecta, HI-5); the subset the
        tote agrees with best wins. Per DQ, not per race, because one race
        can hold both kinds: CT 2022-02-03 R7 had an on-track DQ from 3rd
        and a later ruling against the winner. Ties (the DQ only moves horses
        outside every paid position): a footnote naming a positive test or a
        commission ruling means as run, otherwise the stewards' placing.
        Non-betting interests are NULL, and betting horses behind them move
        up one.
      * **Misread DQ'd winners.** In 7 races the DQ'd winner's Fin token was
        read as 11th/12th (`11/2` = 1st by 1 1/2 in a 10+ field). The DQ
        line's "from 1" is used for the official order. These are 7 of the
        13 winnerless races in #15; their `finish_pos` (the training label)
        is still wrong and is NOT fixed here.
      * **Decisions over 762 DQ races:** stewards' placing by tote 505 (incl.
        2 of 2 DQs applied in 4 races), as run by tote 217, 1 of 2 applied by
        tote 2, ties 38 (32 stewards' default, 1 partial default, 5 as run by
        footnote). 13 races still disagree with the tote by 2+
        records under the chosen order (2019-2024, none on a logged card);
        not hand-fixed. Note the tote check has a noise floor: crossing order
        also disagrees with the tote by 1-2 records in 862 of 41,782 races
        without a DQ (coupled entries, small-field WPS layouts).
      * **DB.** ALTER + backfill from a full-corpus re-parse: 4,830 chart
        days, 318,724 entries, **0 differences** in every existing field.
        Every pre-existing column of every table is identical to the backup.
        1,668 entries in 541 races differ from crossing; 416 differ in ITM
        status. Tote cross-check: 42 win-payout horses are not official 1st
        (37 coupled-entry races, 5 #14 E residuals), against 299 under
        crossing order. Races with results but no official 1st: 6 (the #14 E
        list); no crossing 1st: 13.
      * **Scoring.** `score_predictions` grades `actual_finish` / `hit_itm` /
        `hit_win` on the official column; a non-betting interest is not
        graded and not counted as a starter. `model_health` reads winners
        from it. The `2d96ea3` guard is removed from both.
      * **Re-score check (every logged card, 1,587 rows):** identical except
        CT 8/29 R3 and CT 7/25 R7, exactly as predicted above. CT 8/29 R3
        model #4 (pgm 7) is now an ITM hit; the DQ'd horses (8/29 pgm 5, 7/25
        pgm 2) are graded at their placing instead of dropped, so
        `n_starters` there goes 6 → 7. Top-pick ITM is unchanged in every
        window; top-pick WIN 34/133 → 35/136 ("no recorded winner" 3 → 0).
        The live `scored_predictions.jsonl` was re-scored with `--all`; that
        also adds DED 10/15 R7 #9 Misdeal (the #13 dead heat, never
        re-scored).
      * **Not switched (outside this piece):** `tracking/watch_people_tally.py`
        still grades on `finish_pos`.

    **D. Dropped chart rows (last-place horses).**
    * 34 entries: a starter's row was lost in the PDF text, so
      `field_size = len(entries)` is one short. The last horse's bare
      `11`/`12`/`13` Fin token then reads as "1st by X", and the WPS rule
      clears it.
    * Real positions: 11th (17), 12th (15), 13th (1) and 14th (1).
    * **41 vs 34.** The #13 cause table's 41 was a first-pass label for
      everything cleared that was neither a dead heat nor a DQ from 1st
      (42 entries with the small-field case). Checked against the
      Trainers: line, 34 sit in races with a missing starter. The other 7,
      plus the small-field case, are the 8 in E below; none of those races
      is missing a starter. After #13 the cleared entries were 287 =
      245 (A) + 34 (D) + 8 (E).
    * **Labels:** none change.
    * **Features:** 22 of these horses ran again, and 64 of their later
      entries change: `last_3_avg_finish`, `avg_class_recent`,
      `class_drop_signed`, `last_race_finish_pos` and `last_race_won`
      (NULL → 0).
    * **Parser fix:** take the field size from the chart's `Trainers:`
      line (every starter is listed) when it exceeds the parsed rows.
    * **Related, larger, not covered by this fix:** the dropped rows
      themselves. 75 starters in 70 races appear on the Trainers line but
      have no entry in the DB. See "75 missing starters" below.

    **E. Residual, 8 cleared entries.**
    * 5 races have no stored winner because the WPS row was attributed to
      the wrong horse. Examples: a 3-horse race with no show column; a race
      with a DQ from 2nd to 9th.
    * 3 positions come from a text artifact: a bare `12` or `11/2` that is
      really 2nd, 3rd or 4th. The missing slot shows it.
    * A crossing-order rule that keeps the Fin-token position (with the
      true field size) and stops clearing restores the 5 winners. The 3
      artifacts need the position-slot check or a manual fix.

    **Suggested order, one commit each:**
    1. B, the re-link: the biggest feature effect, and no label risk.
    2. A, the crossing-order parser rule, plus the 245 in-place updates.
    3. D, field size from the Trainers line, plus the 34 updates.
    4. C, the official column plus the scoring change.

    **APPLIED 2026-10-16: B, A, D (Doug's order). C is still a proposal.**
    * Backup: `scripts/racing_full.db.pre-cleanup14.bak` (after #13, before
      B). Per-step snapshots: `.pre-cleanup14A.bak`, `.pre-cleanup14D.bak`.
    * For each step the parser was patched first. Chart days were
      re-parsed: every DQ, dropped-row and residual day plus 150 random
      ones, 913 days and 62,600 entries. The DB was then set to the
      parser's exact values and compared row by row with the snapshot.
    * **B, `a29d414`.** The parser strips `DQ-`, sets
      `entry["disqualified"]` and logs `disqualified:pgm=X`.
      * **761 entries**, not 756: this morning's Disqualification-line scan
        missed GP 2026-04-16 R1, GP 2026-04-30 R8 and LAD 2026-06-29 R1,
        plus the 2 E residuals below.
      * 743 entries were re-linked to their real horse and those 716
        phantoms deleted. 18 phantoms with no other record were renamed.
      * 50 entries' `claimed_in_race` / `new_trainer_after` /
        `new_owner_after` were corrected. A claimed DQ'd horse never
        matched the claim list while its name carried the prefix.
      * One renamed phantom, MNR 2023-10-17 R4 Gizmo's Mission (post-race
        positive-test DQ), carried the promoted horse's pedigree (Circle
        Indy: same sire, dam and foaling date). It was cleared to NULL.
      * Check: `entries` changed only `horse_id` (743) and the claim
        columns (50). `horses` changed only the 734 phantoms. Every other
        non-derived table is identical.
    * **A, `4743d71`.** A `DQ-` horse that crossed 1st is no longer cleared
      by the WPS pass.
      * **247 entries** NULL → 1 (finish_status 'finished', beaten_lengths
        0.0, token margin). That is the 245 plus EVD 2026-06-25 R6 Julia's
        Warrior and MNR 2026-06-29 R3 Flight Control: both footnotes say
        "disqualified and placed second". They were 2 of the 8 in E.
      * Check: only those 247 rows, and only 4 columns.
    * **Scoring guard, `2d96ea3`.** See C. Re-scoring every logged card
      (1,232 rows) and `model_health` output are identical before and after
      A. Tested on EVD 6/25 R6 (DQ'd horse → no recorded result) and DED
      10/15 R7 (both dead-heat winners stay 1st).
    * **D, `15493dc`.** Positions are read against the Trainers: count when
      rows are missing (warning `field_size_from_trainers:N>M`).
      `races.field_size` is unchanged: it counts loaded entries, and the
      missing rows are the separate item below.
      * **34 entries in 33 races:** 11th (17), 12th (15), 13th (1),
        14th (1). Values match the measured plan.
      * Check: only those 34 rows.
    * **Loader, `d042ca9`.** The Winner: pedigree goes only to the horse the
      chart names. Before this, a dead-heat co-winner or a DQ'd horse at
      finish 1 would get the official winner's pedigree on later loads.
      Nothing in the DB was affected except Gizmo's Mission above. A
      full-corpus parse found 489 finish-1 horses that differ from the
      Winner: line: 421 DQ'd and 68 dead-heat co-winners, none else.
    * **Stored pedigrees of the 489, checked:**
      * **DQ'd horses (421):** none carries the winner's pedigree. 342 have
        a pedigree that differs from the named winner's and matches no other
        horse; 79 have none stored.
      * **Dead-heat co-winners (68):** 48 have their own pedigree and 12
        have none.
      * **8 carry the other co-winner's pedigree** (same sire, dam and
        foaling date). This dates from their original load: before #13
        the parser kept the co-winner the Winner: line does not name.
        * GP 2022-05-13 R7 Star Sign (has Speargun's)
        * GP 2024-05-31 R4 Souper Attentive (Zozan's)
        * CT 2021-05-28 R5 I'ma Total Diva (Jacks Sister Jill's)
        * CT 2024-03-20 R5 Margarita Sunset (Symptomatic's)
        * DED 2023-01-27 R5 Dallas Gold (Bode's Light's)
        * EVD 2023-07-20 R7 Luminous Flight (Hushed Court Room's)
        * LAD 2023-06-11 R6 Quickto Blame (Pesoin My Pocket's)
        * LAD 2023-09-02 R5 Halfpriced (Louisiana Cowgirl's)
      * **FIXED 2026-10-16 (Doug's call).** All 8 were cleared (color, sex,
        foaled date and place, sire, dam, breeder). They were refilled only
        from a race the horse won outright: sole finish-1, win payout, and
        named on that chart's Winner: line. Where there are several such
        wins, all must agree on everything except sex (filly → mare), and
        the earliest is used.
        * **Refilled (4):**
          * Souper Attentive (GP 2026-01-01 R4: Kitten's Joy – Giant Cats
            Eye)
          * I'ma Total Diva (CT 2021-07-03 R6, 2 wins agree: Fiber Sonde –
            Soul Queen)
          * Margarita Sunset (CT 2025-10-29 R1: Golden Years – Daiquiri)
          * Luminous Flight (FG 2023-03-09 R7, 3 wins agree: Requite – My
            Queen Olivia)
        * **Left NULL, no outright win (4):** Star Sign, Dallas Gold,
          Quickto Blame, Halfpriced.
        * **Check:** against `racing_full.db.pre-ped14.bak`, only those 8
          `horses` rows changed and no rows were added. Every other
          non-derived table is identical.
        * `pedigree_features.py` reads these, so they are picked up by the
          rebuild after the 75-starters load.
      * Scratch: `ped489.py`, `apply_ped.py`.
    * **After all steps:** 6 cleared entries remain (the E list below).
      Races with results but no `finish_pos = 1` went from 260 to 13.
    * **Full-corpus regression after all steps:** 4,800 chart days, 316,637
      entries, **0 differences** between the parser and the DB. The 134
      other rows are the two staged PP cards.
    * **Rebuild (once, after D):**
      * `computed_speed_figures_dpv1`: 316,771 rows, 247 changed (the A
        winners now have figures).
      * `entry_features_dpv1`: 316,771 rows × 129 columns. 266,927 changed,
        208,000 of them 2022+.
        * The changes are mostly `track_dirt_bias_90d` (140k) and
          jockey/trainer win rates.
        * Field-experience terms change on about 50k.
        * The A rows (247), the DQ rows themselves (511 of 761) and 30 of
          the D rows also change.
      * **Live/pre-race rows:** 134, on the staged CT 10/01 and GP 10/02
        cards. 95 changed, all small:
        * jockey/trainer win rates, max 0.009;
        * field-experience terms, max 0.89 against an SD of 5.6.
      * **Labels:** 247 ITM 0 → 1 and 247 WIN 0 → 1 (193 in 2022+).
        `finish_pos` changed on 281 entries.
      * `dpv1.pkl`, `dpv1_pp_reranker.pkl` and `dpv1_classctx_reranker.pkl`
        have the same sha256. The live model is unchanged until a retrain.
    * **E residual now 6:** GP 2022-08-27 R6, GP 2024-03-17 R6, GP 2024-08-04
      R3, GP 2025-11-01 R11, GP 2026-02-28 R13 and GP 2026-05-31 R3. Not
      touched.
    * **Not re-scored:** DED 10/15 (Misdeal's dead heat, 10 rows differ
      on a re-score).
    * Scratch: `regress14.py`, `apply_B.py`, `apply_A.py`, `apply_D.py`,
      `verify14.py`, `diff14.py` (2026-10-16 scratchpad, session
      26e98f80).

    **75 missing starters: investigated 2026-10-16, nothing loaded.**
    * Every one is a horse-table row the parser rejected: re-parsing the
      70 races gives exactly 75 `horse_row_unparsed` warnings, one per
      missing starter.
    * **34 recoverable exactly: long shots at 100-1 or more.** The Fin
      token and the odds are glued together, e.g. `12321/2111.80` = Fin
      `12321/2` (12th by 32 1/2) + odds `111.80`. The glued-odds fallback
      only handles odds under 100.
      * Every candidate split was tried (2- or 3-digit odds, margin
        fractions /2 or /4). Each of the 34 has exactly one valid split.
      * In all 34 the recovered position fills the race's single empty
        finishing slot.
    * **40 non-starters.** Bets were refunded and there is no finish.
      * 37 are labelled on the chart ("declared non-starter", "reared,
        non-starter", ...).
      * 3 were confirmed by Doug from the race notes: GP 2021-08-22 R5
        Raspberry Ballet (hit the gate), GP 2024-12-22 R6 Oxymore and
        GP 2025-01-24 R6 Some of It (stall doors did not open in unison).
    * **1 purse-only runner:** GP 2025-03-30 R5 Samaritano ran "for purse
      money only" (Doug, from the notes). He has a real finish (`6Neck`)
      but was not part of the wagering, so he has no odds.
    * **APPLIED 2026-10-16 (Doug: load the 34 and Samaritano; non-starters
      stay out, as scratches do).**
      * **Parser, glued odds.** Try 1-, 2- and 3-digit odds; keep splits
        whose prefix is a well-formed Fin token; use the split only if
        exactly one works.
      * **Parser, rows with no odds.** The row is read by the header's
        column count. It is kept only when the footnotes say `<NAME>
        RAN|RACED FOR PURSE MONEY ONLY` and do not call it a non-starter.
        It then gets `non_betting = 1` and warning `non_betting:pgm=X`.
        Every other row with no odds is left out
        (`no_odds_left_out:pgm=X`). Raspberry Ballet's footnote says
        "non-starter ... and ran for purse money", so she stays out.
      * **Schema.** `entries.non_betting INTEGER NOT NULL DEFAULT 0`, in
        `db_schema.sql` and by ALTER on the live DB. The loader writes it.
        `market_probability_normalized` is NaN for a NULL-odds row, and
        the race sum skips it.
      * **Test on the 70 races:** the 34 load with exactly the classified
        position and odds, Samaritano loads at 6th by a neck with NULL
        odds and `non_betting` 1, and all 40 non-starters stay out.
      * **Misread check (Doug's question): none.**
        * Full-corpus re-parse (4,800 days, 316,637 existing entries), now
          also comparing odds, favorite flag, pace calls, trip comment,
          post, start and weight. No existing row changes. The old
          fallback only ever failed outright; it never produced a wrong,
          smaller value.
        * Independently, the winner win payout vs 2 × (odds + 1) check
          (41,521 winners): 138 disagree, all of them dead heats (the pool
          is split). None involves odds of 100+.
        * The DB's odds top out at 276.7.
      * **DB.** Backup `racing_full.db.pre-starters14.bak`. 35 entries were
        inserted through `db_loader.ingest_entry`, as a fresh load would.
        This added 2 horses never seen before. `races.field_size` went up
        by 1 on those 35 races, since it counts loaded entries.
        * Check: `entries` +35, no existing row changed; `horses` +2;
          `races.field_size` on exactly the 35. Everything else identical.
        * Re-parse after the load: 0 diffs and 0 unloaded rows.
    * Scratch: `missing75.py`, `classify75.py`, `test75.py`, `apply_75.py`
      (2026-10-16 scratchpad).

    Rebuild once after all of them, then the next retrain picks them up.

15. **FOLLOW-UP (logged 2026-10-16, Doug: don't chase today): positions
    still missing after #14.**
    * **6 entries without a position** in races that have results:
      * GP 2022-08-27 R6 #1 Sea Trident
      * GP 2024-03-17 R6 #2 Launch
      * GP 2024-08-04 R3 #7 Bayernee
      * GP 2025-11-01 R11 #12 Layabout
      * GP 2026-02-28 R13 #3 Layabout
      * GP 2026-05-31 R3 #5 Giant Teddy

      These are #14 E: the WPS row was attributed to the wrong horse, or a
      text artifact in the Fin token.
    * **13 races with results but no `finish_pos = 1`** (track, date, race,
      entries, win payouts):

      | race | entries | win payouts |
      |---|---|---|
      | GP 2019-04-14 R11 | 12 | 1 |
      | GP 2019-05-12 R11 | 12 | 1 |
      | GP 2019-09-15 R1 | 12 | 1 |
      | EVD 2022-05-27 R5 | 11 | 1 |
      | GP 2022-08-27 R6 | 9 | 1 |
      | LAD 2022-09-24 R8 | 12 | 1 |
      | GP 2022-10-22 R8 | 12 | 1 |
      | DED 2023-11-09 R5 | 10 | 1 |
      | GP 2024-03-17 R6 | 3 | 0 |
      | LAD 2025-07-21 R7 | 12 | 1 |
      | GP 2025-08-02 R8 | 7 | 1 |
      | GP 2025-12-13 R11 | 10 | 1 |
      | GP 2026-05-31 R3 | 3 | 1 |

      Three of them hold E entries (GP 2022-08-27, 2024-03-17, 2026-05-31).
      **Update 2026-10-19 (#14 C):** 7 of the 13 are DQ'd winners whose Fin
      token was read as 11th/12th (GP 2019-04-14 R11, 2019-05-12 R11,
      2019-09-15 R1, 2022-10-22 R8; EVD 2022-05-27 R5; LAD 2022-09-24 R8,
      2025-07-21 R7). The official column is right for them; their
      `finish_pos` label is not fixed.
      **FIXED 2026-10-19 (Doug's call, before the purse-change retrain).**
      The parser now takes a DQ'd horse's crossing position from its
      Disqualification line when the Fin token starts with it (warning
      `dq_crossing_from_dq_line`). Backup `racing_full.db.pre-dqlabel15.bak`
      (sha256 = live, integrity ok, equal counts). Re-parse of all 705 DQ /
      non-betting days + 150 random (57,689 entries, 18 fields incl. the
      official column): exactly these 7 differ, in `finish_pos` (11/12 → 1),
      `beaten_lengths` (→ 0.0) and `winning_margin_text` (token margin). DB
      set to those values; checked against the backup: only those 7 rows and
      3 columns changed, no other table changed, no duplicate positions in
      the 7 races. Winnerless races with results: 13 → 6 (the #14 E list).
      Rebuild (`PYTHONHASHSEED=0`): 7 speed figures changed; features
      318,724 rows, 20,794 changed (14,564 in 2022+; mostly track turf/dirt
      bias and jockey/trainer rates), 0 rows without results changed.
      `dpv1.pkl` and both rerankers unchanged (sha256). Labels: 7 ITM/WIN
      0 → 1; only GP 2022-10-22 R8 is in the 5-track training window.
      Most are 10-12 horse fields with one win payout: worth checking
      whether the winner's Fin token was read as a bare position. Not
      investigated.
    Scratch scripts: `cleanup_sim.py`, `relink.py`, `diff_cleanup*.py`,
    `scan_starters.py` (2026-10-16 scratchpad).

16. **FOLLOW-UP (logged 2026-10-19, Doug: not now): pre-registered arm (b2),
    a tighter cap on purse drops.** Arm (b) (P1 = ln purse ratio clipped at
    ±ln 4) fixed most of the purse-change calibration error (bucket error
    1.107 → 0.874pp, stakes tail +14.4 → +4.3pp, fund log-loss z -6.54) but
    over-corrected big drops: ≤ -50% went from +1.55 to **-2.35pp (z -4.2)**,
    because the log stretches drops (ln 0.25 = -1.39 against a raw -0.75).
    Ranking effect nil (+0.06pp, p 0.70); DED -0.36pp n.s.
    * **Candidate (b2):** asymmetric cap, e.g. clip(ln ratio, -ln 2, +ln 4),
      so drops stop at -50% while rises keep the 4× ceiling. Alternatives to
      weigh when it is written: -ln 1.5 floor; or P1 plus a separate drop
      indicator.
    * **Procedure, as for (b):** commit the rule file and evaluator first;
      control = the then-live `dpv1.3.1-5track-clean` (arm (a)) on identical
      held-out rows and cleaned labels; Gate 0 determinism; Rules 1-2; report
      the purse-bucket table with the ≤ -50% bucket called out, fundamental
      log-loss, and calibration error.
    * **If promoted, it needs code:** `purse_logratio_clipped` (or the b2
      name) in `feature_builder_dpv1.py`, the config, and
      `pp_feature_bridge.py`, which bridges `purse_change_from_last` on live
      cards; otherwise `dpv1_runtime._ensure_columns` feeds NaN.
    * Artifacts to start from: `_purse15/` (`prep_purse15.py` makes the
      column, `train_arm.py --p1` pins it).

Related, already documented elsewhere and still open:

* ~~**Routine PP ingest**~~ **DONE** (`load_pp_card.py` stages at load time, and `parse_pp_files.py --incremental` sweeps the catalogue). Was a hard
  prerequisite for Gap #1 Option A and for the third component of Gap #6
  Option C. See `PHASE_6D_ROADMAP.md`.
* **607 charts for Delta Downs, Evangeline, Fair Grounds and Fairmount Park**
  sit unloaded on disk. Loading them would materially reduce Gap #1, since many
  CT/ELP shippers come from exactly those tracks — but it expands the corpus
  into tracks the model does not train on, so it wants a deliberate decision.
  `retrain_pipeline.py --all-tracks` would pull them in.

---

## Resolved traps (2026-09-02)

Three recurring hazards, each of which had cost real work, closed in one pass.

### RESOLVED: log-corruption on an already-scored card

**The trap.** `card_picks.py --save` appended to `predictions.jsonl` regardless
of whether the card's results were already loaded. Re-running picks on a scored
card predicts the *post-scratch* field, and logging that made it the newest run
— the one `latest_run_only` keeps — silently superseding the genuine pre-race
prediction the live record was built on. It bit three times, most recently when
a verification run on CT 2026-08-29 overwrote a scored 3/8 record.

**The fix.** `card_is_scored()` checks the DB before anything is written. If any
race on the card has a recorded finishing position and neither `--log-file` nor
the new `--force` is set, the run refuses with **exit code 3** and prints the
two ways forward. The check happens *before* the `.txt`/`.csv` are written, so a
refused run leaves nothing behind at all.

| invocation | behaviour |
|---|---|
| scored card, no flags | refuses, exit 3, nothing written |
| scored card, `--log-file <path>` | proceeds, writes to the scratch log |
| scored card, `--force` | proceeds, prints a warning that the audit trail is being superseded |
| unscored card | proceeds normally, no message |

Verified on CT 2026-08-29 (8 of 8 races scored) for the first three, and against
a DB copy with that card's finishing positions nulled for the fourth.
`predictions.jsonl` stayed at 956 lines throughout except where a test
deliberately exercised the writing paths, and the scored record still reads
3/8 = 37.5%.

### RESOLVED: Piece 4 candidate-path collision

**The trap.** `retrain_pipeline.py` named its candidate `dpv1_YYYYMMDD.pkl`, so
a second retrain on the same day silently overwrote the first. It bit on
2026-08-31 when a feature-set retrain would have destroyed the corpus-only
control being held deliberately as a comparison baseline; that run only
survived because the control was renamed by hand first. Separately,
`prune_models()` recognised only all-digit suffixes, so suffixed research
artifacts were invisible to it.

**The fix.** Candidates are now `dpv1_YYYYMMDD_HHMMSS.pkl` — collision-free by
construction. `is_pipeline_candidate()` recognises both shapes:

| artifact | classified |
|---|---|
| `dpv1_20260831.pkl` | candidate (old form, still honoured) |
| `dpv1_20260902_123252.pkl` | candidate (new form) |
| `dpv1_20260831_corpus_only.pkl` | **protected** |
| `dpv1_20260901_interact.pkl` | **protected** |
| `dpv1.pkl`, `dpv1_3track.pkl`, `dpv1_pp_reranker.pkl` | **protected** |

The suffixed research artifacts are deliberately excluded rather than
accidentally: they are controls kept for later comparison, and a pruner that
reaped them would quietly destroy the only baseline that makes a feature change
legible. Existing files were left exactly as they are — nothing was renamed.

Lexicographic sort on the stem is chronological for both shapes because the
timestamps are zero-padded and fixed-width, and a date-only artifact correctly
sorts before a same-day timestamped one.

Verified in a temp directory with 7 candidates and 5 protected files at
`keep=5`: the two oldest candidates were deleted, five survived, every
protected file remained. A dry run now reports
`dpv1_20260902_123252.pkl` as the candidate name.

### RESOLVED: parse_pp_files.py could not run incrementally

**The trap.** `parse_pp_files.py parse` was `DROP TABLE IF EXISTS` on both
`pp_entries_raw` and `pp_parsed_files`, so adding one newly acquired PP file
meant re-parsing the entire catalogue. That made routine ingest impractical and
was why the table sat untouched from 2026-08-21 to 2026-09-01. It also had no
per-card dedup, which is how GP 2026-05-09 accumulated 425 rows for an 85-horse
card from five Brisnet products.

**The fix.** A `--incremental` flag on `parse`. Default behaviour is untouched.

| mode | table | per card |
|---|---|---|
| default | dropped and rebuilt | every parsed product accumulates |
| `--incremental` | `CREATE TABLE IF NOT EXISTS`, rows kept | the card being parsed is replaced, others untouched |

**Card-grain replacement, not row-grain UPSERT.** The brief suggested
`INSERT ... ON CONFLICT` on `(track, race_date, race_num, program_num)`. That
needs a UNIQUE constraint the table does not have, and adding one is unsafe:
the parser has been observed emitting **two horses on the same program number**
in one race (`gpx0509a.pdf`), so a unique index would convert a mis-parse into
a hard insert failure. Row-grain upserting also strands rows when a re-parse
yields a different set of horses — a scratch dropped, a program number
corrected. Replacing the card reaches the same end state for that key while
handling the horses that disappear, and matches what
`load_pp_card.stage_pp_entries` already does, so the two writers agree.

`INCREMENTAL_DDL` is derived from `DDL` by string substitution rather than
copied, so the column list has exactly one definition and the two modes cannot
drift into different schemas.

**Verified on a copy of the live database.**

* `--incremental`: 4,266 rows before and after, 57 cards, CT 2026-08-29 still
  71 rows. **Zero duplicated natural keys, zero cards with more than one
  source.** The competing-source warning fired five times for GP 2026-05-09,
  naming each superseded file.
* default: reproduces the old state exactly — 4,606 rows, GP 2026-05-09 back at
  425, one card with multiple sources. Backward compatible.

This unblocks the PP acquisition automation follow-up: new files can now be
staged without a full rebuild.

---

## RESOLVED (2026-09-12): cross-model attribution in `latest_run_only`

### This is NOT the log-corruption trap

The two bugs both surface through `latest_run_only`, which is why they are easy
to file together. They are different failure modes:

| | log-corruption (closed 2026-09-02) | cross-model attribution (this entry) |
|---|---|---|
| when | a card is re-run **after** its results load | two models are run **before** results load |
| what is written | a post-scratch re-read, a *worse* opinion | two genuine pre-race opinions, both valid |
| what goes wrong | the re-read supersedes the pre-race prediction *of the same model* | one model's run supersedes a *different model's* run |
| where it lives | the write path (`card_picks.py --save`) | the aggregation path (`latest_run_only` and its callers) |
| fix | refuse to log (exit 3) | collapse re-runs within a model only |

**The Piece 1 guard cannot catch this one.** Both runs happen before any result
exists, so `card_is_scored()` correctly sees an unscored card and lets both
log. Nothing is wrong with the data written; the bug was in how it was counted.

### The trap

`latest_run_only` collapsed re-runs to the newest `generated_at` keyed on
`(track, race_date, race_num)`, **before** anything filtered by model. When
Doug runs `dpv1.pkl` and then `dpv1_3track.pkl` on the same card, the second
run is not a re-run: it is a different model's opinion. The old key treated
it as one and discarded the live model's run.

Every consumer inherited this:

* `model_health.py` credited the races to whichever model ran last.
* `retrain_pipeline.live_metrics` collapsed first and filtered by version second,
  so the live model's races silently fell out of its own record.
* `print_reranker_split` and `build_races` grouped by race alone.

**How it surfaced.** GP 2026-09-04 was run under `dpv1.2.0-4track` at 20:17:28
and `dpv1.1.0` at 20:18:07 on 2026-09-03. Once scored, all nine races were
credited to `dpv1.1.0`, and the live `2.0-4track` record stayed at 33/55 instead
of moving to 40/64.

CT 2026-08-29 had the same shape but hid the error in the other direction.
Its newest run was `2.0-4track`, so **`dpv1.1.0`'s CT 8/29 record vanished**
instead.

### The fix

* **`score_predictions.py`**
  * New `race_model_key(r)` returns `(track, race_date, race_num, model_version)`.
  * `latest_run_only` collapses on that key: newest run **per race per
    model**. It keys on `model_version`, never `model_pkl`, consistent with the
    existing rule for back-filled rows.
  * `print_summary` reports per-card rates per model.
* **`model_health.py`**
  * `build_races` and `print_reranker_split` group by `race_model_key`. The
    reranker split is reported separately per base model, because the reranker
    was trained on one base model's logit, and a card run under two bases is
    two experiments.
  * When a window holds races run under more than one model, the header says
    so and points at `--model`. Those races count once per model.
* **`retrain_pipeline.live_metrics`** needed no change. Collapse-then-filter is
  correct once the collapse is per model.

### Re-attribution (`score_predictions.py --all`, 2026-09-12)

The re-score wrote 933 rows before and after. **Row-level diff against the
pre-fix log, ignoring `scored_at`: zero rows added, zero removed.** The scored
data was always right; only aggregation changed.

| card | models run | version | before | after |
|---|---|---|---|---|
| CT 2026-07-25 | 1 | dpv1.2.0-4track | 6/9 | 6/9 |
| CT 2026-08-28 | 1 | dpv1.2.0-4track | 7/12 | 7/12 |
| CT 2026-08-29 | 2 | dpv1.2.0-4track | 3/8 | 3/8 |
| CT 2026-08-29 | 2 | dpv1.1.0 | **0/0 (hidden)** | **4/8** |
| ELP 2026-08-21 | 1 | dpv1.2.0-4track | 4/9 | 4/9 |
| ELP 2026-08-22 | 1 | dpv1.2.0-4track | 5/9 | 5/9 |
| ELP 2026-08-23 | 1 | dpv1.2.0-4track | 8/8 | 8/8 |
| GP 2026-09-04 | 2 | dpv1.2.0-4track | **0/0 (hidden)** | **7/9** |
| GP 2026-09-04 | 2 | dpv1.1.0 | 7/9 | 7/9 |

Every single-model card is unchanged. Each two-model card gains the record of
the model the old key had hidden, and the other model's figure is unchanged.

**Live baselines, top-pick ITM:**

| version | before | after |
|---|---|---|
| `dpv1.2.0-4track` | 33/55 = 60.0%, show ROI -9.6% | **40/64 = 62.5%, show ROI -7.3%** |
| `dpv1.1.0` | 7/9 = 77.8%, show ROI +6.7% | **11/17 = 64.7%, show ROI -2.9%** |

No other version appears in the scored log, and no row is missing a version.
`dpv1.1.0` is the version string recorded in the log rows for
`dpv1_3track.pkl`. It carries no `-3track` suffix, so filter on `dpv1.1.0`.

`model_health.py --model <version>` and `retrain_pipeline.live_metrics` both
reproduce the "after" column exactly.

Two CT 8/29 notes, so nobody re-investigates them:

* Of `2.0-4track`'s four runs that day, the newest (2026-08-31 08:17) predates
  the Piece 1 guard. All four score 3/8, so which one is kept does not move
  the baseline.
* `dpv1.1.0` ran twice: 11:29 scored 5/8, and 14:36 scored 4/8. The later run
  is kept, as the within-model rule intends.

### Forward verification

The test used real tools on scratch copies: `racing_full.db.pre-gp0904.bak`, a
scratch `--log-file`, and a scratch `--out-file`.

1. With GP 2026-09-04 still unscored (64 entries, 0 finishers),
   `card_picks.py --save` ran three times: `dpv1.pkl`, then `dpv1.pkl` again (a
   same-model re-run), then `dpv1_3track.pkl` last, the case that triggered the
   bug. All three logged; the Piece 1 guard correctly did not fire.
2. Only then was the result chart loaded (purge 64, load 59), followed by
   `score_predictions.py` into the scratch log.
3. Results on the same 177 scored rows:
   * **old** `latest_run_only`: kept only the `dpv1.1.0` run; `2.0-4track` had
     **zero** races.
   * **new**: kept `dpv1.1.0`'s run *and* `2.0-4track`'s **second** run. The
     same-model re-run still collapses, and each model scores 9 races
     independently.
   * `model_health.py` on the scratch log shows both models at n=9 under a
     MIXED header, with the reranker split reported per base model.
4. The sha256 of `dpv1.pkl`, `dpv1_3track.pkl` and `dpv1_pp_reranker.pkl` was
   identical before and after.

The scratch runs used `--iters 2000` rather than the default 10000. `p_itm` is
simulated, so `2.0-4track` probabilities moved by up to 2.8pp and one top pick
(R2) flipped on a 0.05pp margin. That is Monte Carlo noise, not attribution.
It also shows the live R2 reranker swap on this card sat inside simulation
noise.

### Live-side data issue (found 2026-11-30, NOTHING CHANGED): PP cards stored before parser fix 87ee6fa

Read-only check (Doug 2026-11-30; `candidate_1_4/live_pp_stale_*.py`,
`live_pp_best_speed_check.py`, outputs in `candidate_1_4/results/live_pp_stale/`).
Live DB hash the same before and after. The pre-fix cards are the 62 in
`pp_entries_raw` with no `pp_text_reader` (4,631 rows: CT 1,160, GP 1,368, EVD 899,
FP 744, ELP 206, DED 167 = 10/10 and 10/14, MNR 87; list in `cards.csv`).

* **Every one of the 4,631 stored rows differs from a re-read with the current
  parser on at least one field** (control: 5 post-fix DED cards, 409 rows, 0
  feature differences). Nearly all from the **text reader, not 87ee6fa**: the
  pre-fix parser on the old reader (pdftotext) reproduces 58 cards (4,353 rows)
  exactly; the other 4 (GP 9/04, CT 10/01, GP 10/02, DED 10/14) were read with
  pdfplumber, and the pre-fix parser with pdfplumber reproduces 3 of them exactly
  (GP 9/04 differs on 8 rows). Today's fields most affected: conditions text,
  negative angles, trainer/jockey angles, beaten-lengths slope, last distance
  and class. Days off differs on 2 rows, career starts on 8, races in 60 days
  on 1, best speed on 1,050. 3 horses are in the re-read and not stored (GP
  5/30 R9 Chapita, GP 6/20 R5 Loud Applause, GP 6/26 R3 Brick City).
* **Reranker (pp-reranker-1.0):** all 1,910 training rows (259 races) are on
  pre-fix cards, and all have at least one differing field. Of the reranker's
  own inputs only **`pp_best_speed`** differs: **455 rows, 206 races** (CT 236,
  GP 180, ELP 39). Career starts, days off, races in 60 days and running style
  are identical on all 1,910.
* **The re-read is not simply better: the CURRENT parser misreads best speed
  too.** `extract_speed_figures` takes the late-pace column, or glued post and
  start digits ("1 10" read as 110), as a speed figure. Against the lifetime
  best printed in the PP's own Life box (a best shown speed cannot exceed it):
  * pre-fix cards (4,294 rows with the printed figure): stored too high on 779,
    current parser too high on 1,055. Where they differ (1,039): stored equals
    the printed figure on 255, current on 400.
  * **post-fix live DED cards (1,917 rows): stored too high on 481 (25%)**,
    123 of them by 3 or less and 134 by more than 10. All 39 values of 105 or
    more are too high. 10 of 10 random cases checked by hand on the PP are
    misreads (e.g. One Sure Hit 11/21: stored 110, printed 68).
  * The reranker's `pp_best_speed` weight is +0.0127 logit a point, so a 42-point
    misread adds about +0.53 logit. Effect on logged cards not measured.
* **Proposed fix, to be applied with the rest of the live load at 1.4 go-live
  (or whenever Doug sets it, 1.4 having failed its pass mark), not now:**
  1. first fix `extract_speed_figures` (own PHASE_6E entry, off/on proof, hand
     check), because reloading with today's parser raises the misreads (779 to 1,055);
  2. then re-load the 62 pre-fix cards with that parser (card-level replace,
     backup first), and DED post-fix cards too if their stored best speed should
     be corrected;
  3. the reranker keeps its pickle; its training rows would then differ from the
     stored rows, so note that in any later retrain.

### Input change (SCRATCH candidate only, NOT live), 2026-11-30: PP speed reader

Doug 2026-11-30. Code in `candidate_speed_fix/`; the live parser, DB, model and
pipeline are unchanged (DB hash 42f05bcd0f57 before and after). Switch
`BENTER_PP_SPEED_FIX`, default **off** (= the live parser).

* **What it does.** Reads each race line's SPD figure from its own column (bold,
  by position) instead of taking the last 25-130 number after "E2/". The old rule
  took the late-pace column when SPD is below 25, and glued post and start digits
  ("1 10" as 110). Two rules added after the first version failed the proof on 7
  DED rows: a race run in yards (870y, 1000y) gives no figure (another scale, left
  out of Brisnet's lifetime best), and a minus figure is no figure. Surface rule
  unchanged. It needs the standard reader (pdfplumber).
* **Fields it changes:** best speed, best turf and AW speed, last speed, average of
  the last 3, improving flag, speed slope, recent-high ratio. Nothing else.
* **Proof** (`speed_fix_proof.py`, `results/proof.txt`), all 88 stored cards (62
  pre-fix, 26 post-fix DED), 6,701 rows:
  * switch off equals the live parser on all 88 cards; on, only those fields change;
  * **above the printed lifetime best (6,247 rows with a printed figure): 0** (stored
    1,254; live parser re-read 1,530). On the 4 rows whose box was not matched by
    name (Dixie, Mr. Mo, Bello, Iron) the figure, checked by hand, equals the printed one;
  * 8 or fewer lifetime starts: 2,112 of 2,112 equal the printed figure;
  * **rows whose best speed changes from stored: 2,282** (pre-fix 1,617 of 4,631,
    post-fix DED 665 of 2,070); last speed 1,043;
  * hand check 20 of 20 on the PP pages (`results/handcheck_rows.csv`), incl. One
    Sure Hit 11/21 (110 to 68).
* **Logged DED cards** (`rescore_logged.py`, `tally.py`, `results/tally.txt`): 28
  cards, 240 scored races, 1,983 starters. The 26 cards with snapshots reproduce
  the logged rows exactly; 10/10 and 10/14 (no snapshot) use the logged row plus the
  change in the linear best-speed term.
  * Best speed changes on 640 starters in 222 races. **The reranked #1 changes in 14
    of 240 races.** Reranked #1: logged 71 W / 159 ITM, corrected 67 W / 159 ITM (base
    #1 74 W / 157 ITM). P(ITM) log loss summed: base 1207.54, logged 1197.00,
    corrected 1196.70.
  * **Reranker review (27):** base #1 8 W / 13 ITM; reranked #1 as logged 6 W / 17
    ITM, with corrected speed 7 W / 17 ITM on the same 27. The set itself would be 28
    (24 in both, 3 out, 4 in): there base #1 9 W / 14 ITM, corrected reranked #1 6 W /
    17 ITM. The review count stays 27 as logged.
  * Information: last speed also feeds the bridge (`last_race_speed_figure`): 449
    bridged starters, 63 wrong. Corrected too, the base #1 changes in 1 of 223 races.
* **Retraining** (`refit_check.py`, `results/refit.txt`; in memory, no pickle
  written): 608 of the 1,910 training rows change (228 of 259 races; 259 stored
  values above printed, 0 corrected; mean change -1.06). Refit on corrected rows:
  best-speed weight 0.0122 to 0.0111, larger moves on the first-timer and
  missing-speed terms (with corrected speed, missing equals first-timer on all 1,910
  rows, so those two inputs become one). Race-grouped CV log loss corrected -
  stored: -0.00034 (-0.00174, +0.00096); top-1 ITM 184 vs 181 of 259. Stored -
  base: -0.00025 (-0.00429, +0.00377). The refit on today's stored rows does not
  reproduce the live pickle exactly (max coefficient difference 0.038; not traced).

### Live maintenance release 2026-12-01: PP speed reader fix (best and last speed) and reload of all 88 stored PP cards with the fixed reader. Model on HOLD, no reranker refit.

Approved by Doug. `dpv1.pkl` (33bfb329cd5b) and the reranker pickle
(cd4a5c791f74) are unchanged; HOLD_STATUS is unchanged. Scripts, proofs and
output: `_maint1201/`. Backup: `scripts/racing_full.db.pre-maint1201.bak`
(42f05bcd0f57) and `_maint1201/backup/` (manifest with sha256s).

* **Parser** (`brisnet_pp_parser.py`): speed figures are read by position from
  the SPD column. Switch `BENTER_PP_SPEED_FIX`, **default on**; `off` is the
  old text rule. Needs pdfplumber, no automatic fallback. Live code vs the
  proven scratch reader on 88 cards: off = old live parser, on = scratch, 0
  differences; 100,094 figures read, 698 blank, 0 missing, 0 conflicts. Both
  best speed and last speed change.
* **Reload** (`pp_entries_raw` only, one transaction): 88 cards, 6,701 to 6,704
  rows. DB sha256 42f05bcd0f57 to **57ab4f4f6ce1**, byte-identical to the scratch
  copy that passed first. Proofs on live, all PASS
  (`results/reload_proof_live.txt`): all 71 stored fields equal a fresh re-read
  (0 differing rows); best speed above the printed lifetime best 0 of 6,250, last
  speed 0; 8 or fewer starts equal the printed figure 2,114 of 2,114; other 24
  tables and the schema identical; all 1,965 corpus links kept, 2 new, no
  duplicates. Changed from stored: best speed 2,282 rows, last speed 1,043.
  (The 4 rows whose box is not matched by name were hand-checked 11/30.)
* **3 rows the old reader had dropped:** Chapita (GP 5/30 R9 #4, linked to entry
  115522), Loud Applause (GP 6/20 R5 #7, no chart race), Brick City (GP 6/26 R3
  #1, linked to 116164). Best speeds 75, 74, 82 equal the printed ones; program
  numbers match the PDF and, for the two linked rows, the chart.
* **Not changed:** `entry_pp_features` (1,965 rows, derived, not read by the live
  path) and `pp_parsed_files`. They still hold the old figures.
* **No reranker refit.** The reranker's weights were fitted on old-reader speeds.
* **11/28 card, dry run.** Built twice with runbook B: on a copy of
  `.ded1128-run.bak`, and on a copy of the reloaded live DB with the 11/28 day
  taken out. The two builds are identical on every field of the 66 rows. All
  steps rc 0, pdfplumber, frozen pars, 0 missing cells, name matching ON. With the
  switch off the logged rows reproduce exactly. Against the logged picks: P(ITM)
  moves 0.0092 on average, max 0.0373 (R7 #4 Easy Like Breezy 0.4454 to 0.4081);
  base P(ITM) moves on 15; 2 rank changes, both below 4th; no #1 changes in 9
  races; top-4 orders and the high-confidence set unchanged. The logged picks stay.
* **Side-by-side streak restarts at 0 from the next card** (a `reset` row in
  `tracking/incremental_side_by_side.csv`; it was 10 of 14).
* **Reranker review:** "clearly behind" set and approved (6D roadmap). Official
  count stays on the as-logged picks.
* **Refit mismatch (0.038), traced, information only:** `corpus_starts` rose on
  132 of the 1,910 training rows after later chart loads; with the September
  values the max coefficient difference falls to 0.012. The rest is the L-BFGS fit
  stopping early: the same rows in 10 other orders give 0.003 to 0.022. No data
  error.

**Incident during this release (no data lost).** The first run of `reload.py` on
the live DB was meant to be a dry run and wrote to it: 87 of 88 cards were
committed (42f05bcd0f57 to 103cf42b2d39) while it printed "rolled back". It was run
on live without being run on a scratch copy first, and its "one transaction" had
not been tested.
* *Cause:* `stage_pp_entries` calls `ensure_pp_raw_table`, whose `executescript`
  commits any open transaction, so each card committed the one before it.
* *Caught by* the sha256 after the run; work stopped and was reported.
* *Restore (Doug's decision):* the backup was copied over live, sha256 back to
  42f05bcd0f57, integrity ok (`results/restore.txt`).
* *Fix (script only, live loader untouched):* the table is ensured before an
  explicit `BEGIN IMMEDIATE`, the call inside is a no-op in that script, and the
  script stops if any COMMIT or ROLLBACK runs before the end.
* *Second finding on scratch:* the corrected dry run still changed 2 pages of the
  file. Both were unused free-list pages (content not journaled by SQLite, table
  contents identical). `pragma cache_spill=off` keeps everything off disk until
  COMMIT. After it, a dry run and a run stopped at card 44 both left the sha256
  unchanged; then the full scratch run passed every proof; then live (dry run
  hash unchanged, then commit).
* *Standing rule added to* `RUNBOOK_card_night.md`.

### Live bug logged 2026-12-01, NOT FIXED: `load_pp_card.stage_pp_entries` commits any open transaction

`stage_pp_entries` calls `ensure_pp_raw_table`, which uses
`sqlite3.Connection.executescript`; that commits any open transaction first.
`load_card` removes the old card, inserts the race day, races and entries, then
calls `stage_pp_entries` under the comment "Same transaction as the entries
insert: a card is either loaded and queryable, or neither". That is not true
today: the entries are committed before the PP rows are written. If staging then
fails, the DB holds a partial card: entries, with no PP rows or the previous
load's. A rerun of `load` replaces the card, so it is recoverable. No such
failure is known.

* **Proposed fix (later, on Doug's approval):** in `ensure_pp_raw_table`, replace
  `executescript` with one `conn.execute` per statement (these do not commit on
  Python 3.6+). Alternative: call `ensure_pp_raw_table` right after connecting,
  before the first write, and drop it from `stage_pp_entries`. The first is
  smaller and protects every caller.
* **Proposed test:** on a scratch copy, load a card with a fault raised inside
  `stage_pp_entries` after its DELETE. The DB must hold no trace of the card
  (race day, races, entries, PP rows as before), and on a replace load the
  previous card must be intact. Assert `conn.in_transaction` is still true after
  `ensure_pp_raw_table`. Then a normal load must give the same rows as today.
* **Until then:** after a failed `load`, restore the `-run.bak` rather than
  continuing.

### Live data issue logged 2026-12-01, NOT FIXED: MNR exotic payout rows are stored twice

Found by the exotics study. MNR chart PDFs list their payout block twice and the
loader keeps both, so `exotic_payouts` holds every MNR row twice (same race,
wager, numbers, payoff and pool, new id). Extra rows in the live DB: 2021 4,187;
2022 3,912; 2023 3,782; 2024 3,939; 2025 3,656; 2026 1,594 = **21,070**. No other
track has an exact duplicate row. `scratch_wide/wide.db` has the same duplicates.
Nothing was changed.

**Who reads `exotic_payouts`, and whether MNR is double-counted** (checked in the
code 2026-12-01):
* Card night is not affected. `card_picks.py` does not read payouts.
  `tracking/ticket_replay.py`, `tracking/bet_type_hits.py` and
  `tracking/paired_2026-11-01/run_card.py` read DED only.
* Already safe: `dpv1_metrics.load_payouts` (drops duplicates, with a comment
  saying MNR is doubled), `validate_phase6a.py` and `scripts_v2a/itm_metrics.py`
  (take the first row per race and wager), `exotics_study/extract.py` (drops
  duplicates), `exotics_study/don_p4.py` (DED, uses a set).
* **Affected:**
  * `payout_model.py` `_collect`/`fit`: every MNR row enters the fit twice. The
    MNR cells change only where some MNR days are not doubled. The all-track
    fallback and the field-size corrections give MNR double weight.
    `dpv1_payout_model.json` (fitted 2026-08-22, 99,021 rows) was built this way.
    `handicap_card.py` and `ticket_ev.py` use it; neither is part of card night.
  * Row counts: `run_validation.py`, `analyze_full_load.py`,
    `candidate_1_4/step3_checks.py` (per-race payout count) and the exotics data
    check (`exotics_study/check2.py`, where it was reported) count MNR rows twice.
  * Any new ad-hoc query that sums payoffs, or counts payout rows, over MNR.
* **Proposed fix (later, on Doug's approval, scratch first by the runbook
  rule):**
  1. Loader: in `db_loader.ingest_exotics`, skip a row identical to one already
     taken for that race (wager type, numbers, qualifier, payoff, pool,
     carryover). This is per race, so a real dead-heat row (different numbers)
     is kept.
  2. Data: one script that deletes the higher-id copy of each exact duplicate,
     dry run first (sha256 unchanged on a scratch copy), then expected count
     21,070, then live.
  3. Refit `payout_model` only if a tool that uses it comes back into use.
* **Proposed test:** load an MNR chart into a scratch copy and check that each
  payout row is stored once and the row count matches the payout lines on the
  PDF. A DED dead-heat chart must keep both rows. After the clean-up, a
  `GROUP BY` on all row fields must return no group with more than 1 row (every
  track and year), and MNR must lose exactly 21,070 rows with no other table
  changed (per-table fingerprint).
* **Until then:** drop duplicates on all row fields before any query that
  sums or counts MNR payouts.

### Status at close, 2026-12-02

* Live DB sha256 `57ab4f4f6ce1` (verified after the 12/01 release). Card builds
  can resume.
* Next DED card: runbook B+C as usual. It is the first card of the new
  side-by-side streak (1/14).
* HOLD_STATUS unchanged. The exotics study is closed (holdout 0 of 5 pass; see
  PHASE_6D_ROADMAP "Exotics study").
* Open for Doug, both proposed above and not fixed: the `stage_pp_entries`
  commit bug (until fixed: after a failed `load`, restore the `-run.bak`) and
  the MNR duplicate payout rows.

### Status at close, 2026-12-03

* Live DB, model, runbook and pipeline untouched this session (all queries
  read-only on `scratch_wide/wide.db`, plus a read-only look at `pp_entries_raw`).
* DED 12/02 and 12/03 cards were logged by Doug and committed in 22b855c (12/02 run
  09:27 and 09:45 by the snapshots, picks file 09:27 only; 12/03 run 10:00). Not
  checked by Claude and NOT scored: neither chart (DED120226USA.pdf,
  DED120326USA.pdf) is on disk yet. Next: score both with the step list once Doug
  saves the charts. Side-by-side streak position for these cards to be confirmed
  then.
* First-time starter study CLOSED (989d161, 8f860cb, 4a2f0fc, e1ec454): holdout
  declined before running; conclusions in PHASE_6D_ROADMAP "First-time starter
  study". No rule goes forward. HOLD_STATUS unchanged.
* Read-only answers given in chat, nothing stored: jockey wet-track records
  (Pompell, Ramos) and wet profiles for DED 12/03 R5-R8 (12/03 was sloppy).
* Open items unchanged from 2026-12-02: the `stage_pp_entries` commit bug and the
  MNR duplicate payout rows.

### DED 12/02 + 12/03 close-out, 2026-12-04

* Live model, runbook and card pipeline unchanged. Model on HOLD (HOLD_STATUS
  unchanged).
* **Side-by-side:** none ran for the 12/02 or 12/03 builds (no longer
  checkable). The 12/04 build (Doug, 10:17) was checked before any chart load:
  clean, **streak 1 of 14** (restarted at 0 by the 12/01 release). The 12/04
  picks stand; not rebuilt.
* **Charts loaded** with `load_chart.py` (backups `pre-ded1202res.bak`,
  `pre-ded1203res.bak`, both verified; `errors` 0): 12/02 8 races, 58 entries
  (10 scratches, 2 DNF); 12/03 8 races, 59 entries (8 scratches). 12/03 sloppy
  (sealed).
* **12/02 was built after post** (12/03 09:27, `ded1202y.pdf`). Confirmed from
  `ded1203-run.bak` (12/03 09:30): the day held 0 finishes, odds, payouts and
  times at build time. Scored for accuracy only. A second 12/02 run at 09:45
  used `--pp-file ded1203y.pdf` (the 12/03 file); no picks file, not a record.
  Both runs are in `predictions.jsonl` / `scored_predictions.jsonl` (append-only,
  untouched); `score_predictions.py` headlines the latest (09:45).
* **Tracking scripts (not pipeline) pinned for 12/02:** `watch_people_tally.py`
  and `missing_last_race_tally.py` use the 09:27 run; `ticket_replay.py` and
  `bet_type_hits.py` leave the model's 12/02 picks out (built after post); Don's
  12/02 picks count. Replay: 873 earlier rows unchanged, +45.
* **Data-track gap found:** FG 11/19 and 11/20 charts are not in the DB (3 DED
  starters' last races). Not loaded.
* **Bankroll OPEN −$0.05:** calculated $40.42, TwinSpires $40.37 (12/04 after
  the PP file). Not adjusted; Doug sends the history lines. 12/02 PP file
  never charged.
* Reviews: `tracking/DED_2026-12-02_review.md`, `tracking/DED_2026-12-03_review.md`.

### Excluded runs file + FG hand-download rows, 2026-12-04

* Live model, live DB, runbook and card pipeline unchanged. HOLD unchanged.
* **`tracking/excluded_runs.csv`** (date, track, run_time, reason, added), Doug's
  OK 12/04: logged runs that are never a card's record. First row: DED 12/02 run
  `2026-12-03T09:45:22`, "built with the 12/03 PP file by mistake; no picks
  file". Helper `tracking/excluded_runs.py`.
* The four tracking scripts drop the 12/02 special cases and skip any run in the
  file, then take the latest of what is left: `watch_people_tally.py`,
  `missing_last_race_tally.py`, `ticket_replay.py`, `bet_type_hits.py`. For
  12/02 the record is then 09:27, which was built after post. The replay and
  bet-type hits leave a card's model picks out when its record run was generated
  on a later date than the races (`built_after_post`; in the DED log only 12/02
  qualifies). Don's and Doug's picks still count.
* **Identity proof** (old vs new code, same DB): `watch_people_tally` (printout
  and CSV), `missing_last_race_tally` (printout and `--json`) and `ticket_replay`
  (CSV and printout) are byte-identical, and the replay CSV equals the committed
  one. Without the file the watch tally takes 09:45 for 12/02, so the file is
  what decides it. `bet_type_hits.py` proof NOT run yet: its baseline was
  stopped by the system for low memory; it compiles, and the rules line is now
  built from the data with the same wording.
* **`score_predictions.py` (pipeline) left alone:** its 12/02 headline uses
  the excluded 09:45 run. The record figures for 12/02 (09:27, accuracy only) are
  in `tracking/DED_2026-12-02_review.md`.
* **Hand-download list:** FG 2026-11-20 (last race of 12/02 R7 #4 My Hintof
  Platinum and 12/03 R1 #2 My Leo) and FG 2026-11-19 (last race of 12/02 R8 #9
  Highly Flammable) added as ranks 706-707 (set 29) with a top note in
  `hand_list.html`, and as open rows in `tracking/chart_archive/known_gaps.csv`
  so a list rebuild keeps them. FG is a live-DB track, while the inbox script
  loads into the scratch archive by default, so how they go live is Doug's call
  when the files are in.

### bet_type_hits proof; inbox routes by track (live-DB tracks live), 2026-12-04 evening

* Live model, runbook and nightly pipeline unchanged. **Nothing was loaded into
  the live DB**: `racing_full.db` sha256 `81c39c745b0d…` at the start and the end.
* **`bet_type_hits.py` identity proof (excluded_runs change, 8c0f287): PASS.**
  * First pair, default hashing: old and new differ on one line only, the
    no-data track list on line 301. The committed file has a third order. The
    counts are the same and only the order of tied tracks differs: line 356 builds
    the list from a `set` and sorts by count alone, so ties follow Python's
    per-process string hash. That was already the case before the change.
  * Rerun with `PYTHONHASHSEED=0` for both: output file and printout
    byte-identical. About 25 minutes per run.
* **New rule (Doug, 12/04), PLAN.md section 20 and roadmap updated:** "load
  everything live at 1.4 go-live" is retired (1.4 FAILED 11/30).
  * Hand-downloaded or archive charts for tracks already in the live DB load
    live with `load_chart.py` as normal maintenance (each one is an input change
    with a PHASE_6E entry).
  * Other tracks stay in scratch until a model trained to use them passes its
    own test.
* **`hand_downloads/process_inbox.py`:**
  * It routes each file by track: tracks with race days in the live DB go
    there through `load_chart.py` (unchanged; on the real live DB the call is
    exactly as before), and everything else goes to scratch.
  * The dry run prints the DB for every file. Duplicates are checked against
    that DB.
  * New flags: `--no-coverage`, and `--sandbox DIR` for proofs only.
  * `config.json`: `target_db` renamed `scratch_db`; the old key is still read.
  * Three pre-existing faults fixed. (1) A load message the console couldn't
    print crashed the run partway (stdout is now UTF-8). (2) On the scratch
    route a parse exception crashed the run; it is now reported for that file
    and the run goes on. (3) On the scratch route a new track was committed
    before the load, so a failed load left the track row behind. The insert
    now commits with the chart or is discarded with it.
* **Proof on scratch copies of the live DB** (`D:/Benter Model_v2
  Data/scratch_inbox_proof/`, log `proof_log.txt`):
  * P1, dry run (7 files): both DB hashes, the hand list and the inbox were
    unchanged. GP 2026-11-01 went live, TAM 2022-01-01 to scratch, the DED
    12/03 copy was caught as a duplicate, and a non-PDF and an unreadable CD
    chart stayed in the inbox.
  * P2, failed run (`--execute`): a GP chart with page 3 damaged (live route)
    and a TAM chart with page 3 damaged (scratch route, new track). Both NOT
    LOADED, the run finished, both hashes unchanged.
  * P3, good run: GP 11/01 loaded in the stand-in live DB only (11 races, 73
    entries, checked backup taken). TAM 2022-01-01 loaded in scratch only (10
    races, 75 entries, new track). The duplicate went to duplicates/.
    quick_check ok on both.
  * Real dry run with the new config: inbox empty, live hash unchanged.
* **Known, not changed:** a file that fails to load has already been moved into
  its archive folder, and its hand-list row says "on disk, not loaded" (as
  before). The six GP Nov 2026 charts on disk (held since 11/29) are now
  eligible for a live load, but none was loaded; that needs Doug's word.

### Live gap load prepared; bet_type_hits tie order, 2026-12-04 late (IN PROGRESS at close)

Doug 2026-12-04: (1) break ties in the bet_type_hits no-data track list by
name; (2) PREPARE the live gap load, LOAD only on Doug's go (planned Sunday
12/06, no DED card that night). Nothing was loaded into the live DB; live
sha256 81c39c745b0d... at close.

* **(1) Tie order.** `scripts_dpv1/tracking/bet_type_hits.py` line 356 now
  sorts by `(-count, track)`. The edit is in the working tree, **NOT
  COMMITTED**: proof runs with PYTHONHASHSEED=0 and 12345 were still running
  at close (outputs `tie0.md/.txt`, `tie1.md/.txt` in the session scratchpad
  `s1204/exr/bth/`, which a reboot may clear). Pass = vs `new0.md` only line
  301 differs, same tracks and counts, order within ties only; tie0 == tie1.
  If the scratchpad is gone, rerun both seeds (about 25 min each), compare,
  then commit.
  **RESULT: PASS** (late 12/04). tie0 == tie1 byte for byte (md and
  printout). Against `new0`, the only differing line is the no-data track
  list (line 301 in the committed layout): same tracks and counts, ties now
  in name order. (The new outputs went to fresh paths, so they have no
  hand-written Summary section; the script carries that over only from the
  file it overwrites. Compared with that section removed.) Committed.
  `DED_bet_type_hits.md` itself was not regenerated; its next rerun picks up
  the new order.
* **(2) Gap list: 28 charts**, exactly the registered 28 days (DED 2022 x7,
  EVD 2021 x3, CT Nov 2026 x8, GP Nov 2026 x6, MNR Nov 2026 x4). Load order
  and paths: `D:/Benter Model_v2 Data/scratch_gapload_1206/load_list.txt`
  (date order, repo copies). Also found: EVD 2023-08-10 (excluded, permanent
  image-only chart, known_gaps.csv); every chart has an identical copy in
  `scratch_wide/pdfs`; all 28 PDFs are already tracked in git. FG 2026-11-19
  and 11-20 not on disk yet (add if Doug downloads them before the go).
* **Scratch rehearsal** (`scratch_gapload_1206/`, copy of live, sha matched):
  * `load_chart.py --dry-run --require-backup` on all 28: all pass, no
    backup taken, hash unchanged (`dryrun_log.txt`).
  * Real load, one `load_chart.py --db <copy> --cache <scratch cache>
    --require-backup` per chart: 24 of 28 loaded, 0 refused, when this was
    written (`load_log.txt`).
  * **REHEARSAL RESULT (late 12/04): PASS.** All 28 loaded, 0 refused,
    `"errors": 0` on every chart, each with its own verified backup. +28 race
    days, +248 races, +1,856 entries (equal to the charts' totals);
    integrity_check ok. Parser notes: 4 disqualifications, 2 dead heats, and
    unparsed-row warnings in MNR 2026-11-11 R3 (2 furlongs): all 5 horses
    loaded with finish and odds; only the race's final time (22.26) is blank
    (1,657 races in the DB already have none). All Thoroughbred.
  * Test build on the copy: `speed_figures_dpv1.py compute` and
    `feature_builder_dpv1.py build` (329,141 rows = entries; 154.6 s), then
    `card_picks` DED 12/04 with `ded1204y.pdf` (no --save): header
    `dpv1.3.2-5track-stretch`, name matching ON, no PP-reader warning
    (`build_log.txt`, `card_1204.txt`).
  * Against the logged 12/04 picks (10:17): **#1 unchanged in all 9 races,
    top four unchanged in every race**; P(ITM) moves by 0.2-0.4 pts on
    average, largest R4 #1 Olympic Flame 30.1 -> 36.3 (cov 65). This mixes
    two effects: the 28 days and the 12/02 + 12/03 charts loaded after the
    10:17 build (the live features were 117 entries behind the live entries).
  * Live sha256 81c39c745b0d... unchanged throughout. The scratch folder holds
    the copy plus 28 per-chart backups; delete after the live load.
* **On Doug's go (live):** verified backup of the live DB; load the list with
  `load_chart.py` (default checked backup each); runbook A checks per chart;
  integrity_check; confirm the next card build works; one PHASE_6E
  input-change entry for the whole batch; the side-by-side streak restarts
  (it stands at 1 of 14 after 12/04). Delete the scratch folder and the
  per-chart backups after Doug confirms.

### Hand set 2: scratch route loaded, live route held for Sunday; --scratch-only; gap-load list now 37, 2026-12-05

Doug 2026-12-05: dry run set 2; load scratch-route files now; DON'T load
live-route files: hold them in inbox/hold_for_live/ and add them to the Sunday
live gap-load list; add `--scratch-only` if the script can't split the run,
proved on a scratch copy first. Nothing went into the live DB (sha256
81c39c745b0d... throughout).

* **Set 2 = 25 PDFs, all on the hand list (set 2), no extras, no real
  duplicates.**
  * Live route (7, HELD): EVD 2021-07-24, 08-21, 09-11, 09-17, 09-18;
    DED 2022-02-26, 03-03 -> `hand_downloads/inbox/hold_for_live/`, hand-list
    status "held for live load 2026-12-05".
  * Scratch route (17, LOADED into `scratch_archive_impact/archive.db`):
    LS 2022-07-21..24; EMD 2023-08-20, 08-27, 09-02, 09-09, 09-16; CLS
    2023-10-22, 10-28, 10-29; LS 2023-11-03; HAW 2024-09-22 (new track);
    TP 2024-12-14 (new track); KD 2025-09-07; HCN 2026-08-08. +17 days, +155
    races, +1,138 entries, +2 tracks (equal to the per-chart lines);
    quick_check ok. Copy taken first: `archive.db.pre-set2.bak` (ffadad97...).
  * **LS 2023-11-03 loaded 11 races with 0 entries:** a Quarter Horse card
    (9 QH, 2 Mixed); the chart parser finds no horse table in QH charts
    ("horse_table_header_not_found"). Same as the 426 zero-entry QH/Mixed days
    already in archive.db from the archive build. Its 4 DED starters stay
    uncovered.
  * **Not loaded, still in the inbox: FAN 2024-10-22.** The header reads
    "FanDuel Sportsbook and Horse Racing" (Fairmount Park's later name), which
    is not in tracks.csv or header_names.json; and the chart parser itself
    reads 0 races from it. Needs a header-name entry AND parser work; nothing
    done.
* **`process_inbox.py --scratch-only`** (new flag): scratch-route files load as
  before; live-route files are not loaded and not filed into the repo, they
  move to `inbox/hold_for_live/` (note + hand-list status). Without the flag
  the script is unchanged.
* **Proof** (`D:/Benter Model_v2 Data/scratch_inbox_proof2/`, log
  `proof_log.txt`; copies of live and archive.db):
  * P1 dry run `--scratch-only` (25 set-2 copies + a damaged LS chart): both
    hashes, the hand list and the inbox unchanged; no backup next to live.
  * P2 failed run `--execute --scratch-only` (damaged LS 2022-07-21, page 3
    stream overwritten; EVD 2021-07-24; FAN): LS NOT LOADED, both hashes
    unchanged, EVD moved to hold_for_live, FAN stayed.
  * P3 good run on all 25: 17 loaded to the scratch copy, 7 held, FAN stayed;
    stand-in live hash unchanged, no backup taken.
* **Operator error, corrected, nothing loaded:** the first real `--execute`
  ran while P3's `<repo>/_inbox_sandbox/` was still there, so all 17
  scratch-route files were taken as "already on disk" and moved to
  `inbox/duplicates/` (both hashes unchanged; the 7 holds were right). Folder
  deleted, files moved back, correction line in `_notes.txt`, rerun: as P3.
  Lesson: delete `_inbox_sandbox` straight after each sandbox run.
* **Coverage** (DED starters' previous races elsewhere; last race / last 3):
  * Scratch archive.db, before set 2: all 95.3% / 89.9% (8,300); 2023+ 96.8%
    / 93.2% (6,539). After: all 95.8% / 90.6%; 2023+ 97.2% / 93.5%.
  * Live DB now: all 78.7% / 69.6% (8,032); 2023+ 79.7% / 71.6% (6,563).
    After Sunday without set 2 (30 charts): all 78.9% / 69.9%; 2023+ 79.8% /
    71.7%. With set 2 (37): all 78.9% / 70.1%; 2023+ 79.8% / 71.8%.
  * The two DBs count a different set of starters (archive.db is a copy of
    11/29); compare within a DB only.
* **Sunday live gap-load list: 37 charts**, now tracked in
  `scripts_dpv1/tracking/live_gap_load_20261206.csv` (n, track, date, file
  now, load path, origin): the registered 28 + the 7 held set-2 charts + FG
  2026-11-19 and 11-20 (on disk since 12/05 06:36, untracked; committed with
  the load). The 7 held files must be moved from `hold_for_live/` to their
  load path (repo folder) before `load_chart.py`, which needs repo paths.
* **Rehearsal extended to 37** on `scratch_gapload_1206/live_copy.db` (which
  had the 28): the 9 added charts dry run (hash unchanged) then load: 0
  errors, +667 entries (= charts); dead heats only. Rebuild: speed (frozen
  pars, 1 timed cell not in them), features 329,808 rows (169 s), card_picks
  DED 12/04: correct model, name matching ON; vs the logged 12/04 picks **#1
  and top four unchanged in all 9 races**, mean |dP(ITM)| 0.40 pts, largest
  R4 Olympic Flame +6.4. Temporary repo copies (`_gapload_rehearsal/`)
  deleted.
* Scratch folders to delete after Sunday (Doug's OK): `scratch_gapload_1206`
  (~29 GB with per-chart backups), `scratch_inbox_proof2`,
  `scratch_inbox_proof`; `archive.db.pre-set2.bak`.

### Shadow DB built; shadow forward test registered and started (card 1 = 12/05); look back, 2026-12-05

Doug 2026-12-05: a SHADOW DB to see what full shipper history does to the live
model's picks. Information only. Live DB, model, runbook and nightly pipeline
unchanged; nothing written to the live DB (sha256 819f4cdb0c5a... = Doug's
12/05 card build, unchanged through the session).

* **Registration first:** roadmap "Shadow forward test", `9752d0e` (Doug's
  wording verbatim + fixed definitions), log-loss wording corrected before any
  result `d39f2bb` (the log holds the published pre-race P(ITM), not a
  post-scratch one).
* **Tools** (`scripts_dpv1/shadow/`, `e140d19`): `build_shadow.py`
  (copy / list / load), `shadow_card.py` (nightly, by hand, not pipeline),
  `look_back.py`, `shippers.py`.
* **Proofs on scratch copies** (`D:/Benter Model_v2 Data/shadow_proof/`):
  * build_shadow: `copy` verified (sha = live, integrity ok); full dry run of
    all 11,091 charts on a live copy: hash unchanged; failed runs (damaged
    chart, a day already holding a chart, a new-track non-chart FAN file):
    hash unchanged, no track row left behind; good run of 10 (6 new tracks,
    2 held files): counts equal to the charts.
  * shadow_card `card` on Doug's pre-12/05 backup (`ded1205-run.bak`, sha
    checked): loads the PP card, rebuilds, picks: **all 80 rows identical to
    the live 12/05 run** (P(ITM), P(win), base/final, rank, coverage, shipper
    flag, reranker delta). So the shadow pipeline = the live build on live data.
  * shadow_card `chart` on `pre-ded1203res.bak`: chart load ok; scoring
    refused the rebuilt run as built after post (the registered exclusion);
    with the proof-only switch (needs `--out-csv`), live 12/03 scored 35.155751
    over 59 starters, #1 0/8 win, 6/8 ITM = the official scored record exactly.
  * The first card proof wrote 160 name-match rows to the LIVE
    `logs/name_matches.jsonl` (load_pp_card had no shadow log setting). Found
    at once, removed (exactly the 13:44:32Z rows), and every shadow step now
    gets the shadow's own name-match log. A later run left every live log and
    tracking file unchanged (hash of all of them before/after).
* **Shadow build** (`D:/Benter Model_v2 Data/shadow/shadow.db`): copy of live
  at 07:33 (819f4cdb...), then 11,091 charts not in it (every long- and
  short-name chart under the repo + the 7 in hold_for_live; permanent gap EVD
  2023-08-10 left out), loaded oldest first with the live parser (parse cache
  from the 11/29 build reused, sha-checked; the parser is unchanged since
  10/22) and load_chart.py's checks, new tracks allowed.
  * **Loaded 11,015**, refused 62 (61 FanDuel-era FAN + FL 2023-08-15: parser
    reads 0 races), failed 14 (damaged PDFs, the 11/29 set). +98,180 races,
    +667,219 entries, +48,513 horses, +43 tracks (51 in all); 345 loaded
    charts are QH/mixed cards with no entries. Integrity ok. All 37 Sunday-list
    charts are in it.
  * Run time: load 1 h 49 min (6,534 s); speed 15 s; feature build 6.5 min
    (`feature_builder_targets.py --targets DED --lowmem`, peak 3.0 GB, 32,340
    DED rows). Disk: shadow folder 3.4 GB (DB 1.25 GB, parse cache 1.4 GB,
    look-back control copy 0.8 GB).
  * Speed figures: frozen pars, so the 664,696 entries at new tracks have no
    figure (as expected); the 8 tracks 280,005 of 329,888.
  * Coverage of DED starters' previous races (last race / last 3): live all
    78.7% / 69.6% (8,032), 2023+ 79.7% / 71.6% (6,563); shadow all 95.8% /
    90.7% (8,338), 2023+ 97.2% / 93.5% (6,563).
* **Forward test card 1 = DED 12/05**: shadow card built 09:30, before first
  post (4:40 PM CT). vs live: #1 differs in R3 (6 -> 8) and R4 (1 -> 3); top
  4 also reordered in R5, R7, R8 (R8 shipper #4 enters). Compare file
  `shadow/compare/DED_2026-12-05.txt`. Scored after the 12/05 chart with
  `shadow_card.py chart`.
* **Look back (NOT A TEST), 29 cards 10/10-12/03, 12/02 out**: control (plain
  live copy) vs shadow, both rebuilt the same way (results-loaded, starters
  only). #1 changes 51 of 248 (21%; 21 with a shipper involved), top-4 set
  changes 89 (36%). Mean P(ITM) move 2.9 pts (shippers 11.4, non-shippers
  2.2). Scored: #1 win 27.8% -> 29.8%, #1 ITM 68.5% -> 66.9%, winner in top 4
  78.6% -> 74.6%, ITM log loss all 0.5904 -> 0.5873, shippers (158) 0.6227 ->
  0.5848, non-shippers (1,884) 0.5877 -> 0.5875. Full table
  `tracking/shadow_look_back_2026-12-05.md`.
* Scratch to delete later (Doug's OK): `shadow_proof/` (2.3 GB). Keep
  `shadow/`.

### Input change: live gap load, 37 charts (Doug's GO), 2026-12-06

Doug 2026-12-06 (Sunday close-out, part 5): "verified backup of the live DB,
then load the Sunday list into the LIVE DB with load_chart.py". Model on HOLD
(unchanged). This is the one PHASE_6E input-change entry for the whole batch.

* **Before:** DED 12/04 and 12/05 charts loaded and scored first (runbook A;
  `589ea7c`). Then a whole-DB copy, `scripts/racing_full.db.pre-gapload1206.bak`:
  sha256 e475e71e34fb6370... = live, integrity_check ok (4,967 race days,
  43,974 races, 327,351 entries).
* **The 7 held files** (EVD 2021-07-24, 08-21, 09-11, 09-17, 09-18; DED
  2022-02-26, 03-03) moved from `hand_downloads/inbox/hold_for_live/` to their
  load paths (sha256 checked after the move); the hold folder is empty.
* **Load:** `load_chart.py <load path>` once per chart, in list order
  (`tracking/live_gap_load_20261206.csv`), default checked backup each
  (`racing_full.db.pre-<trk><mmdd>res.bak`, 37 files, 25 GB). The driver
  stopped at the first chart that was not a clean load; none was.
  * **37 of 37 loaded, 0 refused, `"errors": 0` on every chart.** +37 race
    days, **+331 races, +2,523 entries** (2,510 with a finish) = the charts'
    totals = the 12/05 rehearsal (1,856 + 667). After: 5,004 / 44,305 /
    329,874; integrity_check ok. Live sha256 now 8206175148ff6360...
  * Parser notes: 4 disqualifications (EVD 2021-09-15 R5, DED 2022-03-02 R3,
    DED 2022-10-08 R7, CT 2026-11-06 R5), 4 dead heats (EVD 2021-07-24 R7,
    MNR 2026-11-11 R1, CT 2026-11-14 R2, FG 2026-11-19 R5). Unparsed-row
    warnings in MNR 2026-11-11 R3 and **MNR 2026-11-10 R6** (the rehearsal
    noted only the first): every horse loaded with finish and odds; only the
    race's final time is blank in both.
* **Checks after:** runbook A per chart (lines above); integrity ok; counts
  exact. **Test card build on a scratch copy of the post-load DB** (live not
  rebuilt): speed (frozen pars-v1-20261108, 1 timed cell not in them, same
  as the control), features 329,874 rows = entries (165 s), `card_picks` DED
  12/05 with `ded1205y.pdf`, no `--save`: model `dpv1.3.2-5track-stretch`,
  name matching ON in the config; its "loaded with name matching OFF" warning
  is an artefact of re-running a charted day (no PP match log for it).
  * **Gap load's own effect** (same build on a copy of the pre-gapload
    backup, compared): #1 changes in **R3** (#6 Unosailor -6.9 pts: his last
    race, FG 11/19, is now in the DB; #8 becomes #1) and **R4** (#1 -> #3, a
    near-tie); R5 #7/#8 swap at 3-4; mean |dP(ITM)| 0.28 pts over 72 runners.
    Both #1 changes are the shadow's two #1 changes on 12/05 (looked at after
    the result; not evidence).
* **Live shipper coverage** (`hand_downloads/coverage.py report`, DED starters
  2022+ whose previous race was at another track; last race / last 3):
  before 8,049 starters 78.7% / 69.6%; after 8,355 (the 9 new DED 2022 days
  add starters) 79.2% / 70.6%. Same starters: 2023+ 79.7% / 71.6% -> 79.8% /
  71.9%; current meet 84.4% / 76.5% -> 84.7% / 76.8%.
* **Records:** gap list status "loaded LIVE 2026-12-06"; known_gaps FG
  2026-11-19 / 11-20 closed; hand list statuses for the 9 hand-route charts;
  the 9 newly tracked PDFs and the per-chart backup `.json` files committed.
* **Side-by-side streak restarts:** reset row in
  `incremental_side_by_side.csv` (it was 2 of 14 after 12/05, clean). The
  next card is 1 of 14. The next card build (runbook B) rebuilds the full
  features on live as usual.
* **Deleted after the checks (Doug's OK):** `scratch_gapload_1206/` (29 GB),
  `scratch_inbox_proof2/`, `scratch_inbox_proof/`, `shadow_proof/`,
  `scratch_archive_impact/archive.db.pre-set2.bak`, and today's test-build
  copies. **Kept:** `pre-gapload1206.bak`, `pre-ded1204res.bak`,
  `pre-ded1205res.bak`, `shadow/`.
* **37 per-chart backups deleted 2026-12-06 (Doug's OK)**, 27.5 GB
  (`racing_full.db.pre-<trk><mmdd>res.bak` for the 37 list charts; their
  committed `.json` records stay). The whole-DB `pre-gapload1206.bak` covers
  a restore of the batch.

### Hand-download list: FG 2026-11-21 added (2026-12-06)

* Found by the key race report on DED 12/05: R2 #1 Tonteria's last race (PP:
  21Nov26 FG, turf mile, OC12.5k/n1x, 10th) is in neither the live DB nor
  shadow.db, and the chart is not on disk. Added as hand_list rank 708 (set 29,
  note in `hand_list.html`) and an open row in
  `tracking/chart_archive/known_gaps.csv`. FG is a live-DB track, so it goes
  live via load_chart.py on Doug's word when the file is in. No DB was touched.

### Live-side data issue (found 2026-12-10, NOTHING CHANGED): extreme last-race speed figure and margin from a horse's own margin over an eased horse (DED 12/09 R7 #5 Black Iron)

Read-only check (Doug 2026-12-10). No DB, model, feature or card file was
changed. Script: session scratchpad `s1210/outliers.py` (reads the DED card
snapshots and the live DB read-only).

* **What the model saw.** DED 12/09 R7 #5 Black Iron (record run 15:16):
  `last_race_speed_figure` **19.35** and `last_race_beaten_lengths` **55.25**
  (reasons block: speed figure last race -1.18, margin over next finisher
  +1.09). He was ranked last of 7 (P(ITM) 20.4%, base 28.5%; the reranker took
  another -0.42 logit off). He ran **3rd at 9.6-1**.
* **Where the values came from: the live DB, not the PP bridge.** The card
  snapshot's `frame_pre_bridge` and `frame` hold the same values for him (the
  bridge only fills NULL slots: "the database always wins"). His only DB start
  is **ELP 2024-07-14 R9** (1 1/16 miles, MSW, 6th of 7): `beaten_lengths`
  55.25 = his chart margin **over the 7th horse** (#8 Mission River,
  "falter 5/16, eased"; Fin call "6 55 1/4"). The figure comes from
  `speed_figures_dpv1.compute_entry_speed_figures`: horse time = final time
  1:38.49 + 55.25 x 0.20 s = 109.54 s against a par of 97.41 s, so
  80 + (97.41 - 109.54) x 5 = 19.35. That formula treats the horse's **own
  margin over the next finisher** as lengths behind the winner: the known
  issue in 1.4 bundle item 3 (PHASE_6D_ROADMAP "Speed-figure formula fix";
  "Item 3, total lengths behind the winner" in the 11/30 entry above).
  Summing the margins of the five horses ahead of him (neck + 0.1 + 2 + 5.5 +
  0.75) puts him about **8.6 lengths behind the winner**, a figure of about
  **66**, not 19.35.
* **He was also a stale last race.** The PP shows his real last race, CD
  2024-11-28 (741 days; Brisnet speed 76, beaten 14 lengths, $50,000, 8.5f).
  CD is not a DB track, so the DB's last race was 878 days back and the bridge
  did not step in. On the bridge's scale (`58.36 + 0.28 x Brisnet`) that race
  would have given about 79.6.
* **How many others on this meet's cards.** 31 DED record-run snapshots
  (10/15 to 12/09; the excluded 12/02 rerun left out), 2,439 horse rows.
  "Far outside" = figure below 45.8 or above 95.0 (the live corpus 0.5th and
  99.5th percentiles of `computed_speed_figures_dpv1`) or margin of 22 lengths
  or more (99th percentile of `entries.beaten_lengths`).
  * **Bridged: 0.** A bridged figure is `58.36 + 0.28 x Brisnet` (about
    58-92 for real Brisnet values), and a bridged margin exists only for a
    1st-3rd finish (exact), so the bridge cannot produce these.
  * **From the DB: 27 rows** (19 figure, 15 margin, 7 rows both).
    Low figures (the Black Iron pattern) **8 rows**, 7 of them with a margin
    of 22+: 10/15 R1 #7 First Class Harlow (42.7 / 36.5; 5th at 34-1), 10/15
    R8 #6 Voodoo Lady (43.7 / 31.3; **won** at 2.9-1), 10/16 R9 #12 Whatdidwedo
    (16.9 / 53.8; also-eligible, did not run) and again 11/04 R2 #1 (4th at 57-1), 10/17
    R10 #4 Cat's Custom (44.3, margin normal; 4th), 10/21 R8 #6 Gab (21.7 /
    33.3; 5th), 10/23 R6 #8 Wordsof Wisdom (45.6 / 46.0; 8th), 12/09 R7 #5
    Black Iron (19.4 / 55.3; 3rd). Margin 22+ with a normal figure: 8 more
    rows (e.g. Ripple's Rocket 24.0 twice, Louisiana Native 28.3). High
    figures above 95: 11 rows; the same formula can push them up (a beaten
    horse a nose clear of the next gets nearly the winner's time), not
    checked one by one.
  * About 1 horse in 90 on the meet's cards carries an extreme value, always
    from the DB.
* **Proposed fix (nothing applied; model on HOLD):**
  1. **Proper fix = 1.4 bundle item 3**, already built and proved on scratch
     (11/30): the speed figure from total lengths behind the winner, and
     `last_race_beaten_lengths` as total lengths behind the winner. It changes
     model inputs that 1.3.2 was fitted on, so it goes in only with a new
     model version that passes its own pre-registered test, not as a patch
     to the live 1.3.2.
  2. **Interim, display only (needs Doug's OK):** in `card_picks.py`, a
     warning line under any horse whose last-race figure is below 45.8 or
     whose own margin is 22+ lengths ("extreme last-race input: margin over an
     eased or trailing horse; check the PP"), and under any horse whose PP
     days off are shorter than the DB's (the PP's newer last race is not in
     the DB). Model inputs and P(ITM) unchanged; it only tells Doug which
     ranks to distrust. Prove first that the picks CSV and predictions log
     are byte-identical with the warning on.
  3. Not recommended: clipping or blanking these values inside 1.3.2 (that
     is a model-input change made without a test).

### Display-only change, 2026-12-10 (Doug's approval): `card_picks.py` input warnings

Approved by Doug 12/10 as display only. The model, features, probabilities,
rankings, picks CSV, prediction log and card snapshot are unchanged. The only
change is extra `⚠ INPUT — ...` lines in the picks .txt, under a horse when:

* its DB last-race speed figure is outside 45.8-95.0 (corpus 0.5th / 99.5th
  percentiles), or its DB margin over the next finisher is 22+ lengths
  (99th percentile): the Black Iron pattern (entry above);
* its PP days off are more than 3 days shorter than the DB's days since its
  last race (stale last race: the newer race is not in the DB);
* it carries the shipper flag but has no PP race lines (a first-time starter,
  not a shipper; DED 12/09 R4 Mark's Diva).

`input_warnings()` reads the pre-bridge frame and `pp_entries_raw`; any error
in it is logged and skipped, never fatal. The result is kept in
`r["input_warnings"]`, outside the table, `snapshot_inputs` and
`prediction_rows`.

**Proof (scratch, before any live use).** A copy of
`racing_full.db.pre-ded1209res.bak` (the 12/09 pre-race build; sha
5795e22e..., unchanged after both runs) and the DED 12/09 card built twice
with `--save` into `D:/Benter Model_v2 Data/scratch_warn_proof/`: A = the
committed `card_picks.py`, B = with the warning.
* Picks CSV **byte-identical**.
* Picks .txt: identical apart from the `generated` line and **5 added
  warning lines**: R2 #11 Righteous Star (stale, PP 18 vs DB 55 days; scratched
  also-eligible), R4 #1 Mark's Diva (first-time starter flagged shipper), R7
  #5 Black Iron (figure 19.3, margin 55.25, stale 741 vs 878 days).
* 70 prediction rows identical apart from id, `generated_at` and
  `picks_file`; and identical to the real 12/09 record run (15:16:25).
* Snapshot races identical; meta differs only in time, stamp and picks file.
* The live DB was not used by the proof (`--db` on the copy, logs to the
  scratch folder, name-match log redirected).

**First use, DED 12/10.** The 12/10 card of record (10:18) was built with the
unchanged script before the proof. The warnings for it come from a second run
**without `--save`** on live (live sha and prediction log unchanged; .txt
identical apart from 11 warning lines). Flags: 4 R1 horses whose last race
was the cancelled DED 11/18 R6 (no contest, so no result exists: harmless),
R2 #11 Hay Jude and #1 Tdzshininluckystar (FG 11/21, open gap), R5 #7
Astrologysprotege and R6 #3 Charlie Prime (FG 11/26, new gap, added to
`known_gaps.csv`), and first-time starters flagged shipper R3 #5, R8 #6, R8
#2. No Black Iron-style figure or margin on the 12/10 card. From the next
card the warnings appear in the saved .txt.

The side-by-side for 12/10 ran while the script was being edited; its
card_picks runs compare main and side with the same code and do not read the
warning (result clean, 74 rows, 0 diffs).

### Input change: 12/14 hand-download round, 109 charts (55 LIVE, 54 scratch, all 109 shadow), 2026-12-14

Doug 2026-12-14: hand-downloaded every available chart on the 12/14 priority list
(`hand_downloads/priority_list.py`, `7327644`) and approved the load ("once the
rehearsal is clean, run the real load as planned"). Model on HOLD (unchanged);
no model, feature, runbook or pipeline change. Non-card day.

* **Inbox:** 113 PDFs. 109 loaded; 2 byte-identical "(1)" copies (TP 2026-02-13,
  FG 2026-12-11) moved to `inbox/duplicates/`; FAN 2022-08-06 and FAN 2024-10-22
  stay in the inbox (FanDuel-era header the parser cannot read; note in
  `_notes.txt`, known_gaps rows stay open).
* **Not downloaded (22 of the 132 listed):** FG 11/22 and 11/29 and CT 11/26
  (Thanksgiving) were not race dates; 19 unavailable at Equibase (fully corrupted
  there, or race data missing): MNR 2026-10-05, KEE 2025-10-04, LS 2022-04-29,
  LS 2026-04-24 and the 15 damaged-on-disk known gaps (CD, OP x2, PRM, PRX, PEN
  x2, FL x2, WO, LRL x2, DEL, BAQ, TAM). All 22 are `permanent` in
  `tracking/chart_archive/known_gaps.csv` (18 rows changed, 4 added).
* **Rehearsal first** (`process_inbox.py --sandbox --execute` on copies of live and
  scratch): 55/55 live-route and 54/54 scratch-route loads clean, 0 errors, both
  copies integrity ok. Sandbox and `<repo>/_inbox_sandbox` deleted after.
* **Backups:** `scripts/racing_full.db.pre-hand1214.bak` (whole DB, sha256
  36013775baf07ed2... = live, integrity ok, 5,011 / 44,367 / 330,350;
  manifest `.json`); `scratch_archive_impact/archive.db.pre-hand1214.bak`;
  `shadow/shadow.db.pre-hand1214.bak` (sha256 = shadow, integrity ok, 15,989 /
  142,216 / 995,046). Plus `load_chart.py`'s checked per-chart backup for each
  live chart (55 `racing_full.db.pre-<trk><mmdd>res.bak`, about 44 GB; their
  `.json` committed).
* **LIVE load** (`process_inbox.py --execute`, live route = `load_chart.py`
  unchanged): **55 of 55, 0 refused, "errors": 0 each**: FG 2026-11-27, 12-03..06,
  12-10..13 (9); CT 2026-11-18..12-12 (15); GP 2026-11-15..12-13 (16); MNR
  2026-11-15..12-08 (15). +55 race days, **+472 races, +3,328 entries** (= the
  rehearsal). After: 5,066 / 44,839 / 333,678; integrity_check ok. Latest loaded:
  FG 12/13, GP 12/13, CT 12/12, MNR 12/08.
* **Scratch load** (archive.db): 54 of 54 (TP 39, KD 9, CD 2, EUR 2, GRP 1, SAR 1;
  GRP and SAR new tracks), +543 races, +5,061 entries, integrity ok.
* **shadow.db:** all 109 (live-track via `load_chart.py --db <shadow> --no-backup-check`
  as `shadow_card.py chart`; other tracks via `process_inbox.load_scratch`, which
  creates GRP/SAR in the same transaction): 109/109, +1,015 races, +8,389
  entries; after 16,098 / 143,231 / 1,003,435, integrity ok. **This is before
  shadow card #6 (the next DED card)**; noted in
  `tracking/shadow_forward_test_notes.csv` (not as a row in
  `shadow_forward_test.csv`: `shadow_card.py` totals every row of that file as
  numbers and rewrites it with fixed columns).
* **Meet starters' last race in shadow** (DED 10/09-12/12, 2,508 starts by 1,371
  horses, 2,345 with a previous race): before 9 starts (9 horses) had no
  last-race chart; **8 gain one** (Lady Orient SAR 8/02, K Dog and Uxmal EUR
  10/31, Obsidian Storm GRP 9/27, Fifth Prince KD 9/06, Flashy Rich Deal CD
  6/27, Daryl's Bolt and Cloudy Past EUR 10/24); **1 still has none** (11/05 R7
  #2 Wave Maker, MNR 10/05, unavailable). Kentucky charts named in meet
  starters' PP lines now held: CD 76/76, KEE 27/28, TP 40/40, KD 10/10, ELP 29/29.
* **Side-by-side streak restarts:** reset row in `incremental_side_by_side.csv`
  (it was 3 of 14 after 12/12, clean); `status` reads 0 of 14, so the next card
  (Wednesday 12/16) is 1 of 14. The next card build (runbook B) rebuilds the
  features on live as usual; the CT/GP/MNR/FG charts change those tracks'
  history (and FG shippers' last races) for that build.
* **Hand list rebuilt** (`hand_downloads/hand_list.html`): 1 chart left, FAN
  2022-08-06 (needs parser work, no download). Earlier lists in
  `hand_downloads/previous_lists/`.
* **Kept:** the three whole-DB `pre-hand1214.bak` files (live, scratch
  `archive.db`, `shadow.db`).
* **55 per-chart backups deleted 2026-12-15 (Doug's OK)**, 44,319,830,016
  bytes (41.3 GiB; `racing_full.db.pre-<trk><mmdd>res.bak` for FG 9, CT 15,
  GP 16, MNR 15; the list is exactly the 55 `.json` records added in
  ed3b95c, each checked: created 2026-12-14, name = track/date, not a DED or
  `-run` backup; the committed `.json` records stay). Checked first: live
  `pre-hand1214.bak` sha256 36013775baf0... = its record = pre-load live,
  integrity ok, counts 5,011 / 44,367 / 330,350 = pre-load live. Not touched:
  35 `ded*-run.bak` (incl. Doug's `.partial`), 33 `pre-ded*res.bak`,
  `pre-fg1121/1126/1128res.bak` (12/10), `pre-gapload1206.bak` and every
  other backup. D: free 604 GB -> 645 GB.

### Input change: PP loader fixes + display lines + 21-chart load (Doug's YES to all five), 2026-12-25

Lands **after shadow card #11 (12/23) and before card #12 (12/28)**. One side-by-side
reset covers all of it. Model on HOLD (unchanged); no model, feature or pick-rule change.
Report: `candidate_loader_fix/REPORT_2026-12-25.md`; proofs: `candidate_loader_fix/results/applied/`.

* **`load_pp_card.py` (what the model is fed):** (1) "1m70yds" = 1,830 yards; (1b) the PDF's
  1/16 and 1/8 characters (U+02C6, U+201E) read, so 1 1/16 is no longer 1 mile; (2) "OClm" =
  STARTEROPTIONALCLAIMING ("OC" stays ALLOWANCEOPTIONALCLAIMING). Garbled forms stay blank.
* **Display only:** `card_picks.py` `horse_notes` prints (3) "SHIPPER — last race <date> at <track>
  (track not in the live DB)" when the newest PP race is at a track outside the 8 live ones and
  the old shipper line did not already fire; (4) "FIRST-TIME STARTER — no past races" in place of
  SHIPPER and of the old "shipper flag is wrong" note. `brisnet_pp_parser.py` passes the newest PP
  line's track and date for this; neither is staged or modelled. The logged `shipper_flag` is
  unchanged. The "shipping in today" input gap is left alone (Doug).
* **Live and shadow:** `shadow_card.py` runs these same files, so one edit covers both.
* **Proof on the applied code:** all 888 PP headers read as the tested candidate. 12/03, 12/18, 12/19
  rebuilt from their `-run.bak`: race results identical to the report's scratch proof; only 12/03
  R1 R4 R8, 12/18 R4, 12/19 R2 change; no #1 changes. 12/23 rebuilt end to end: all 9 races'
  inputs and probabilities = the saved card; only 3 display lines differ (first-time starters,
  R3 and R9). 12/23 through `shadow_card.py` on a scratch copy: top 4 same in 9 of 9.
* **Charts, 21 of 21, 0 errors:** LIVE 15 (FG 12/17-12/20; CT 12/16-12/19; GP 12/17-12/20, 12/24;
  MNR 12/09; LAD 2021-08-01): +15 days, +136 races, +1,020 entries, now 5,088 / 45,036 / 335,166.
  Scratch 6 (TP 2026-02-11, 02-25, 03-14, 03-25; CD 2025-06-29; RP 2026-12-02): now 15,851 /
  141,166 / 990,325. shadow.db all 21: +195 races, +1,520 entries, now 16,126 / 143,487 /
  1,005,423. Integrity ok on all three; totals = the rehearsal on copies; a full speed + feature
  build ran clean on the post-load copy before the real load. LAD 2021-08-01 is now LAD's
  earliest live day (was 2022-05-07).
* **First load attempt stopped, nothing loaded:** the rehearsal's `_inbox_sandbox` was still in the
  repo, so the inbox script took all 21 as duplicates (moved to `duplicates/`), then stopped
  ticking off the hand list (its columns differ from the 12/14-style list). PDFs checked
  byte-identical, moved back, sandbox deleted, all three DBs confirmed = their backups, re-run clean.
* **Still in the inbox:** FAN 2022-08-06 and 2024-10-22 (header the parser cannot read).
* **Backups:** `racing_full.db`, `shadow.db`, `archive.db` each `.pre-loaderfix1225.bak` (sha256 =
  source, integrity ok); code in `D:/Benter Model_v2 Data/loaderfix_backup_20261225/`; plus
  `load_chart.py`'s 15 per-chart live backups (about 12 GB).
* **15 per-chart backups deleted 2026-12-25 (Doug's OK)**, 12,223,258,624 bytes (11.4 GiB;
  `racing_full.db.pre-<trk><mmdd>res.bak` for LAD 1, MNR 1, CT 4, FG 4, GP 5; each checked against
  its `.json` record: created 2026-12-25, not DED; the committed `.json` records stay). Checked
  first: live `pre-loaderfix1225.bak` sha256 ebe4de0531d4... = its record, integrity ok, counts
  5,073 / 44,900 / 334,146 = pre-change live. Nothing else in `scripts/` removed: 40 `ded*-run.bak`,
  40 `pre-ded*res.bak` and every other backup stay. D: free 619.6 -> 631.0 GiB.
