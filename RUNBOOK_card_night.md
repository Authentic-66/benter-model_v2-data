# Runbook: card night by hand (2026-11-10)

Run from `D:\Benter Model_v2 Data\benter-model_v2-data`. Example: DED, 11/10
card, after the 11/09 races. Change the track, the dates and the file names.

## A. Results load (previous card's chart), first

```
python scripts_dpv1/load_chart.py "Delta Downs/ded-results-2026/DED110926USA.pdf"
python scripts_dpv1/score_predictions.py --track DED --date 2026-11-09
python scripts_dpv1/tracking/watch_people_tally.py
```

`load_chart.py` takes and checks its own backup
(`scripts\racing_full.db.pre-ded1109res.bak` + `.json`), purges the pre-race
card and loads the chart (`retrain_pipeline.load_charts`, the same path as
every chart since 10/16). No `Copy-Item` needed.

**Good:**
* `backup verified: racing_full.db.pre-ded1109res.bak`.
* One line ending `+Nr Ne (purged M first) [replaced a pre-race card]`.
  N races and entries match the chart; M is the card's entries.
* The totals show `"errors": 0`, and the last line is
  `loaded: DED <date> N races, E entries, E with a finish; replaced a
  pre-race card of M entries`.

It refuses and writes nothing (`REFUSED: ...`) if the file is not a chart,
its header and file-name dates disagree, the track is not in the DB, the day
already holds a chart (`--reload` to replace one, e.g. a re-download), the
chart has fewer races than the card (truncated), or an existing backup no
longer matches the DB. Since 2026-11-11 no load path keeps a card silently:
`db_loader.py ingest` / `pipeline` refuse a day that is already loaded
(exit 2) unless given `--replace` (PHASE_6E "Code change, 2026-11-11").

### After the load: scoring checklist (added 2026-11-13)

Fill these for the scored card (all in `scripts_dpv1/tracking/`), then write
`DED_<date>_review.md` (same layout as the last review) and commit:

* `reranker_changes.csv`: base1/rr1 finish and `both_ran` for the rows
  logged pre-race; put the race's P(ITM) log loss (base vs reranked) in the
  note.
* `high_conf_top1.csv`: grade the pre-race rows (final odds, official
  finish, $2 win/place; 0 on a loss).
  Over-4-1 subset = FINAL odds over 4.0 (Doug 2026-11-15, as
  pre-registered). In the review, show the morning-line view as reference
  only. Pass mark: see PHASE_6D_ROADMAP (open until Doug picks, before race 40).
* `consensus_top1.csv`: one row per post-scratch three-way #1 (Model, Doug,
  Don only; Random never counts).
* **Random** (from 12/09): `bet_type_hits.py` grades it like the other
  sources (a scratch promotes the next horse in its random order); report
  it in the review as the control line. If the card has no Random picks
  (not run before post), leave it out; never make them after post.
* **Short-price test** (registered 12/08): `python
  scripts_dpv1/tracking/short_price_test.py add --date <date> [--late R,..]`
  and report the running totals.
