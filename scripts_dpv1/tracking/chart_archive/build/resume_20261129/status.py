"""Read-only: chart archive status (logs + disk + batch files). No network."""
import csv, glob, json, os, sys
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.stdout.reconfigure(encoding='utf-8')
R = r"D:\Benter Model_v2 Data\benter-model_v2-data"; CA = R + r"\scripts_dpv1\tracking\chart_archive"
S = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(S + r"\inv_all.json"))
disk = {(r['track'], r['date']) for r in inv if not r['bad'] and r['pdf']}
disk_bad = {(r['track'], r['date']) for r in inv if r['bad'] or not r['pdf']}
# logs
last = {}; okrows = []; allrows = []
for lp in sorted(glob.glob(R + r"\chart_download_log_*.csv")):
    for r in csv.DictReader(open(lp, encoding='ascii', errors='replace')):
        allrows.append((os.path.basename(lp), r))
        if r['status'] in ('ok', 'none', 'error'):
            k = (r['track'], r['date']); prev = last.get(k)
            # ok/none are final; error only if nothing final
            if r['status'] in ('ok', 'none') or prev is None or prev == 'error': last[k] = r['status']
        if r['status'] == 'ok': okrows.append(r)
cnt = Counter(r['status'] for _, r in allrows)
print('log rows by status', dict(cnt))
arch_ok = {(r['track'], r['date']) for r in okrows}
# archive downloads = ok rows whose (track,date) is a job in any batch/test/probe file
jobfiles = sorted(glob.glob(CA + r"\batches\*.csv")) + [CA + r"\batch_00_test.csv"]
jobs = {}; order = []
for f in jobfiles:
    b = os.path.basename(f)
    if b in ('batch_index.csv',): continue
    for r in csv.DictReader(open(f, encoding='utf-8')):
        k = (r['track'], r['date'])
        if b.startswith('dropped_'): continue
        if k not in jobs: jobs[k] = (b, r); order.append(k)
arch = {k for k in arch_ok if k in jobs}
print('archive downloads (ok in log and a job):', len(arch), '; of them on disk now:', len(arch & disk))
by = defaultdict(Counter)
for t, d in arch: by[t][d[:4]] += 1
print('archive downloads by year:', dict(sorted(Counter(d[:4] for _, d in arch).items())))
print('total good chart files on D: (all, any naming):', len(disk), 'bad/non-pdf files:', len(disk_bad))
kg = {(r['track'], r['date']): r for r in csv.DictReader(open(CA + r"\known_gaps.csv", encoding='utf-8'))}
# remaining = jobs not on disk and not final in logs, not known gaps
rem = [k for k in order if k not in disk and last.get(k) not in ('ok', 'none') and k not in kg]
errs = [k for k in rem if last.get(k) == 'error']
print('remaining jobs (never asked or only errored):', len(rem), ' of which errored before:', len(errs), errs[:20])
remby = defaultdict(Counter)
for t, d in rem: remby[t][d[:4]] += 1
json.dump({'rem': rem, 'last': {f"{k[0]}|{k[1]}": v for k, v in last.items()}}, open(S + r"\status.json", 'w'))
src = Counter(jobs[k][0] for k in rem)
print('remaining by source file:', dict(src))
print('\nremaining by track x year:')
tr = {r['track_code']: r for r in csv.DictReader(open(CA + r"\tracks.csv", encoding='utf-8'))}
for t in sorted(remby, key=lambda t: (tr.get(t, {}).get('priority_group', 'z'), int(tr.get(t, {}).get('priority_rank') or 999))):
    c = remby[t]; print(f"  {t:<4} {tr.get(t,{}).get('priority_group','?')}{tr.get(t,{}).get('priority_rank','')}  shippers {tr.get(t,{}).get('ded_pp_last_race_count','')}  " + " ".join(f"{y}:{c[y]}" for y in sorted(c)) + f"  = {sum(c.values())}")
print('\nknown gaps:'); [print('  ', k, v['status'], v['retry_after']) for k, v in kg.items()]
