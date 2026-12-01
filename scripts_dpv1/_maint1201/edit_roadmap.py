p='PHASE_6D_ROADMAP.md'; s=open(p,encoding='utf-8',newline='').read(); nl='\r\n' if '\r\n' in s else '\n'; s=s.replace('\r\n','\n')
i=s.index('* **"Clearly behind": NOT YET SET.**'); j=s.index('* **Input change inside the window (2026-11-04):**',i)
new='''* **"Clearly behind": SET 2026-12-01 (proposed wording, shown to Doug), at
  27 of 40.** Over the first 40 qualifying races, the reranked #1 has **at
  least 6 fewer in-the-money finishes** than the base #1 (15 points of 40;
  5 fewer is not enough). **"No better" on log loss:** the summed P(ITM) log
  loss over all starters in those 40 races is equal to or higher under the
  reranked probabilities than under the base. Both must hold.
  * **Official count:** the races, the two #1s and the probabilities **as
    logged** before post (`tracking/reranker_changes.csv`, `both_ran` = 1).
    Races are never re-judged with corrected inputs. From the first card
    built after the 2026-12-01 maintenance release the logged picks use the
    fixed speed reader; report races 1-27 (old reader) and 28-40 (fixed)
    separately as well as pooled. Decide on the pooled 40.
  * **Not blind, stated plainly.** This line was to be written before anyone
    tallied. It was not: the tally through race 27 (11/05-11/28) was seen
    first. Reranked #1 6 W / 17 ITM, base #1 8 W / 13 ITM; in the money only
    the reranked #1 10, only the base #1 6, both 7, neither 4. The corrected-
    speed re-run of the same races had been seen too (7 W / 17 ITM).
  * **Where 6 comes from.** If the two #1s were equally good and differed as
    often as so far (16 of 27), a deficit of 6 or more in 40 fresh races comes
    up by chance 13% of the time (5: 18%, 8: 6%). The number was not
    chosen from the current standing.
  * **What it means now.** The reranked #1 is 4 ahead, so the rule can only
    trigger if it loses the last 13 by a net 10 or more (under 0.1% by chance).
    In practice the reranker passes this review at 40. The review then says
    "not clearly worse", not "better".
'''
s=s[:i]+new+s[j:]
open(p,'w',encoding='utf-8',newline='').write(s.replace('\n',nl))
