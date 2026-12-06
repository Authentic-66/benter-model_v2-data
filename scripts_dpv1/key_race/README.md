# Key race / next-out (read-only; PHASE_6D_ROADMAP "Key race study", 2026-12-06)

* `key_race_core.py` - shared definitions (class codes, registered class comparison, strong flag), read-only shadow connection (refuses the live DB).
* `key_race_report.py` - nightly handicapping report, run by hand after the card build:
  `python scripts_dpv1/key_race/key_race_report.py --date 2026-12-05` (add `--brief` for tables only).
  Writes `D:/Benter Model_v2 Data/key_race/DED_<date>_key_race.txt`. About 80 s (loads all starts).
* `key_race_backtest.py explore` - explore backtest (2022-2024) -> `explore_results.json`. `holdout` is refused until Doug's go.
Not part of the pipeline; no model input; the model stays on HOLD.
