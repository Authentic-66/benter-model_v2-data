# 1.4 item 3: 20 beaten horses checked by hand against their charts (2026-11-30)

Picked from the live DB (read-only) by `out/item3_spotcheck_pick.csv` (14 random beaten horses, 2 last-placed,
2 in DQ races with crossing != official, 2 behind a dead heat; seeds 20261130/1/2/3). Chart text of each race's
horse table: `item3_spotcheck_chart_text.txt`. The Fin column token is position + margin over the next horse to
cross (fractions are one digit over one digit, so `1113/4` = 1st by 11 3/4). Total = sum of the margins of every
crossing position ahead, a dead-heated position's margin counted once.

| # | race | horse | crossed (official) | hand sum from the chart Fin column | bundle_items total | ok |
|---|---|---|---|---|---|---|
| 1 | GP 2019-08-22 R2 | Justcallmenorman | 5 | 2 1/4 + 3/4 + 3/4 + 1 1/2 = 5.25 | 5.25 | yes |
| 2 | GP 2020-01-25 R4 | Makea Classic | 4 | 3/4 + 1 1/4 + 5 3/4 = 7.75 | 7.75 | yes |
| 3 | CT 2021-01-06 R6 | I'm Able (last, behind DH 3rd) | 10 | 1 1/2 + Nk + Nk(DH, once) + Nk + 2 + 3/4 + 3/4 + 3 3/4 = 9.50 | 9.50 | yes |
| 4 | GP 2021-02-27 R3 | Joyof Painting (DQ race) | 3 (2) | 2 3/4 + 1 = 3.75 | 3.75 | yes |
| 5 | CT 2021-11-17 R4 | Strollntothebank | 4 | 3/4 + Nk + 3/4 = 1.75 | 1.75 | yes |
| 6 | GP 2022-03-13 R7 | Star Sign (behind DH 7th) | 9 | 4 1/4 + 3/4 + 1 1/2 + 2 1/2 + 1 1/4 + Nk + Nk(DH, once) = 10.75 | 10.75 | yes |
| 7 | CT 2023-03-02 R1 | Tina's Song | 6 | 11 3/4 + 1 + 3/4 + 2 1/2 + 6 3/4 = 22.75 | 22.75 | yes |
| 8 | CT 2023-09-23 R3 | Scarlet Rebel (last) | 8 | 3 3/4 + 1 1/2 + 1 1/2 + 2 1/2 + 2 3/4 + 3/4 + Nk = 13.00 | 13.00 | yes |
| 9 | DED 2023-11-17 R8 | Spheroid (last) | 7 | 5 3/4 + 2 1/4 + 3 1/2 + Nk + 1 1/2 + 8 1/4 = 21.50 | 21.50 | yes |
| 10 | GP 2024-02-09 R7 | Catherine Wheel | 2 | 5 3/4 = 5.75 | 5.75 | yes |
| 11 | MNR 2024-05-20 R1 | Sinaloa (DQ race, winner DQ 1->7) | 6 | 8 1/2 + 4 1/2 + 5 1/4 + 9 + Nk = 27.50 | 27.50 | yes |
| 12 | MNR 2024-07-23 R5 | Dixie Rag (DH 3rd) | 3 | 2 + 1/2 = 2.50 | 2.50 | yes |
| 13 | GP 2024-08-17 R7 | Ruiz Junior | 7 | Nk + 3 + 4 1/4 + 1 1/2 + 4 + 8 = 21.00 | 21.00 | yes |
| 14 | GP 2024-09-06 R8 | Dropkick Murphy | 5 | Ns + 3/4 + 3/4 + Nk = 1.80 | 1.80 | yes |
| 15 | FG 2025-03-03 R8 | Star Ready (DQ 2->4) | 2 (4) | 1/2 = 0.50 | 0.50 | yes |
| 16 | GP 2025-03-07 R4 | Money Tour (last) | 6 | 4 + Nk + 6 3/4 + 1 1/2 + 4 1/2 = 17.00 | 17.00 | yes |
| 17 | GP 2025-04-05 R2 | Anacapri | 6 | 4 1/2 + 3/4 + 3/4 + 3/4 + Ns = 6.80 | 6.80 | yes |
| 18 | GP 2025-04-19 R7 | Red River Rebel | 2 | 3/4 = 0.75 | 0.75 | yes |
| 19 | MNR 2025-12-09 R6 | Fancy Princess | 4 | 5 1/4 + 1 1/2 + 3 1/4 = 10.00 | 10.00 | yes |
| 20 | MNR 2026-07-08 R2 | Royal Salute | 2 | 1 3/4 = 1.75 | 1.75 | yes |

Nose 0.05, Head 0.1, Neck 0.25 (the live parser's values). **20 of 20 agree.** (Row 7: I first read `1113/4` as
13 3/4; the chart's fraction convention makes it 11 3/4, which is what the code has.)
Also checked on the whole live DB: the copied margin rule reproduces `entries.beaten_lengths` for all 282,144
beaten finishers; every crossing winner gets 0; 187 of 325,103 finishers get no total (a gap or missing margin ahead).
