# Feeder-track scoping for a 1.4 candidate (read-only, 2026-11-22)

Scoping only. The live model, live DB, runbook and nightly pipeline were not
changed. The live DB was opened read-only (`mode=ro`). The parse check went into
a throwaway scratch DB in the session scratchpad, which is not kept. No
Equibase requests were made.

Scripts and outputs are in `tracking/feeder_tracks_scoping/`:

| step | script | outputs |
|---|---|---|
| a | `demand.py` | `demand_charts.csv`, `demand_pp_meet.csv`, `demand_summary.json`; `lastrace_ded1118_1121.json` is the PP scan of the 4 newer cards |
| b | `supply.py` | `supply.csv` |
| c | `parse_check.py` | `parse_check.csv` |
| d | `pars.py` | `pars_coverage.csv` |

**Short answer:**
* **Who to add.** About 6% of DED starters each year last ran at a track
  not in the DB (1,586 of 25,775 since 2022; 155 of 1,882 this meet). Five
  tracks supply half of them: RP, PRM, LS, OP and CBY.
* **Charts.** All of the top 10 are on disk for 2022–2026 and nearly
  complete.
* **Parsing.** The existing parser reads them. There are three small
  parser gaps:
  * a bare "FinalTime" with no fractional times (the fair meets);
  * Fairmount's "FanDuel" header;
  * "One Mile And Forty Yards".
* **Breeds.** Arabian races carry entries, so they need the breed purge.
* **Pars.** The new tracks have no pars. Point-in-time pars (1.4 item 2)
  are the natural way to add them.
* **Size.** Loading the top 10 adds about 24,000 races and 184,000 entries
  (+56%). That is roughly a 1.25 GB file, about 1 hour of parsing, and a
  3.5–4 GB peak in the feature build. SQLite and 11.9 GB of RAM handle it.

## a. Demand: where DED starters last ran

### Sources

* **Charts.** Every DED Thoroughbred starter 2022–2026 in the live DB
  (25,775). The last-race track comes from the chart's "Last Raced" column
  (Equibase codes).
* **"Top-4".** The horse is in the model's top 4 by P(ITM) among the horses
  that ran:
  * **This meet (10/09 on):** the logged pre-race record run for each race
    (1,808 ranked starters). These span the models that ran this meet:
    1.3.0 to 10/17, 1.3.1 on 10/21, 1.3.2 after.
  * **2023 to 10/17/2026:** 1.3.2's out-of-sample fold predictions
    (`dpv1_fold_predictions.csv`, `p_fund`).
  * **2022:** no fold predictions, so no rank.
* **PP lines.** The 24 DED PP files this meet, every horse including
  scratches (1,963 horses, Brisnet codes): `chart_archive/build/inputs/lastrace.json`
  for 20 cards, plus a fresh scan of 11/18–11/21.

### Totals

| | |
|---|---|
| DED TB starters 2022–2026 | 25,775 (2022 5,520 · 2023 5,946 · 2024 4,944 · 2025 5,484 · 2026 3,881) |
| last race at a DB track | 22,885 |
| first-time starters | 1,301 |
| **last race at a track not in the DB** | **1,586 (6.2%) at 55 tracks**; share by year 5.7% · 7.0% · 6.3% · 5.7% · 6.1% |
| this meet | 155 of 1,882 starters (8.2%); **49 of them on the model's top-4 list** |
| ranked no-data starters on the top-4 list | 534 of 1,263 (42%), vs 50% for horses whose last race is in the DB |
| ITM rate, no-data vs DB last race | 40.8% vs 37.0% |

* The no-data horses are ranked lower than the rest and finish in the money
  more often. This is the same direction as the fetch test's no-data group
  (14 ITM vs 9.3 expected).
* Unparsed last races: 3 starters, all from abroad: ASC 2022, MEY 2023, HCH
  2025. Foreign codes have no race number, so the chart regex skips them.
  The KEE and CD sample charts have many such lines (MEY, LIN, DEA, LEO);
  at DED it is 3 horses in 5 years.

### Ranking (chart starters 2022–2026, not in the DB)

| # | track | starters | 2022 | 2023 | 2024 | 2025 | 2026 | this meet | top-4 (ranked) | top-4 this meet | ITM | PP last race, this meet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | RP Remington | 253 | 62 | 63 | 63 | 45 | 20 | 8 | 83 / 191 | 2 | 91 | 8 |
| 2 | PRM Prairie Meadows | 245 | 67 | 99 | 34 | 27 | 18 | 17 | 48 / 178 | 5 | 102 | 16 |
| 3 | LS Lone Star | 133 | 33 | 22 | 28 | 27 | 23 | 18 | 43 / 98 | 6 | 44 | 17 |
| 4 | OP Oaklawn | 113 | 17 | 26 | 16 | 29 | 25 | 5 | 57 / 96 | 2 | 49 | 6 |
| 5 | CBY Canterbury | 106 | 16 | 42 | 25 | 9 | 14 | 14 | 34 / 87 | 2 | 47 | 10 |
| 6 | HOU Sam Houston | 84 | 17 | 20 | 7 | 21 | 19 | 3 | 24 / 67 | 0 | 36 | 2 |
| 7 | ARP Arapahoe | 76 | 15 | 10 | 15 | 22 | 14 | 12 | 19 / 61 | 4 | 24 | 14 |
| 8 | CD Churchill | 75 | 12 | 15 | 16 | 20 | 12 | 4 | 44 / 61 | 1 | 49 | 3 |
| 9 | GIL Gillespie | 45 | 5 | 4 | 10 | 12 | 14 | 13 | 6 / 40 | 2 | 10 | 14 |
| 10 | IND Horseshoe Indy | 44 | 7 | 8 | 6 | 19 | 4 | 3 | 27 / 37 | 2 | 25 | 3 |
| 11 | DEL Delaware | 37 | 9 | 5 | 10 | 8 | 5 | 4 | 20 / 28 | 4 | 16 | 3 |
| 12 | KEE Keeneland | 34 | 7 | 7 | 7 | 10 | 3 | 2 | 9 / 27 | 1 | 19 | 2 |
| 13 | HAW Hawthorne | 30 | 6 | 8 | 7 | 8 | 1 | 0 | 10 / 24 | 0 | 10 | 0 |
| 14 | EMD Emerald | 29 | 0 | 27 | 1 | 1 | 0 | 0 | 5 / 29 | 0 | 13 | 0 |
| 15 | TP Turfway | 23 | 4 | 2 | 5 | 10 | 2 | 0 | 12 / 19 | 0 | 15 | 0 |
| 16 | **SWF Sweetwater** | 22 | 0 | 0 | 0 | 0 | 22 | **22** | 8 / 22 | **8** | 8 | 21 |
| 17 | TAM Tampa | 18 | 2 | 3 | 7 | 3 | 3 | 0 | 6 / 16 | 0 | 6 | 0 |
| 20 | **HCN** (Columbus, Nebraska?) | 14 | 0 | 0 | 4 | 3 | 7 | 7 | 1 / 14 | 0 | 1 | 6 |
| | ATO Atokad | 7 | 0 | 0 | 0 | 0 | 7 | 7 | 0 / 7 | 0 | 2 | 7 |
| | EUR Eureka | 2 | 0 | 0 | 0 | 0 | 2 | 2 | 2 / 2 | 2 | 1 | 4 (last races 2026-10-17 and 10-25) |

### By top-4 placings
* **Ranked by placings over the whole period:** RP 83, OP 57, PRM 48, CD 44,
  LS 43, CBY 34, IND 27, HOU 24, DEL 20, ARP 19.
* **This meet:** SWF 8, LS 6, PRM 5, ARP 4, DEL 4.
* **The meet is unusual.** SWF had no DED shippers at all in 2022–25. This
  meet it has 22, from its 2026 meet.

### Tracks named only in PP lines
These codes appear in this meet's PP running lines but never as a chart
last race at DED:

| code | lines | note |
|---|---|---|
| EDR | 31 | Brisnet code; not identified in this pass |
| HPO | 29 | Brisnet code; not identified in this pass |
| FPK | 3 | Brisnet's code for Fairmount Park (Equibase FAN to 2024, FP from 2025) |
| WYO | 2 | |
| PRX | 1 | Brisnet code for Parx (Equibase PRX/PHA) |
| SUN | 1 | |
| FER | 1 | |
| TIM | 1 | |

HCN (16 lines) and EUR (2 lines; 4 PP last races) appear both ways. No
European or other foreign codes appear in this meet's PP lines. "Europe" at
DED is only the 3 chart starters above.

## b. Supply: charts on disk, top 15 (+ SWF, HCN, ATO)

* **How it was counted.** A full inventory of D:, including the archive
  downloads, gives 16,001 good charts. "Expected" is the plan's race days
  from `estimate_by_track_year.csv`: exact 2023 XML days, other years
  estimated.
* **Demand on disk.** Of the specific last-race dates the DED starters
  above came from, this is how many are on disk. Most misses are 2021 dates,
  which are outside the 2022+ window.

| track | 2022 | 2023 | 2024 | 2025 | 2026 | on disk | MB | demand starters on disk | gaps |
|---|---|---|---|---|---|---|---|---|---|
| RP | 68/67 | 67/67 | 67/67 | 63/67 | 44/50 | 309 | 39 | 237/253 | misses are all 2021 |
| PRM | 83/80 | 80/80 | 79/80 | 79/80 | 78/80 | 399 | 42 | 234/245 | 2021 ×5, 2022-09-29, 2024-09-26 |
| LS | 43/42 | 42/42 | 40/42 | 41/42 | 40/42 | 206 | 29 | 108/133 | 2021 ×6; 2022-07-21..24, 2023-11-03/24, 2024-07-03/10-17/11-08 are not on disk and in no batch; also 2 charts corrupt at Equibase (2022-04-29, 2026-04-24; known_gaps, retry after 11/30) |
| OP | 68/68 | 68/68 | 71/68 | 68/68 | 56/60 | 331 | 50 | 106/113 | 2021 only |
| CBY | 65/53 | 53/53 | 54/53 | 52/53 | 51/53 | 275 | 27 | 103/106 | 2021 only |
| HOU | 30/42 | 42/42 | 45/42 | 42/42 | 42/42 | 201 | 27 | 79/84 | **2022 short**: 4 Jan–Mar 2022 dates |
| ARP | 28/36 | 36/36 | 33/36 | 30/36 | 30/36 | 157 | 12 | 68/76 | 2022-09-20/26/27, 10-04 (09-26 is in mopup_01) |
| CD | 65/58 | 57/58 | 73/58 | 77/58 | 66/48 | 338 | 61 | 66/75 | 2021 ×7; 2024-06-26/27 not on disk and in no batch |
| GIL | 8/7 | 7/7 | 8/7 | 8/7 | 8/7 | 39 | 3 | 42/45 | 2024-08-23 |
| IND | 127/116 | 116/116 | 124/116 | 123/116 | 126/113 | 616 | 89 | 42/44 | 2021 |
| DEL | 88/85 | 85/85 | 77/85 | 75/85 | 78/85 | 403 | 80 | 33/37 | 2021, 2025-09-28 |
| KEE | 34/32 | 32/32 | 33/32 | 31/32 | 34/32 | 164 | 31 | 34/34 | none |
| HAW | 0 | 0 | 0 | 0 | 0 | **0** | | 0/30 | **all pending** (unrun archive batches, paused to ≥11/27; 559 jobs) |
| EMD | 0 | 0 | 0 | 0 | 0 | **0** | | 0/29 | all pending (423 jobs) |
| TP | 0 | 0 | 0 | 0 | 0 | **0** | | 0/23 | all pending (468 jobs) |
| SWF | 16 | 16 | 18 | 18 | 18 | 86 | 6 | 22/22 | none |
| HCN | 0 | 0 | 0 | 0 | 0 | **0** | | 0/14 | **no jobs at all.** Code not verified (PLAN.md §1); 13 known dates in `extra_pp_only_tracks.csv` |
| ATO | 0 | 2 | 2 | 1 | 5 | 10 | 0.5 | 7/7 | none |

