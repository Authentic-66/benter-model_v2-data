"""One-off edit of extract.py: duplicate rows, misread bases, exacta second-place check."""
p = 'exotics_study/extract.py'
s = open(p, encoding='utf-8').read()


def sub(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


sub('e={}, win=set(), st=0)', 'e={}, win=set(), sec=set(), st=0)')
sub('''            r["win"].add(k)
''', '''            r["win"].add(k)
        if (off if off is not None else fin) == 2:
            r["sec"].add(k)
''')
sub('''        X[rid, NAMES[nm]].append((base, nums, q, pay, pool, car))
''', '''        w = NAMES[nm]
        if base not in ((1.0, 2.0) if w == "EX" else (0.2, 0.5, 1.0, 2.0, 3.0)):
            dup[w, f"misread or rare base ${base}", y] += 1
            continue
        row = (base, nums, q, pay, pool, car)
        if row in X[rid, w]:
            dup[w, "row printed twice", y, R[rid]["t"]] += 1   # MNR charts print every row twice
            continue
        X[rid, w].append(row)
''')
sub('samples = Counter(), Counter(), Counter(), Counter(), []', 'samples = Counter(), Counter(), Counter(), Counter(), []\ndup = Counter()')
sub('''            bad = [g for g in good if g[0][0] != "ALL" and not (g[0][0] & r["win"])]
            if bad:''', '''            bad = [g for g in good if g[0][0] != "ALL" and not (g[0][0] & r["win"])]
            place = r["win"] | r["sec"] if len(r["win"]) > 1 else r["sec"]
            if not bad and any(g[0][1] != "ALL" and not (g[0][1] & place) for g in good):
                ex_issue[y, "second differs from official second"] += 1
                if len(samples) < 40:
                    samples.append(("EX2", r["t"], r["d"], r["n"], [x[1] for x in rows], sorted(r["win"]), sorted(r["sec"])))
                continue
            if bad:''')
sub('''        r = R[rid]
        bases[w, y] += 0
''', '''        r = R[rid]
        if not rows:
            continue
        best = {}
        for row in rows:
            k = (row[1], row[2])
            if k in best:
                dup[w, "same numbers, other base or payoff (larger pool kept)", y, r["t"]] += 1
            if k not in best or (row[4] or 0) > (best[k][4] or 0):
                best[k] = row
        rows = list(best.values())
''')
sub('print("\\nEXACTA ISSUES"', 'print("\\nDUPLICATE / DROPPED ROWS", {" ".join(map(str, k)): v for k, v in sorted(dup.items(), key=str)})\nprint("\\nEXACTA ISSUES"')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