* `top_pick_data_issues.csv`: one row per post-scratch #1.
* `late_jockey_changes.csv`: one row per PP rider who did not ride (compare
  the chart's jockeys against `pp_entries_raw.pp_jockey`).
* `doug_bets.csv` + `bankroll.csv`: Doug's bets, with non-DED tracks kept
  out of DED scoring and the replay; check the rebate (at least $2 on the
  DED card).
* `ticket_replay.py` to a scratch file first. Check that every earlier row
  is unchanged and that one card adds 34 rows (model 12, Don 11, Doug 11;
  fewer when a source sent no picks, e.g. 23 on 11/13). Count data rows,
  not file lines: the header made the 11/07 and 11/11 notes one too high.
* **A source sent no picks** (Don, 11/13): add one row per race to its
  picks file with blank picks and a `MISSING: no picks received` note. The
  replay skips those races, and there are no consensus races that night.
* **Doug's picks taken from `DED_Picks.xlsx` at scoring:** confirm with Doug
  that they were made before post before marking them valid.
* **Late jockey changes:** always compare every chart rider with
  `pp_entries_raw.pp_jockey`, not only Doug's list. On 11/13 the comparison
  found one more change (R4 #2 Skenes Crews).
* **A horse that did not finish** (e.g. lost rider): the load stores
  `finish_status = 'DNF'` with no finish position, and scoring counts it as
  a starter that missed the board. Report it; nothing to fix.
* **New people at the card load:** if a "new" trainer or jockey has a
  charted twin under another spelling, check identity read-only (starts by
  track and date, owners, the horse's earlier trainer), then add a row to
  `scripts_dpv1/name_aliases.csv` only when Doug approves (Calhoun 11/04,
  Garcia 11/14). The alias is not in the feature build version, so it does
  not reset the side-by-side streak.

* **Dead heat** (first one 11/20 R7, 4th): the parser warns
  `dead_heat:pos=N:pgm=X`, the DB stores both horses with the same
  `official_finish_pos` (the next starter skips a place), and the chart's
  extra exotic payout rows are loaded too. `ticket_replay.py` grades every
  combo against every payout row, so either finish order pays. Report it;
  nothing to fix.
* **Payout differs from the chart / bet boosts** (11/20): log what
  TwinSpires actually paid in `doug_bets.csv` and note the chart figure. A
  profit-boost token goes in `bankroll.csv` as its own row, separate from
  the chart payout.
* **Missing-last-race tally:** `python
  scripts_dpv1/tracking/missing_last_race_tally.py` (read-only; `--to
  <date>` to stop at the scored card). In the review, always report the two
  groups separately (Doug, 2026-11-14): **data tracks** (EVD/LAD/MNR...: a
  chart loaded late, truncated or not loaded) and **no-data tracks**
  (shippers from tracks with no data in the DB). It checks each horse
  against the card's own `-run.bak`, so scratched horses and charts loaded
  later no longer show up as gaps; it needs that card's `-run.bak` on disk.
  It takes about 20 minutes (it opens every card's `-run.bak`): run it in
  the background to a file. **Start it only after `score_predictions.py`
  has finished for the card** (11/21 lesson). It reads
  `scored_predictions.jsonl` when it starts, so a run started alongside the
  scoring silently leaves the new card out. Check that the night's date is
  in its `cards:` line.

## B. Card build

```
python scripts_dpv1/pre_race_backup.py --track DED --date 2026-11-10
python scripts_dpv1/load_pp_card.py load "Delta Downs/ded-pps-files/ded1110y.pdf"
python scripts_dpv1/tracking/check_watch_list.py --track DED --date 2026-11-10
python scripts_dpv1/speed_figures_dpv1.py compute
python scripts_dpv1/feature_builder_dpv1.py build
python scripts_dpv1/card_picks.py --track DED --date 2026-11-10 --pp-file "Delta Downs/ded-pps-files/ded1110y.pdf" --save
python scripts_dpv1/tracking/random_picks.py --date 2026-11-10
```

* **Random control picks** (added 2026-12-09): run `random_picks.py` right
  after the card build, **before first post**, and commit
  `tracking/random_picks.csv` straight away (the commit time is the proof).
  It refuses a re-roll and a card whose results are loaded. `--verify`
  re-derives the orders from the recorded seed. Random is a control group
  only: not in consensus, the short-price test or any registered test.

**Good:**
* The backup writes `racing_full.db.ded1110-run.bak` plus `.json`, with no
  refusal.
* The load says `text reader: pdfplumber` and `loaded: N races, M entries`.
* Speed says `Pars: FROZEN version pars-v1-20261108` and `0 timed cells not
  in it` (or a small number).
* Features says `done — N rows` (about 160 s). N is the previous run's count
  plus tonight's starters.
* card_picks writes the picks file and `snapshot -> ...`. Its header has no
  PP-reader WARNING.
* The card_picks header names the model `dpv1.3.2-5track-stretch` (first
  line: `DPv1 dpv1.3.2-5track-stretch — DED <date>`).
* The card_picks header says `name matching: ON` (with the config line and
  the alias / new-person counts).

Always pass `--pp-file`; without it, P(ITM) changes.

## C. Incremental side-by-side (after the picks are out; from 2026-11-12)

Run after **every full build of record** (`feature_builder_dpv1.py build`),
card night or chart night, once card_picks has saved. It does not change the
picks or `entry_features_dpv1`.

```
python scripts_dpv1/incremental_side_by_side.py run --step card --track DED --date 2026-11-10 --pp-file "Delta Downs/ded-pps-files/ded1110y.pdf"
```

* `--step card` on a card night. On a night with a full build and no new
  card (for example after a chart backfill), use `--step chart` and, with
  `--pp-file`, the last card's date and PP file.
* It takes about 5-8 min: the side update (about 50 s), the table compare,
  and card_picks twice on a scratch copy of the DB (about 550 MB of free
  disk space next to the DB, deleted afterwards).
* It writes only the side table `entry_features_dpv1_inc` and its records
  in the live DB, plus one row in
  `scripts_dpv1/tracking/incremental_side_by_side.csv`. Commit that file with
  the night's logs.

**Good:** `0 differing cells, 0 type diffs, ids only main/side 0/0, hash
equal True`, `picks: N rows, 0 diffs`, and `result: clean; streak K of 14`.

* The first run (or a run after `--reseed`, a config change or a par refreeze)
  says `seed` or `fallback`. Those are logged, but they don't count and don't
  reset the streak.
* `REFUSED: the full build of record is not current`: run
  `feature_builder_dpv1.py build` first (nothing was logged).
* `result: DIFF` (exit 1) resets the count to 0. **Report it to Doug** with
  the `detail` column, and don't reseed until it is understood. After the
  fix, use `run ... --reseed`.
* **If Doug built the card himself and did not run C** (added 2026-11-27):
  run it next session **before any chart load**. It compares against the
  current full build, and a chart load followed by a rebuild replaces that
  build, so the night can no longer be checked (11/25 was run this way on
  11/27: clean).
* **Card built before the previous chart was loaded** (as on 11/25): the
  card's horses are not affected unless they ran on the missing date, but the
  jockey and trainer stats are one card behind. That card's pre-race mounts
  count as starts with no wins. To measure the effect, compare
  that card's `entry_features_dpv1` rows in its `pre-...res.bak` (taken just
  before its own chart load, so it still holds the pre-race build) with the
  next full build, matched on race and program number. Don't use the next
  night's `-run.bak`: by then the chart has replaced those entries.
* **Pass:** 14 clean nights in a row. Doug then decides whether incremental
  becomes the build of record.
* **Weekly full-rebuild check:** every run compares against that night's
  full build. `python scripts_dpv1/incremental_side_by_side.py status`
  prints the streak, and it warns if no comparison has run for 7 days. In
  that case, run a full build and then `run --step weekly`.

## Chart archive downloads and the live DB (added 2026-11-16)

The chart archive (`tools/chart_downloader.ps1`, batches in
`scripts_dpv1/tracking/chart_archive/`) saves charts into the same track
folders as the live charts (CharlesTown, Ellis, Gulfstream Park, Mountaineer,
Delta Downs, Evangeline Downs, Fair Grounds, Louisiana Downs, Fairmount Park).

* Card night is not affected: section A loads only the one chart named to
  `load_chart.py`, and the side-by-side reads only the DB.
* `retrain_pipeline.py --execute` loads every chart on disk that is not in the
  DB, **except** chart-archive downloads: any chart whose track and date are a
  job in a chart-archive batch file is **HELD** and listed under "HELD" in
  section 1 of its output. Only `--load-archive` loads them, and that is for a
  planned corpus rebuild only, never a routine retrain.
* `db_loader.py pipeline --pdf-dir` and `_load_ct_backlog.py` load whole
  folders with no such guard. Don't run them on the live DB.
* Archive charts in the live-track folders are committed to git only together
  with the change that loads them into the DB.

## Standing rule: scripts that write to the live DB (Doug, 2026-12-01)

Any script that writes to the live DB is proven on a scratch copy first,
before it touches live. The proof includes a **dry run that leaves the
file's sha256 unchanged** (and, for a one-transaction script, a deliberately
failed run that also leaves it unchanged). A printed "rolled back" is not
proof: compare the hash before and after. Why: PHASE_6E, "Live maintenance
release 2026-12-01" (a dry run committed 87 of 88 cards, because
`load_pp_card.stage_pp_entries` commits any open transaction). Scripts that
need an unchanged hash after a rollback also set `pragma cache_spill=off`.

## If a check fails

| Symptom | Do this |
|---|---|
| pre_race_backup: "already contains that night's card" | The card is already loaded, so the backup would be wrong. Stop. Restore the last `-run.bak` or ask. |
| pre_race_backup: "same sha256 as the previous card's backup" | The previous chart was not loaded. Do section A first. |
| pre_race_backup warns that the previous card has no results | The chart is late. Go on, and load it tomorrow before that night's backup. |
| load_pp_card refuses (backup missing or sha mismatch) | Something changed the DB after the backup. Rerun pre_race_backup with `--replace` only if nothing else was loaded since. Never use `--no-backup-check` on the live DB. |
| text reader is not pdfplumber, or "PP text reader error" | Clear `BENTER_PP_READER` and load again. |
| Speed: many timed cells not in the frozen pars | Stop and ask. Don't pass `--recompute-pars` on the live DB. |
| Feature build error, or a row count off by more than the card | Stop. The live table was not replaced. Restore the `-run.bak` and ask. |
| card_picks PP-reader WARNING | Re-run the load (step 2 of B), then card_picks. |
| card_picks header shows another model than `dpv1.3.2-5track-stretch` | Stop. Don't use or send the picks. Check `scripts_dpv1/dpv1.pkl` and ask. |
| card_picks header says `name matching: OFF` | Stop. Check `name_match_config.json` and that `BENTER_NAME_MATCH` is not set, then reload the card (B from the backup) and ask. |
| Chart load: `errors` > 0, `FAILED` or `CHECK FAILED` | Restore `pre-...res.bak` and ask. Don't build the card on it. |
| retrain_pipeline lists charts under "HELD" | Expected: those are chart-archive downloads. Don't add `--load-archive` unless the archive load is the planned job. |
| Chart load: `REFUSED` | Nothing was written. Read the reason: re-download a short chart; `--reload` only for a deliberate re-download over a chart; for "backup exists but the DB has changed", find out what wrote to the DB before moving the old backup aside. |

Restore = `Copy-Item <backup> scripts\racing_full.db` (close every other
program using the DB first).
