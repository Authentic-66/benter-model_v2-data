# Build wide, test narrow: scoping (2026-11-29, read-only, nothing built)

Doug, 11/29: "I want the model to eventually handle any track's PP file (call
that 1.5), and I don't want to build anything twice. So the shared pieces get
built for ALL tracks during feeder step 5, while 1.4's test stays exactly as
pre-registered."

This replaces item 5 of Doug's earlier 11/29 message (1.4 history source and a
1.5 outline). Nothing from the old item 5 had been built; this note covers both
of its questions. **Feeder step 5 still waits for Doug's go-ahead.** The live
model, live DB, runbook and pipeline are unchanged.

**The 1.4 test as pre-registered** (roadmap 1.4, decisions 11/22 and 11/27).
None of this changes in this note:
* 10 feeder tracks (RP, PRM, LS, OP, CBY, HOU, ARP, CD, GIL, IND), 2022–26.
* History only; the training races are the current five tracks.
* PIT pars, train from 2023 (2022 as history), a 1.3.2 control retrained on
  the same window, compared on the 2024–26 folds.
* Pass mark: (1) better ITM log loss overall; (2) better on no-data shippers;
  (3) shipper calibration closer to actual; (4) no worse on the rest.
* The overlay test is reported but doesn't decide.

## a. Components of the 1.4 plan

Key: **(i)** already works for all tracks; **(ii)** built for DED/feeders,
could be generalised now; **(iii)** 1.4-specific test logic that should stay
narrow.

| # | Component | Where | Class | Notes |
|---|---|---|---|---|
| 1 | Chart parser 0.2.2 (bare final time, Fairmount header, distance words, suffix country) | `candidate_1_4/equibase_pdf_parser_cand.py` | **(i)**, nearly | Track-agnostic code. Proven identical on the 8 live tracks and checked on the 10 feeders. The archive's other 24 tracks were loaded with the LIVE parser 0.1.0, not 0.2.2; 2 charts (FAN 2022-08-06, FL 2023-08-15) aren't read as charts by either. |
| 2 | Non-TB purge (QH, Mixed, NULL, Arabian) | `candidate_1_4/purge_non_tb.py` | **(i)** | Runs on breed, not track. |
| 3 | Race exclusions (no-contests, damaged) | `candidate_1_4/apply_exclusions.py`, `excluded_races.csv` | **(ii)** | List is feeder-only; the rule (no-contest, chart count mismatch) is general. |
| 4 | Horse identity: suffix-aware key + re-key | `candidate_1_4/horse_identity.py`, `rekey_horses.py` | **(i)** | Name + country key; no track logic. |
| 5 | PP suffix fallback | `candidate_1_4/horse_resolve_cand.py` | **(i)** | Track-agnostic; checked on 13 foreign-bred cards + 24 DED cards. |
| 6 | Candidate PP parser (suffix-aware) | `candidate_1_4/brisnet_pp_parser_cand.py` | **(ii)** | Track code from the FILE NAME through a fixed map (GP, CT, MNR, FP, EVD, MVR, DED/DD). A PP file from another track needs its prefix in the map, or a header read. |
| 7 | Point-in-time pars | `candidate_1_4/pit_pars.py` | **(i)** in method, **(ii)** in what it's run on | Per track, from that track's earlier races only; never pooled. Any track with timed races gets pars after its burn-in (20/10 races per cell). Run so far on 8 + 10 tracks. |
| 8 | Feature build | `feature_builder_dpv1.py` (+ start-of-day item 5) | **(ii)**, needs a change for size | Reads every entry at every track and builds every row in memory. 327 k entries: 3.7 min, fits. archive.db, 982 k entries: killed for low memory at "career counts" (~3 GB free of 11.9 GB). See below. |
| 9 | Training row filter (5 tracks, 2023+) | `prepare_training_dpv1.py` (`TRAIN_DATE_MIN`, track list) | **(iii)** | Stays narrow for 1.4. |
| 10 | `track_code` one-hot | feature config, `handle_unknown="ignore"` | **(iii)** for 1.4; 1.5 item | Unknown track = all zeros. Fine while training races stay on 5 tracks. |
| 11 | Retrain + control retrain, folds | `dpv1_train.py` path, scratch arms | **(iii)** | As pre-registered. |
| 12 | OOS comparison, shipper groups, calibration | step 7 (`missing_last_race_tally.py` logic) | **(iii)** | "No-data shipper" is defined against the LIVE DB's tracks; keep that definition fixed for 1.4. |
| 13 | PP bridge | `pp_feature_bridge.py` | **(i)** | Fills NULL slots from any PP file; no track list. |
| 14 | PP reranker (pp-reranker-1.0) | `dpv1_pp_reranker.pkl` | **(iii)** | Trained on 259 races (1,910 rows) of logged PP cards. 1.4 keeps it as is. Retraining it for other tracks is 1.5, and needs PP files from those tracks. |
| 15 | Name matching (jockeys, trainers) | `name_match.py`, `name_match_config.json` | **(ii)** | Code is general; the switch is ON for `tracks: ["DED"]` only. Candidate list = people with a charted start in the DB, so a wider DB means more candidates (more "core" hits, also more "ambiguous"). The validation (11/04) was on DED cards only. |
| 16 | PP card loading | `load_pp_card.py`, `parse_pp_files.py` | **(ii)** | The loader is general (track from the card). Track name stripping is generic. But the filename map is as in row 6, and the shipper flag in `card_picks` counts starts at `TRAINING_TRACKS` only. |
| 17 | Chart loading (live) | `load_chart.py` | **(i)** except new tracks | Refuses a track not in the DB (on purpose for card night). The scratch loaders create it. |
| 18 | Side-by-side check | `incremental_side_by_side.py` | **(i)** | General, but a large history load is an input change: streak restart (as Doug set for 1.4 go-live). |
| 19 | Hand-download coverage + inbox | `hand_downloads/` | **(i)** | Already all tracks. |

