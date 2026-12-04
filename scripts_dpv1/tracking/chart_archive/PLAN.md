# Chart archive: Equibase result charts, US/Canada Thoroughbred, 2022 → today

Plan and prep only (2026-11-15). **Claude made no request to Equibase.** Doug runs
every download with `tools/chart_downloader.ps1`. Nothing pushed.

**Status 2026-11-16:** feeders and the feeder follow-up are done (§7). Archive
PDFs are **not committed** (`.gitignore`). Live-track charts (the
DED/EVD/LAD/FG/CT/GP/ELP/MNR folders) are committed **only together with the
change that loads them into the DB** (Doug 11/16); the logs are committed each
time. Next: the ARP probe (119 requests) and group b, one batch per session.

```powershell
cd 'D:\Benter Model_v2 Data\benter-model_v2-data'
.\tools\chart_downloader.ps1 -JobsCsv .\scripts_dpv1\tracking\chart_archive\batches\probe_arp_01.csv
.\tools\chart_downloader.ps1 -JobsCsv .\scripts_dpv1\tracking\chart_archive\batches\batch_03.csv
```

**Live DB safety.** The card-night runbook only loads the chart it names
(`load_chart.py <one pdf>`), and the side-by-side reads only the DB, so new
files in the live folders change nothing by themselves.
`retrain_pipeline.py --execute` scans `CharlesTown`, `Ellis`, `Gulfstream
Park` and `Mountaineer` (plus `Delta Downs`, `Evangeline Downs`, `Fair Grounds`
and `Fairmount Park` with `--all-tracks`) and loads every chart not yet in
`parsed_files`, **but since 11/16 it holds every chart-archive download** (a
chart whose track and date are a job in a batch file here, recheck rows
excepted) and lists them under "HELD". Only `--load-archive` loads them, for a
planned rebuild (RUNBOOK_card_night.md). On 11/16 it holds the 8 CT test-batch
charts (11/04–11/14), which a plain `--execute` would otherwise have loaded.
`db_loader.py pipeline --pdf-dir` and `_load_ct_backlog.py`
(`ct-results-2026`) also load a whole folder; neither is in the runbook. No
scheduled task runs any project script (checked 11/16).

Do **not** rerun `build_plan.py` before batches 03–07: it renumbers the
batches (group a would shrink to the 2 LS retries) and group b is unchanged
by the feeder logs.

Feeders = `batch_01` (1,500 requests: PRM, ARP, GIL, LS, ATO, part of RP) +
`batch_02` (578: rest of RP, SWF): about 2.7 h + 1 h at the test's measured
pace (6.5 s per request), about 1,200 charts expected.

## Files

| file | what |
|---|---|
| `tracks.csv` | master list: 126 track codes from the 2023 XMLs, with category, country, status, 2023 race days/dates/months/weekdays, TwinSpires check, DED PP last-race count, charts on disk, priority |
| `estimate_by_track_year.csv` | per track × year: candidate dates, already on disk, requests, expected race days, expected new charts, expected MB |
| `batch_00_test.csv` | test batch, 52 rows, **run 2026-11-15** (kept as run; the build no longer rewrites it) |
| `batches/batch_01.csv` … `batch_20.csv` | all jobs in priority order, ≤1,500 requests each, **a new batch at each group boundary** (01–02 feeders, 03–07 group b, 08–20 group c); `batch_index.csv` lists the tracks in each |
| `extra_pp_only_tracks.csv` | known HCN / EUR dates from DED PP lines (not in any batch; see §1) |
| `build/` | the read-only scripts that made all of the above, and `inputs/`. `build_plan.py` also reads every `chart_download_log_*.csv` in the repo root (ok = on disk, 404 = never asked again) and `known_gaps.csv` (never asked again; §10) |
| `known_gaps.csv` | charts corrupt at Equibase: excluded from batches, each retried once by hand (§10) |
| `../../../tools/chart_downloader.ps1` | the downloader |

## 1. Master track list (`tracks.csv`)