* **The top 10 by demand are all on disk** for 2022–2026: 2,871 charts,
  377 MB. They cover 93% of their own demanded starters (1,085 of 1,174),
  and the misses are nearly all 2021.
* **Ranks 13–15 (HAW, EMD, TP) have no charts.** Their jobs wait on the
  paused archive. Doug runs those, at 1 batch a day.
* **HCN needs its code confirmed** before any download.

## c. Parse check (existing parser, throwaway scratch DB)

### Setup

* Ten charts per track, two per year at the 1/3 and 2/3 points of each
  year's dates. ATO and FP had only 7 to pick from.
* They were copied to the scratchpad and loaded with the existing loader
  into a new scratch DB:
  `scripts/db_loader.py pipeline --db <scratch>/parse_check.db --schema scripts/db_schema.sql --pdf-dir <scratch>/pdfs --cache <scratch>/cache`.
* DED and EVD were included as controls (known-good tracks).
* **174 PDFs, 171 loaded, 3 skipped, 0 errors, 1,540 races, 9,525 entries,
  in 229 s** (45.7 charts a minute, parse and load together).

| track | charts ok | races | TB | QH | other | TB entries | entries = field | no final time (TB) | no distance | last race parsed | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| RP | 10/10 | 90 | 90 | 0 | | 737 | 100% | 0 | 0 | 100% | clean |
| PRM | 10/10 | 105 | 70 | 35 | | 448 | 100% | 0 | 0 | 100% | QH races: header only, 0 entries |
| LS | 10/10 | 92 | 92 | 0 | | 734 | 100% | 0 | 0 | 100% | clean (the spring TB meet) |
| OP | 10/10 | 99 | 83 | 0 | NULL 16 | 702 | 100% | 0 | 0 | 99.9% | 16 races, no horse table, breed NULL, 0 entries |
| CBY | 10/10 | 83 | 69 | 14 | | 448 | 100% | 0 | 0 | 100% | turf 27 races |
| HOU | 10/10 | 90 | 83 | 0 | **Arabian 6** | 671 | 100% | 0 | 0 | 100% | **Arabian races carry entries** |
| ARP | 10/10 | 79 | 64 | 15 | | 396 | 100% | 0 | 0 | 100% | 1 stakes race with 0 entries |
| CD | 10/10 | 96 | 96 | 0 | | 807 | 100% | 0 | 0 | 99.5% | foreign last races (MEY, LIN, GAR) |
| GIL | 10/10 | 104 | 24 | 72 | Mixed 6, **Arabian 2** | 199 | 100% | **24 of 24** | 0 | 100% | see below |
| IND | 10/10 | 100 | 63 | 27 | NULL 10 | 473 | 100% | 0 | 0 | 100% | |
| DEL | 10/10 | 83 | 69 | 0 | NULL 14 | 458 | 100% | 1 | 0 | 100% | |
| KEE | 10/10 | 96 | 96 | 0 | | 865 | 100% | 0 | 0 | 98.3% | foreign last races (DEA, LEO, ASC…) |
| SWF | 10/10 | 108 | 22 | 73 | NULL 13 | 154 | 100% | **22 of 22** | 0 | 100% | see below |
| ATO | 7/7 | 23 | 23 | 0 | | 109 | 100% | **16 of 23** | 0 | 100% | hand-timed; 298 "row unparsed" warnings (FinalTime/Run-Up/WPS lines read as rows) |
| FP | **4/7** | 31 | 31 | 0 | | 214 | 100% | 1 | 0 | 100% | **3 FAN charts skipped** (see below) |
| TAM | 10/10 | 91 | 91 | 0 | | 745 | 100% | 0 | **15** | 100% | "One Mile And Forty Yards" not parsed |
| DED (control) | 10/10 | 87 | 87 | 0 | | 699 | 100% | 0 | 0 | 100% | |
| EVD (control) | 10/10 | 83 | 82 | 0 | NULL 1 | 609 | 100% | 0 | 0 | 100% | |

Odds, jockey, trainer, weight and pace calls were present on 100% of TB
entries at every track. Beaten lengths are missing on 13–19% of non-winners
everywhere (ATO 27%), the same as the DED control (14%).

### Format differences found

1. **Final time lost when a chart has no fractional times** (GIL, SWF; most
   of ATO).
   * The chart prints a bare `FinalTime:1:19.46`.
   * The parser only reads the final time from a
     `FractionalTimes: … FinalTime:` line (`_parse_fractionals`).
   * So those races get no final time, and therefore no speed figure. The
     2023 XMLs do have winning times for these races.
   * **Fix:** a fallback regex for a bare `FinalTime:`. This is a parser
     change, so it needs re-parse checks on the existing tracks: their
     output must be identical.
2. **Fairmount 2022–2024 (FAN) charts are skipped as "not a result chart."**
   * The race header reads `FanDuelSportsbookandHorse Racing - August 6, 2022 - Race 1`.
   * It is mixed case, and `_HEADER_RE` only matches an upper-case track
     name, so no race is found.
   * The FP charts from 2025 on parse. (The skipped 2024-06-25 chart
     opens with race 1 cancelled for weather.)
   * **Fix:** a header alias. Fairmount's demand is small (13 starters).
3. **TAM "One Mile And Forty Yards"** is not in the distance parser, so 15 of
   91 sample races have no distance. TAM is outside the top 15, but the
   same parser gap would hit any 1m40y race.
4. **Non-Thoroughbred races.**
   * **QH, Mixed and NULL-breed races** load as race headers with 0 entries
     ("horse table header not found"). They are harmless, but they still
     need deleting.
   * **Arabian races load with entries** (HOU 6 of 90, GIL 2). The breed
     purge must name them explicitly, as for the GP Arabian race (breed
     filter lesson).
   * **Breed mix in the sample (controls included):** TB 1,235, QH 236, NULL 55, Mixed 6,
     Arabian 8.
   * **TB share of races:** RP, LS, CD, KEE, TAM 100%; PRM 67%; IND 63%;
     GIL 23%; SWF 20%.
5. **Foreign last races** (no race number in the code, e.g. `26Mar22MEY16`)
   are not matched by the last-race regex. They are common at KEE and CD,
   and rare at DED.
6. **Horse identity is by normalised name only** (`get_or_create_horse`).
   With 10 more tracks, same-name collisions between different horses
   become more likely. Audit this in the scratch load: same name, different
   sire or dam, or two starts on one day.

## d. Pars

* **Why new pars are needed.** The frozen `pars-v1-20261108` has cells only
  for the 8 DB tracks (354 fine, 114 coarse). Every new track needs its own
  cells. Without them, its races get no speed figure, so `last_race_speed_figure`,
  track bias and the class/cross-track terms stay blank for exactly the
  shipper horses this is meant to help. The par never borrows from another
  track.
* **The cell rule** (`speed_figures_dpv1`):
  * fine = (track, surface, distance, condition), at least 20 races;
  * coarse = (track, surface, distance), at least 10 races.
* **Source of these counts.** From the 2023 chart XMLs: TB races with a
  winning time, by cell. They are scaled to 2022–26, and to a 2022–24
  history window, by the number of charts on disk per year.

| track | TB races 2023 | est. 2022–26 | coarse cells (2023) | coarse cells ≥10, 2022–26 | fine ≥20, 2022–26 | races with a par, 2022–26 | **with 2022–24 history only** | main cells |
|---|---|---|---|---|---|---|---|---|
| IND | 983 | 5,220 | 11 | 11 | 29 | 100% | 99.7% | D6f, D5.5f, T1m, D1m70y |
| CD | 575 | 3,410 | 20 | 20 | 19 | 100% | 99.0% | D6f, D1 1/16, D7f |
| OP | 654 | 3,183 | 8 | 5 | 14 | 99.4% | 99.4% | D6f (378), D1 1/16, D1m |
| DEL | 680 | 3,224 | 19 | 15 | 26 | 99.1% | 97.4% | |
| RP | 605 | 2,790 | 14 | 12 | 19 | 99.5% | 99.5% | D6f, D5.5f, D1m |
| PRM | 556 | 2,773 | 8 | 7 | 11 | 99.8% | 99.8% | D6f, D5.5f, D1m |
| CBY | 396 | 2,055 | 14 | 14 | 13 | 100% | 98.2% | D6f, T1m, D1m, T7.5f |
| LS | 379 | 1,859 | 16 | 13 | 14 | 99.2% | 99.2% | |
| HOU | 360 | 1,723 | 14 | 11 | 12 | 98.9% | 98.9% | |
| KEE | 302 | 1,548 | 15 | 13 | 16 | 99.3% | 98.7% | |
| ARP | 231 | 1,007 | 8 | 6 | 6 | 98.7% | 98.7% | D5.5f, D6f, D7f |
| SWF | 54 | 290 | 5 | 4 | 4 | 98.1% | 98.1% | D5.5f |
| GIL | 16 | 89 | 4 | 3 | 2 | 93.8% | **75%** | D4f, D5.5f |
| ATO | 6 | 30 | 1 | 1 | 1 | | | |
| HAW / EMD / TP | 527 / 431 / 579 (2023) | no charts | 13 / 8 / 8 | | | | | |

* **Enough races for pars.** Every top-10 track except GIL has enough
  races. With three years of history (2022–24), 98–100% of its timed races
  fall in a cell that has a par. GIL, SWF and ATO are tiny meets:
  * a handful of races a year;
  * GIL's 4-furlong races are a cell no other track uses;
  * GIL's figures would be thin even after the final-time parser fix.
* **These counts are an upper bound for GIL, SWF and ATO.** The PDF parser
  loses their final times today (c.1). The XML counts assume the fix.