**Does the feature build need to run in chunks?** Yes for any DB much over
the live size. The simplest form isn't chunks of the history but a **target
subset**:
* History is read for all entries (that part ran: the prior-race lookup took
  14 s on archive.db).
* Feature ROWS are computed and kept only for the entries that are scored or
  trained on (for 1.4: the 5 training tracks + DED cards, ~330 k).
* Then each feature block keeps only those rows before the merge.

The heavy blocks (career counts/aggregates 74 s, cross-track, field
experience) group by horse, trainer and jockey across all history. They need
the history in memory, but not 982 k output rows times 132 columns. If that
still doesn't fit, a second step is chunking the targets by year with the full
history behind each chunk; every feature already uses only earlier dates, so
the chunks are independent.

## b. Generalising the (ii) items now

| Item | Work | Risk | Touches the 1.4 test? |
|---|---|---|---|
| 3 Exclusions | Run the same no-contest / count-mismatch rules over every loaded track; write one `excluded_races.csv` with a track column. ~0.25 session. | Low. | **No**, if the feeder rows come out the same (checked by diffing the feeder subset). |
| 6/16 PP parser + loading for other tracks | Read the track from the PP header (Brisnet prints the track name) with the file-name map as a cross-check, like `process_inbox` does for charts; refuse on a mismatch. ~0.5 session. No live change: candidate parser only. | Medium. We have DED PP files only, so it can only be tested on DED until Doug has a PP file from another track. | **No.** 1.4 is scored on DED cards. |
| 7 PIT pars, all tracks | Run `pit_pars.py build` on the wide DB instead of the 18-track one. Compute only. | Low. Per-track by design; burn-in tracks just get no figure early on. | **No** for the 8 + 10 tracks' figures, which depend only on each track's own races. **Check: identical figures on those 18 tracks** before using it. |
| 8 Feature build, target subset | Add a `--targets` option (track list + date) to a **candidate copy** of the builder (as with the parser). Prove that on the live-size DB the full build and the target-subset build give **identical** rows for the targets. ~0.5–1 session. | Medium: any change to the builder must be proved identical. The live builder is not touched until a promotion. | **No**, if the identity proof passes; it's a memory change, not a feature change. |
| 15 Name matching, other tracks | Nothing to build for 1.4. For later: rerun the 11/04 validation on a wider DB before switching any other track ON. | Low now. | **No.** |

**Flag for Doug (would change the 1.4 test; not done):**
* **Feeding the all-track history into 1.4** (item c below).
* **Any change to the training-row filter, `track_code`, the reranker, or the
  definition of "no-data shipper".** All are kept as pre-registered.

## c. The 1.4 history source: archive.db + hand charts instead of feeder_cand_022.db?

**It counts as a change.** The pre-registration names the history: "the top
10: RP, PRM, LS, OP, CBY, HOU, ARP, CD, GIL, IND, 2022–2026", history only.
* An all-track history changes the inputs for many more horses than the
  target group: trainer/jockey "other tracks" rates, field-average career
  starts, `horse_shipping_starts`, days off.
* So a 1.4 result on it would test a different thing from what was
  pre-registered. The pass mark itself (four conditions) could stay word for
  word, but the treatment is different.

**Also, archive.db as it stands isn't 1.4-ready.** It was loaded for the
impact check:
* with the LIVE parser 0.1.0 (not 0.2.2);
* without the non-TB purge, the exclusions or the suffix re-key.

Using it would mean rebuilding it: the archive loaded with 0.2.2 into a fresh
copy, plus the purge, exclusions and re-key, with the feeder rows proved the
same as `feeder_cand_022.db`'s.

