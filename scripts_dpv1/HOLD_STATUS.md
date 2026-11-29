# HOLD_STATUS

**Status: ON HOLD**
**Date:** 2026-11-29 (Doug)

## Rule

Pre-registered in `PHASE_6D_ROADMAP.md` (pass mark set 2026-11-21):

> If Test 1 fails, or Test 2 fails or stops early: the model goes on hold,
> and HOLD_STATUS is written then.

## Reason

Test 1 failed. The $2 place ROI was −0.6% over 40 bets ($79.50 back on
$80), and the pass mark was above 0%. That fits the out-of-sample result
for the same rule: −17.1% over 625 bets (`tracking/overlay_test.md`
section 6). The roadmap records it under "RESULT 2026-11-29".

## In effect

No real-money bets based on model signals. That covers:

- high-confidence place bets
- overlays
- the model's #1

## Continuing as normal

- Nightly card builds (runbook part B).
- Chart loading and scoring.
- The part C side-by-side streak (10 of 14).
- The reranker review (27 of 40).
- Consensus and bet-type tracking.
- The 1.4 feeder candidate work on the scratch DB.

The hold does not change the live model (`dpv1.3.2-5track-stretch` +
`pp-reranker-1.0`), the DB, the runbook or the nightly pipeline. No code
reads this file.

## Lifting the hold

Only a model version that passes its own pre-registered out-of-sample test
can lift the hold (for example, 1.4 against the 1.3.2 control). It also
needs a betting test that is set before any results are known.