* **Tie to 1.4 item 2 (point-in-time pars).**
  * Adding tracks means a new par set whichever way the par policy goes.
  * Under the frozen policy, a `pars-v2` freeze would take whole-corpus
    medians over the new tracks. That is the same mild look-ahead the
    overlay test flagged (section 1), now on 10 more tracks.
  * Under point-in-time pars (item 2), each race's par uses only races
    before its date, so the new tracks are clean from the start. The cost
    is a burn-in: until a cell has 10 or 20 earlier races there is no
    figure. With charts only from 2022, roughly the first season at each
    track has thin or missing figures.
  * The scoring window should therefore start in 2025 or later, with
    2022–24 as history. The "with 2022–24 history only" column is that
    case.
  * **Recommendation:** build item 2 first and give the feeder tracks pars
    through it. Do not freeze a `pars-v2`. That way items 2 and 4 cost one
    par rebuild and one retrain, not two.
  * The cell-minimum and fine/coarse fallback need point-in-time versions
    either way (item 2's own note).
* **Track-condition codes.** The XMLs and the PDF parser use different
  condition codes (FT/MY vs "Fast"/"Muddy"). The fine-cell counts above
  are from the XML codes, so they are approximate.

## e. Size and build time: top 10 feeders 2022–2026 in a scratch copy

The top 10 are RP, PRM, LS, OP, CBY, HOU, ARP, CD, GIL and IND.

| | today (live) | added | after |
|---|---|---|---|
| charts | (8 tracks) | 2,871 (377 MB of PDFs, all on disk) | |
| TB races | 42,856 | about 24,100 (XML-scaled) | about 67,000 |
| entries | 326,828 | about 184,000 (6.2–8.5 per race; PRM, ARP and CBY have small fields) | **about 511,000 (×1.56)** |
| DB file | 797 MB (≈2.4 KB per entry, all tables) | about 450 MB | **about 1.25 GB** |

**Time, measured or scaled from measured steps:**

| step | estimate | basis |
|---|---|---|
| parse + load 2,871 charts | **about 63 min** | 45.7 charts/min in the parse check; the JSON cache makes a re-load fast |
| breed purge + checks | minutes | SQL |
| speed figures | under 10 s | 4 s at 326k entries (PHASE_7) |
| feature build (full) | **about 4–5 min** | 155–165 s at 326k entries, scaling about linearly |
| retrain (5-track fit + 4 folds) | **about 3–5 min** | arm s1 took about 1.5 min on 179k fitted starters. If feeders are also fitted, the fitted rows rise to about 360k |
| out-of-sample rerun + analysis (as 11/20) | about 15–20 min | |

**Memory.** The feature build peaks at 2.34 GB today, at the `to_sql` write
of the 132-column frame. Linear scaling gives **about 3.5–4 GB** at 511k
entries. The machine has 11.9 GB, with 4.7 GB free at the time of this check.
PHASE_7 puts the tight point at about 25 tracks (0.8M entries).
* **This load fits.** Close other heavy programs during the build. Do not
  run it alongside a card night.
* **SQLite is not a limit** at 1.25 GB for a single user (PHASE_7).
* **Disk.** About 1.3 GB for the scratch copy, plus a backup, plus a 2–3 MB
  JSON cache per 100 charts. D: has 747 GB free.

**Larger scopes.** Adding ranks 11–15 (DEL, KEE, plus HAW, EMD and TP once
downloaded) adds about 12,000 more races and 95,000 entries, to about
605k. That is still under PHASE_7's 25-track mark.

**A lean option.** RP, PRM, LS, OP, CBY, ARP and SWF together cover 948 of
the 1,586 no-data starters (60%), and this meet's top movers. That is about
14,000 races and 105,000 entries, against the top 10's 24,000 races,
mostly because it leaves out IND and CD.
* **IND and CD are the two biggest data loads** in the top 10 (5,220 and
  3,410 races), and they supply only 44 and 75 starters.
* **They are better kept as a second arm,** not left out entirely.

## f. Proposed plan (each step in a scratch copy; nothing live)

Each step ends at a checkpoint for Doug. Effort is Claude working time; the
compute time is in section e.

| # | step | what | done when | effort |
|---|---|---|---|---|
| 0 | **Decisions (Doug)** | Which tracks: top 10, lean 7, or both as arms. Whether feeders are history only or also fitted. Par route: item 2 first (recommended). Test window: suggest 2025-01-01 on, history 2022–24. Pre-register the comparison metrics and pass mark before any result is seen. | written into PHASE_6D_ROADMAP 1.4 | Doug |
| 1 | **Parser fixes**, behind a version bump | (a) bare `FinalTime:` fallback; (b) FanDuel/Fairmount header alias; (c) "One Mile And Forty Yards"; (d) optional: foreign last-race codes. **Re-parse every live-DB chart into a scratch DB and require identical output** for the 8 tracks before using the new parser anywhere. | identical re-parse on live tracks; GIL/SWF final times present | 0.5–1 session |
| 2 | **Scratch DB** | Byte copy of `racing_full.db` (sha256 recorded). Load the chosen tracks' 2022–26 charts with `db_loader pipeline --db <scratch>` (never the live path, never `retrain_pipeline --execute`). Purge non-TB races (QH, Mixed, NULL and **Arabian**, explicitly). Load log + per-track counts vs `supply.csv`. | counts match; 0 non-TB entries | 0.5 session (+1 h compute) |
| 3 | **Data checks** | Per track: field size = entries, final time, distance, surface, odds, payouts. Horse-name collision audit (same name, different pedigree). **Link check:** for each DED no-data starter in `demand_charts.csv`, is the last race now in the DB under the same horse id? Target ≥ 95% for 2023+. Re-run `missing_last_race_tally.py` logic on the scratch copy. | link rate reported; collisions listed | 0.5 session |
| 4 | **Point-in-time pars (1.4 item 2)** | Implement as-of-date pars (fine/coarse/minimums as of each date) in a scratch branch of `speed_figures_dpv1`. Report figure coverage by track and year, and the burn-in. **Validation:** on the 8 existing tracks, point-in-time figures vs frozen for 2025–26 (distribution, correlation), and an OFF switch that reproduces frozen pars exactly. | coverage table; OFF reproduces | 1–1.5 sessions |
| 5 | **Feature build + shipper measurement** | Full feature build on the scratch copy (start-of-day item 5 applied). Before any retrain, measure on DED no-data starters with the **live 1.3.2** model: how their inputs change (last-race figure present, days off, connections), and P(ITM) log loss / Brier / #1 ITM on scored DED races, DB-as-is vs scratch. This shows whether data alone moves anything; the 11/14 fetch test says expect little or worse without a retrain. | before/after table | 0.5 session |
| 6 | **1.4 candidate retrain** | Same feature set, retrained on the scratch copy (items 2, 4, 5; items 1 and 3 only if Doug bundles them, as the roadmap says). Arms in their own directories: (A) feeders as history only; (B) feeders also fitted; plus a **control** retrained on the same copy without the feeder charts, so the feeder effect is separate from the par/item-5 effect. | 2–3 pickles + folds, sha256 recorded | 1 session (+15 min compute) |
| 7 | **Out-of-sample comparison vs 1.3.2** | (a) Fold metrics on the pre-registered window: #1 ITM, P(ITM) log loss, Brier, overall and for **DED no-data shippers** (the target group), with paired tests. (b) **DED paired comparison** on the logged cards (same starters; as `DED_paired_comparison_2026-11-01.md`). (c) **Overlay test rerun** (sections 2, 5, 6 of `overlay_test.md`) on the same 1,055 races plus the new tracks' 2026 races: rules A/B, the blend vs tote, the high-confidence place check. (d) The two-group missing-last-race tally under the candidate. | report + plain reading | 1–1.5 sessions |
| 8 | **Decision (Doug)** | Promote, hold, or a second arm. Any promotion goes through the usual PHASE_6E input-change entry and the live load of the feeder charts, which is a separate step with its own backup and the load-with-the-commit rule. | | Doug |

**Total: about 5–7 Claude sessions,** plus Doug's decisions at steps 0 and
8. Most of the compute fits within a session.

### Sequencing notes
* **Timing.** None of this needs the live DB until step 8, so it doesn't
  touch the high-confidence test or the side-by-side streak. Do steps 2–7 on
  days without a card, or after the night's work.
* **Downloads.** Steps 1–7 need no downloads for the top 10 or the lean 7.
  HAW, EMD and TP wait for the archive to resume (≥11/27, 1 batch a day,
  Doug).
* **HCN** needs its code confirmed and its own job list first.
* **What to expect.**
  * The overlay test (section 3) argued that more tracks mainly tighten the
    intervals around the same answer on pricing.
  * The feeder load is aimed at a different, measured problem: the no-data
    shippers' calibration gap.
  * Judge it on the target group first (step 7a/7d), not on overall ROI.

---

## Feeder tracks: build log

Decisions (Doug, 2026-11-22) are in `PHASE_6D_ROADMAP.md`, 1.4 item 4,
"DECISIONS 2026-11-22": top 10 tracks 2022–26, history only, point-in-time
pars first, parser gaps and breed issue fixed before loading, and the
pre-registered pass mark. Everything here runs on scratch copies. The live
parser, live DB, model, runbook and nightly pipeline are unchanged.

### Step 1: parser fixes (2026-11-22) — fixes work; identity check NOT met, decision needed

**What was built** (`scripts_dpv1/candidate_1_4/`):
* `equibase_pdf_parser_cand.py`: a copy of `scripts/equibase_pdf_parser.py`
  (0.1.0, sha256 `736efc72…`, untouched; the nightly loader imports it) with
  three changes, version `0.2.0-cand1.4`:
  * (a) bare `FinalTime:` fallback when the `FractionalTimes … FinalTime:`
    pattern does not match;
  * (b) race-header alias for Fairmount 2022–24, "FanDuel Sportsbook and
    Horse Racing";
  * (c) "Forty" as a distance word ("One Mile And Forty Yards" = 1,800 yd).
  * Optional item (d), foreign last-race codes, was not done (3 DED starters).
* `load_with_candidate.py`: runs the unchanged `db_loader` with the candidate
  parser. It refuses the live DB path and refuses a cache written by
  another parser version. The loader reuses cached JSON by sha256 without
  checking the parser version, so every candidate load needs a new cache
  directory.
* `purge_non_tb.py`: the breed fix. It works on the named feeder tracks
  only and runs as a dry run unless `--execute` is given. It purges
  QuarterHorse, **Arabian** and Mixed races with their entries, and NULL-breed
  races that have no entries. NULL-breed races **with** entries are kept and
  listed for review. In the live DB the only ones are two GP TB stakes whose
  "Thoroughbred" wrapped onto the next line, which a positive TB-only filter
  would wrongly delete. It deletes the whole dependency chain, as
  `db_loader.purge_day` does.
* `reparse_identity.py`: extracts each chart's text once, runs both
  parsers on it, and compares the output with `parser_version` dropped.

**Feeder sample (the 174 scoping charts).** The comparison is in
`out/feeder_sample_changes.csv`. Every change goes from missing to a value:
* bare final times: GIL 26, SWF 22, ATO 16, DEL 1 races;
* FAN: 3 charts now parse (23 races, 14 of them TB);
* TAM: 15 races now have a distance (1,800 yd).

A scratch load with the candidate (`out/sample_load_pipeline.log`) gave
**174 of 174 charts loaded, 0 skipped** (was 171 and 3), 1,563 races and
9,614 entries, in 314 s. The purge removed 313 races and their 57 entries
(the Arabian races: 8 races, 57 entries; plus QH, Mixed and empty NULL
races). Afterwards the feeder tracks have **0 non-TB entries**, and **0 TB
races without a final time or distance**. FAN loads as track code `FAN`,
separate from `FP`; it needs a code alias if Fairmount is ever loaded. It is
not in the top 10.

**Identity re-parse on the live DB's 4,959 charts** (`out/live_reparse_identity.csv`,
1,898 s):
* **4,548 identical, 411 different.**
* Fixes (b) and (c) change nothing on any live chart.
* **Every difference is fix (a): 580 TB races gain a final time**
  (`out/live_changed_races.csv`): GP 283, MNR 110, LAD 109, EVD 31, DED 30,
  FG 10, CT 7, spread over 2019–2026. No other field changes, and no entry
  rows change.
* **Why they lack one today.** The live parser's FractionalTimes pattern
  accepts only digits, so the final time is lost:
  * when any fraction prints as `N/A` (474 races, e.g.
    `FractionalTimes:24.72 48.83 N/A FinalTime:1:21.36`);
  * when there is no fractions line at all (106 races: 105 MNR two-furlong
    races, 1 GP).
* **What it costs live.** These are 580 of the live DB's 594 TB races with no
  final time. Their **4,391 entries have no speed figure today** (all 4,391
  rows in `computed_speed_figures_dpv1` are NULL).
* **The recovered times are the chart's own.** For the 458 races with a
  same-track/surface/distance cell, time ÷ cell median: median 1.004, 5–95%
  0.978–1.041. Only 12 fall outside 0.97–1.06, e.g. a LAD chart that prints
  a final time slower than its time from the gate.

**So step 1's "done when" (identical output on the live tracks) is not met.**
Fix (a) cannot be identical on live charts without being switched off for
them. **Doug to choose:**
1. **Keep fix (a) everywhere (recommended).** The 580 live-track races get
   final times, and so figures, in the 1.4 candidate. This is a second
   input change on live tracks. It needs its own PHASE_6E entry, and the
   step-6 **control arm must use the same parser**, so that the feeder effect
   stays separate from it. The point-in-time par rebuild (item 2) changes
   every figure anyway, so this does not add a retrain.
2. **Gate fix (a) to the feeder tracks.** The live tracks stay identical and
   the gap stays. That is simpler to compare, but it keeps a known data
   defect, and the feeder tracks get a rule the live tracks don't.
3. **Narrow fix (a)** to "no FractionalTimes line" only. That covers GIL,
   SWF and ATO and still changes 106 live races (MNR 105, GP 1), so it is not
   identical either.

Once Doug chooses, step 1 is finished by re-running `reparse_identity.py`:
either all 4,959 identical (option 2), or the 580 listed races as the only
differences (option 1). Then comes step 2, the scratch DB and the top-10
load (about 1 hour of compute).

#### Step 1 closed, 2026-11-22: option 1 (Doug), plausibility and identity checks pass

