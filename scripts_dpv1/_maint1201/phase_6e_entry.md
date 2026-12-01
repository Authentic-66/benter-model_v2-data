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