**Options:**
1. **Keep 1.4 as registered (recommended).** Feeders only. Build the wide DB
   (all tracks, parser 0.2.2, purge, PIT pars) alongside, as the shared base,
   but don't train 1.4 on it. The wide DB is then the starting point for 1.5.
2. **Re-register 1.4 with all-track history.** Before any result is seen,
   write the change in the roadmap (the history source, the reason, the date)
   and keep the pass mark as it is. Add a third arm so the feeder-only effect
   is still measured: control / feeders only / all tracks, same window and
   folds. Cost: one more retrain (~15 min) and one more comparison column.
   The danger is picking whichever arm wins. That's why the deciding arm must
   be named before the run.

**Memory and time for the all-track history:**
* Load: about 30 min for 10.8 k charts (as on 11/29, with fast commits on the
  scratch copy).
* PIT pars: minutes.
* Feature build: doesn't fit as it is (see a). With the target subset it
  should be near today's 4 min plus the history reads. Not measured.
* Retrain: unchanged (same training rows).
* Disk: ~1.3 GB per DB copy.

## d. 1.5 outline: "any track" (starts only after 1.4 has its result)

What's left after the shared pieces:
1. **Training rows at all tracks.** Lift the 5-track filter. Training rows go
   from ~180 k to roughly 600 k+ (2023+).
   * Memory: training needs the full feature matrix, so the target-subset
     builder must write to disk (parquet per year) and training read it back.
   * Logistic/GBM training on ~600 k × 125 fits in RAM if read once as
     float32 (~0.3 GB); the feature build is the bottleneck, not the fit.
2. **Track coefficients.**
   * The one-hot grows from 5 to ~40 levels, and many tracks are thin.
   * Options: shrink rare tracks to a "track group" level (by purse level or
     circuit); use track-level features (purse, field size, surface mix)
     instead of identity; or train on all tracks and calibrate per track.
3. **Pars and figures across tracks.**
   * PIT pars are per track, so a figure at RP and one at DED aren't on the
     same scale.
   * 1.3.2 already lives with this across its 5 tracks. 1.5 would need either
     a cross-track variant (track-to-track offsets fitted from horses that
     ship) or features relative to the field.
4. **Accuracy per track.**
   * Fold metrics by track; calibration per track.
   * A minimum race count per track before its picks are shown, with thin
     tracks flagged.
   * A "track never seen" path: refuse, or score with a warning.
5. **PP files from other tracks.**
   * The header-based PP track read (b, row 6/16).
   * Name matching validated per track.
   * The reranker either retrained on a mixed PP corpus or switched off at
     non-DED tracks: it was trained only on DED PP cards.
   * Doug would need sample PP files from a few other tracks (by hand, like
     the charts).
6. **Its own pre-registered test,** written after 1.4's result: which tracks,
   which window, pass mark per track group.

**Rough size:**
* 5–8 sessions after 1.4.
* Compute: hours, not days.
* Memory: the target-subset/parquet builder is the gate. Without it nothing
  past ~400 k entries fits in 11.9 GB.

**Risks:**
* Thin tracks overfit.
* Cross-track figure scales.
* Jockey/trainer name collisions grow with the DB.
* Reranker mismatch on non-DED PP files.
* The charts' own gaps: 2021 and earlier at most feeders, and the damaged
  ones in `known_gaps.csv`.
* Effort spread over too many tracks before one new track is shown to work.

## e. Recommended order for step 5 under "build wide, test narrow"

Each step ends at a checkpoint; nothing live.
1. **Feature builder, target-subset candidate + identity proof** on the
   live-size DB (full vs subset identical for the targets). This unblocks
   everything wide and costs 1.4 nothing.
2. **Wide scratch DB:**
   * a fresh copy of live;
   * all archive charts + hand charts loaded with parser 0.2.2;
   * the non-TB purge, exclusions and suffix re-key, with the generalised
     exclusion list (b, item 3).
   * Check: the 10 feeders' rows identical to `feeder_cand_022.db`.
3. **PIT pars on the wide DB.** Check: identical figures for the 18 tracks
   already run.
4. **1.4 as registered: feeder step 5 proper.** The feature build on the
   feeder DB (or the wide DB filtered back to feeders, proved identical), the
   live-1.3.2 before/after on DED no-data starters, then steps 6–7 as planned.
   Option 2 of (c) only if Doug re-registers before step 6.
5. **PP parser header read (b, row 6/16)** as a candidate, tested on DED
   files until another track's PP file exists.
6. **After 1.4's result:** 1.5 scoping into its own pre-registration (d).

At 1.4 go-live (Doug, 11/29): all archive charts and every hand chart go into
the live DB at the same time as 1.4. That means one PHASE_6E input-change
entry and one side-by-side streak restart.