* **Doug's decision.** Option 1: keep fix (a) on all 8 live tracks in the 1.4
  candidate.
  * The live parser stays untouched. The fix lives only in `candidate_1_4/`.
  * The control arm uses the same candidate parser.
  * PHASE_6E entry: "Input change (1.4 candidate only, NOT live),
    2026-11-22".
* **Harness fix.** The first run's per-race detail keyed races by list
  position. It now keys them by race number. Chart-level statuses were not
  affected. `out/live_changed_races.csv` was rebuilt from a keyed rerun of
  the 411 charts.
* **Plausibility of the 580 recovered times.** Outputs are
  `out/plausibility_races.csv`, `plausibility_groups.csv` (61
  track/surface/distance groups, with median, min and max ratio),
  `plausibility_spot_checks.csv` and `plausibility_hand_timed.csv`.
  * **Against the group's timed live races:** 459 races. For the 121 races
    whose group has fewer than 5 timed live races (mainly MNR two-furlong,
    105), the group is the recovered races themselves.
  * **Ratio to the group median:** median 1.003, min 0.948, max 1.460.
  * **2023 XML WIN_TIME:** 29 of 29 match.
  * **Printed final time:** 15 of 15 spot checks match, re-read with
    `extract_words`, including 5 MNR two-furlong races.
  * **|z| > 3: 21 races, all kept.**
    * Hand-timed GP turf, all-weather and yielding races: 13.
    * Wet dirt: DED 2021-11-11 R5 (muddy) and EVD 2022-04-13 R8 (sloppy).
    * Two fast MNR two-furlong races (21.2 s, consistent with their gate
      times).
    * LAD 2022-07-17 R5: fast, 54.71 for about 5 furlongs on turf.
    * MNR 2026-08-09 R6: 1¾ miles, but its distance doesn't parse, so it
      gets no figure.
    * **LAD 2022-07-16 R3: likely chart misprint** (final 1:39.91 against a
      time from the gate of 1:31.10, z 6.2). Doug to decide whether to keep
      it; it is not dropped.
  * **Hand-timed:** 255 of the 580 (GP 245), median ratio 1.0043, against
    1.0038 for the electronically timed ones.
* **Identity rerun, all 4,959 live charts** (1,459 s):
  * **4,548 identical** (the same 4,548 as the first run) and **411
    different**.
  * The race-level differences are **exactly the 580 listed races**: GP 283,
    MNR 110, LAD 109, EVD 31, DED 30, FG 10, CT 7.
  * Each one is final time NULL → value. **No other field changes and no
    entry row changes.**
* **Next: step 2.** Scratch copy of the DB, load the top 10's 2,871 charts
  with `load_with_candidate.py` (new cache directory), `purge_non_tb.py`,
  then count checks against `supply.csv`.

#### Session end, 2026-11-22: where to resume

* The step 1 report went to Doug on 11/22: the plausibility results and the
  identity rerun above. **Step 2 has not started.** It waits for Doug's go-ahead.
* **Open for Doug:** keep or drop LAD 2022-07-16 R3 (likely chart misprint).
  It is kept until he decides.
* **When step 2 starts:**
  * copy `scripts/racing_full.db` to a scratch path whose name is not
    `racing_full.db`;
  * `python -I scripts_dpv1/candidate_1_4/load_with_candidate.py pipeline --db <scratch> --schema scripts/db_schema.sql --pdf-dir <top-10 chart dir> --cache <NEW empty dir>`;
  * `purge_non_tb.py <scratch> RP PRM LS OP CBY HOU ARP CD GIL IND` (dry run
    first, then `--execute`);
  * count checks against `feeder_tracks_scoping/supply.csv`.
* The load is about an hour of parsing. Run it on a night with no DED card
  (the next card is Tue 11/24).
* Unchanged: the live parser, DB, model, runbook and nightly pipeline. Nothing
  is pushed. `DED_Picks.xlsx` and the `.bak.partial` file are Doug's and stay
  untouched.

### Step 2: scratch load of the top 10, 2026-11-23

**Doug's go-ahead, 11/23.** Scratch copy only; the live DB, parser, model,
runbook and nightly pipeline are unchanged.

* **Setup.**
  * Charts: a fresh D: inventory (`inventory.py --include-downloads`,
    16,001 good) gives **2,871 track-dates** for the top 10 in 2022–26, the
    same as `supply.csv`, with exactly one file per date. They were copied
    under their Equibase names (manifest: `candidate_1_4/out/step2_manifest.csv`).
  * DB: `scripts/racing_full.db` copied with the SQLite backup API, opened
    read-only (43,906 races, 326,828 entries before the load). The plan said
    a byte copy; the backup API gives the same content without touching the
    live file. Live DB sha256 `e909b393683db4bd7d09ecea5dbae9075235feaa448cb6a4cb0a564ca6eb6e0b`,
    last modified 2026-11-21 20:54, unchanged by this step.
  * `load_with_candidate.py pipeline` (0.2.0-cand1.4) with a new cache.
    Durable copy of the result: `D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_step2.db`
    plus `cache_cand/` (outside the repo, 1.3 GB). Run time 65 min.
* **A first run was thrown away.** I had copied the charts with a date prefix
  on the file name. The parser takes the track code and date from the file
  name, so the feeders loaded under the header's first two letters (RE, PR,
  CH, OA, LO, SA, HO, AR, CA, GI) and the purge found nothing. The DB copy,
  cache and copies were deleted and the load rerun with the original names.
  `load_with_candidate.py` now refuses any PDF whose name gives no track
  code or date (tested on a renamed copy).
* **Load: 2,867 ok, 0 skipped, 4 failed.** 26,817 races, 179,034 entries,
  137,683 exotics. The 4 failures are damaged PDFs, not parser errors
  (`pdfminer` cannot decode them; added to `chart_archive/known_gaps.csv`):

  | chart | problem |
  |---|---|
  | CD 2025-05-31 | page 4 of 6: bad Ascii85 stream |
  | OP 2023-04-01 | does not open ("Unknown filter") |
  | OP 2024-03-28 | page 1 of 3: bad Ascii85 stream |
  | PRM 2024-05-18 | does not open |

* **Purge (`purge_non_tb.py`, dry run then `--execute`):** 3,764 races and
  976 entries.
  * Before: TB 23,052 races / 178,051 entries; QH 2,887 / 0; Arabian 144 /
    976; Mixed 16 / 0; NULL 718 / 7.
  * Purged: all QH, Arabian and Mixed races, and the 717 empty NULL-breed
    races (with 16,162 exotic rows). No derived rows existed yet.
  * **Kept for review: HOU 2026-03-21 R8** (7 entries), the Texas
    Thoroughbred Association Oaks. "Thoroughbred" wraps onto the next line,
    the same pattern as the two GP stakes in the live DB, so its breed is
    NULL. Left as it is, like those.
  * After: the feeder tracks hold only TB races, plus that one race.
* **LAD 2022-07-16 R3 dropped (Doug, 11/23).** Listed in
  `candidate_1_4/excluded_races.csv` with the reason; `apply_exclusions.py`
  removes it from a scratch DB (1 race, 8 entries, 5 exotics and its derived
  rows; 16 `feature_input_hashes` rows still point at it, as purges leave
  that table).
  * **Misprint:** About 7½ f turf, firm, hand-timed, run-up 25 ft. The chart
    prints FinalTime 1:39.91 and TimefromGate 1:31.10. A final time 8.81 s
    slower than the gate time is impossible. The gate time matches the par.
  * **Pars:** the live DB stores NULL for its final time (N/A fractions), so
    live pars and the frozen pars are unaffected. Under the candidate parser
    it would move the LAD turf 1650-yd firm par from 90.900 to 90.905 s
    (n 185 → 186) and the coarse par from 90.965 to 90.980 s (n 198 → 199).
    The real harm was to its own 8 starters' figures, about 9 s slow.
  * **Re-apply after any re-load** of LAD with the candidate parser (e.g. the
    control arm's re-parse).
* **Counts against `supply.csv`** (`candidate_1_4/count_check.py`,
  `out/step2_counts.csv`): **every track-year matches** except the 4 damaged
  charts (PRM 2024, OP 2023, OP 2024, CD 2025 one short each).

  | track | charts | days loaded | TB races | TB entries |
  |---|---|---|---|---|
  | RP | 309 | 309 | 2,774 | 21,500 |
  | PRM | 399 | 398 | 2,748 | 17,574 |
  | LS | 206 | 206 | 1,791 | 14,123 |
  | OP | 331 | 329 | 3,040 | 27,446 |
  | CBY | 275 | 275 | 2,030 | 13,843 |
  | HOU | 201 | 201 | 1,618 | 12,696 |
  | ARP | 157 | 157 | 882 | 5,437 |
  | CD | 338 | 337 | 3,288 | 27,121 |
  | GIL | 39 | 39 | 78 | 595 |
  | IND | 616 | 616 | 4,803 | 37,716 |
  | **total** | **2,871** | **2,867** | **23,052** | **178,051** |

  Whole scratch DB after purge and exclusion: 66,958 races, 504,878 entries
  (= before + loaded − purged − excluded). Integrity check ok, 0 foreign-key
  violations.
* **TB races at the feeders with gaps** (the 174-chart sample showed none):
  * **No distance: 35** (CD 27, OP 5, CBY 1, LS 1, PRM 1). The distance words
    "One And One Fourth Miles" (29, every Kentucky Derby and Oaks-day 1¼),
    "One And Three Fourth Miles" (OP, 5 Arkansas Derby-day races) and "One
    And Thirteen Sixteenth Miles" (1) do not parse: "Fourth" and "Thirteen"
    are not in the word table. Times are present; they just get no par or
    figure. **The live DB has the same gap: 36 TB races** (ELP 18, MNR 11,
    GP 5, DED 1, LAD 1). A fix is a candidate parser change and needs its
    own identity rerun; not done in this step.
  * **No final time: 4.** IND 2023-05-31 R7–R9 have no horse table (0
    entries; header-only TB rows, harmless). CBY 2022-09-14 R4 (9 entries):
    the `FinalTime:` line is unparsed.

#### Where to resume (after step 2)

* **Step 2 pass mark** ("counts match; 0 non-TB entries"): counts match
  except the 4 damaged charts; 0 QH/Arabian/Mixed entries; the only
  non-"Thoroughbred" label left is the HOU 2026-03-21 R8 stakes (NULL breed,
  really TB, 7 entries).
* **Next: step 3, data checks**, on
  `D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_step2.db`: field size =
  entries, time/distance/surface/odds/payouts per track; horse-name collision
  audit; link check of DED no-data starters' last races (target >= 95% for
  2023+); missing-last-race tally logic on the scratch copy. Then step 4,
  point-in-time pars. Each waits for Doug's go-ahead.
* Open for Doug: whether to fix the "Fourth"/"Thirteen" distance words in
  the candidate before pars (35 feeder + 36 live races; needs an identity
  rerun), and whether the 4 damaged charts are worth a re-download.

### Step 3 and the distance-word fix, 2026-11-23

**Doug, 11/23:** go-ahead for step 3; fix every distance text the parser
can't convert, before the pars; give the 4 damaged charts' names and URLs.
Scratch copy only.

#### Distance words: candidate parser 0.2.1-cand1.4 (fix (d))

* **Scan.** Every distance text on file: all races in the live DB plus every
  race in the feeder parse cache, including the races the purge removed. 125
  distinct texts. 106 converted correctly (every one checked against its
  yards). **19 did not convert:**
  * miles: "One And One Fourth Miles" (TB, CD/ELP/GP/MNR/DED/LAD/PRM/CBY),
    "One And Three Fourth Miles" (OP, MNR), "One And Thirteen Sixteenth
    Miles" (LS);
  * Quarter Horse / Arabian yard counts: "One Hundred" up to "One Thousand"
    Yards (13 forms; FG QH races in the live DB, and feeder QH/Arabian races).
* **Separate class, not a distance-word problem:** 1,615 races with no
  distance text at all (898 live, 717 feeder). **All are cancelled races**
  (the page says "Cancelled" under the race header; checked on every chart
  in the rerun).
