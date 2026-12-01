"""One-off edit of explore.py: ALL in a consolation row is a wildcard; own-money pool impact column."""
import re

p = 'exotics_study/explore.py'
s = open(p, encoding='utf-8').read()
a = s.index('def ex_ret(')
b = s.index('def pk_tickets(')
s = s[:a] + '''def paid(h, v, cost, pool):
    """Return on h winning $1 combos at chart payoff v: (as printed, with our own money in the pool at a 20% takeout)."""
    if not h:
        return 0.0, 0.0
    return h * v, (h * (pool + cost) * .8 / (pool * .8 / v + h) if pool else np.nan)


def ex_ret(T, pays, pool):
    r = q = 0.0
    for p, v in pays:
        x = paid(sum((p[0] == "ALL" or a in p[0]) and (p[1] == "ALL" or b in p[1]) for a, b in T), v, len(T), pool)
        r, q = r + x[0], q + x[1]
    return r, q if pool else np.nan


''' + s[b:]
a = s.index('def pk_ret(')
b = s.index('band = lambda')
s = s[:a] + '''def pk_ret(T, pays, cost, pool):
    """A combo is paid by the best row it matches. A row for all n legs, or with ALL in it, needs every named leg (ALL = any horse);
    a row for k < n legs without ALL needs exactly k legs right, or k or more when no row pays n."""
    n = len(T)
    top = max(k for _, k, _ in pays)
    if top == n and len(pays) == 1 and "ALL" not in pays[0][0]:
        x = paid(int(np.prod([sum(h in p for h in t) for t, p in zip(T, pays[0][0])])), pays[0][2], cost, pool)
        return x[0], (x[1] if pool else np.nan)
    H = defaultdict(int)
    for cb in product(*T):
        best = None
        for i, (p, k, v) in enumerate(pays):
            ok = [x == "ALL" or h in x for h, x in zip(cb, p)]
            hit = all(ok) if k == n or "ALL" in p else (sum(ok) == k if k < top or top == n else sum(ok) >= k)
            if hit and (best is None or v > pays[best][2]):
                best = i
        if best is not None:
            H[best] += 1
    r = q = 0.0
    for i, h in H.items():
        x = paid(h, pays[i][2], cost, pool)
        r, q = r + x[0], q + x[1]
    return r, (q if pool else np.nan)


''' + s[b:]


def sub(x, y, n=1):
    global s
    assert s.count(x) == n, x
    s = s.replace(x, y)


sub('from itertools import permutations', 'from itertools import permutations, product')
sub('len(T), ex_ret(T, e["pays"])) + seg)', 'len(T), *ex_ret(T, e["pays"], e["pool"])) + seg)')
sub('c, pk_ret(T, s["pays"])) + seg)', 'c, *pk_ret(T, s["pays"], c, s["pool"])) + seg)')
sub('"how rule day cost ret track', '"how rule day cost ret adj track')
sub('''def stat(q):
''', '''def stat(q):
    z = q[q.adj.notna()]
    d = boot(z, "adj") if len(z) else dict(roi=np.nan, lo=np.nan, hi=np.nan, lo90=np.nan)
    return {**boot(q, "ret"), "adj_races": len(z), **{"adj_" + k: d[k] for k in ("roi", "lo", "hi", "lo90")}}


def boot(q, col):
    q = q.assign(ret=q[col])
''')
sub('for k in ("roi", "lo", "hi", "lo90", "hit", "top_share"):', 'for k in ("roi", "lo", "hi", "lo90", "hit", "top_share", "adj_roi", "adj_lo", "adj_hi", "adj_lo90"):')
sub('''"| lower bound > 0:", int((cells.lo > 0).sum()))''', '''"| lower bound > 0:", int((cells.lo > 0).sum()),
          "|| with own money in the pool: ROI > 0:", int((cells.adj_roi > 0).sum()), "| lower bound > -10%:", int((cells.adj_lo > -.10).sum()), "| > 0:", int((cells.adj_lo > 0).sum()))''')
sub('''f2.sort_values("roi", ascending=False)''', '''f2.sort_values("adj_roi", ascending=False)''')
sub('''f2.sort_values("lo", ascending=False)''', '''f2.sort_values("adj_lo", ascending=False)''')
s = s.replace('TOP 25 BY ROI', 'TOP 25 BY ROI (own money in the pool)').replace('TOP 25 BY LOWER BOUND', 'TOP 25 BY LOWER BOUND (own money in the pool)')
open(p, 'w', encoding='utf-8', newline='\n').write(s)

p = 'PHASE_6D_ROADMAP.md'
s = open(p, 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip('\n')
s += '''

**Corrections found during the explore run (2026-12-01; made after the first
explore table, before any holdout ticket).** Found because HOU Pick 3 showed +168%.
* MNR charts print every payout row twice; the second copy is dropped (it would
  double MNR's returns). Also dropped: exacta rows with a base under $1 and Pick
  rows with a $0.10, $0.60 or $5 base (misread or rare).
* In a consolation row such as `7-3-ALL`, ALL is any horse, not a correct leg. A
  combination is paid once, by the best row it matches.
* **Own money in the pool.** Small pools ($100-900) paid the replay more than the
  pool held. Each result is also given with the ticket's own money added (20%
  takeout assumed; races with no parsed pool left out of that column). The
  shortlist and the pass mark use this column, which is the stricter one.
* Exactas whose second does not match the official second are left out.
'''
open(p, 'wb').write(s.replace('\n', '\r\n').encode('utf-8'))