**Source:** `D:\From Downloads\2023 Result Charts\` (4,906 TCH chart XMLs,
`<trk><yyyymmdd>tch.xml`, all 2023). Each race has a `<BREED>` tag (TB 35,989
races, QH 6,016, mixed 559, Arabian 54). A **race day** below = a day with at
least one Thoroughbred race; QH-only nights (e.g. at DED, EVD, LAD) are not
counted. The XMLs have no country field: country is from the track.

| category | tracks | notes |
|---|---|---|
| main (26+ TB days in 2023) | 55 | |
| small / fair meet (≤25 TB days) | 41 | includes feeders GIL, ATO, SWF |
| steeplechase / hunt meet | 23 | AIK, CAM, CHA, CHE, CHL, FH, FX, GLN, GN, GRM, GV, MAL, MID, MON, MTP, ODH, PMT, PW, SHW, TRY, UNI, WIL, WNT (1–3 days a year; last in the queue) |
| QH-only in 2023 (skipped) | 7 | AJX, FPL, FTP, JRM, **RET**, SRM, WBR. Retama had no TB race in 2023 (QH and Arabian only) although TwinSpires lists it |
| dropped | 1 | **CMR** (Camarero, Puerto Rico): 404 on a known 2023 race day under `usa`; Doug 11/15: US and Canada only |

**Country:** Canada = WO, ASD, HST, FE, CTM, CTD, LBG, GPR, MIL (and AJX, QH).
**Canadian charts are under `can`** (test: WO 2023-08-27 404 under `usa`, ok
under `can`), so every job for those nine tracks has `country=can` (2,673
jobs). The file is saved as `<yyyymmdd>-can-<trk>-a-d.standard.pdf`.

**Closed tracks:**

| code | track | status used in the plan |
|---|---|---|
| GG | Golden Gate Fields | closed; last race day **2024-06-09**; probed only to that date |
| PLN | Pleasanton | closed (TwinSpires). 2023 meet is in the XMLs (6/16–7/09). **Year of the last meet not verified:** the 2024 window is probed (31 requests), 2025+ not |
| GPW | Gulfstream Park West | closed, not in the 2023 XMLs; no probes. **Not verified whether it raced in 2022**; if it did, those charts are not in the plan |
| PM | Portland Meadows | closed 2019 (from memory, not verified); out of scope |
| NP | Northlands Park | closed; TB racing ended 2016 (from memory, not verified); out of scope |

**TwinSpires cross-check** (Doug's copy of twinspires.com/race-tracks; the
page itself timed out twice for me). On the TwinSpires list but **not in the
2023 XMLs:** Stockton, Les Bois Park, Atlantic City, and the three closed ones
(GPW, PM, NP). Their Equibase codes and race dates are unknown, so they have no
jobs. In the XMLs with TB racing but **not on TwinSpires' list** (the list says
"most" tracks): 58 codes, mostly fair, hunt and small meets, plus BAQ, CNL,
FL, MED, MVR, TIM, WYO, CMR, GPR, LBG and the feeders ATO, GIL, SWF. All are
kept.

**DED PP last-race codes not in the 2023 XMLs** (all 20 DED PP files this meet,
1,651 horses):

* **HCN**: 5 last-race horses, 56 PP lines, all 2026 (Fri–Sun, 7/24–8/23),
  Nebraska horses (e.g. Husker Butch). **Probably Harrah's Columbus, Nebraska,
  replacing CLS (Columbus); not verified.** If so, the CLS jobs for 2024–2026
  will mostly 404, and HCN needs its own windows. 13 known dates are in
  `extra_pp_only_tracks.csv`.
* **EUR**: Eureka Downs, Kansas. 2 last-race horses, one date (2026-10-17).
* **FPK**: Brisnet's code for Fairmount Park (PP lines 2025). Equibase uses
  **FAN for 2022–2024** (test: 2022-08-06 ok as FAN, 404 as FP) and **FP from
  2025**. The batches follow that split.
* Every other DED PP last-race code is also a code in the 2023 XMLs (same letters; I did not check each is the same track).

## 2. Inventory (charts already on D:)

Scanned all of D: for both naming styles (`<yyyymmdd>-usa-<trk>-a-d.standard.pdf`
and `<TRK><MMDDYY>USA.pdf`, plus `MVR030326USA8.pdf`-style suffixes):
**5,157 files, 5,147 good charts, 833 MB** (about 166 KB each; recent GP charts
are about 370 KB). 10 are in `_bad_charts` folders. Long name 4,891, short 265.
**Free space on D: 705 GB** (228 GB used of 932 GB).

| track | folder | 2022 | 2023 | 2024 | 2025 | 2026 | older |
|---|---|---|---|---|---|---|---|
| CT | CharlesTown | 180 | 167 | 160 | 165 | 127 (109 short) | 2021: 177 |
| DED | Delta Downs | 77 | 83 | 73 | 76 | 52 (22 short) | 2021: 75 |
| ELP | Ellis | 23 | 41 | 25 | 27 | 28 | 2021: 31 |
| EVD | Evangeline Downs | 84 | 61 | 71 | 73 | 73 | |
| FG | Fair Grounds | 84 | 78 | 92 | 76 | 51 | 2021: 21 |
| FAN / FP | Fairmount Park (`fp-results-*`) | – | – | 60 (FAN) | 53 (FP) | 18 (FP) | |
| GP | Gulfstream Park | 200 | 195 | 197 | 199 | 99 | 2019–21: 596 |
| LAD | Louisiana Downs | 84 | 61 | 70 | 62 | 56 | |
| MNR | Mountaineer | 132 | 124 | 127 | 120 | 103 | 2021: 133 |
| MVR | Mahoning Valley (**`mvr-<year>-results`**) | – | – | – | 44 | 63 | |

Outside the repo: `D:\From Downloads\MVR030326USA8.pdf` and
`D:\20261005MNRUSA0.pdf` (the corrupted MNR 10/05). Every track in
`tracks.csv` has a `charts_on_disk` column.

The downloader indexes **every** chart under the repo by (track, date) at start,
in both naming styles, so neither the MVR folder layout nor short names cause a
second download.

## 3. Race-day windows and the request estimate

* **2023:** the exact XML race days (no guessing): 3,646 requests, all
  expected hits.
* **2022, 2024, 2025, 2026 (to 11/14):** a date is probed if (a) the same
  month-day in 2023 is within **14 days** of a 2023 race day at that track
  (this keeps split meets split) and (b) it falls on a **weekday the track raced
  in 2023**. Real dates from DED PP running lines are added even outside the
  window.
* **Atokad (ATO) has its own rule.** It races 2–5 days a year and the meet
  moves (2023: Jun 3–4; 2026 from PP lines: Aug 29–30, Sep 5–7). The
  2023-based guesses for 2022, 2024 and 2025 all 404'd (Jun 5, Jun 2, Jun 1).
  So for those years and 2026: **every Saturday May 1 – Oct 31** plus the
  PP-known dates (26–29 requests a year, 108 in all, vs 38 before). A race
  weekend almost always has a Saturday; after `batch_01`, each Saturday hit
  gets a small follow-up (Fri, Sun, Mon of that weekend) built from the log.
* **Tracks with charts on disk:** the earlier downloads swept their date ranges,
  so for those years only dates **before the first or after the last chart on
  disk** are probed. A gap inside the range is treated as a non-race day.
* Closed tracks are cut at the closing date (GG 2024-06-09; PLN after 2024).
* **Logs feed back in:** a date the downloader logged `ok` counts as on disk,
  and a date it logged `none` (404) is never put in a batch again. The test
  charts count as single dates, not as swept ranges.
* **End date 2026-11-14.** The test showed charts are at the long-name address
  the next day (CT 11/14 fetched 11/15), so nothing is held back. Dates after
  11/14 need a later top-up batch (rerun `build_plan.py` with a new `END`).

**Expected race days** for a year = the track's 2023 TB days (2026 prorated to
11/14). **Size** = 16.1 KB per race (median of the charts on disk) × the track's
races per day.

Rebuilt 2026-11-15 after the test (CMR dropped, Canada on `can`, ATO Saturday
scan, test charts and 404s taken out). Before: 29,317 requests, ≈17,600 charts.

| year | requests | expected new charts | expected MB |
|---|---|---|---|
| 2022 | 6,469 | 3,447 | 474 |
| 2023 | 3,426 | 3,426 | 471 |
| 2024 | 6,233 | 3,346 | 461 |
| 2025 | 5,984 | 3,217 | 444 |
| 2026 | 5,605 | 3,058 | 422 |
| **total** | **27,717** | **≈16,500** | **≈2.3 GB** |

| priority group | batches | requests | expected new charts | expected MB |
|---|---|---|---|---|
| a. feeders | 01–02 | 2,078 | 1,202 | 178 |
| b. DED PP last-race tracks | 03–07 | 7,038 | 4,379 | 621 |
| c. everything else | 08–20 | 18,601 | 10,913 | 1,474 |

About 60% of requests should be hits; the rest are 404s on non-race days. The
test ran at **6.5 s per request** (52 in 5 min 37 s), so a 1,500-request batch
takes about **2.7 hours** and all 20 batches about **50 hours**. Disk is not a
constraint (2.3 GB of 705 GB free).

**Known weak spots:**
* A track that changed its race weekdays after 2023 will have missed dates
  (e.g. raced Wed in 2025 but not in 2023). Check each track's hit count
  against expected after its batch; for a big shortfall, probe the other
  weekdays.
* Tracks or meets that raced in 2022 or 2024–2026 but **not in 2023** have no
  window (HCN, EUR, possibly GPW 2022, Stockton, Les Bois, Retama TB).
* Weekday and 14-day buffer are estimates; dates far outside the 2023 meet
  (a meet moved by a month) will be missed.

## 4. Priority order

* **a. Feeders:** PRM, ARP, GIL, LS, ATO, RP, SWF (batch_01 and batch_02).
* **b. DED PP last-race tracks, by count this meet** (all 20 PP files, 1,651
  horses; 121 with no running line): EVD 561, DED 480, LAD 335, FG 18, CBY 10,
  OP 5, then DEL, ELP, GP, HOU, IND, WO (2 each), then ALB, BAQ, BTP, CD, CNL,
  CT, DMR, FON, KEE, LEG, MED, MNR (1 each). EVD/DED/LAD/FG/GP/CT/MNR are
  mostly on disk already, so they cost few requests. (SWF 19, PRM 16, LS 15,
  ARP 13, GIL 13, ATO 7, RP 7 are the feeders in group a.)
* **c. Everything else**, main tracks by 2023 race days, then small/fair
  meets, then steeplechase/hunt meets last.

Within a batch: track by track, oldest date first.

## 5. Downloader (`tools/chart_downloader.ps1`)

Built around Doug's `Get-Chart`. **The web request is unchanged:** plain
`Invoke-WebRequest -UseBasicParsing`, no headers, no user-agent. Nothing tries
to get past a bot check; a block stops the run. The only change inside
`Get-Chart` is that the `usa` in the URL and file names comes from the job's
`country` column (default `usa`).

* **Jobs from a CSV:** `track,country,folder,date` (`date` = yyyy-MM-dd;
  optional `recheck`, test batches only). Saves to
  `<Root>\<folder>\<trk>-results-<year>\`.
* **Stops the whole run** after **3 HTTP 403s** (total, as before) or **3
  not-a-PDF responses in a row** (the bot-check page is an HTTP 200 HTML page,
  so it never counts as a 403). The stop is logged as a `stop` row.
* **Per-run cap** `-MaxRequests` (default 1,500) and a **random 4–8 s delay**
  between requests. Skips are not requests and are not delayed.
* **Skips** charts on disk in either naming style anywhere under the repo
  (index built at start), and `Get-Chart` keeps its own check of the target
  folder.
* **Log:** the same CSV (`timestamp,track,date,status,detail`), default
  `chart_download_log_<yyyyMMdd>.csv` in the repo root. **Summary:** one line
  per track, then
  `Downloaded: X   Already had: Y   No race day: Z   Errors: N`.
* **`-DryRun`:** no requests, nothing logged; prints what it would fetch.
  Checked on the test batch (52 would-fetch, 5,146 charts indexed) and, after
  the rebuild, on batch_01 (1,500 would-fetch, 0 already on disk, 5,187
  indexed) and batch_05 (WO rows go to `can`).
* **Empty folders (added 11/15):** a 404 or error now removes the year folder
  if it is empty, so a no-race probe leaves no empty `xxx-results-<year>`
  folder. The request line is untouched.

**Fairmount folder:** the FAN-coded jobs (2022–2024) create `fan-results-<year>`,
while the existing folders are `fp-results-<year>`. Skipping is unaffected (the
index is by track code and date, and FAN/FP are both indexed). Move them by hand
if you want one folder.

## 6. Test batch (`batch_00_test.csv`, 52 requests, about 6 minutes)

| rows | what | tells us |
|---|---|---|
| 35 | one date per feeder per year 2022–2026. 2023 dates are from the XMLs; other years from DED PP running lines where a horse ran there (ARP 2025, ATO 2026, …), otherwise **estimated** from the 2023 pattern (`date_source` column) | the URL pattern works for each feeder and year; an estimated-date 404 means "no race that day", not a failure |
| 2 | WO 2023-08-27 with `usa`, then the same date with `can` (`recheck=1`, so both run) | which country path Canadian charts use |
| 1 | CMR 2023-07-07, `usa` | whether Puerto Rico is under `usa` |
| 2 | Fairmount 2022-08-06 as FAN, then as FP | which code Fairmount used in 2022 |
| 8 | CT 11/14 back to 11/04 (Wed–Sat; 1–11 days old), not on disk | how soon a chart appears at the long-name address |
| 4 | CT 10/28–10/31 (15–18 days old), on disk under the short name only; `recheck=1`, saved to `chart_archive_recheck\CharlesTown\` | whether the long-name address has caught up by 2–3 weeks. Delete that folder afterwards |

**Results (Doug ran it 2026-11-15, 21:15–21:20; 52 requests, 45 ok, 7 × 404,
0 errors, no bot check, no 403):**

| question | answer | change made |
|---|---|---|
| long-name URL, 2022–2026 | works every year | none |
| Canadian path | WO: 404 under `usa`, ok under `can` | `country=can` for all 9 Canadian tracks |
| Puerto Rico | CMR 2023-07-07 404 (a known race day) | CMR dropped (Doug: US and Canada only) |
| Fairmount 2022 code | FAN ok, FP 404 | FAN 2022–2024, FP 2025+ |
| recent-date lag | CT 11/04–11/14 all ok on 11/15 (11/14 one day old) | nothing held back |
| bot check at 4–8 s | none, no 403 | none |
| feeder guesses | 404: ARP 2024-07-29 (a Monday; ARP raced Sat–Mon in 2023), ATO 2022-06-05, 2024-06-02, 2025-06-01 | these were single test dates; the batches probe the full window for every year. ATO now has the Saturday scan (§3) |

**CT recheck (10/28–10/31):** each long-name copy matched the short-name copy
already on disk: same page count (8, 9, 8, 8), same races (8 each), and the
same text once whitespace and one stray watermark glyph per page are ignored
(file sizes differ by 9–26 bytes). The `chart_archive_recheck` folder (4 PDFs,
640,588 bytes) was deleted. Empty folders left by the 404s were also removed:
`Fairmount Park\fp-results-2022`, `Camarero\` (with `cmr-results-2023`),
`Atokad Downs\ato-results-2022`, `-2024`, `-2025`, `Arapahoe Park\arp-results-2024`.

**Next:** run `batches/batch_01.csv` and `batch_02.csv` (commands at the top),
one per session (cap 1,500). After each, compare each track's hits with
`estimate_by_track_year.csv`, and build the ATO follow-up from the log.

## 7. Feeders: batch_01 + batch_02 (Doug, 2026-11-15/16)

Rebuilt from the logs (the window closed overnight). **Both ran to the end:**
every job in the CSV is in the log, in order; no `stop` row, no 403.

| batch | log | ran | requests | ok | 404 | errors | s/req |
|---|---|---|---|---|---|---|---|
| 01 | `chart_download_log_20261115.csv` rows 53–1552 | 11/15 21:29 → 11/16 00:07 | 1,500 | 827 | 671 | 2 | 6.3 |
| 02 | `chart_download_log_20261116.csv` | 11/16 05:07 → 06:09 | 578 | 299 | 279 | 0 | 6.4 |

The 2 errors are single `not a PDF` responses (LS 2022-04-29, LS 2026-04-24),
each followed by an ok, so not a block. 1,126 new PDFs = 1,126 `ok` rows.

| track | downloaded | expected (estimate) | 404 rate | note |
|---|---|---|---|---|
| PRM | 394 | 395 | 15% | on target |
| ARP | 105 | 176 | 57% | **short**: 2024 6 (Sep 7–22 only), 2025 12 (Sep 13 – Nov 14); 2026 races Fri–Sun, Fridays probed only on PP dates |
| GIL | 34 | 30 | 66% | on target (7 a year) |
| LS | 201 | 205 | 51% | on target; 2 retries |
| ATO | 7 | 8 | 94% | 2022: no Saturday hit; 2024 May 11; 2025 Aug 16; 2026 Aug 29–30, Sep 5–7 |
| RP | 304 | 313 | 50% | on target |
| SWF | 81 | 75 | 39% | on target |
| **total** | **1,126** | **1,202** | **46%** | |

**Follow-up** `batches/followup_feeders_01.csv` (11 requests): ATO Fri/Sun/Mon
around each Saturday hit not already covered (2024-05-10/12/13,
2025-08-15/17/18, 2026-08-28, 08-31, 09-04) + the 2 LS retries. ATO 2022 had no
Saturday hit in May–Oct; not followed up (a Sunday-only or outside-window meet
would need a separate probe). **ARP open:** the 2024 and 2025 meets look moved
or cut short and 2026 runs Fri–Sun; a probe of Fridays and of Sep–Nov 2025 is
not built yet.

**Follow-up run (Doug, 11/16 06:35, log `chart_download_log_20261116.csv`):**
ATO 2024-05-10 ok; the other 8 ATO dates 404 (so ATO = 2024 May 10–11,
2025 Aug 16 only, 2026 Aug 29–30 + Sep 5–7). Both LS retries were `not a PDF`
**again**. Each of those two dates gives a non-PDF every time while the
requests around them are fine, so it is the dates, not a block. They are not
retried; whether those days raced is open.

## 8. ARP probe (`batches/probe_arp_01.csv`, 119 requests)

Every Fri, Sat and Sun from Jun 1 to Nov 30 (2026: to Nov 14), plus the
holiday Mondays in that span (Labor Day and Columbus Day each year, Veterans
Day 2024-11-11), for 2024–2026. Dates already on disk or logged ok/404 are taken
out: 2024 49 requests (6 on disk, 27 logged 404), 2025 39 (13, 29), 2026 31
(29, 13).

**Result (Doug, 11/16 06:40–06:53; log `chart_download_log_20261116.csv`):**
119 requests, 45 ok, 74 × 404, 0 errors, no stop. The meets **moved to the fall**
in 2024 and 2025 and race Fri–Sun:

| year | new | ARP charts on disk now | meet (from the hits) |
|---|---|---|---|
| 2024 | 27 | 33 | Fri 9/06 – Sun 11/17 |
| 2025 | 17 | 30 | Fri 9/12 – Sun 11/16 |
| 2026 | 1 (Fri 7/31) | 30 | Fri 6/12 – Sun 8/16 |

No holiday Monday hit. The two weeks after each meet's last day were probed and
404'd, so the ends look complete. 2022 (25 charts) has hits on Sundays and Mondays
only, and every Saturday 404'd. Fridays were never probed for 2022.

**ARP 2022 Friday probe** (`batches/probe_arp_02_2022fri.csv`, built 11/16 at
Doug's request): 18 Fridays, Jun 3 – Sep 30 2022. **Run 11/16 10:02–10:04:
18 × 404**, 0 errors. ARP 2022 raced Sun + Mon only (to at least Sun 9/25).

**ARP 2022 end-of-meet probe** (`batches/probe_arp_03_2022end.csv`, built
11/16): every Fri, Sat, Sun and Mon from Sep 30 to Nov 30 2022, minus dates
already logged (Fri 9/30): 35 requests. **Run 11/16 13:15–13:19: 3 ok
(Sat 10/01, Sun 10/02, Mon 10/03), 32 × 404, 0 errors.** Nothing after 10/03.

**ARP 2022 = 28 charts, Sun 7/03 – Mon 10/03** (Sun + Mon, plus the closing
Saturday 10/01). Every Fri/Sat/Sun/Mon from Jun 3 to Nov 28 is now asked
**except Mon 9/26**, which no probe covered (the first probe stopped at 9/25,
the end probe started at 9/30). It is very likely a race day (every other
Monday from 7/04 to 10/03 has a chart): one request to finish 2022.

## 9. Live-track dates in group b (`live_track_dates_b03_07.csv`)

Group b has 322 rows in the live-loader folders (DED 9, EVD 23, FG 35 and
LAD 23 in batch_03; ELP 185 and GP 65 in batch_04; CT 27 in batch_06; MNR 32 in
batch_07). By construction the plan only probes dates **outside** each year's
span of charts on disk, so nearly all are season edges, and many will be 404s:

| track | rows | why not on disk |
|---|---|---|
| DED | 9 | New Year edges (Dec 30–Jan 3) of 2022/24/25/26 |
| EVD | 23 | 7 before DB coverage (2022 March); 16 opening week (late March / early April) before each year's first chart |
| LAD | 23 | 8 before DB coverage (2022 April); 15 late-April opening days |
| FG | 35 | 30 after DB coverage (2026, after 03-22: not loaded yet); 5 year-end edges |
| ELP | 185 | 129 late May / June dates from the 2023 meet (DB years start Jul 3–8, except 2023 Jun 10); 40 late Aug / early Sep; 16 after DB coverage (2026 after 08-23) |
| GP | 65 | 34 **already on disk** under hand-saved names (below); 16 Tue/Wed Jan–Feb 2026; 12 after DB coverage (2026 after 10-31); 3 year-end |
| CT | 27 | Christmas/New Year edges (Dec 17 – Jan 5) |
| MNR | 32 | Dec 10–27 meet end and mid-April opening; 4 after DB coverage (2026 after 11-04) |

**Inside a year's charted span in the DB (possible gaps), only GP 2026:**
the 8 Wednesdays 01-07, 01-14, 01-21, 01-28, 02-04, 02-11, 02-18, 02-25 (GP
raced Wednesdays in Jan–Feb 2024 and 2025, but the DB has none in 2026) and the
8 Tuesdays a day before each (GP did not race Tuesdays then, so probably 404).
Loading any of these is a later planned rebuild, not now.

**After batch_04 runs:** report which of these 16 dates downloaded
(`ok` in the log). Any that did are gaps in the live DB: list them here for the
planned rebuild; **do not load them.** **Result (batch_04, 11/16): all 16 were
404**, so GP did not race Tue/Wed in Jan–Feb 2026 and the DB has no gap there.
(Other batch_04 live-track results: section 12.) Run batch_04 **as committed**: a
rebuilt plan (with the fixed inventory) no longer contains these dates at all,
because they fall inside GP 2026's span on disk and the builder treats dates
inside a span as non-race days.

**GP 2026 hand-saved names.** `Gulfstream Park\gp-results-2026` holds 47 charts
named `GP020126.pdf` or `01.01.26 GP Results.pdf`, which the 11/15 inventory and
the downloader index did not recognise. They are all charted in the DB. The
downloader index now recognises both styles (only inside a `*results*` folder),
so batch_04 skips the 34 that are in it (dry run: 1,466 requests, 34 already
had). **Inventory fixed 11/16:** new `build/inventory.py` (read-only scan, all
four naming styles, archive downloads left out) regenerated
`build/inputs/inventory.json`: exactly the 47 GP files added, nothing else
changed (5,157 → 5,204 files). A scratch rebuild then has no GP Jan–Feb 2026 rows
(the committed batch_04 has 50).

## 10. Known gaps (`known_gaps.csv`)

Charts that are corrupt or missing **at Equibase**. `build_plan.py` reads this
file and never puts these dates in a batch (tested 11/16 on a scratch copy:
the LS dates drop out with the list and come back without it). Each one is
retried **once**, by hand, after its `retry_after` date, from its own small
batch; then `status` is set to `fixed` or `permanent`.

| track | date | problem | retry after | how |
|---|---|---|---|---|
| MNR | 2026-10-05 | downloaded 11/07, damaged (Unexpected EOF) | 2026-11-21 | by hand (live track; `load_chart.py --reload`) |
| LS | 2022-04-29 | not a PDF twice (11/15, 11/16); won't load on equibase.com (Doug) | 2026-11-30 | `batches/retry_ls_after_20261130.csv` |
| LS | 2026-04-24 | same | 2026-11-30 | same batch |

```powershell
# on or after 2026-11-30, once only
.\tools\chart_downloader.ps1 -JobsCsv .\scripts_dpv1\tracking\chart_archive\batches\retry_ls_after_20261130.csv
```

The 8 known gaps from `../chart_audit_2026-11-07.md` (image pages, short
files, EVD 2023-08-10) are files on disk, so the builder never asks for them
anyway; they are not in this list.

## 11. batch_03 (Doug, 2026-11-16 06:54 → 09:36)

Log `chart_download_log_20261116.csv` (rows from 06:54:01), transcript
`chart_download_transcript_20261116_065400.txt`. **Ran to the end:** 1,500
requests, every job logged in order, 931 ok, 569 × 404, 0 errors, no stop,
no 403, 6.5 s/request.

| track | requests | downloaded | expected (estimate) | 404 rate | note |
|---|---|---|---|---|---|
| CBY | 457 | 275 | 265 | 40% | on target (2022 65, 2023 53, 2024 54, 2025 52, 2026 51) |
| OP | 550 | 331 | 332 | 40% | on target |
| DEL | 403 | 325 | 255 + part of 2025 | 19% | 2022 88, 2023 85, 2024 77; 2025 75 of the first 97 (12 more rows in batch_04) |
| EVD | 23 | 0 | 0 | 100% | live track |
| DED | 9 | 0 | 22 | 100% | live track |
| LAD | 23 | 0 | 4 | 100% | live track |
| FG | 35 | 0 | 6 | 100% | live track |

**Live tracks: nothing downloaded.** All 90 DED/EVD/LAD/FG dates (section 9)
were 404, so the DB already has every chart these tracks ran in the probed
season edges; no files landed in the live folders and nothing is held for a
rebuild. (FG 2026 Mar 23 – Apr 9 and Nov 3–14: no races; DED New Year
edges: no races.) The DED/LAD/FG estimates assumed edge race days that did
not exist.

## 12. batch_04 (Doug, 2026-11-16 10:04 → 12:38)

Log `chart_download_log_20261116.csv` (rows from 10:04:30), transcript
`chart_download_transcript_20261116_100429.txt`. **Ran to the end:** 1,500
jobs in order, 1,466 requests (34 GP skipped, already on disk under the
hand-saved names), 832 ok, 634 × 404, 0 errors, no stop, 6.3 s/request.

| track | requests | downloaded | expected (estimate) | 404 rate | note |
|---|---|---|---|---|---|
| DEL | 120 | 78 | 85 (2026) | 35% | 2025 last 12 rows all 404 (2025 = 75 in all); DEL total 403 vs 425 |
| HOU | 299 | 201 | 210 | 33% | on target |
| IND | 831 | 547 | 464 + part of 2026 | 34% | 2022 127, 2023 116, 2024 124, 2025 123; 2026 57 of the first 93 (100 more rows in batch_05) |
| ELP | 185 | 0 | 49 | 100% | live track: no races on any season-edge date |
| GP | 31 | 6 | 69 | 81% | live track; estimate counted the 34 hand-named charts as new |

**Live tracks:**

* GP 2026 Tue/Wed Jan 6 – Feb 25 (16 dates): **all 404**, no live-DB gap.
* ELP (185 dates, incl. 2026 after 08-23): all 404, no gap.
* **GP November 2026: 6 downloaded**, all after the DB's last GP day
  (2026-10-31): 11-01 (14 pages), 11-06 (11), 11-07 (14), 11-08 (15),
  11-13 (12, 82 KB), 11-14 (13). Header dates match. **Gaps in the live DB,
  for the planned rebuild; not loaded, not committed** (untracked in
  `Gulfstream Park/gp-results-2026/`). `retrain_pipeline.discover_charts`
  lists all 6 under HELD (checked read-only 11/16). GP 11-03/04/05 and
  11-10/11/12 were 404 (no racing Tue–Thu).

**Running total (11/15–11/16 logs):** 2,980 new charts from 5,244 requests
(test batch 45, batch_01 827, batch_02 299, follow-up 1, ARP probe 45,
batch_03 931, ARP Fridays 0, batch_04 832).

## 13. batch_05 (Doug, 2026-11-16 13:19 → 16:00)

Log `chart_download_log_20261116.csv` (rows from 13:19:27), transcript
`chart_download_transcript_20261116_131926.txt`. **Ran to the end:** 1,500
requests in order, 1,113 ok, 386 × 404, **1 error**, no stop, no 403,
6.4 s/request. The error is one `not a PDF` for WO 2023-11-17, followed by an
ok (a single bad response, not a block). It is not logged ok or 404, so a
later rebuild would ask for it again; if it repeats, add it to `known_gaps.csv`.

| track | requests | downloaded | expected (estimate) | 404 rate | note |
|---|---|---|---|---|---|
| IND | 100 | 69 | (2026) | 31% | IND 2026 done: 126 vs 113; IND total 616 vs 577 |
| WO | 712 | 622 | 619 | 13% | on target (2023 126 of 127: the 1 error) |
| ALB | 281 | 178 | 170 | 37% | on target |
| BAQ | 239 | 121 | 130 | 49% | 2022 28, 2023 26, 2024 32 (Jun 23 – Nov 3), 2025 34 (Jun 29 – Nov 2); **2026 1** (May 14 only) vs 26: BAQ 2026 probably raced under another code; not checked |
| BTP | 168 | 123 | 93 + part of 2023 | 27% | 2022 93; 2023 30 so far (rest in batch_06) |

No live-track rows in batch_05.

**Running total (11/15–11/16 logs):** 4,096 new charts from 6,779 requests
(+ ARP end probe 3, batch_05 1,113).

## 14. batch_06 – batch_14 (Doug, 2026-11-16 18:42 → 2026-11-19 09:12)

Logs `chart_download_log_20261116.csv` (rows from 18:42) through
`_20261119.csv`; one transcript per run. Speed 6.1–6.4 s/request on every
full run. "est" = the plan's expected new charts for the jobs actually asked.

| batch | ran | asked | ok | est | 404 | errors | end |
|---|---|---|---|---|---|---|---|
| 06 | 11/16 18:42–21:19 | 1,500 | 846 | 800 | 652 (43%) | 2 | ran to the end |
| 07 | 11/17 05:33–07:22 | 1,038 | 582 | 578 | 455 (44%) | 1 | ran to the end |
| 08 | 11/17 10:08–12:46 | 1,500 | 965 | 961 | 535 (36%) | 0 | ran to the end |
| 09 | 11/17 14:37–17:13 | 1,500 | 814 | 877 | 686 (46%) | 0 | ran to the end |
| 10 | 11/17 17:14–19:50 | 1,500 | 885 | 909 | 615 (41%) | 0 | ran to the end |
| 11 | 11/17 19:51–22:29 | 1,500 | 1,039 | 1,043 | 461 (31%) | 0 | ran to the end |
| 12 | 11/18 05:08–07:46 | 1,500 | 798 | 795 | 701 (47%) | 1 | ran to the end |
| 13 | 11/18 07:53–09:46 | 1,068 of 1,500 | 781 | 799 | 284 (27%) | 3 | **STOPPED: 3 not-a-PDF in a row (bot check)** |
| 14 | 11/18 14:32, 11/19 09:12 | 3 + 3 | 0 | – | 0 | 3 + 3 | **STOPPED twice on the first 3 requests** |

**6,710 new charts** from 11,109 requests. Single `not a PDF` errors (each
followed by an ok, not a block): BTP 2026-05-15, CD 2023-05-12, KEE
2025-10-04, AQU 2026-04-25. They are not logged ok/404, so a rebuild asks
again.

**The block.** batch_13 stopped at 09:46 on 11/18 after TUP 2026-04-11/12/13
came back as HTML (the Imperva page). Both restarts (batch_14, 11/18 14:32
and 11/19 09:12) stopped on their first three requests (LA 2026-01-11/17/18).
No 403s. Per the rules nothing was changed in the request. The 435 jobs
batch_13 never got (TUP 40 incl. the 3 blocked, LA 395) are in
`batches/batch_13_rest.csv`.

Per track (ok / est, 404 rate):

* 06: BTP 337/342 (29%), CD 338/280 (52%), CNL 140/135 (39%), **CT 0/14
  (27 × 404)**, DMR 31/29.
* 07: DMR 188/176, FON 172/210 (34%), KEE 164/160, LEG 13/5, MED 41/25,
  **MNR 4/2 (28 × 404)**.
* 08: PRX 728/737, LRL 237/224. 09: LRL 391/439 (49%), PEN 423/438.
* 10: PEN 167/197 (58%), GG 308/314, MVR 390/373, TDN 20/25.
* 11: TDN 492/480, TAM 431/445, AQU 116/118. 12: AQU 307/319, SA 471/451
  (53%), FL 20/25. 13: FL 417/411 (9%), TUP 364/388 of the asked.

**Live-track downloads (held: not loaded, not committed):** **MNR
2026-11-08, 11-09, 11-10, 11-11** (`Mountaineer/mnr-results-2026/`), after
the DB's last MNR chart (11/04): live-DB gaps for the planned rebuild, like
the 6 GP Nov 2026 charts. CT: all 27 Christmas/New Year edge dates 404,
nothing held.

**Running total:** 4,096 (through batch_05) + 6,710 = **10,806 new charts**
from 17,888 requests.

## 15. BEL / BAQ / AQU, drops and missing codes (2026-11-19, no requests)

**Belmont.** BEL was closed July 2023 – September 2026 (NYRA ran as BAQ at
Aqueduct; the 2024–25 Belmont Stakes were at Saratoga). batch_16 had BEL
jobs for Apr–Jul of every year: the **244 jobs for 2024, 2025 and 2026 are
dropped** (moved to `batches/dropped_bel_closed_20261119.csv`; batch_16 now
1,256 rows). BEL 2022 (81) and 2023 May–Jul (38) stay. **build_plan.py
would put them back** (its windows come from 2023 race days): exclude them
before any rebuild.

What the logs show:

* **AQU 2026:** charts 1/01–4/26; **5/01–5/14 all 404, and 10/19–11/14 all
  404.** Nothing ran under AQU in the spring after 4/26 or this fall.
* **BAQ 2026:** only 5/14 (ok). Its other 52 jobs were Sep 2 – Nov 12, all
  404 (that is BEL). The spring/summer meet (about 4/30 – 7/12, before
  Saratoga) was never asked.
* **BAQ 2024 / 2025:** charts from 6/23 and 6/29 (one PP-known date each)
  then Sep–Nov. Their **spring/summer meets were never asked either** (the
  2023 window was fall only).
* Doug's BEL bet on 11/07 confirms BEL racing this fall.

**Proposed probes (not built):**

| probe | dates | requests |
|---|---|---|
| BEL 2026, stage 1 | Saturdays 9/05 – 11/14 | 11 |
| BEL 2026, stage 2 | Thu/Fri/Sun inside the span stage 1 finds (9/03 – 11/14 at most) | ≤ 32 |
| BAQ 2026 | Thu–Sun 4/30 – 7/12, less 5/14 (have) and 6/04–07 | 39 |
| SAR, Belmont Stakes weeks | 2024 6/06–09, 2025 6/05–08, 2026 6/04–07 | 12 |
| BAQ 2024 | Thu–Sun 4/25 – 7/07, less 6/23 (have) and 6/06–09 | 39 |
| BAQ 2025 | Thu–Sun 4/24 – 7/06, less 6/29 (have) and 6/05–08 | 39 |

(If the 2026 Belmont Stakes was not at Saratoga, the 2026 SAR rows 404 and
the BAQ week 6/04–07 needs adding.)

**Sharp drops in 2024–2026** (fully asked track-years, non-live tracks,
on-disk + new vs the estimate and 2022/23):

| track-year | have | expected | read |
|---|---|---|---|
| BAQ 2026 | 1 | 26 | meet/code change (above) |
| GG 2024 | 66 | 121 (2022/23) | real: Golden Gate closed mid-2024; 2025/26 correctly have no jobs |
| TUP 2024 | 57 | 82 | Jan 2024 mostly 404 (late start); fall meets never asked (2023 had none), but Dec 2025 has 2 PP-known charts |
| FAN 2025/26 | 0 | 60 | the FAN → FP rename (known); batch_15 not run yet |

MVR looked short in the estimate but is not: `tracks.csv` shows 44 (2025) and
63 (2026) charts on disk that the estimate's `on_disk` column does not.
The live DB tracks (CT, DED, ELP, EVD, FG, GP, LAD, MNR) look short only
because just their season edges were asked. Tracks in batch_14–20 (not run)
cannot be judged yet.

**Codes missing from `tracks.csv`** (DED PP lines 10/10–11/19, incl. ded1118y
and ded1119y, and Doug's bet logs; every bet-log code is in `tracks.csv`):

| code | seen | proposal |
|---|---|---|
| HCN | 62 PP lines, 5 last races; dates 7/24 – 8/23/2026 (Fri–Sun) | probe the 13 PP-known 2026 dates + Fri–Sun 7/10 – 9/06 (14) + 2025 Saturdays 7/19 – 8/30 as a code check (7). If HCN 2025 hits, CLS's batch_19 jobs should move to HCN |
| FPK | 2 PP lines (2025-07-08 Tue, 2025-09-06 Sat), no last race | not identified: Doug to name the track before any probe |
| EUR | 3 lines (Europe) | out of scope (US + Canada only) |

**Also proposed:** TUP fall Saturdays 2024 10/05 – 12/28, 2025 10/04 – 12/27,
2026 10/03 – 11/14 (33) to find the fall meets.

**Mop-up batch built:** `batches/mopup_01.csv` = ARP 2022-09-26 + WO
2023-11-17 (re-asked once; if it fails again, it goes in `known_gaps.csv`).

## 16. Pause, and the rules for resuming (Doug, 2026-11-20)

* **Bulk downloads are PAUSED** because of the bot check that started on
  11/18 (section 14). The pause lasts **at least a week**: no bulk run before
  **2026-11-27** (a week from this note; the block began 11/18 09:46).
* **When resuming:** **at most one batch per day**, **10–15 s between
  requests** and **at most 500 requests per run**. These are the downloader's
  existing parameters, so the request line itself is unchanged:

  ```
  .\tools\chart_downloader.ps1 -JobsCsv <batch.csv> -MaxRequests 500 -MinDelaySec 10 -MaxDelaySec 15
  ```

  Start with `mopup_01.csv` (2 requests), as in "Where things stand".
  `batch_13_rest.csv` (435) fits in one run. The 1,500-job batches need
  splitting into 500-job files first: a rerun of the same file skips only
  charts already on disk, so it would ask every 404 day again (30–50% of
  jobs). Not split yet.
* **If the block comes back at that pace, the archive STOPS** and Doug
  contacts Equibase. No further runs, and no change to the request, until
  then.
* Claude makes **no requests to Equibase**; Doug runs every download.
* **Updated 2026-11-21 (Doug), after the test run in section 17:** the pause
  now runs to **2026-11-28**. **No more test runs before 11/28.** Nightly DED
  charts are downloaded by hand in Doug's browser (not with the
  downloader).

## 17. Block test run (Doug, 2026-11-21 08:24–08:25)

A small run by Doug to see whether the Equibase block had cleared. Log
`chart_download_log_20261121.csv`; transcript
`chart_download_transcript_20261121_082459.txt` (gitignored, like the
others).

* **Jobs file:** `batches/batch_14.csv` (1,500 jobs; 15,999 charts on disk
  at the index step). The downloader's default delays were used (5 s between
  the two requests), not the section 16 resume settings.
* **2 requests, 2 errors, 0 charts:** LA 2026-01-11 and LA 2026-01-17, both
  `not a PDF`. These are the same first two batch_14 jobs that hit the bot
  check on 11/18 and 11/19. No 403s.
* **The run ended after the 2nd request.** There is no 3rd request, no
  `stop` row and no transcript end, so it was ended by hand before the
  3-in-a-row stop rule could fire.
* **Result: still blocked.** 2 of 2 requests came back as not-a-PDF, the
  bot-check response, and none returned a PDF. The stop rule did not fire,
  so this is a reading of the 2 responses, not a downloader STOP.
* Action (Doug): the archive stays paused to 11/28, with no test runs
  before then (section 16).

## 18. Resume after the pause (prepared 2026-11-29; NOT RUN yet)

Prepared by Claude, no requests (the downloader `-DryRun` only, which returns
before any web request). Doug runs both files himself.

**Status (from every `chart_download_log_*.csv`, the batch files and a fresh
read-only `inventory.py --include-downloads` scan of D:):**

* Logs 11/05–11/21: 10,912 ok, 7,321 × 404, 171 errors, 3 stops.
* **Archive downloads: 10,806 charts** (2022 2,333, 2023 2,289, 2024 2,227,
  2025 2,097, 2026 1,860), all still on disk. D: has 16,004 distinct good
  charts (track + date) in all, and 10 bad or non-PDF files.
* **Still to ask: 9,828 jobs.** That is 9,797 open jobs in the batch files
  (never asked, or only ever errored), plus the 31 new dates below. Known gaps
  are left out. By year: 2022 2,214, 2023 1,075, 2024 2,042, 2025 1,994,
  2026 2,003, after today's 500. At the 50–60% hit rate so far, that should
  give roughly 5,000–6,000 charts.

**Priority (Doug, 11/29).** The full list is in
`build/resume_20261129/priority_all.csv` (n, group, track, country, folder,
date, why), built by `build_resume.py`. `status.py` builds that script's
inputs, `status.json` and `inv_all.json`, in its own folder; the JSON is not
committed.

* **a. The 10 feeder tracks for 1.4** (RP PRM LS OP CBY HOU ARP CD GIL IND),
  2022–2026: **32 jobs.**
  * 2 open jobs: ARP 2022-09-26 (from `mopup_01`) and CD 2023-05-12 (one
    `not a PDF` in batch_06).
  * 30 dates after the plan's END (11/14), up to 11/28. These follow the
    2023 window rule, cut to the weekdays each track raced in Oct–Nov 2026:
    * RP: 8 (Wed–Sat)
    * CD: 10 (Wed–Sun)
    * IND: 12 (Mon–Sat). IND's 2024 and 2025 meets ended by 11/14, so most
      may 404.
  * OP and the others had no racing in that span. OP opens in December
    (2024: 12/06, 2025: 12/12), so it goes in a later top-up.
  * No other feeder track-year has an open job. Every PP-known feeder race
    date is on disk.
  * Left out: the LS 2022-04-29 and 2026-04-24 retries (after 11/30) and the
    4 damaged charts Doug re-downloads by hand (CD 2025-05-31, OP 2023-04-01,
    OP 2024-03-28, PRM 2024-05-18).
* **b. DED: 1 job.** The DB's DED race days (444) and the DED chart files
  (444) match one for one, 2022–2026, and every 2026 PP card date has a
  chart. The one gap is **2022-10-05**: a DED running-line date in the PP
  files that was never asked. The DB's 2022 meet starts 10/12.
  `retrain_pipeline` HOLDs it if it downloads, because `resume_*.csv` is in
  `batches/`.
* **c. Everything else: 9,795 open jobs.** Ordered by DED last-race shippers
  (`tracks.csv`), then by DED PP running lines at the track (`lastrace.json`,
  20 cards to 11/14; FPK lines counted for FAN/FP), then the plan's rank.
  Within a track, oldest date first.
  * The order starts WO, KEE, BTP (the single errors), then TP (48 lines),
    EDR, HPO, HAW, WRD, FMT, AQU, FE, TUP, SAR, MTH, LRC, FAN, FP, PID, WYO.
  * Then the tracks with no DED line in the plan's order (LA, EMD, ASD, HST,
    BEL …), with the steeplechase meets last.
  * This list replaces the order of batch_13_rest–batch_20. Those files are
    kept as they are.
  * The non-feeder 2026 dates still stop at 11/14. Their top-up is not built.

**Job files** (4-column format: track, country, folder, date):

| file | rows | contents |
|---|---|---|
| `batches/resume_20261129_test.csv` | 10 | RP 2026-11-18…11-28 (8), ARP 2022-09-26, CD 2023-05-12 |
| `batches/resume_20261129_day1.csv` | 490 | CD 2026-11-15…28 (10), IND 2026-11-16…28 (12), DED 2022-10-05, WO 2023-11-17, KEE 2025-10-04, BTP 2026-05-15, TP 2022-01-01…2026-04-09 (464) |

**Dry runs (11/29, no requests):**
* test: 10 would-fetch, 0 already on disk.
* day1: 490 would-fetch, 0 already on disk.
* Index at the time of the dry runs: 16,004 charts.

**Settings** (the section 16 rules):
* 10–15 s random delay between requests.
* Cap: 10 requests on the test, 490 on day1 (500 total).
* The downloader's stop rules are unchanged: 3 HTTP 403s in total, or 3
  not-a-PDF responses in a row.
* A transcript is written on every real run.

**Expected time:** about 12.9 s per request (the 12.5 s mean delay plus
0.4 s), so the test takes about 2 minutes and day1 about **1 h 45 min**,
plus a minute to build the index.

**Next batch: day 2, no sooner than 2026-11-30.** After day1's log is in,
rebuild with `build_resume.py` against a fresh `status.py`. That drops
everything day1 logged as ok or 404, so a 404 day is never asked twice.
On or after 11/30, the LS retry (`retry_ls_after_20261130.csv`, 2 requests)
can go in the same run.

## 19. Resume test run (Doug, 2026-11-29 14:37): STOPPED, read as the block

Log: `chart_download_log_20261129.csv`. Transcript:
`chart_download_transcript_20261129_143713.txt`. Settings: 10–15 s delays,
cap 10.

**Result: 3 requests, 3 × `not a PDF`, then the downloader's STOP.**
RP 2026-11-18, 11-19 and 11-20 came back 14:37:15–14:37:41. Nothing was
downloaded. The investigation afterwards sent no requests:

* **No response body was kept.** `Get-Chart` deletes a non-PDF response as
  soon as it reads the first 4 bytes, and the transcript only prints
  "not a PDF". So the page itself can't be shown. The downloader is
  unchanged.
* **The archive delay is not the cause:**
  * The same long-name URL served charts **1–3 days after the race**: CT
    2026-11-14 on 11/15; RP 11-13/11-14 on 11/16; GP, WO and CD 11-14 on
    11/16.
  * 137 ok responses came for race dates 21 days old or less (lag 1–21),
    alongside 160 404s.
  * Before the 11/18 block, **no date under 3 weeks old ever returned
    `not a PDF`.** Every earlier single not-a-PDF was for a date 185+ days
    old (LS, WO, BTP, CD, KEE, AQU). The 11/18–11/21 block rows were dates
    about 220 days old (TUP, LA).
  * Today's three, 9–11 days old, are the only recent-date errors in any log.
* **The hand-saved DED charts don't tell us anything about the archive URL.**
  * The DED charts Doug saves from his browser are short-named:
    `DED112726USA.pdf` (saved 11/28 08:29) and `DED112826USA.pdf` (11/29
    11:45), both valid PDF-1.3. All 30 DED 2026 files from 10/09 on are
    named this way.
  * The 30 long-name files (`2026MMDD-usa-ded-a-d.standard.pdf`) are the
    Jan–Feb 2026 charts, saved 9/18.
  * The short name is the name the browser gives the file. It doesn't show
    that the archive URL lags.
* **The pattern matches the block:**
  * Like 11/18 09:46, 11/18 14:32, 11/19 09:12 and 11/21 08:24, the first
    requests of the run all failed in a row.
  * They were on known race days (RP races Wed–Sat), where a missing chart
    would be a 404, not an HTTP 200 page.
* **Reading: (a), a block**, on everything the logs show. The one thing not
  confirmed is the page itself.

**Archive STOPPED (section 16 rule).** Doug decides about contacting
Equibase. `resume_20261129_test.csv` and `_day1.csv` are **not to be run**
until then. Nothing new was built, and no request or downloader change was
made.

## 20. Downloader RETIRED; hand downloads; all chart data to the live DB (Doug, 2026-11-29)

**UPDATE 2026-12-04 (Doug): live-DB tracks load live now; other tracks stay in scratch.**
"Load everything live at 1.4 go-live" no longer applies: 1.4 FAILED its pass mark on
11/30 (PHASE_6D_ROADMAP, "RESULT 2026-11-30"), so there is no go-live to wait for.
The rule from 12/04:
* **Hand-downloaded or archive charts for tracks ALREADY in the live DB** (tracks with
  race days in `scripts/racing_full.db`: CT, DED, ELP, EVD, FG, GP, LAD and MNR on 12/04)
  **load live with `load_chart.py` as normal maintenance.** That means its checked backup,
  its refusals and a PHASE_6E entry. These are input changes for horses with races
  there, as with the EVD/LAD charts on 11/05.
* **Charts for every other track stay in scratch** (`scratch_archive_impact/archive.db`)
  **until a model trained to use them passes its own test.**
* `process_inbox.py` routes each file by track: a live-DB track goes to the live DB
  through `load_chart.py`, unchanged, and anything else goes to scratch. The dry run
  prints which DB each file would go to, and duplicates are checked against that DB.
  `config.json` names only the scratch DB (`scratch_db`). The script still runs only
  when Doug says so.
* Proved on scratch copies on 12/04 (PHASE_6E entry of that date). A dry run and a
  failed run left both DB hashes unchanged; a good run put GP in the stand-in live DB
  only and TAM in scratch only.
* Nothing was loaded into the live DB on 12/04. Archive charts already on disk for
  live-DB tracks (e.g. the six GP Nov 2026 charts, held since 11/29) are not loaded
  yet. Loading them is a separate maintenance step on Doug's word.

The 11/29 text below is kept as the record. Where it says the inbox targets scratch
only, or that everything loads live at 1.4 go-live, the update above replaces it.

**The downloader is retired.** Equibase blocked scripted requests on 11/18
(batch_13), 11/18 14:32, 11/19, 11/21 and again on 11/29 (section 19). Doug is
not contacting Equibase.
* `tools/chart_downloader.ps1` is not to be run again.
* No more batch files are built for it. The `batches/` files and the
  `resume_20261129_*` files are kept as a record only.
* Nothing may be automated (a script, a browser or anything else) to get past
  the bot check.

**Hand downloads (from 11/29).**
* Doug downloads charts himself, in his own browser and at his own pace.
* The work list is `D:/Benter Model_v2 Data/hand_downloads/hand_list.html`,
  with the same rows in `hand_list.csv`. It comes in sets of 25: rank,
  track, date, the DED starts each chart fills, and the Equibase archive
  link.
* Built by `scripts_dpv1/hand_downloads/coverage.py report ... --write-list`.
  * It ranks every missing chart by the DED starts it fills: a horse's last
    race counts 3, its 2nd race back 2, its 3rd 1.
  * Starters on the current meet's cards (from 2026-10-09) count double.
  * It leaves out charts already in the DB or the archive, and dates the old
    downloader logged `none`.
  * Every open row of `known_gaps.csv` is always listed.
* Doug saves PDFs into `D:/Benter Model_v2 Data/hand_downloads/inbox/`.
  `scripts_dpv1/hand_downloads/process_inbox.py` is run **only when Doug
  says so**. It is a dry run by default; `--execute` does the work:
  1. Checks the file is a valid PDF.
  2. Reads the track and date from the chart header (never from the file
     name).
  3. Skips duplicates into `inbox/duplicates/`.
  4. Renames the file to the archive format and moves it to
     `<track folder>/<trk>-results-<year>/`.
  5. Loads it into the target DB in `hand_downloads/config.json`.
  6. Ticks the chart off the list and prints coverage before and after.
  * Anything it can't identify stays in the inbox, with a line in
    `inbox/_notes.txt`.
  * `header_names.json` holds the chart-header names that `tracks.csv`
    doesn't spell the same way (SWF, ATO, CT, MNR …).
* **(Superseded 12/04: routed by track, see the update above.) Target DB: the scratch copy with the archive loaded**,
  `D:/Benter Model_v2 Data/scratch_archive_impact/archive.db`, because Part 2
  (the live load) did not run. It changes to the live DB only on Doug's word.
  With the live DB as target, the script calls `load_chart.py` unchanged,
  with its backup and its refusals, including the new-track refusal.

**Decision (Doug, 11/29): all chart data goes to the LIVE DB eventually**:
the archive's 10,800 charts and every hand download, giving one DB and a
model that can handle any track's PP file.
* The condition: check first what it does to the live 1.3.2 model.
* The impact check is in `scripts_dpv1/archive_impact/` (scratch DBs in
  `D:/Benter Model_v2 Data/scratch_archive_impact/`). The result is in the
  "Archive impact check" entry in PHASE_6D_ROADMAP.
* **The live DB was not loaded:** 1.3.2's features change for horses with
  history at the new tracks, so its picks would change. Doug decides the next
  step.

**Decisions (Doug, 11/29, after the impact report):**
* **(Superseded 12/04: 1.4 failed 11/30; live-DB tracks load live now, see the update above.) The live load waits for 1.4.** When 1.4 goes live, all archive charts and
  every hand chart go into the live DB together, with one PHASE_6E
  input-change entry and one side-by-side streak restart.
* Until then the live DB is unchanged and the streak carries on from 10/14.
* The six-card measurement is not rerun (the code check settles it; see the
  roadmap).
* **(Superseded 12/04 for live-DB tracks.) Inbox target stays the scratch `archive.db`**, including the DED 2022 gap
  days (2022-10-05..08 and late Feb–Mar 2022). Those days are not on disk;
  Doug downloads them by hand from set 1.
* **Hand list:**
  * EVD 2023-08-10 is removed (permanent, image-only; `known_gaps.csv`
    status `permanent`).
  * Non-US/Canada codes (MEY, HCH, ASC, HIP) are left out.
  * HCN, EUR, GPW and AP links are marked "unverified". HCN and EUR are
    Equibase's own codes (its DED charts print them in Last Raced), but no
    link of theirs has been tried.
  * Starters before 2023 count half, since 2022 is history only in the 1.4
    plan. This keeps the first 100 rows on the starts that matter most.
  * Doug works one set of 25 per sitting, from set 1.

**Archive load (scratch, 11/29):**
* 10,786 of 10,798 archive charts loaded with `load_chart.py`'s checks
  (`archive_impact/load_archive.py`), 24 new tracks created, integrity OK.
* 12 charts did not load. They are added to `known_gaps.csv` for hand
  re-download:
  * 10 damaged PDFs (bad Ascii85 streams or a password-locked file):
    PRX 2023-01-10, PEN 2023-07-05, FL 2023-08-30, WO 2024-07-13,
    LRL 2025-06-21, DEL 2025-07-16, PEN 2025-09-03, BAQ 2025-10-25,
    LRL 2025-11-07, TAM 2025-11-19.
  * 2 that the live parser doesn't read as charts: FAN 2022-08-06 and
    FL 2023-08-15.

## Not done / open

* GPW 2022, Stockton, Les Bois, Atlantic City, Retama TB: no codes or dates, so
  no jobs. HCN and EUR: dates listed separately, not in a batch.
* Other small meets can move as ATO did. The per-track hit check after each
  batch is how a shortfall shows up.
* Loading these charts into the DB is a separate decision (pars, feature build,
  retrain; see PHASE_6D_ROADMAP 1.4 item 4). This plan only fills the archive.
* GG's closing date and the PM/NP dates are from memory, not checked against a
  source (TwinSpires only says "closed").

## Where things stand (2026-11-29, evening)

* **Downloader RETIRED.** From now on charts come only from Doug's hand
  downloads, worked from `hand_list.html` through the inbox script
  (section 20).
* The archive (10,786 charts) is loaded **only in the scratch copy**. Nothing
  was loaded into the live DB.

## Where things stood (2026-11-29, afternoon)

* **UPDATE 14:37: the test run STOPPED on 3 not-a-PDF responses (section
  19). Read as the block. The archive is stopped and Doug decides about
  contacting Equibase. Do not run the resume files.** What follows is the
  morning's prep, kept for reference.
* **The pause has ended** (to 11/28). Resume files are prepared but not run
  (section 18):
  * `resume_20261129_test.csv` (10 requests) first.
  * Then, if the test is clean, `resume_20261129_day1.csv` (490 requests).
  * Settings: 10–15 s delays, 500 requests a day, one batch a day.
* **If the test comes back as not-a-PDF or HTTP 403, the archive STOPS** and
  Doug decides whether to contact Equibase. No change to the request.
* **Still to ask:** 9,828 jobs (9,328 after today). The 10,806 archive charts
  so far are all on disk.
* **Known gaps, all open:**
  * MNR 2026-10-05: by hand, live track.
  * LS 2022-04-29 and LS 2026-04-24: retry on or after 11/30.
  * The 4 damaged charts: Doug, by hand.
* Held, not loaded: 6 GP and 4 MNR Nov 2026 charts (as below).

## Where things stood (2026-11-19)

* **Done:** test batch, batch_01–12, feeder follow-up, ARP probes 01–03;
  batch_13 to job 1,068. **10,806 new charts** from 17,888 requests. Logs
  through 11/19 committed.
* **Blocked since 11/18 09:46** (the Imperva page; batch_13 and two restarts
  stopped on not-a-PDF). Nothing to change in the downloader. **Paused until
  2026-11-28 (Doug, 11/20, extended 11/21 after a 2-request test run that was
  still blocked; sections 16–17): no test runs before then; nightly DED
  charts by hand in Doug's browser. Then one batch a day, 10–15 s
  delays, 500 requests per run; if blocked again at that pace, the archive
  stops and Doug contacts Equibase.** Next run, after the pause:
  `mopup_01.csv` (2 requests) first; if both come back as a PDF or a 404, then
  `batch_13_rest.csv` (435), then batch_14 split into 500-job files. If they come
  back as not-a-PDF, stop (section 16).
* **Held, untracked, not loaded:** 6 GP Nov 2026 + 4 MNR Nov 2026 charts
  (11/08–11/11), live-DB gaps for the planned rebuild.
* **BEL:** 244 closed-period jobs dropped from batch_16. Probes proposed
  (section 15): BEL 2026, BAQ 2024–26 spring/summer, SAR Belmont Stakes
  weeks, HCN, TUP fall. FPK needs identifying. Not built until Doug says.
* **Dated retries:** MNR 2026-10-05 after 11/21 (by hand, live track);
  LS x2 on/after 11/30 (`batches/retry_ls_after_20261130.csv`).
* **Roadmap:** PHASE_6D_ROADMAP "Queued after this" #4, chart top-up for the
  DB's 8 tracks, starts after the side-by-side streak passes (4 of 14 on
  11/19).

## Where things stood (2026-11-16, end of session)

* **Done:** test batch, batch_01–05, feeder follow-up, ARP probes 01–03.
  4,096 new charts from 6,779 requests. All logs committed (last e2d118c).
* **Next run:** batch_06 (1,500 requests: BTP, CD, CNL, CT, DMR; 27 CT
  Christmas/New Year edge dates), then batch_07 (MNR live rows), then
  group c (batch_08–20). After each one: summary per track (section 11
  format), commit the log only, list any live-track dates that downloaded.
* **Held, untracked, not loaded:** 6 GP Nov 2026 charts
  (`Gulfstream Park/gp-results-2026/20261101…20261114-usa-gp-a-d.standard.pdf`),
  live-DB gaps for the planned rebuild (section 12). Don't commit or load
  them except with that rebuild.
* **Small follow-ups (not built):** ARP 2022-09-26 (1 request, finishes ARP
  2022); WO 2023-11-17 (one `not a PDF` in batch_05; re-ask once, then
  `known_gaps.csv` if it repeats); BAQ 2026 (1 chart vs 26 expected: check
  which code the 2026 meet used).
* **Dated retries:** MNR 2026-10-05 after 11/21 (by hand, live track);
  LS x2 on/after 11/30 (`batches/retry_ls_after_20261130.csv`).
* **Roadmap:** PHASE_6D_ROADMAP "Queued after this" #4, chart top-up for the
  DB's 8 tracks, starts after the side-by-side streak passes.