* **Fix:** "Fourth", numerators Thirteen to Fifteen and the tens added to the
  word table; a cardinal-number path (Hundred/Thousand) that runs only when
  one of those words is present. Version 0.2.1-cand1.4; the live parser is
  untouched. After the fix all 125 texts convert, and the 106 that converted
  before give the same yards.
* **Identity reruns** (`reparse_identity.py`, new `--base`/`--out-name`
  options and a cancelled-race check; `out/live_vs_cand021.csv`,
  `out/feeder_cand020_vs_021.csv`):
  * **Live DB charts, live parser vs 0.2.1:** 4,959 charts, 4,500 identical.
    The differences are the 580 known final times and **185 distance gains**
    (FG 149 QH races with no entries; TB: ELP 18, MNR 11, GP 5, DED 1,
    LAD 1). **No other field changes.**
  * **Feeder charts, 0.2.0 vs 0.2.1:** 2,867 charts (4 damaged), 1,718
    identical; **2,939 distance gains** and nothing else. Most are QH /
    Arabian races the purge removes; **35 are TB** (CD 27, OP 5, CBY 1,
    LS 1, PRM 1).
  * **TB races gaining a distance: 71** (35 feeder + 36 live).
* **Scratch DB updated without a re-load** (`apply_distance_fix.py`):
  distance_yards set from the stored distance text for the 220 races the
  candidate now converts (71 TB with entries, 149 FG QH without). No TB
  race with entries is left without a distance. Note: the durable
  `cache_cand/` holds 0.2.0 JSONs; any re-load needs a new cache (the loader
  refuses a mixed one).

#### Step 3: data checks (`candidate_1_4/step3_checks.py`, outputs `out/step3_*`)

* **A. Per track, TB races 2022+** (`step3_A_track_checks.csv`):
  * field size = number of entries in **every** feeder race;
  * no final time: 4 (IND 2023-05-31 R7–R9 cancelled-style header rows with
    0 entries; CBY 2022-09-14 R4); no distance: 0 after the fix; no surface:
    0; final odds missing: 1 entry (HOU);
  * **win payout missing: PRM 123 of 2,748 races (4.5%)**, ARP 24, CBY 18,
    IND 17, LS 11, CD 10, RP 8 (live tracks 1–32). Cause: a pre-existing
    parser rule lines the W/P/S amounts up from the right. When a race's
    mutuel table has only Win and Place columns and the winner shows one
    amount, that amount is filed as the PLACE payout (PRM 2022-05-13 R6:
    Rome $2.40 to win, stored as place). Final odds are present, so features
    are unaffected; payout-based ROI tests are. Not fixed (parser change).
  * DQs: races where the win payout went to a horse not first across the
    line are counted separately (`win_paid_not_first`; PRM 2022-05-13 R4).
  * **TB races loaded with 0 entries: 11 at the feeders** (ARP 4, IND 3,
    RP 2, CD 1, CBY 1; live EVD 4). 3 are the IND cancelled rows. The rest
    are mostly small non-wagering stakes: the horse table has no Odds column,
    so its header is not found (ARP 2022-08-14 R9, Colorado Oaks, 3 runners).
    Not fixed (parser change).
