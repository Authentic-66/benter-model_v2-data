# Shadow look back (LOOK BACK, NOT A TEST)

29 DED cards, 2026-10-10 to 2026-12-03 (12/02 left out: built after the races; 12/04 and 12/05: no results yet).
Both sides rebuilt from results-loaded DBs with the same code (card_picks with the card's PP file), so each card is its starters only. CONTROL = plain copy of the live DB; SHADOW = live + every archive and hand-downloaded chart. Shipper = last PP race at a track outside the live DB's 8. Information only.

## Shadow vs control: how much the picks change

- Races: 248. **#1 changes: 51** (21%); shipper involved (old or new #1 a shipper): 21, no shipper: 30.
- **Top-4 set changes: 89** (36%); a shipper among the horses that moved in or out: 45, none: 44.
- P(ITM) moves: mean 2.93 pts over 2042 horses; 316 horses moved 5 pts or more, 116 of them shippers (shippers are 158 of 2042 horses, 8%).
- Mean move, shippers 11.40 pts; non-shippers 2.22 pts.

Biggest P(ITM) moves (control -> shadow):

| card | race | pgm | horse | shipper | control | shadow | move |
|---|---|---|---|---|---|---|---|
| 2026-10-10 | R7 | 2 | Perceptive | yes | 0.202 | 0.658 | +45.6 |
| 2026-10-10 | R2 | 6 | Pondicherry | yes | 0.399 | 0.778 | +37.9 |
| 2026-11-24 | R4 | 1 | K Dog | yes | 0.290 | 0.624 | +33.4 |
| 2026-10-15 | R2 | 2 | Wickedwithbourbon | yes | 0.694 | 0.379 | -31.5 |
| 2026-10-17 | R4 | 7 | Periphery | yes | 0.093 | 0.401 | +30.8 |
| 2026-10-14 | R2 | 7 | Skipthe Line | yes | 0.100 | 0.391 | +29.1 |
| 2026-10-28 | R1 | 7 | Purse Thief | yes | 0.260 | 0.548 | +28.8 |
| 2026-11-19 | R4 | 8 | Powerful | yes | 0.571 | 0.294 | -27.7 |
| 2026-10-16 | R4 | 6 | Adelyn's Rocking | yes | 0.272 | 0.535 | +26.4 |
| 2026-11-25 | R8 | 9 | Ambrose | yes | 0.179 | 0.431 | +25.2 |
| 2026-10-22 | R4 | 10 | Cause I'm Rollin | yes | 0.260 | 0.499 | +24.0 |
| 2026-10-21 | R7 | 1 | Whata Moon | yes | 0.301 | 0.538 | +23.7 |
| 2026-11-12 | R5 | 10 | Carrythe Flag | yes | 0.229 | 0.465 | +23.6 |
| 2026-10-17 | R8 | 12 | Wedding Gift | yes | 0.172 | 0.406 | +23.4 |
| 2026-11-04 | R4 | 3 | Time to Tell | yes | 0.479 | 0.711 | +23.1 |

## Scored against the results

| | control | shadow |
|---|---|---|
| #1 win | 69/248 (27.8%) | 74/248 (29.8%) |
| #1 ITM | 170/248 (68.5%) | 166/248 (66.9%) |
| winner in top 4 | 195/248 (78.6%) | 185/248 (74.6%) |
| ITM finishers in top 4 (of 3 a race) | 501 (2.02/race) | 500 (2.02/race) |
| ITM log loss, all (2042 starters) | 0.5904 | 0.5873 |
| ITM log loss, shippers (158 starters) | 0.6227 | 0.5848 |
| ITM log loss, non-shippers (1884 starters) | 0.5877 | 0.5875 |

Look back, not a test: these cards were seen before the shadow existed, the samples are small, and nothing here can change the live model or lift HOLD_STATUS. The registered forward test decides.