* **B. Horse identity** (horses match by normalized name only; charts carry
  no pedigree, so "same name, different pedigree" can't be tested directly):
  * **Same horse id twice on one day: 1.** "Never Walk Alone" ran at EVD R9
    and CD R2 on 2025-04-26: two different horses merged by name (the CD one
    came from AQU). The clash is new: the CD race came in with the feeders
    and was matched to the existing EVD/LAD/DED horse by name.
  * **Chain check** (an entry's chart "last raced" race is in the DB but the
    horse id is not in it): 105 of 343,247 entries since 2022 (0.03%). 58 of
    them point at races that loaded with 0 entries (above). The other 47:
    **17 involve a feeder track** (of 145,619 checked), 30 are live-only (of
    197,628); same rate. Listed in `step3_B2_chain_breaks.csv`.
* **C. Link check: DED TB starters since 2022 whose last race was at a
  no-data track** (`step3_C_link_rates.csv`, per starter in
  `step3_C_ded_shipper_links.csv`):

  | DED starters | scope | starters | linked | rate |
  |---|---|---|---|---|
  | **2023+** | **last race at a top-10 feeder** | **923** | **896** | **97.1%** |
  | 2023+ | any no-data track | 1,270 | 896 | 70.6% |
  | 2022 | top-10 feeder | 251 | 181 | 72.1% (45 last raced in 2021) |
  | all years | top-10, last race 2022+ | 1,127 | 1,077 | 95.6% |

  * **Pass mark met: 97.1% ≥ 95% for 2023+.**
  * Every last race that is in the DB has the horse in it under the same id.
    The 27 misses (2023+) are charts not on disk (20; LS 19 of all years,
    see supply), races missing from a loaded day (5) and 2 last raced in 2021.
  * The 374 others (2023+) last ran at tracks outside the top 10.
* **D. Current meet, scored cards** (`missing_last_race_tally.py --json`,
  then re-checked on the scratch DB): 52 no-data-track starters; **all 30
  whose last race was at a top-10 track now have it in the DB.** The other
  22: SWF 5, KEE/EUR/BTP/DEL/HCN 2 each, ATO/BAQ/FON/DMR/MED/SAR/AQU 1 each.

#### Where to resume (after step 3)

* **Next: step 4, point-in-time pars (1.4 item 2)** on
  `D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_step2.db` (now with the
  0.2.1 distances). Waits for Doug's go-ahead.
* **Open for Doug:**
  * the W/P/S right-alignment rule (win payout filed as place; PRM 4.5%):
    fix in the candidate or leave (affects payout-based tests only);
  * 0-entry non-wagering races (horse table without Odds; 8 feeder races
    with runners, plus EVD 4 live): fix or leave;
  * "Never Walk Alone": split the two horses or leave (one same-day clash);
  * the 4 damaged charts: URLs in `chart_archive/known_gaps.csv`.
* The scratch DB's live-track rows still carry the live parser's output
  (the 580 final times are not in them); the control arm's re-parse with the
  candidate is a later step.

### Parser 0.2.2, horse identity and the rebuilt scratch DB, 2026-11-23 (evening)

**Doug, 11/23:** fix the W/P/S filing, load the no-Odds races, split "Never
Walk Alone" and any other same-day two-track horse; keep the country-of-
foaling suffix in horse identity; one parser change, one identity rerun;
log the live side in PHASE_6E; live parser unchanged.

* **Changes (candidate only):**
  * (e) W/P/S: the winner's payout row is read from the LEFT when it shows
    fewer amounts than there are money columns, only when it is the first
    line of the payout table and its horse was not disqualified. Both guards
    were added after the first rerun showed two wrong results:
    MNR 2025-10-20 R3 (Landy, DQ'd from 1st, prints first with a place
    amount) and PRM 2025-05-19 R2 (the first line does not parse because
    exotic text spills onto it, so the show horse looked first).
  * (f) horse-table header without an Odds column (non-wagering races):
    rows load as non-betting with no odds. Used only when "Odds" is nowhere
    in the header; QH tables ("Fin Odds Ind.Time Sp.In. Comments") still do
    not match, as before (an earlier version of the fix loaded them with
    misread columns; caught in testing).
  * Horse identity: key = normalized name + country suffix
    (`horse_identity.py`), applied in `load_with_candidate.py` around
    db_loader's own horse lookup. Sires/dams and the winner-pedigree match
    are unchanged.
* **Identity rerun** (3 workers; a first attempt was stopped by Claude Code
  for low system memory and rerun with Doug's OK; full per-entry detail in
  `out/*_022_detail.jsonl`, classified by `classify_reparse.py`):
  * **live charts (live parser vs 0.2.2): 845 races** = 580 final times +
    185 distances + **81 W/P/S re-files** + **4 no-Odds races** (EVD
    2022-07-14 R5–R8, 31 runners). Nothing else.
  * **feeder charts (0.2.1 vs 0.2.2): 207 races** = **196 W/P/S re-files**
    (PRM 121, ARP 20, CBY 16, IND 13, LS 11, CD 9, RP 6) + **8 no-Odds
    races** (41 runners; ARP 4, CBY, CD, RP 2) + IND 2023-05-31 R7–R9
    (cancelled, header text only). Nothing else.
  * All 277 re-filed win amounts go to the horse that finished first.
  * One of the no-Odds races, **CD 2026-09-19 R2, was declared a
    no-contest** (6 of 10 did not finish; value $0). It loads as charted.
* **Horse identity, live DB (read-only):** all 326,828 entries match a chart
  row. **19 horse ids are two horses** (46 entries), 14 of them with a
  pedigree that may belong to either; 1,104 foreign-bred horses only change
  key. List: `out/live_db_suffix_merges.csv`. Logged in PHASE_6E.
* **Rebuilt scratch DB** `D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_022.db`
  (the step 2 DB is kept as `feeder_cand_step2.db`):
  * fresh backup-API copy of the live DB; `rekey_horses.py --execute`
    (1,104 renamed, 19 split, 46 entries moved); LAD 2022-07-16 R3 dropped;
    185 distances; feeders loaded with 0.2.2 and a new cache
    (`scratch_1_4/cache_022`); purge.
  * **The scratchpad chart copies were partly deleted during the load**
    (only 1,158 of 2,871 were left). The missing 1,714 were copied to
    `scratch_1_4/pdfs_022` on D: and loaded into the same DB. Future copies
    go on D:, not the scratchpad.
  * Counts (`out/step3b_counts_022.csv`): every track-year matches
    supply.csv except the 4 damaged charts; feeder TB 23,052 races,
    **178,092 entries** (= 178,051 + the 41 no-Odds runners); purge 3,764
    races / 976 entries, as in step 2. Whole DB 66,958 races, 504,919
    entries; integrity ok, 0 foreign-key violations.
  * **Same-day two-track horses: 0** (Never Walk Alone was the only one), so
    no further split was needed.
  * Step 3 rerun (`out/step3b/`): feeder races without a win payout PRM
    123 → 2, ARP 24 → 5; feeder 0-entry races 11 → 3 (the cancelled IND
    rows); chain breaks involving a feeder 46 → 17; link check unchanged
    (97.1% for 2023+).
  * **Still live-parser output in the scratch DB's live-track rows:** the
    580 final times, 81 W/P/S re-files and the 4 EVD no-Odds races (horse
    keys and distances are updated). The control arm's re-parse of the live
    tracks with the candidate is a later step.

#### Where to resume (after the 0.2.2 rebuild)

* **Next: step 4, point-in-time pars**, on `feeder_cand_022.db`, after the
  11/24 card build (nothing heavy before the 1:30 PM card).
* Open for Doug: the 14 split horses whose pedigree may belong to the other
  horse (`out/rekey_splits_feeder_cand_022.csv`); the 4 damaged charts (his
  re-download); Brisnet PP matching (`pp_entries_raw.horse_norm`) still uses
  the suffix-free key, to check before step 5.

### Doug's answers on 1489f50, 2026-11-23 (late)

* **Pedigree review list:** `candidate_1_4/out/split_pedigree_review.csv`
  (28 rows = the 14 pairs). Each row shows the name with its suffix, the
  horse id, every start (track, date, race, finish), the sire, dam,
  dam-sire and foaling details now attached, and which row holds them, plus
  blank `correct_*`, `equibase_refno` and `doug_note` columns for Doug.
  Nothing has been changed; apply after his answers.
* **No-contest races (Doug confirmed CD 2026-09-19 R2):** dropped from the
  candidate data entirely, along with the 2 others the chart scan found:
  CBY 2022-09-14 R4 (rider dislodged leaving the chute, field pulled up) and
  RP 2025-08-30 R1 ("technical issues"). Logged in `excluded_races.csv`
  (with Doug's sources) and in PHASE_6E. The scratch DB
  (`feeder_cand_022.db`) lost 3 races, 27 entries and 3 exotic rows.
  CD chart summary: `out/cd_20260919_r2_no_contest.md`. Live: none of the
  three are in it, and no live-track chart has one.
  * Scan method: footnotes, start notes and trip comments in the scratch DB
    (every loaded chart, live and feeder) for no-contest wording, plus Value
    of Race $0 and races with odds but no payouts. Five trip notes that say
    "no contest" in the sense of "no match" were checked and kept.
  * Re-apply `apply_exclusions.py` after any candidate re-load.
* **PP name matching, suffix-aware (candidate):**
  `candidate_1_4/brisnet_pp_parser_cand.py`. The live Brisnet parser read
  the "(Ire)"/"(GB)" after the horse name and threw it away. The candidate
  keeps it as `horse_country` and as part of the name ("Name (IRE)"), the
  same form as the candidate chart DB, so every name-based key downstream
  (card horse lookup, `pp_entries_raw.horse_norm`, the bridge index,
  card_picks' ML map) includes it. Check: `pp_identity_check.py` on every
  DED PP file (see below).
  * The candidate Brisnet parser reads the country from the name line
    ("(Ire)") or, failing that, the breeder line ("Brdr: Yano Bokujo (JPN)";
    US state and Canadian province codes ignored, matching the charts, which
    give Canada-breds no suffix). Foreign-breds usually show it only on
    the breeder line.
  * **Known miss:** when the breeder name is long, the left-column text cuts
    it off before the code, and the full-width line is garbled (Restore (FR),
    elp0823y). In the candidate DB that horse is "Restore (FR)", so a missed
    suffix would load it as a NEW horse with no history. The check now
    compares every card horse's resolved horse id (live parser + live DB vs
    candidate + scratch DB) to count these.
  * First DED run (11/23 ~21:00) was INVALID: a bug fed every file the
    first card's text. It was fixed and rerun; the empty output was deleted.
  * Running at session end: `out/pp_check_ded/` (24 DED cards) and
    `out/pp_check_foreign/` (13 GP/CT/ELP cards with known foreign-breds).
    Read each `pp_identity_check.log`: "other differences" must be 0, and the
    card-load line shows same horse / LOST / DIFFERENT counts.

#### Where to resume (11/24)

1. **Morning: the 11/24 card build + side-by-side first** (1:30 PM card;
   nothing heavy before it).
2. Read the two pp_check logs (above). If any LOST rows: decide with Doug how
   to handle a missed suffix (e.g. a fallback when the bare key finds no
   horse but exactly one "Name (CC)" exists, flagged, not silent). The
   suffix-aware PP path is candidate only and isn't wired into any loader yet
   (step 5).
3. Then **step 4, point-in-time pars**, on `feeder_cand_022.db` (no-contests
   and LAD R3 already excluded).
4. Waiting on Doug: `out/split_pedigree_review.csv` (14 pairs), the 4 damaged
   charts.

#### PP check results (finished 11/23 night)

* **DED, all 24 cards: PASS.** 1,963 horses; outputs identical except 3
  suffix horses (Holy Stick (CHI), Bombacha Veloz (CHI), Simplexity (IRE)),
  and **every card horse resolves to the same horse id as the live load**
  (1,963/1,963). So the change affects no DED card load except where a
  suffix applies, and even there the horse is the same.
* **13 GP/CT/ELP cards with known foreign-breds:** 1,034 horses, 0 other
  differences, 19 suffixes found. 1,024 resolve to the same horse; 5 are new
  both ways; **1 gained** (Dee Snook (IRE) now finds its feeder-track
  history); **4 LOST** because a suffix was missed (the breeder line is cut
  off): Emerging Leader (gpx0508y), Es Aristocratico (gpx0621y), Restore
  (elp0823y), Sod Siren (gpx0509y). That's 4 of 23 foreign-bred appearances
  on these cards. Decide with Doug before step 5 (e.g. a flagged fallback:
  bare key not found and exactly one "Name (CC)" in the DB -> use it and log).

### Step 4: point-in-time pars (1.4 item 2), 2026-11-24 morning

Script: `candidate_1_4/pit_pars.py` (candidate only; imports
`speed_figures_dpv1` unchanged; opens the live DB read-only and `build`
refuses it). Outputs and logs: `candidate_1_4/out/step4_pit_pars/`.

**Rule (PIT, "ON").** Each race's par is the median final time of timed races
at the same track in the same cell on **strictly earlier dates** (same-day
races excluded). Same cells, thresholds and fallback as the frozen pars: fine
(track, surface, distance, condition) if n >= 20 earlier races, else coarse
(track, surface, distance) if n >= 10, else no par and no figure. The track is
never pooled. The figure formula is unchanged. **OFF** = the live frozen path
(`load_frozen_stats` + `frozen_par_times` + `compute_entry_speed_figures`
under `pars-v1-20261108`).

**Proofs (live DB, read-only):**
* `prove-off`: OFF recomputed in memory vs the live
  `computed_speed_figures_dpv1` (built this morning): 326,893 / 326,893 rows,
  **0 differing rows in every column**. OFF reproduces the frozen figures
  exactly.
* `check-asof`: the as-of machinery queried as of the day after the freeze's
  last race (2026-11-07) gives **all 354 frozen fine cells with identical n and
  median** (0 missing, 0 extra). So PIT, with a cutoff at the freeze date,
  is the frozen pars.

**Build (scratch `feeder_cand_022.db`):** new tables
`computed_speed_figures_dpv1_pit` and `computed_speed_figures_dpv1_frozen`
(the reference); `computed_speed_figures_dpv1` is untouched. 504,892 entries:
OFF 55.0% with a figure (the feeders have no frozen pars), PIT 82.6%. About
30 s. Harmless warning: the live `resolve_par` casts a NaN coarse n to int for
feeder cells with no frozen coarse cell (`_frozen` reference table only, rows
are `insufficient` anyway; the live DB never has such a cell).

**PIT vs frozen, 8 existing tracks, 2025-26** (`pit_vs_frozen_2025_26.csv`;
entries with both figures):

| track | entries | frozen % | PIT % | mean diff | sd diff | abs diff p95 | > 5 pts | Pearson |
|---|---|---|---|---|---|---|---|---|
| CT | 16,759 | 85.6 | 85.6 | +0.28 | 0.44 | 1.00 | 0.1% | 0.9985 |
| DED | 9,365 | 84.7 | 84.7 | +0.47 | 0.42 | 1.05 | 0.0% | 0.9980 |
| ELP | 3,768 | 86.5 | 87.2 | +0.13 | 0.88 | 1.95 | 0.0% | 0.9948 |
| EVD | 10,296 | 86.7 | 86.5 | +0.33 | 0.44 | 1.15 | 0.0% | 0.9986 |
| FG | 8,990 | 86.8 | 86.6 | +1.23 | 1.58 | 4.85 | 4.0% | 0.9869 |
| GP | 25,134 | 86.1 | 86.1 | +0.17 | 0.35 | 0.75 | 0.0% | 0.9991 |
| LAD | 5,383 | 84.1 | 84.1 | +0.28 | 0.66 | 2.10 | 0.0% | 0.9971 |
| MNR | 12,183 | 83.2 | 83.0 | -0.66 | 0.64 | 1.60 | 0.0% | 0.9964 |
| all 8 | 91,878 | 85.5 | 85.5 | +0.24 | 0.82 | 1.45 | 0.4% | 0.9951 |

* Coverage is unchanged in 2025-26 (85.5% both). Tiers: 98.9% same; 696
  entries go fine -> coarse (a cell that reached 20 races only later), 72
  coarse -> none, 32 none -> coarse. Distributions in
  `figure_quantiles_2025_26.csv` (sd 8.05 frozen vs 8.21 PIT).
* **FG is the one real mover, and it is FG turf:** 2025-26 dirt +0.43 (sd
  0.41), turf **+2.87 (sd 1.79)** on 2,562 entries
  (`fg_2025_26_by_surface.csv`). FG turf times got faster than the earlier
  years they are now compared with; the frozen pars took in those later
  races.
* **By year (`diff_track_year.csv`):** PIT minus frozen is larger in earlier
  years and shrinks toward 0 in 2026 at every track (e.g. GP 2019 +2.22 ->
  2026 0.00; DED 2022 +2.37 -> 2026 +0.17; MNR 2021 +2.73, then negative
  2023-26). That is the look-ahead in the frozen pars made visible: a
  whole-period median compares old races with times run years later. PIT
  removes it by construction.

**Coverage by track x year, PIT** (`coverage_track_year.csv`; frozen for the 8
existing tracks alongside). From 2023 every track is at 81-88% except GIL
(29.5 / 45.8 / 70.3 / 82.0 in 2023-26; 78 races in all). Lower in each
track's first year: feeders 2022 49-79% (ARP 49.0, LAD 53.1, LS 54.1, HOU
54.1); existing tracks' first year: ELP 2021 51.5 (frozen 83.7), FG 2021 45.7
(84.8), MNR 2021 71.8 (83.1), DED 2021 77.7 (86.3), EVD 2022 66.4 (81.9), LAD
2022 53.1 (68.9), GP 2019 78.5 (85.0).

**Burn-in** (`burn_in.csv`, `coverage_track_month.csv`): first PIT figure
within 1-3 weeks of a track's first race (GIL a year). Monthly coverage first
reaches 80%: in 1-4 months at most tracks (CT, DED, FG, GP, HOU, IND, OP, PRM,
RP, EVD, CBY, CD, LAD), 6 months at MNR, ~11-14 months at ARP, LS, ELP;
GIL not until 2026-07.

**What this means for the plan.** The pre-registered test window (2025+ with
2022-24 as history) is fully past the burn-in at every track but GIL. The
burn-in cost falls in training years: 2022 figures are thinner under PIT at
EVD, LAD and the feeders, and 2021 at ELP/FG. Feature build + retrain on PIT
pars is step 5; nothing here touches the live DB, model or pipeline.

#### Where to resume (after step 4)

1. Report step 4 to Doug (this section). Questions for him: (a) is the FG
   turf shift (+2.9 pts in 2025-26) acceptable as the honest PIT answer or
   does he want it looked at (rail settings / course change) first; (b)
   training window start given the burn-in (2022 thin at EVD/LAD/feeders).
2. Still open from before: PP suffix fallback (4 LOST horses) before step 5;
   `out/split_pedigree_review.csv` (14 pairs); the 4 damaged charts.
3. Step 5 (feature build on the scratch DB with the PIT figures) waits for
   his go-ahead. The candidate table is `computed_speed_figures_dpv1_pit`;
   the feature build reads `computed_speed_figures_dpv1`, so step 5 must
   point it at the PIT table in the scratch copy (never the live one).

### Decisions 2026-11-27 (Doug), after step 4 — recorded only, step 5 not started

1. **FG turf +2.9 accepted** as the honest point-in-time result. Open for
   later (not blocking): check FG turf rail settings / course changes in
   2024–26 against the shift (charts carry the rail distance in the race
   header; a course renovation would show as a step change by month).
2. **Training window: from 2023; 2022 is history only.**
   * 1.3.2 trains from **2022-01-01** (`prepare_training_dpv1.TRAIN_DATE_MIN`),
     with rolling yearly folds validating 2023, 2024, 2025, 2026.
   * **So 1.3.2 needs a control retrain on the same window for a fair
     comparison: yes.** Otherwise the candidate differs from 1.3.2 in three
     ways at once (feeders, PIT pars, window), and a 2022 row still carries
     about a third of a 2026 row's weight at the 2.5-year half-life. The
     control = 1.3.2's config and frozen pars, no feeders, training rows
     2023+, 2022 as history, the candidate parser (option 1), same grid and
     folds. Scratch copy only; the live model is untouched.
   * Folds: with no 2022 training rows, the 2023 fold has nothing to train on.
     Both arms are compared on the **2024, 2025 and 2026 folds** (same OOS
     races). The pre-registered 2025+ test window is unchanged.
   * **Confirmed by Doug 2026-11-27 (later):** control retrain on 2023+,
     scratch copy only, compared on the 2024–26 folds; live 1.3.2 untouched.
   * Optional, reported but not deciding: the 1.3.2-as-shipped (2022 start)
     OOS on the same races, to show what the window alone does.
3. **PP suffix fallback: APPROVED by Doug 2026-11-27 as written below;
   coded and tested on the scratch copy (results after this list).** A flagged
   fallback, never silent:
   * Only when the suffix-aware key finds **no** horse, and the bare name
     finds **no** suffix-free horse, and **exactly one** "Name (CC)" horse
     exists in the DB.
   * Then also require the PP's sire to match that horse's sire where both
     are known (Brisnet prints the sire); a mismatch means new horse + flag.
   * Every use is logged (method `suffix_fallback`, PP name, matched id and
     name, file, race, program) in the same log as the other name matches,
     and counted on the card_picks header line like alias matches.
   * Two or more "Name (CC)" candidates: no guess; load as new and flag for
     Doug.
   * **Acceptance:** rerun `pp_identity_check.py`. The 13 foreign-bred cards
     must show the 4 LOST (Emerging Leader, Es Aristocratico, Restore, Sod
     Siren) as same horse, with 0 DIFFERENT and 0 other differences, and the
     24 DED cards must stay 1,963/1,963 same horse. Candidate only until
     step 5 wires it in.
   * Why not fix the breeder-line read alone: the code is cut off in the
     PDF text itself (the full-width line is garbled), so a better regex
     cannot recover it on every card. The fallback covers that case and the
     log shows each use.

**Suffix fallback, coded 2026-11-27 (candidate only, not in any loader):**
`candidate_1_4/horse_resolve_cand.py` `resolve(db, name, country, pp_sire)`
returns (id, method, log record). Methods: `exact`, `new`, `suffix_fallback`
(used; "sire unchecked" when either sire is unknown) and
`suffix_fallback_refused` (two or more twins, or a sire mismatch).
`pp_identity_check.py` now resolves the candidate side through it and writes
every fallback decision to `<out>/suffix_fallback.jsonl`.
**Acceptance: PASSED 2026-11-27.**
* 13 foreign-bred cards (`out/pp_check_foreign_fallback.log`): 1,034 horses,
  0 other differences, 0 DIFFERENT. All 4 LOST now resolve to the live horse
  via `suffix_fallback`. Emerging Leader (ARG), Restore (FR) and Sod Siren
  (FR) were used with the sire matching. Es Aristocratico (ARG) was used with
  the sire unchecked (the DB has no sire for it; the PP says Angiolo).
  Methods: exact 1,025, new 5, fallback 4, refused 0.
* 24 DED cards, the same set as the 1,963 baseline (`out/pp_check_ded_fallback.log`):
  1,963/1,963 same horse, all exact, 0 fallback decisions.
* Unit checks: a sire mismatch is refused, two suffixed twins are refused
  (in-memory DB), and a read suffix never falls back.
* For step 5: the 3 DED cards added since (11/24, 11/25, 11/27; 208 horses)
  give 14 mismatches, none from the fallback. 10 are debut or new horses that
  the live DB created after the scratch copy (24 Nov 08:15). 4 are shippers
  that live loaded as new horses (ids 50406/50409/50415/50416) but the
  scratch DB finds with feeder history: K Dog (PRM), Faire Plaisir (CD),
  Lucy Pearl (LS) and Ambrose (PRM). The PP sire matches for 3; Lucy Pearl
  has no sire in the scratch DB. This is the intended feeder gain. Step 5
  has to re-key these live ids when it rebuilds from the live DB.
Next: step 5 on Doug's go-ahead (after the weekend of 11/28–29). Step 5 wires
`resolve()` into the candidate load path and logs fallback uses to
`logs/name_matches.jsonl`.

**HOLD (Doug, 2026-11-24 ~8:30 AM):** weekly usage at 94%. No 1.4 work until
Thursday 2026-11-26; only the 11/24 scoring and the 11/25 card + scoring run
before then. Resume here on Thursday with the step-4 questions above (FG turf,
training-window start, PP suffix fallback), then step 5 on Doug's go-ahead.

### Step 5, steps 1–3 (build wide, test narrow), 2026-11-29 (GO from Doug for steps 1–3 only)

Everything below is scratch only. The live model, live DB, runbook and pipeline
are unchanged. Step 4 (training 1.4) waits for Doug's go.

#### Step 1: memory-saving feature build (`candidate_1_4/feature_builder_targets.py`)
Every module still computes over every entry (all of history, the live
builder's code imported unchanged); each module's output is cut to the target
entries straight away, so the frames and the merge hold only target rows.
Proof on `scratch_archive_impact/control.db` (live-size, 327,084 entries),
`out` in `scratch_archive_impact/step1_proof.txt`:
* targets CT,DED,ELP,GP,MNR: 259,260 rows, **IDENTICAL** to the full build
  (0 / 0 rows differ on all 132 columns, values and stored types); 156 s;
  peak working set 1,625 MB.
* targets all: 327,084 rows, **IDENTICAL**; peak 2,036 MB.
* the live builder on the same DB: peak 2,337 MB (`peak_live.py`).
Split by year not built. The wide DB is ~3x live (982,842 entries); the
projected peak is ~4.5–5 GB against ~4–5.5 GB free, so a split may still be
needed at step 4 (decided then, and stopped and reported if it runs out).

#### Step 2: the wide scratch DB (`candidate_1_4/build_wide.py`, `D:/Benter Model_v2 Data/scratch_wide/wide.db`)
Recipe (same as feeder_cand_022, every track):
1. `copy`: backup-API copy of the live DB (read-only), 29 Nov; integrity ok,
   26 tables, 0 count mismatches, 327,084 entries, DED through 2026-11-28.
2. `rekey_horses.py --execute`: 1,104 renamed, 19 split, 46 moved (same as
   11/23). **Bug fixed in rekey_horses.py:** its derived-table discovery reused
   the cursor it was iterating, so no derived table was updated on either the
   11/23 or the 11/29 run. On wide.db the derived rows were updated by hand
   (entry_features_v1 23, feature_input_hashes 92, entry_features_dpv1_inc 46,
   entry_features_dpv1 46, entry_pp_features 0) and the script fixed.
   feeder_cand_022.db carries the same stale derived rows; all of them are
   tables 1.4 rebuilds, so nothing it measured used them.
3. `apply_distance_fix.py`: 185 updated.
4. `links`: 10,823 chart PDFs (archive list + the 25 hand set-1 charts) hard-linked
   under `scratch_wide/pdfs/<TRK>/`, 0 missing. `seedcache`: 2,867 0.2.2 JSONs from cache_022.
5. `parse` (0.2.2-cand1.4, 3 workers, 3,533 s): 7,946 parsed, 10 errors = the 10
   damaged charts already in known_gaps.csv (PRX 2023-01-10 password; BAQ, DEL,
   FL 2023-08-30, LRL x2, PEN x2, TAM, WO Ascii85).
6. `load` (load_with_candidate.py, unchanged, 1,233 s): 10,812 ok, 1 skipped as
   not a chart (FL 2023-08-15, a known gap), 10 errors (same 10). FAN 2022-08-06,
   unreadable by live 0.1.0, reads under 0.2.2 (8 races, 47 entries).
7. `nocontest` over every chart: the 4 known (LAD R3 is a misprint, listed
   separately) plus **one new: PRX 2025-02-05 R3** ("Due to a spill on the first
   turn involving two horses this race was declared a no contest"; 0 runners
   parsed). Added to `excluded_races.csv` under Doug's 11/29 "exclusions widened
   to all tracks". PRX is not a feeder, so feeder_cand_022 is unaffected.
   `apply_exclusions.py --execute`: 5 races, 35 entries.
8. `purge_non_tb.py --execute` on all 41 non-live tracks: 7,980 races, 987
   entries (Arabian 146 races / 987 entries, QH 4,808 races / 0 entries, Mixed 17,
   NULL-breed header-only 3,009). Kept for review, both TB stakes whose breed
   word wrapped: HOU 2026-03-21 R8 (also kept in 022) and LRL 2026-05-16 R6.
   Live-8 tracks not purged, as in 022.
9. Integrity ok, 0 FK violations. 132,432 races, 982,842 entries, 98,008 horses; 1.34 GB.

**Proofs (`compare_wide.py`, outputs in `scratch_wide/proof/`):**
* `feeders`: races 23,050 identical / 0 changed / 0 only-old; entries 178,072
  identical / 0 changed / 0 only-old; exotics 0 differing in old. **Only in wide:
  the 2 feeder days hand set 1 added, GIL 2024-08-23 (8 races, 5 entries: 7 QH
  races) and PRM 2024-09-26** (10 races, 63 entries, 58 exotics in all).
  Horse attributes (reported, not counted): 3,845 feeder horses differ, 3,658
  of them blank -> filled (sex, colour, foaled, sire, dam from a non-feeder
  winner's chart), 187 sex label only (Filly/Mare, Colt/Horse etc., from a chart
  of a different age). No race or entry row differs.
* `shippers`: K Dog 50406, Faire Plaisir 50409, Lucy Pearl 50415, Ambrose 50416:
  each one horse row, live id kept, feeder + DED starts (K Dog and Ambrose also
  gain their set-1 EUR starts). PASS.
* Suffix fallback (`pp_identity_check.py`, `PP_SCRATCH_DB=wide.db`, all 28 DED
  PP files): 2,237/2,237 same horse as live, all exact, 0 other differences;
  the 3 suffix horses (Holy Stick (CHI), Bombacha Veloz (CHI), Simplexity (IRE))
  land on their live ids. `scratch_wide/proof/pp_identity/`.

Live-track days in wide but not in the live DB (28; matter for step 4, see
"Item 5" below): DED 2022-02-25, 03-02, 03-05, 10-05..10-08; EVD 2021-09-04,
09-09, 09-15; CT 2026-11-04..07, 11-11..14; GP 2026-11-01, 06, 07, 08, 13, 14;
MNR 2026-11-08..11.

#### Step 3: PIT pars on wide.db (`pit_pars.py build`)
OFF figures: 279,341 of 982,842 entries (28.4%; the frozen pars cover the live
tracks only). PIT: 792,075 (80.6%). No memory problem (peak not recorded: the
wrapper's import failed after the build had finished and written its tables).
`compare_wide.py pit` on the 18 feeder_cand_022 tracks: **identical on ARP,
CBY, CD, ELP, FG, HOU, IND, LAD, LS, OP, RP** (and CT, GP, MNR apart from new
rows on their added days). Changes only at tracks with an added day, and only
on/after it (`proof/pit_diff.csv`):

| track | first added day | changed | new rows on added days | median abs change | p95 | max | figure gained |
|---|---|---|---|---|---|---|---|
| DED | 2022-02-25 | 22,890 | 801 | 0.05 | 0.30 | 5.0 | 3,280 |
| EVD | 2021-09-04 | 18,900 | 202 | 0.025 | 0.575 | 2.4 | 3,473 |
| PRM | 2024-09-26 | 5,819 | 58 | 0.025 | 0.10 | 0.3 | 937 |
| GIL | 2024-08-23 | 126 | 5 | 0.05 | 0.25 | 0.25 | 17 |
| CT / GP / MNR | 2026-11-01..08 | 0 | 423 / 438 / 248 | – | – | – | – |

(DED's new rows include the live cards after 11/21.) No figure was lost.

#### Where to resume
Step 4 (train A/B/C) waits for Doug's go and his answer on item 5. Steps 5–6
(PP parser track from header; 1.5 scoping) after 1.4's result.

### Step 4 (train A/B/C/D as registered), 2026-11-29 night — STOPPED at arm C (out of memory)

Registration 0ca509e (before any result). Checkpoints, each committed locally:
1. **Year split** (`feature_builder_targets.py --years`): IDENTICAL to the full build on
   live-size control.db (145,551 rows, 0 diffs, 132 columns; peak 1,145 MB). b81de8e.
2. **Arm DBs** (`run_arms.py <ARM> --stage db`, `scratch_wide/arms/<ARM>/arm.db`): all four
   built, integrity ok, 0 FK. A/D 328,932 entries (live 8), B 507,067, C 982,842.
3. **Arm A** trained + scored, 997895f. **Arm B** trained + scored (feature peak 2,133 MB), 4fcf424.
   Training uses 1.3.2's PINNED 96 features (`registered/fund_cols_1_3_2.json`, as
   `_stretch/train_arm.py`); every arm's validation rows = the 105,453 registered starts
   (checked). 9 starts (GP 2025-03-30, race id 12588: one runner without tote odds, so no
   blended P(ITM)) are dropped identically from every arm, as in live 1.3.2's own folds.
4. **Arm C: killed for low memory** (Claude Code stopped it, ~6.6 GB free at start) in its
   first year (2023) at "Building career counts" / cross_track (`s_t{t}`/`w_t{t}`, one pair
   of columns per track over every entry: 49 tracks x 982,842 rows) — the same step that
   killed the archive build. The year split does not reduce this (each year still computes
   over all history). Per Doug: stopped and reported, not retried, no workaround.
   `C/features.done` was not written, so a restart redoes C's features from the start
   (the first year replaces the table). **Arm D not run** (waits behind C).
**Resume:** Doug decides on C (e.g. close other programs and rerun as is, or another
approach he approves). Then `PYTHONHASHSEED=0 python run_arms.py C|D` + `score_arms.py arm C|D`,
then `score_arms.py compare` (the B vs A pass mark is only computed there).

### 2026-11-30: Doug's decision 1 check (is arm B the registered 1.4?): SUBSET, stopped

Doug 11/30 decision 1: if B lacks pieces the registration includes, do not score
PASS/FAIL; report what is missing and wait. Finding (PHASE_6D_ROADMAP 1.4):
* The 11/08 bundle registers `dpv1.4` as **one candidate model** carrying items 1-5
  ("go into one candidate model ... None of them goes live on its own ... one retrain").
  The 11/22 pass mark is worded for "the 1.4 candidate".
* The 11/29 arm text (Doug) defines B as "1.4 with feeder-track history, exactly as
  already registered: the 10 feeder tracks, history only, PIT pars", i.e. items 2 + 4.
* The sentence "items 1, 3, 5 are not built and are not in any arm" in the 11/29
  "Training, every arm" paragraph (0ca509e) is Claude's wording, not a decision of Doug's.
* So B, as trained, is a **subset** of the registered bundle (items 2 + 4). Nothing scored:
  no D, no compare, no PASS/FAIL, no roadmap C-deferral note (all in decision 2, which
  waits). Missing items and what building each would take: see the 11/30 report to Doug.
* Read-only fact found: `pp_entries_raw` has 1,965 rows matched to entry ids (GP/CT/ELP
  2026-05-08..09-04), all inside the registered scored set; no other training or scored
  row has a PP line.

### 2026-11-30: full bundle (Doug option b): items 1, 3, 5 built and proved; arm B STOPPED (low memory)

* Registration corrected 1cead59 (scope sentence replaced; preview of B without 1/3/5 disclosed and
  superseded; item 3 = lengths behind the winner for last_race_beaten_lengths; C and D get the same
  items). Item 3 crossing-order rule (Doug 11/30) registered before any result.
* c485d6f: items 1, 3, 5 in `candidate_1_4/bundle_items.py` (switches: `feature_builder_targets.py
  --bundle`, `pit_pars.py build-cum`). Proofs on control.db (live-size): OFF IDENTICAL (259,260 rows x
  132 columns); ON changes only the intended columns (item 1: 2 cols / 503 rows; item 3:
  last_race_beaten_lengths / 183,747; item 5: trainer 20,338, jockey 51,114). Item 3 figures:
  `computed_speed_figures_dpv1_pit_cum` in wide.db; pars identical (982,842 rows), crossing winners
  identical (131,549), 816 DQ official winners listed; 20/20 hand spot check. Item 5 info on arm A:
  24,718 of 105,444 scored rows carry the same-day effect; A log loss 0.55416 all / 0.54620 without.
  PHASE_6E entry written. Results: `candidate_1_4/results/bundle/`.
* Preview dirs moved aside: scratch arms/B_preview, D_preview_db, C_preview_db; results/B_preview.
* **Arm B (full bundle) STOPPED 2026-11-30 ~09:32**: db stage done (507,067 entries, 481,821 with
  a figure, B/db.done); features: year 2023 written, then Claude Code killed the run for low system
  memory in year 2024 at "Building career counts" (the step that stopped C). features.done not
  written. Free memory afterwards ~4.3 GB (6.2 GB earlier in the day). The preview B (same tracks,
  no bundle) passed this step on 11/29 with peak 2,133 MB. Not retried (Doug's rule).
* Not run: B train/score, D, compare (no PASS/FAIL), odds-only diagnostic (script
  `candidate_1_4/odds_baseline.py` written, not run), arm C.
**Resume:** on Doug's word, `PYTHONHASHSEED=0 python run_arms.py B` (db stage is skipped; the features
stage restarts from 2023 and replaces the table), `score_arms.py arm B`, then D the same way, then
`score_arms.py compare`, then `odds_baseline.py`.

### 2026-11-30 (later): memory fix PROVED; item 1 problems found; arm B NOT started

* **Memory fix** `candidate_1_4/lowmem.py` (`--lowmem`; run_arms passes it): career counts and the
  per-track step. IDENTICAL, every column and stored type (132): control.db switches off (259,260
  rows); control.db items 1,3,5 on, old code vs new (259,260); wide.db year 2023, arm B's 18 tracks,
  vs the rows the old code wrote 11/30 morning (40,034); wide.db 2022-07..2023-12, 46 tracks, year
  2023 (40,034; peak 1,953 -> 1,029 MB). Arm B 2023 peak 2,151 -> 1,636 MB. Unit check 30 seeds, 0
  mismatches. Results: `candidate_1_4/results/bundle/lowmem/`.
* **Corrections to what was reported earlier on 11/30.** (1) "No other training or scored row has a PP
  line" was WRONG: only entry-id matches had been counted. 1,919 scored DED starts (153 would change) and
  181 at CT/GP/MNR (57) match by track/date/race/name. (2) Item 1 gave 159 debut starters 0 days off
  (503 rows changed, should be 344): fixed, re-proved. Neither was visible in the "only intended columns
  change" proof. Arm B had not been trained, so no result used it.
* The preview B's scratch log arms/B_run.log (11/29) was overwritten by the 11/30 run; its .done files,
  predictions and scores are intact (arms/B_preview, results/B_preview).
**Resume:** Doug decides item 1's matching; then `PYTHONHASHSEED=0 python run_arms.py B` (db stage is done).

### 2026-11-30 (later still): item 1 value-level proof FAILED on 2 rows; stopped before arm B

* Matching rule registered 5cee239, coded (`bundle_items.match_item1`); proof `item1_value_proof.py` on control.db.
  Matched 4,873 of 6,701 PP rows (DED 1,983, GP 1,131, CT 790, MNR 56, ELP 169, EVD 744); ambiguous 0; suffix
  fallback used 0; the 1,965 filled entry ids all reproduced. 558 rows change (GP 179, CT 160, DED 157, ELP 53, MNR 9).
  All checks pass except the two value checks against the source.
* **FAIL, 2 rows, DED 2026-10-14 R5** (ded1014y.pdf): #4 Olympiad's Choice stored 102 days, PP re-read and chart =
  debut (must not change); #3 Here Comes Hellcat stored 55, PP re-read and chart (16Aug26 ARP) = 59. Cause: that card was
  stored before PP parser fix 87ee6fa (2026-10-15, block ran into the neighbouring horse). Every one of the 4,873 matched
  rows was re-read (`item1_reread_all.py`): these are the only 2 that differ.
* Hand check, 20 changed DED starts (19 shippers + Wave Maker): 20/20 (`results/bundle/item1/handcheck_pp_text.txt`).
* The registered set has no DED 2026-11-28 starts (no live feature rows when it was built); 4 of the DED 157 are that day.
**Resume:** Doug decides the 2 rows, then re-prove item 1, then arm B.

### 2026-11-30: item 1 correction registered (cb5958e), value-level proof PASS

* Doug: re-read values for the 2 stale rows (`registered/item1_pp_corrections.csv`). Re-proof: **PASS on every check**,
  557 rows change (DED 156), and all 4,873 matched rows equal the re-read. Arm B (features, train, score) is next.

### 2026-11-30: REGISTERED VERDICT, B vs A (full bundle): **FAIL**

* 1 overall LL lower: yes (-0.0000197; 95% CI spans 0). 2 shipper LL lower: **NO** (+0.000124). 3 shipper gap smaller: **NO** (0.01387 vs 0.01305). 4 rest not significantly worse: yes (-0.000046).
* Arm D, odds-only and arm C still run in the set order, information only (`results/B`, `results/comparison.json`).

### 2026-11-30: arm D and odds-only DONE; arm C killed for low memory (features year 2024), STOPPED

* D (0f56eb4): overall 0.55414, shipper 0.55915, rest 0.55322. D - A: overall -0.000017, shipper +0.000032; B - D: overall -0.0000025, shipper +0.000092. All 95% CIs span 0 except first-time starters D - A (+0.000069, worse, 0.000013..0.000128). Information only.
* Overlay, all arms lose (rule A show / rule B win ROI): A -31.7% / -24.7%, B -31.1% / -24.4%, D -30.8% / -24.5%.
* Odds-only (46bbe6a): overall 0.55444 vs A 0.55416 (model adds 0.00029); raw Harville 0.55898, Platt on train 0.55453; top-1 ITM: raw Harville 0.7528, A 0.7488.
* **Arm C:** db done (132,432 races); features killed by Claude Code in year 2024 (2023 written; peak 3,079 MB loading 982,842 entries; not restarted). It restarts from features.
* **NOT run yet:** the live-DB PP side check (`candidate_1_4/live_pp_stale_check.py` written, pre-fix cards = the rows with no `pp_text_reader`).

### 2026-11-30: live PP side check DONE (read-only, live DB hash unchanged)

* 62 pre-fix cards, 4,631 rows, all differ somewhere; cause = old reader (pdftotext), not mainly 87ee6fa. Reranker training: only `pp_best_speed` differs among its inputs (455 of 1,910 rows). The current parser itself misreads best speed (481 of 1,917 post-fix DED rows above the PP's printed lifetime best). PHASE_6E entry logged; nothing changed. Arm C still not restarted.

### 2026-11-30: 1.4 verdict recorded; arm C DROPPED (Doug)

* Roadmap entry "RESULT 2026-11-30". Arm C not run (memory), not needed. Step 5 is closed.

### 2026-11-30: speed reader fix (scratch, `candidate_speed_fix/`), STOPPED for low memory, waiting on Doug

* Built: `pp_speed_fix.py` (SPD read from its own column; switch `BENTER_PP_SPEED_FIX`, default off; live parser not edited),
  `reread_all.py` (one JSON per stored card, resumable, not committed), `speed_fix_proof.py`, `rescore_logged.py`, `tally.py`, `refit_check.py` (the last three not run).
* The first version failed the proof on 7 DED rows (yard-distance sprints on another figure scale), plus minus figures read without the
  sign; both rules added and every card restarted. Claude Code killed the re-read (3 processes) for low memory: 53 of 90 cards done. Not restarted.
**Resume (on Doug's word):** `python candidate_speed_fix/reread_all.py` with SPEED_FIX_CACHE="D:/Benter Model_v2 Data/scratch_wide/speed_fix_cache" (one process, skips finished cards), then speed_fix_proof, hand check
20, rescore_logged, tally, refit_check, PHASE_6E entry, STATE_OF_MODEL_2026-11-30.md.

### 2026-11-30: speed reader fix DONE on scratch (nothing live changed)

* Corrects the stopped note above: 88 stored cards (62 pre-fix, 26 post-fix DED), not 90. Proof PASS, hand check 20/20; 14 of 240 reranked #1s
  change; retrain check done. PHASE_6E entry; `tracking/STATE_OF_MODEL_2026-11-30.md` written. Doug decides whether it goes live.
